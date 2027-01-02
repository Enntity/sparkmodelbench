#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Run the versioned suite against a serving endpoint."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys

from leaderboard import capabilities, decode5, protocol6, responses, readiness
from card import render
from fidelity import measure_fidelity
from field_guide import capture
from needles import run_needles

ROOT = Path(__file__).resolve().parent
PERF = ROOT / "upstream/rigmark"
QUALITY = ROOT / "upstream/rigmark-quality"
PLAN = json.loads((ROOT / "protocol.json").read_text())


def write(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2) + "\n")
    tmp.replace(path)


def write_generation(out, client, raw, revision, settings, original=None):
    receipt = protocol6.candidate(client, raw, revision, settings)
    name = "generation.json"
    if original is not None and original.exists():
        receipt["original_sha256"] = hashlib.sha256(original.read_bytes()).hexdigest()
        name = protocol6.SUPPLEMENT
    write(out / name, receipt)
    protocol6.report(receipt["generation"])


def revision(path):
    return subprocess.check_output(["git", "-C", path, "rev-parse", "HEAD"], text=True).strip()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base-url", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--metadata", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--comparison-id", default="sparkmodelbench-v1")
    p.add_argument("--trial", help="fresh shared text salt for a matched comparison")
    p.add_argument("--effort", choices=["low", "medium", "xhigh", "default"], default="low")
    p.add_argument("--portable", action="store_true", help="chat-only endpoint: skip exact prefill and use standard C4 chat fields")
    p.add_argument("--lanes", nargs="+", choices=["decode", "prefill", "c4", "quality", "needles", "fidelity", "concurrency"],
                   default=None,
                   help="Protocol 6 defaults to all seven lanes including concurrency")
    p.add_argument("--capabilities", choices=sorted(capabilities.PROFILES), metavar="PROFILE",
                   help="probe the named profile after the measured lanes, on the same server")
    p.add_argument("--build-revision", help="exact package commit or artifact digest for the evidence receipt")
    p.add_argument("--skip-feature", action="append", default=[], help="omit an unavailable or separately tested probe")
    p.add_argument("--supplement-result", type=Path, help="only collect probes for an existing result, in a fresh output folder")
    p.add_argument("--generation-only", action="store_true",
                   help="capture generation.json alone for an existing result with --protocol 6")
    p.add_argument("--protocol", type=int, choices=(5, 6), default=6,
                   help="6 (default) is required for new measurements. Use 5 for historical reproduction only")
    p.add_argument("--execution", type=Path, help="Protocol 6 execution profile JSON")
    p.add_argument("--model-display", help="exact leaderboard model display name for local NLL diagnostics")
    args = p.parse_args()
    if args.lanes is None:
        args.lanes = list(readiness.LANES if args.protocol == 6 else readiness.LANES[:-1])
    protocol = PLAN if args.protocol == 6 else json.loads((ROOT / "protocol5.json").read_text())
    if args.generation_only:
        if args.protocol != 6 or not args.supplement_result:
            p.error("--generation-only requires --protocol 6 and --supplement-result")
        if args.capabilities or args.skip_feature:
            p.error("--generation-only cannot be combined with --capabilities or --skip-feature")
    if args.protocol == 6:
        if not args.execution or not args.build_revision or not (args.capabilities or args.generation_only):
            p.error("Protocol 6 requires --execution, --build-revision and --capabilities or --generation-only")
        if not re.fullmatch(r"[a-fA-F0-9]{40}|sha256:[a-fA-F0-9]{64}", args.build_revision):
            p.error("Protocol 6 requires an immutable commit or artifact digest")
        settings = protocol6.disclosure(json.loads(args.execution.read_text()))
    elif args.execution:
        p.error("use --protocol 6 with --execution")
    if args.capabilities:
        if not args.build_revision or set(args.skip_feature) - set(capabilities.PROFILES[args.capabilities]["requires"]):
            p.error("supply --build-revision and skip only features in the profile")
    elif not args.generation_only and (args.supplement_result or args.skip_feature or args.build_revision):
        p.error("specify --capabilities PROFILE")
    dirty = subprocess.check_output(["git", "-C", ROOT, "diff", "--name-only", "HEAD", "--",
                                     "run.py", "leaderboard/feature_probes.py", "leaderboard/readiness.py",
                                     "leaderboard/policy.py", "leaderboard/nll_references.json",
                                     "leaderboard/protocol6.py", "leaderboard/responses.py", "protocol5.json", "leaderboard/decode5.py", "leaderboard/capabilities.py", "leaderboard/capability_profiles.json", "protocol.json", "field_guide.py",
                                     "fidelity.py", "needles.py", "fidelity_corpus.json"])
    if dirty:
        p.error("commit changes to measured workload files before starting a run")
    if len(args.lanes) != len(set(args.lanes)):
        p.error("each lane can be requested once")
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
        if args.protocol == 6:
            entry_path = args.supplement_result.parent / "entry.json"
            if entry_path.is_file():
                submitted = json.loads(entry_path.read_text())
                if responses.has_bank(submitted):
                    p.error("use verify_answers.py for this model")
                pinned = submitted.get("build_revision")
                if pinned and pinned != args.build_revision:
                    p.error("supplement must match the original build revision")
            if prior.get("protocol", {}).get("version") == 6 and settings != prior.get("execution"):
                p.error("supplement must match the original execution profile")
            original = args.supplement_result.parent / "generation.json"
            if original.exists() and json.loads(original.read_text()).get("probe") == responses.PROBE:
                p.error("shared answer receipt already captured")
            if original.exists():
                previous = protocol6.read_candidate(original, raw, {"build_revision": args.build_revision}, prior)
                if previous["generation"].get("probe", protocol6.LEGACY) != protocol6.LEGACY:
                    p.error("current generation probe already captured. Request review of the existing receipt")
                if settings != previous["execution"]:
                    p.error("supplement must match the original execution profile")
        out.mkdir(parents=True, exist_ok=False)
        if args.capabilities:
            write(out / "capabilities.json", capabilities.capture(client, args.model, args.capabilities,
                  raw, args.build_revision, args.skip_feature, extended=True))
        if args.protocol == 6:
            write_generation(out, client, raw, args.build_revision, settings,
                             args.supplement_result.parent / "generation.json")
        return 0
    out.mkdir(parents=True, exist_ok=False)
    trial = args.trial or secrets.token_hex(12)
    result = {"suite": revision(ROOT), "protocol": protocol, "upstreams": pins,
              "model": args.model, "appliance": meta, "trial": trial,
              "comparison_id": args.comparison_id, "effort": args.effort, "portable": args.portable,
              "requested": args.lanes, "lanes": {}, "errors": {}}
    if args.protocol == 6:
        result["execution"] = settings
        monitor = protocol6.Monitor(base)
        monitor.start()
    summary = out / "result.json"
    write(summary, result)
    for lane in args.lanes:
        print(f"Starting {lane}", flush=True)
        try:
            if lane == "decode":
                raw, result["lanes"][lane] = decode5.measure(result, client)
                write(out / "rigmark.json", raw)
                if raw["duplicate_outputs"]:
                    print("Review repeated answers:", raw["duplicate_outputs"], file=sys.stderr)
            elif lane == "prefill":
                curve = result["lanes"][lane] = {}
                for depth in protocol["prefill_depths"]:
                    if args.portable:
                        curve[depth] = {"skip": "chat-only mode; RigMark exact prefill requires token-ID completions"}
                        continue
                    if depth + 8 > meta["context_limit"]:
                        curve[depth] = {"skip": "context limit including output reserve"}
                        continue
                    record = bench.run_prefill(client, args.model, prompts, [depth],
                                               protocol["prefill_pairs"], args.comparison_id)[str(depth)]
                    curve[depth] = {k: {"ttft_s": v["ttft_seconds"]["median"],
                                        "tokens_s": v["effective_prefill_tokens_per_second"]["median"],
                                        "cached_tokens": [r["cached_prompt_tokens"] for r in v["runs"]]}
                                    for k,v in record.items()}
                    write(out / f"prefill-{depth}.json", record)
                    write(summary, result)
            elif lane == "concurrency":
                plan = protocol["concurrency"]
                extra = {} if args.effort == "default" else {"reasoning_effort": args.effort}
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
            elif lane == "c4":
                rounds = result["lanes"][lane] = {}
                transport_errors = []
                for i in range(protocol["c4"]["repetitions"] + 1):
                    record = capture(base, args.model, key, f"{trial}-{i}", protocol["c4"], args.portable)
                    write(out / f"c4-{i}.json", record)
                    for r in record["requests"]:
                        if r.get("error") or not r["done"] or not r["usage"]:
                            transport_errors.append(f"round {i} stream {r['stream']}: " +
                                                    (r.get("error") or "missing DONE/usage"))
                    rounds["warmup" if i == 0 else str(i)] = {
                        "complete": record["complete"], "wall_s": record["wall_s"],
                        "streams": [{k: r[k] for k in ("ttft_s","max_visible_gap_s","usage")}
                                    for r in record["requests"]]}
                    write(summary, result)
                if transport_errors:
                    raise RuntimeError("; ".join(transport_errors))
            elif lane == "fidelity":
                plan = protocol["fidelity"]
                summary_fid, raw_fid = measure_fidelity(
                    base, args.model, key, ROOT / plan["corpus"],
                    meta.get("context_limit"), args.portable, plan)
                write(out / "fidelity.json", raw_fid)
                result["lanes"][lane] = summary_fid
            elif lane == "needles":
                summary_ndl, raw_ndl = run_needles(
                    base, args.model, key, meta.get("context_limit"),
                    args.effort, protocol["needles"])
                write(out / "needles.json", raw_ndl)
                result["lanes"][lane] = summary_ndl
            else:
                cmd = [QUALITY / "rigmark", "quality", "run", "--model", args.model, "--endpoint",
                       base + "/v1", "--output", out / "quality", "--seconds", str(protocol["task_seconds"]),
                       "--max-output-tokens", str(protocol["task_output_cap"])]
                for task in protocol["quality_tasks"]:
                    cmd.extend(["--task", task])
                if args.effort != "default":
                    cmd.extend(["--reasoning-effort", args.effort])
                if key:
                    cmd.extend(["--api-key-env", "OPENAI_API_KEY"])
                subprocess.run(cmd, check=True)
                tasks = result["lanes"][lane] = {}
                for task in protocol["quality_tasks"]:
                    r = json.loads((out / "quality" / f"{args.model.replace('/', '-')}-{task}.json").read_text())
                    usage = [e.get("usage") or {} for e in r["events"]]
                    tasks[task] = {"passed": r["artefact_passed"], "finished": r["conversation_finished"],
                                   "wall_s": r["elapsed_seconds"], "failure": r["failure"],
                                   "tokens": sum(u["completion_tokens"] for u in usage)
                                   if usage and all(isinstance(u.get("completion_tokens"), int) for u in usage)
                                   else None}
        except (RuntimeError, ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
            result["errors"][lane] = str(exc)
            print(f"{lane} failed: {exc}", file=sys.stderr, flush=True)
        write(summary, result)
    if args.protocol == 6:
        result["telemetry"] = monitor.finish()
        write(summary, result)
        if args.capabilities in responses.BANKS:
            answers = protocol6.answer_candidate(client, summary.read_bytes(), args.build_revision, args.capabilities)
            if not protocol6.save_answers(out, answers, "generation.json"):
                print("Incomplete answer pairs or missing overlap. Keep and disclose this capture.", file=sys.stderr)
        else:
            write_generation(out, client, summary.read_bytes(), args.build_revision, settings)
    if args.capabilities:
        write(out / "capabilities.json", capabilities.capture(client, args.model, args.capabilities,
              summary.read_bytes(), args.build_revision, args.skip_feature, extended=args.protocol == 6))
    if args.protocol == 6:
        report = readiness.report(out, args.model_display)
        write(out / "readiness.json", report)
        readiness.show(report)
    (out / "CARD.md").write_text(render(result))
    files = sorted(f for f in out.rglob("*") if f.is_file())
    (out / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out)}\n" for f in files))
    print(summary)
    return int(bool(result["errors"]))


if __name__ == "__main__":
    sys.exit(main())
