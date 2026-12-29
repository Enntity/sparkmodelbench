# SPDX-License-Identifier: AGPL-3.0-only
"""Ranked Protocol 5. Generate and replay the same fifteen requests from a trial."""
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PERF = ROOT / "upstream/rigmark"
KINDS = ("code", "prose", "structured")
CODE = (
    "TTL cache with Get, Set and lazy expiry",
    "sliding window rate limiter with AllowN and Reset",
    "deduplication set with Seen and expiry",
    "retry budget with Consume and periodic replenishment",
    "rolling event counter with Add and Count over a fixed window",
)
PROSE = (
    "use managed databases or operate them internally",
    "cache API results at the edge or scale the origin",
    "use spot instances for batch jobs or reserve capacity",
    "build an observability stack or buy a hosted service",
    "replicate storage across regions or rely on backups",
)
KEYS = (("size", "area"), ("value", "squared"), ("side", "tiles"),
        ("width", "cells"), ("rank", "score"))


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def cases(trial):
    if not isinstance(trial, str) or not trial.strip():
        raise ValueError("missing trial seed")
    def draw(label):
        return int(digest(f"smb5/{trial}/{label}"), 16)
    for kind, choices in zip(KINDS, (CODE, PROSE, KEYS)):
        for i, item in enumerate(sorted(choices, key=lambda x: draw(f"{kind}/{x}")), 1):
            value = draw(f"{kind}/{i}")
            spec = None
            if kind == "code":
                prompt = (f"Implement a compact, production-quality Go package for one concurrency-safe {item}. "
                          f"Include an injectable clock, constructor validation, and table-driven tests using a fake clock. "
                          f"Include a boundary test at {10 + value % 90} seconds. Return only one implementation code block "
                          "and one test code block, each with its filename, and no prose. Keep the complete answer below 1,100 words.")
            elif kind == "prose":
                prompt = (f"Write a thoughtful internal engineering memo of roughly 700 words. A team of "
                          f"{5 + value % 16} engineers with a monthly budget of USD {10 + value // 16 % 80},000 "
                          f"must decide whether to {item}. Weave cost, latency, reliability, opportunity cost, "
                          "and reversibility into natural prose. Make a clear recommendation, acknowledge uncertainty, and avoid lists.")
            else:
                a, b = item
                start = 1 + 10 * (i - 1) + value % 10
                spec = (a, b, start)
                prompt = (f"Return a JSON array containing 50 objects. Each object must have exactly the integer fields "
                          f"{a} and {b}, where {a} runs from {start} through {start+49} and {b} is {a} multiplied by itself. "
                          "Output only valid JSON with no Markdown fence or commentary.")
            yield kind, i, prompt, spec


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def gate(bench, row, spec):
    if not spec:
        return bench.validate_visible_output(row)
    failure = bench.normal_stream_end(row)
    if failure:
        return failure
    a, b, start = spec
    try:
        data = json.loads(row["output"], object_pairs_hook=unique)
        if isinstance(data, list) and len(data) == 50 and all(
            obj == {a: n, b: n*n} and type(obj[a]) is int and type(obj[b]) is int
            for n, obj in enumerate(data, start)
        ):
            return {"valid": True}
    except ValueError:
        pass
    return {"valid": False, "error": "expected 50 exact integer pairs"}


def measure(result, client=None, receipt=None):
    sys.path.insert(0, str(PERF))
    import bench
    system = json.loads((PERF / "prompts.json").read_text())["system"]
    plan, trial = result["protocol"], result["trial"]
    effort = result["effort"]
    extra = {} if effort == "default" else {"reasoning_effort": effort}
    decode = {k: {"runs": []} for k in KINDS}
    seen = {}
    flags = []
    for kind, i, prompt, spec in cases(trial):
        nonce = bench.nonce(result["comparison_id"], "decode", kind, i)
        body = bench.build_chat_payload(result["model"], system, f"Request nonce: {nonce}\n\n{prompt}",
                                        plan["decode_cap"], 20260905, extra)
        if receipt is None:
            print(f"decode/{kind} {i}/5", flush=True)
            row = client.stream("/v1/chat/completions", body)
        else:
            row = dict(receipt["decode"][kind]["runs"][i-1])
        output = row["output"]
        count, seconds = row["completion_tokens"], row["decode_seconds"]
        speed = row["decode_tokens_per_second"]
        if (type(count) is not int or count < 1 or not math.isfinite(seconds) or seconds < 0
                or not math.isfinite(speed) or speed < 0 or row["output_sha256"] != digest(output)
                or "stream_done_marker" not in row or (count > 1 and (seconds <= 0 or row["measured_sse_events"] < 2))
                or abs(speed * seconds - (count-1)) > .000501 * seconds + .000000501 * speed + 1e-7):
            raise ValueError(f"invalid {kind} timing or output at {i}")
        row.update(run=i, request=body, completion_validation=gate(bench, row, spec))
        key = digest(" ".join(output.split()))
        if output.strip() and key in seen:
            flags.append([seen[key], f"{kind}/{i}"])
        seen[key] = f"{kind}/{i}"
        decode[kind]["runs"].append(row)
    summary = {}
    for kind, group in decode.items():
        rows = group["runs"]
        for key in ("decode_tokens_per_second", "ttft_seconds", "time_to_last_output_seconds", "wall_seconds"):
            group[key] = bench.summarise(rows, key)
        group["completion_gate"] = {"passed": sum(r["completion_validation"]["valid"] for r in rows), "total": len(rows)}
        summary[kind] = {"tokens_s": group["decode_tokens_per_second"]["median"],
                         "last_s": group["time_to_last_output_seconds"]["median"],
                         "output_tokens": [r["completion_tokens"] for r in rows], "gate": group["completion_gate"]}
    return {"trial": trial, "decode": decode, "duplicate_outputs": flags}, summary


def validate(path, result):
    plans = [json.loads((ROOT / name).read_text()) for name in ("protocol5.json", "protocol.json")]
    if result.get("experimental") or result.get("protocol") not in plans:
        raise ValueError("expected ranked Protocol 5 or 6, not a preview or modified plan")
    raw = json.loads((path / "rigmark.json").read_text(), object_pairs_hook=unique)
    expected, summary = measure(result, receipt=raw)
    if raw != expected or result["lanes"]["decode"] != summary:
        raise ValueError("decode requests, gates or summaries differ from replay")
    if expected["duplicate_outputs"]:
        print(f"REVIEW {path.name}: identical answers across distinct prompts {expected['duplicate_outputs']}", file=sys.stderr)
