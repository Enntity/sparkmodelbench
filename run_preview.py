#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Run the versioned suite against a serving endpoint."""
import argparse
import atexit
import contextlib
import hashlib
import json
import os
from pathlib import Path
import secrets
import select
import signal
import subprocess
import sys
import threading
import time

from preview_card import render
from lanes import ALL_LANES, GROUP_IDS, GROUPS, WORKLOAD_FILES, resolve_lanes
from lanes.agents import run_computer_use
from lanes.compliance import run_compliance
from lanes.concurrency import run_rewrite, run_sessions
from lanes.context import run_kv_retention, run_needles, run_prefill, size_text
from lanes.controls import VALID_EFFORTS, rigmark_extra_body
from lanes.correctness import measure_fidelity, run_bos_sink, run_determinism, run_sampling
from lanes.energy import PowerWatch
from lanes.smoothness import capture, run_pacing, run_prefill_stall
from leaderboard import capabilities

ROOT = Path(__file__).resolve().parent
PERF = ROOT / "upstream/rigmark"
QUALITY = ROOT / "upstream/rigmark-quality"
PLAN = json.loads((ROOT / "preview.json").read_text())


def write(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2) + "\n")
    tmp.replace(path)


def outlive_console(path):
    """Log what this run and its children print to `path`, and copy it to the console while there is one.

    A run is often started over ssh, and the connection can drop long before the last lane. The next
    line printed would then raise BrokenPipeError, or a hangup would end the run, between two lanes.
    """
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    log = path.open("wb", buffering=0)

    def copy(source, console):
        while chunk := os.read(source, 4096):
            with contextlib.suppress(OSError):
                log.write(chunk)
            try:  # a console that is gone, or takes nothing for 5 seconds, gets no more
                if console is not None and select.select([], [console], [], 5)[1]:
                    os.write(console, chunk)
                else:
                    console = None
            except OSError:
                console = None

    consoles, threads = {}, []
    for stream in (sys.stdout, sys.stderr):
        stream.flush()
        fd = stream.fileno()
        consoles[fd] = os.dup(fd)
        source, sink = os.pipe()
        os.dup2(sink, fd)
        os.close(sink)
        threads.append(threading.Thread(target=copy, args=(source, consoles[fd]), daemon=True))
        threads[-1].start()

    def restore():
        sys.stdout.flush()
        sys.stderr.flush()
        for fd, console in consoles.items():
            os.dup2(console, fd)
        for thread in threads:
            thread.join(10)

    atexit.register(restore)


def revision(path):
    return subprocess.check_output(["git", "-C", path, "rev-parse", "HEAD"], text=True).strip()


def _group_epilog():
    lines = ["capability groups (--group):"]
    for g in GROUPS:
        lines.append(f"  {g['id']:<12} {', '.join(g['lanes'])} — {g['exposes']}")
    return "\n".join(lines)


