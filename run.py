#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Run the versioned suite against a serving endpoint."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import secrets
import socket
import subprocess
import sys
import threading
from urllib.parse import urlsplit

from leaderboard import capabilities, decode5
from card import render
from fidelity import measure_fidelity
from field_guide import capture
from needles import run_needles

ROOT = Path(__file__).resolve().parent
PERF = ROOT / "upstream/rigmark"
QUALITY = ROOT / "upstream/rigmark-quality"
PLAN = json.loads((ROOT / "protocol.json").read_text())

NVIDIA_SMI_FIELDS = (
    "name",
    "pci.device_id",
    "memory.total",
    "clocks.max.sm",
    "clocks.applications.graphics",
    "clocks.current.graphics",
    "enforced.power.limit",
    "driver_version",
    "compute_cap",
)


def _is_local_endpoint(base_url):
    host = (urlsplit(base_url).hostname or "").strip().lower()
    if not host:
        return False
    local_hosts = {"localhost", "127.0.0.1", "::1"}
    for candidate in (socket.gethostname(), socket.getfqdn()):
        clean = (candidate or "").strip().lower()
        if clean:
            local_hosts.add(clean)
            local_hosts.add(clean.split(".")[0])
    return host in local_hosts


def _read_mem_total_kib():
    meminfo = Path("/proc/meminfo")
    if not meminfo.is_file():
        return None
    try:
        for line in meminfo.read_text().splitlines():
            if line.startswith("MemTotal:"):
                parts = line.split()
                if len(parts) >= 2:
                    return int(parts[1])
    except (OSError, ValueError):
        return None
    return None


def _parse_smi_num(token):
    text = token.strip()
    if not text or text.startswith("["):
        return None
    try:
        return int(text) if "." not in text else float(text)
    except ValueError:
        return None


def capture_hardware_telemetry(base_url):
    """Collect local GPU, clock, architecture, and memory telemetry without failing on remote or non-GPU hosts."""
    if not _is_local_endpoint(base_url):
        return {"scope": "remote_endpoint", "verified": False}
    arch = platform.machine()
    mem_total_kib = _read_mem_total_kib()
    captured_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cmd = [
        "nvidia-smi",
        f"--query-gpu={','.join(NVIDIA_SMI_FIELDS)}",
        "--format=csv,noheader,nounits",
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        return {
            "scope": "local_endpoint",
            "verified": False,
            "arch": arch,
            "mem_total_kib": mem_total_kib,
            "gpu_count": 0,
            "gpus": [],
            "probe_error": str(exc),
            "captured_at": captured_at,
        }
    gpus = []
    for line in proc.stdout.splitlines():
        raw = line.strip()
        if not raw:
            continue
        parts = [p.strip() for p in raw.split(",")]
        if len(parts) < len(NVIDIA_SMI_FIELDS):
            continue
        gpus.append({
            "name": parts[0],
            "pci_device_id": parts[1],
            "memory_total_mib": _parse_smi_num(parts[2]),
            "clocks_max_sm_mhz": _parse_smi_num(parts[3]),
            "clocks_applications_graphics_mhz": _parse_smi_num(parts[4]),
            "clocks_current_graphics_mhz": _parse_smi_num(parts[5]),
            "enforced_power_limit_w": _parse_smi_num(parts[6]),
            "driver_version": parts[7],
            "compute_cap": parts[8],
        })
    observed = [
        g["clocks_current_graphics_mhz"]
        for g in gpus
        if isinstance(g.get("clocks_current_graphics_mhz"), (int, float))
    ]
    telemetry = {
        "scope": "local_endpoint",
        "verified": bool(gpus),
        "arch": arch,
        "mem_total_kib": mem_total_kib,
        "gpu_count": len(gpus),
        "gpus": gpus,
        "max_observed_sm_clock_mhz": max(observed) if observed else None,
        "captured_at": captured_at,
    }
    if not gpus:
        telemetry["probe_error"] = "nvidia-smi returned no GPU rows"
    return telemetry


class ClockSampler:
    """Poll active local GPU clocks during benchmark execution to capture peak load frequency."""

    def __init__(self, interval_s=2.0):
        self.interval_s = interval_s
        self.max_mhz = None
        self.sample_count = 0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True)

    def start(self):
        self._thread.start()
        return self

    def _sample_once(self):
        cmd = [
            "nvidia-smi",
            "--query-gpu=clocks.current.graphics,clocks.current.sm",
            "--format=csv,noheader,nounits",
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=5, check=True)
        except (OSError, subprocess.SubprocessError):
            return
        values = []
        for line in proc.stdout.splitlines():
            for part in line.split(","):
                val = _parse_smi_num(part)
                if isinstance(val, (int, float)) and val > 0:
                    values.append(val)
        if values:
            self.sample_count += 1
            peak = max(values)
            if self.max_mhz is None or peak > self.max_mhz:
                self.max_mhz = peak

    def _loop(self):
        while not self._stop.wait(self.interval_s):
            self._sample_once()

    def stop(self):
        self._stop.set()
        self._thread.join(timeout=3.0)
        return {
            "max_observed_sm_clock_mhz": self.max_mhz,
            "clock_sample_count": self.sample_count,
        }