def quality_reply_cap(context_limit):
    """Tokens allowed per quality reply, always leaving two thirds of the context for the prompt.

    Servers reject a request whose prompt plus max_tokens exceeds the context window.
    """
    cap = PLAN["task_output_cap"]
    return min(cap, context_limit // 3) if context_limit else cap


def main():
    p = argparse.ArgumentParser(
        description=__doc__,
        epilog=_group_epilog(),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--base-url", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--metadata", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--comparison-id", default="sparkmodelbench-v2")
    p.add_argument("--trial", help="fresh shared text salt for a matched comparison")
    p.add_argument("--effort", choices=list(VALID_EFFORTS), default="low",
                   help="explicit reasoning effort for thinking-enabled lanes (default: low)")
    p.add_argument("--portable", action="store_true", help="chat-only endpoint: use standard C4 chat fields")
    p.add_argument("--group", nargs="+", choices=list(GROUP_IDS),
                   help="capability groups to execute (may be combined with --lanes; defaults to all 6 groups)")
    p.add_argument("--lanes", nargs="+", choices=ALL_LANES, default=None,
                   help="individual benchmark lanes to execute (defaults to the full Protocol 5 suite)")
    p.add_argument("--capabilities", choices=sorted(capabilities.PROFILES), metavar="PROFILE",
                   help="probe the named profile after the measured lanes, on the same server")
    p.add_argument("--build-revision", help="exact package commit or artifact digest for the capability receipt")
    p.add_argument("--skip-feature", action="append", default=[], help="omit an unavailable or separately tested probe")
    p.add_argument("--supplement-result", type=Path, help="only collect probes for an existing result, in a fresh output folder")
    p.add_argument("--allow-dirty", action="store_true", help="skip the clean-git workload check during local development")
    ops = p.add_argument_group("operational metadata (unscored)")
    ops.add_argument("--cold-boot-s", type=float,
                     help="cold boot time in seconds (empty JIT/compile cache + cold page cache -> first token)")
    ops.add_argument("--warm-boot-s", type=float,
                     help="warm boot time in seconds (cached JIT/graphs + local disk -> first token)")
    ops.add_argument("--boot-note", help="optional note describing boot measurement conditions")
    ops.add_argument("--extra-feature", action="append", default=[],
                     help="free-form extra feature supported by this build (repeatable, e.g. 'Session resumption on restart', "
                          "'No-restart abliteration / per-request steering', 'LoRA', 'Fine-tuning', 'Switchless multi-node', "
                          "'NVMe KV offload', 'OpenResponses / CustomTool')")
    p.add_argument("--power-node", action="append", default=[], metavar="SPARK",
                   help="measure energy and heat per lane: a Spark that serves the model, "
                        "as an ssh name or 'local' (repeat for every one)")
    p.add_argument("--power-meter", action="append", default=[], metavar="COMMAND",
                   help="read system-wide power from a wall meter instead of the Sparks' own sensors: a command run here that prints watts "
                        "and exits (repeat until the meters cover every --power-node Spark)")
    p.add_argument("--rate", type=float, choices=[0.25, 0.75, 1.5], help="pacing arrivals per second")
    p.add_argument("--streams", type=int, choices=[4, 8, 16], help="background streams during the stall test")
    p.add_argument("--control", action="store_true", help="measure probe waits without injecting a long prompt")
    args = p.parse_args()
    if args.rate:
        PLAN["pacing"]["rate_rps"] = args.rate
    if args.streams:
        PLAN["prefill_stall"]["decode_streams"] = args.streams
    if args.control:
        PLAN["prefill_stall"]["control"] = True
    if args.power_meter and not args.power_node:
        p.error("--power-meter needs --power-node for every Spark the meters cover")
    for flag_name, val in (("--cold-boot-s", args.cold_boot_s), ("--warm-boot-s", args.warm_boot_s)):
        if val is not None and not (val > 0 and val < float("inf")):
            p.error(f"{flag_name} must be a positive finite number")
    if args.capabilities:
        if not args.build_revision or set(args.skip_feature) - set(capabilities.PROFILES[args.capabilities]["requires"]):
            p.error("supply --build-revision and skip only features in the profile")
    elif args.supplement_result or args.skip_feature or args.build_revision:
        p.error("specify --capabilities PROFILE")
    if not args.allow_dirty:
        dirty = subprocess.check_output(["git", "-C", ROOT, "diff", "--name-only", "HEAD", "--", *WORKLOAD_FILES])
        if dirty:
            p.error("commit changes to measured workload files before starting a run")
    try:
        selected_lanes = resolve_lanes(args.lanes, args.group)
    except ValueError as exc:
        p.error(str(exc))
    pins = {}
    for path in (PERF, QUALITY):
        pin = subprocess.check_output(["git", "-C", ROOT, "rev-parse",
                                       "HEAD:" + str(path.relative_to(ROOT))], text=True).strip()
        if revision(path) != pin or subprocess.check_output(["git", "-C", path, "status", "--porcelain"]):
            p.error(f"restore the pinned clean submodule at {path}")
        pins[path.name] = pin
    sys.path.insert(0, str(PERF))
    import bench
    meta = bench.load_metadata(args.metadata)
    base = bench.validate_base_url(args.base_url)
    key = os.getenv("OPENAI_API_KEY", "")
    client = bench.Client(base, key, 1800)
    prompts, _ = bench.load_prompts(PERF / "prompts.json")
    out = args.out.resolve()
    if args.supplement_result:
        raw = args.supplement_result.read_bytes()
        prior = json.loads(raw)
        if prior["model"] != args.model or prior["appliance"] != meta:
            p.error("supplement must use identical model and appliance metadata")
        out.mkdir(parents=True, exist_ok=False)
        write(out / "capabilities.json", capabilities.capture(client, args.model, args.capabilities,
              raw, args.build_revision, args.skip_feature))
        return 0
    power = None
    if args.power_node:
        try:
            power = PowerWatch(args.power_node, args.power_meter)
            atexit.register(power.close)
            power.wait_ready()
        except (OSError, RuntimeError, ValueError) as exc:
            p.error(f"--power-node: {exc}")
    out.mkdir(parents=True, exist_ok=False)
    outlive_console(out.with_name(out.name + ".log"))
    trial = args.trial or secrets.token_hex(12)
    result = {"experimental": True, "dirty_allowed": args.allow_dirty, "suite": revision(ROOT), "protocol": PLAN, "upstreams": pins,
              "model": args.model, "appliance": meta, "trial": trial,
              "comparison_id": args.comparison_id, "effort": args.effort, "portable": args.portable,
              "requested": selected_lanes, "lanes": {}, "errors": {}}
    if args.group:
        result["requested_groups"] = list(args.group)
    if args.cold_boot_s is not None or args.warm_boot_s is not None:
        bt = {}
        if args.cold_boot_s is not None:
            bt["cold_s"] = round(args.cold_boot_s, 2)
        if args.warm_boot_s is not None:
            bt["warm_s"] = round(args.warm_boot_s, 2)
        if args.boot_note and args.boot_note.strip():
            bt["note"] = args.boot_note.strip()
        result["boot_times"] = bt
    if args.extra_feature:
        seen_ef = set()
        feats = []
        for raw_f in args.extra_feature:
            name = raw_f.strip()
            if name and name.lower() not in seen_ef:
                seen_ef.add(name.lower())
                feats.append(name)
        if feats:
            result["extra_features"] = feats
    if power:
        # A list, so the board's links into result.json still find the measured lanes.
        result["energy"] = {"scope": power.scope, "nodes": len(args.power_node), "lanes": []}
    summary = out / "result.json"
    write(summary, result)
    for lane in selected_lanes:
        print(f"Starting {lane}", flush=True)
        started = time.monotonic()
        try:
            # --- 1. Correctness & Fidelity ---
            if lane == "fidelity":
                plan = PLAN["fidelity"]
                summary_fid, raw_fid = measure_fidelity(
                    base, args.model, key, ROOT / plan["corpus"],
                    meta.get("context_limit"), args.portable, plan)
                write(out / "fidelity.json", raw_fid)
                result["lanes"][lane] = summary_fid
            elif lane == "determinism":
                sum_det, raw_det = run_determinism(base, args.model, key, args.effort, PLAN["determinism"], portable=args.portable)
                write(out / "determinism.json", raw_det)
                result["lanes"][lane] = sum_det
            elif lane == "sampling":
                sum_smp, raw_smp = run_sampling(base, args.model, key, args.effort, PLAN["sampling"], args.portable)
                write(out / "sampling.json", raw_smp)
                result["lanes"][lane] = sum_smp
            elif lane == "bos_sink":
                sum_snk, raw_snk = run_bos_sink(base, args.model, key, meta, args.effort, PLAN["bos_sink"], args.portable)
                write(out / "bos_sink.json", raw_snk)
                result["lanes"][lane] = sum_snk

            # --- 2. Agents & Computer Use ---
            elif lane == "quality":
                cmd = [QUALITY / "rigmark", "quality", "run", "--model", args.model, "--endpoint",
                       base + "/v1", "--output", out / "quality", "--seconds", str(PLAN["task_seconds"]),
                       "--max-output-tokens", str(quality_reply_cap(meta.get("context_limit")))]
                for task in PLAN["quality_tasks"]:
                    cmd.extend(["--task", task])
                if args.effort != "default":
                    cmd.extend(["--reasoning-effort", args.effort])
                if not args.portable:
                    cmd.extend(["--thinking", "on"])
                if key:
                    cmd.extend(["--api-key-env", "OPENAI_API_KEY"])
                subprocess.run(cmd, check=True)
                tasks = result["lanes"][lane] = {}
                for task in PLAN["quality_tasks"]:
                    r = json.loads((out / "quality" / f"{args.model.replace('/', '-')}-{task}.json").read_text())
                    usage = [e.get("usage") or {} for e in r["events"]]
                    tasks[task] = {"passed": r["artefact_passed"], "finished": r["conversation_finished"],
                                   "wall_s": r["elapsed_seconds"], "failure": r["failure"],
                                   "tokens": sum(u["completion_tokens"] for u in usage)
                                   if usage and all(isinstance(u.get("completion_tokens"), int) for u in usage)
                                   else None}
            elif lane == "computer_use":
                sum_cu, raw_cu = run_computer_use(base, args.model, key, args.effort, PLAN["computer_use"], portable=args.portable)
                write(out / "computer_use.json", raw_cu)
                result["lanes"][lane] = sum_cu

            # --- 3. Pacing & Smoothness ---
            elif lane == "pacing":
                sum_pc, raw_pc = run_pacing(
                    base, args.model, key, args.effort, PLAN["pacing"], portable=args.portable,
                )
                write(out / "pacing.json", raw_pc)
                result["lanes"][lane] = sum_pc
            elif lane == "prefill_stall":
                sum_ps, raw_ps = run_prefill_stall(
                    base, args.model, key, meta.get("context_limit"), args.effort,
                    PLAN["prefill_stall"], prompts["prefill_unit"], portable=args.portable,
                )
                write(out / "prefill_stall.json", raw_ps)
                result["lanes"][lane] = sum_ps
            elif lane == "c4":
                rounds = result["lanes"][lane] = {}
                transport_errors = []
                for i in range(PLAN["c4"]["repetitions"] + 1):
                    record = capture(base, args.model, key, f"{trial}-{i}", PLAN["c4"], args.portable)
                    write(out / f"c4-{i}.json", record)
                    for r in record["requests"]:
                        if r.get("error") or not r["done"] or not r["usage"]:
                            transport_errors.append(f"round {i} stream {r['stream']}: " +
                                                    (r.get("error") or "missing DONE/usage"))
                    rounds["warmup" if i == 0 else str(i)] = {
                        "complete": record["complete"], "wall_s": record["wall_s"],
                        "streams": [{k: r[k] for k in ("ttft_s", "max_visible_gap_s", "usage")}
                                    for r in record["requests"]]}
                    write(summary, result)
                if transport_errors:
                    raise RuntimeError("; ".join(transport_errors))

            # --- 4. Concurrency & Throughput ---
            elif lane == "decode":
                cmd = [PERF / "rigmark", "bench", "--model", args.model, "--base-url", base,
                       "--metadata", args.metadata.resolve(), "--label", "decode",
                       "--comparison-id", args.comparison_id, "--runs", str(PLAN["decode_runs"]),
                       "--decode-tokens", str(PLAN["decode_cap"]), "--skip-concurrency",
                       "--skip-prefill", "--output", out / "rigmark.json",
                       "--extra-body", json.dumps(rigmark_extra_body(args.effort, args.portable))]
                subprocess.run(cmd, check=True)
                data = json.loads((out / "rigmark.json").read_text())["decode"]
                result["lanes"][lane] = {name: {"tokens_s": row["decode_tokens_per_second"]["median"],
                                                "last_s": row["time_to_last_output_seconds"]["median"],
                                                "output_tokens": [r["completion_tokens"] for r in row["runs"]],
                                                "gate": row["completion_gate"]}
                                         for name, row in data.items()}
            elif lane == "rewrite":
                sum_rw, raw_rw = run_rewrite(base, args.model, key, args.effort, PLAN["rewrite"], args.portable)
                write(out / "rewrite.json", raw_rw)
                result["lanes"][lane] = sum_rw
            elif lane == "concurrency":
                plan = PLAN["concurrency"]
                extra = rigmark_extra_body(args.effort, args.portable)
                record = bench.run_concurrency(client, args.model, prompts, plan["levels"], plan["rounds"],
                                               plan["output"], plan["seed"], extra, plan["workload"],
                                               args.comparison_id)
                write(out / "concurrency.json", record)
                result["lanes"][lane] = {
                    level: {"aggregate_tokens_s": r["aggregate_end_to_end_tokens_per_second"]["median"],
                            "stream_tokens_s": r["per_stream_decode_tokens_per_second"]["median"],
                            "stream_ttft_s": r["per_stream_ttft_seconds"]["median"],
                            "output_tokens": [row["completion_tokens"] for row in r["rounds"]]}
                    for level, r in record.items()}
            elif lane == "sessions":
                sum_s, raw_s = run_sessions(base, args.model, key, args.effort, PLAN["sessions"], args.portable)
                write(out / "sessions.json", raw_s)
                result["lanes"][lane] = sum_s

            # --- 5. Long Context & KV Cache ---
            elif lane == "prefill":
                curve = result["lanes"][lane] = {}
                unit = prompts["prefill_unit"]
                sizing = size_text(base, args.model, key, unit, args.effort, args.portable)
                for depth in PLAN["prefill_depths"]:
                    if depth + 8 > meta["context_limit"]:
                        curve[depth] = {"skip": "context limit including output reserve"}
                        continue
                    curve[depth], record = run_prefill(base, args.model, key, unit, depth, PLAN["prefill_pairs"],
                                                       sizing, args.effort, args.portable)
                    write(out / f"prefill-{depth}.json", record)
                    write(summary, result)
            elif lane == "needles":
                summary_ndl, raw_ndl = run_needles(
                    base, args.model, key, meta.get("context_limit"),
                    args.effort, PLAN["needles"], portable=args.portable)
                write(out / "needles.json", raw_ndl)
                result["lanes"][lane] = summary_ndl
            elif lane == "kv_retention":
                sum_kv, raw_kv = run_kv_retention(
                    base, args.model, key, meta.get("context_limit"), args.effort,
                    PLAN["kv_retention"], portable=args.portable,
                )
                write(out / "kv_retention.json", raw_kv)
                result["lanes"][lane] = sum_kv

            # --- 6. API & Feature Compliance ---
            elif lane == "compliance":
                sum_cmp, raw_cmp = run_compliance(
                    client, args.model, meta.get("context_limit"), PLAN["compliance"]["features"],
                    base=base, key=key, effort=args.effort, portable=args.portable,
                )
                write(out / "compliance.json", raw_cmp)
                result["lanes"][lane] = sum_cmp
        except (RuntimeError, ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
            result["errors"][lane] = str(exc)
            print(f"{lane} failed: {exc}", file=sys.stderr, flush=True)
        if power and lane not in result["errors"]:
            result["energy"]["lanes"].append(power.record(lane, started, time.monotonic(), result["lanes"][lane], out))
        write(summary, result)
    if power:
        power.close()
        (out / "power.json").write_text(json.dumps(power.receipt()) + "\n")
    if args.capabilities:
        write(out / "capabilities.json", capabilities.capture(client, args.model, args.capabilities,
              summary.read_bytes(), args.build_revision, args.skip_feature))
    (out / "CARD.md").write_text(render(result))
    files = sorted(f for f in out.rglob("*") if f.is_file())
    (out / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out)}\n" for f in files))
    print(summary)
    return int(bool(result["errors"]))


if __name__ == "__main__":
    sys.exit(main())