def merge_hardware_telemetry(start, end, active_clocks=None):
    """Combine start-of-run, active-run, and end-of-run hardware telemetry snapshots."""
    if not isinstance(start, dict) or start.get("scope") != "local_endpoint":
        return start
    observed = [
        v for v in (
            start.get("max_observed_sm_clock_mhz"),
            (end or {}).get("max_observed_sm_clock_mhz"),
            (active_clocks or {}).get("max_observed_sm_clock_mhz"),
        )
        if isinstance(v, (int, float))
    ]
    verified = bool(start.get("verified") and (end or {}).get("verified"))
    merged = {**start, "verified": verified, "samples": {"start": start, "end": end}}
    if observed:
        merged["max_observed_sm_clock_mhz"] = max(observed)
    sample_count = (active_clocks or {}).get("clock_sample_count")
    if isinstance(sample_count, int) and sample_count > 0:
        merged["clock_sample_count"] = sample_count
    if not verified:
        merged["probe_error"] = (
            start.get("probe_error")
            or (end or {}).get("probe_error")
            or "incomplete hardware telemetry"
        )
    return merged


def write(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2) + "\n")
    tmp.replace(path)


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
                   default=["decode", "prefill", "c4", "quality", "needles", "fidelity"],
                   help="concurrency (RigMark's 1/2/4/8-request sweep) runs only when named")
    p.add_argument("--capabilities", choices=sorted(capabilities.PROFILES), metavar="PROFILE",
                   help="probe the named profile after the measured lanes, on the same server")
    p.add_argument("--build-revision", help="exact package commit or artifact digest for the capability receipt")
    p.add_argument("--skip-feature", action="append", default=[], help="omit an unavailable or separately tested probe")
    p.add_argument("--supplement-result", type=Path, help="only collect probes for an existing result, in a fresh output folder")
    args = p.parse_args()
    if args.capabilities:
        if not args.build_revision or set(args.skip_feature) - set(capabilities.PROFILES[args.capabilities]["requires"]):
            p.error("supply --build-revision and skip only features in the profile")
    elif args.supplement_result or args.skip_feature or args.build_revision:
        p.error("specify --capabilities PROFILE")
    dirty = subprocess.check_output(["git", "-C", ROOT, "diff", "--name-only", "HEAD", "--",
                                     "run.py", "leaderboard/decode5.py", "leaderboard/capabilities.py", "leaderboard/capability_profiles.json", "protocol.json", "field_guide.py",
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
        out.mkdir(parents=True, exist_ok=False)
        write(out / "capabilities.json", capabilities.capture(client, args.model, args.capabilities,
              raw, args.build_revision, args.skip_feature))
        return 0
    out.mkdir(parents=True, exist_ok=False)
    trial = args.trial or secrets.token_hex(12)
    start_telemetry = capture_hardware_telemetry(base)
    result = {"suite": revision(ROOT), "protocol": PLAN, "upstreams": pins,
              "model": args.model, "appliance": meta, "trial": trial,
              "comparison_id": args.comparison_id, "effort": args.effort, "portable": args.portable,
              "hardware_telemetry": start_telemetry,
              "requested": args.lanes, "lanes": {}, "errors": {}}
    summary = out / "result.json"
    write(summary, result)
    clock_sampler = (
        ClockSampler().start()
        if start_telemetry.get("scope") == "local_endpoint" and start_telemetry.get("verified")
        else None
    )
    try:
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
                    for depth in PLAN["prefill_depths"]:
                        if args.portable:
                            curve[depth] = {"skip": "chat-only mode; RigMark exact prefill requires token-ID completions"}
                            continue
                        if depth + 8 > meta["context_limit"]:
                            curve[depth] = {"skip": "context limit including output reserve"}
                            continue
                        record = bench.run_prefill(client, args.model, prompts, [depth],
                                                   PLAN["prefill_pairs"], args.comparison_id)[str(depth)]
                        curve[depth] = {k: {"ttft_s": v["ttft_seconds"]["median"],
                                            "tokens_s": v["effective_prefill_tokens_per_second"]["median"],
                                            "cached_tokens": [r["cached_prompt_tokens"] for r in v["runs"]]}
                                        for k,v in record.items()}
                        write(out / f"prefill-{depth}.json", record)
                        write(summary, result)
                elif lane == "concurrency":
                    plan = PLAN["concurrency"]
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
                    for i in range(PLAN["c4"]["repetitions"] + 1):
                        record = capture(base, args.model, key, f"{trial}-{i}", PLAN["c4"], args.portable)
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
                    plan = PLAN["fidelity"]
                    summary_fid, raw_fid = measure_fidelity(
                        base, args.model, key, ROOT / plan["corpus"],
                        meta.get("context_limit"), args.portable, plan)
                    write(out / "fidelity.json", raw_fid)
                    result["lanes"][lane] = summary_fid
                elif lane == "needles":
                    summary_ndl, raw_ndl = run_needles(
                        base, args.model, key, meta.get("context_limit"),
                        args.effort, PLAN["needles"])
                    write(out / "needles.json", raw_ndl)
                    result["lanes"][lane] = summary_ndl
                else:
                    cmd = [QUALITY / "rigmark", "quality", "run", "--model", args.model, "--endpoint",
                           base + "/v1", "--output", out / "quality", "--seconds", str(PLAN["task_seconds"]),
                           "--max-output-tokens", str(PLAN["task_output_cap"])]
                    for task in PLAN["quality_tasks"]:
                        cmd.extend(["--task", task])
                    if args.effort != "default":
                        cmd.extend(["--reasoning-effort", args.effort])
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
            except (RuntimeError, ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
                result["errors"][lane] = str(exc)
                print(f"{lane} failed: {exc}", file=sys.stderr, flush=True)
            write(summary, result)
    finally:
        active_clocks = clock_sampler.stop() if clock_sampler else None
    end_telemetry = capture_hardware_telemetry(base)
    result["hardware_telemetry"] = merge_hardware_telemetry(start_telemetry, end_telemetry, active_clocks=active_clocks)
    write(summary, result)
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
