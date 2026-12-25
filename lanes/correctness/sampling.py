# SPDX-License-Identifier: AGPL-3.0-only
"""Lossless stock-sampling benchmark (temp=1.0, top_p=1.0) plus a temp=0 repeat check.

Two different replies at temperature 0 do not show that the server ignored it: batching and floating-point
order can also change them. The check therefore reports only whether the reply repeated.
"""
import concurrent.futures
import json
from statistics import median
import threading
import time
import urllib.error
import urllib.request

from lanes.smoothness.pacing import jains_fairness, summarise_gaps
from lanes.controls import chat_params

DIVERSE_PROMPT = (
    "Invent a completely new 12-word fictional proverb about stars and ocean tides. "
    "Return only the proverb."
)
DECODE_PROMPT = (
    "Write a clean, self-contained Python implementation of a lock-free ring buffer "
    "and a short explanation of memory ordering trade-offs."
)


def _stream_request(base, model, key, body, timeout=900):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(base + "/v1/chat/completions", json.dumps(body).encode("utf-8"), headers=headers)
    t0 = time.monotonic()
    first = None
    times = []
    chunks = []
    usage = {}
    finish_reason = None
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        for raw in resp:
            if not raw.startswith(b"data:"):
                continue
            val = raw[5:].strip()
            if val == b"[DONE]":
                break
            obj = json.loads(val)
            if obj.get("error"):
                raise RuntimeError(str(obj["error"])[:200])
            if obj.get("usage"):
                usage = obj["usage"]
            for choice in obj.get("choices", []):
                delta = choice.get("delta") or {}
                txt = delta.get("content") or delta.get("reasoning_content") or delta.get("reasoning") or ""
                if txt:
                    now = time.monotonic()
                    if first is None:
                        first = now - t0
                    times.append(now)
                if delta.get("content"):
                    chunks.append(delta["content"])
                if choice.get("finish_reason"):
                    finish_reason = choice["finish_reason"]
    wall = time.monotonic() - t0
    comp = int(usage.get("completion_tokens") or 0)
    decode_s = max(wall - (first or 0.0), 1e-6)
    gaps = [b - a for a, b in zip(times, times[1:])]
    return {
        "content": "".join(chunks),
        "ttft_s": round(first, 4) if first is not None else None,
        "wall_s": round(wall, 3),
        "completion_tokens": comp,
        "tokens_s": round(comp / decode_s, 2) if comp else 0.0,
        "finish_reason": finish_reason,
        "gaps_s": gaps,
        **summarise_gaps(gaps),
    }


def _contract_check(base, model, key, temperature, top_p, seed, effort, portable, timeout):
    """Check whether temperature 0 repeats its reply, and that temperature 1.0 gives different ones."""
    def ask(temp, tp, s):
        body = {
            "model": model,
            "messages": [{"role": "user", "content": DIVERSE_PROMPT}],
            "max_tokens": 96,
            "stream": True,
            "stream_options": {"include_usage": True},
            **chat_params(thinking=False, effort=effort, temperature=temp, top_p=tp, seed=s, portable=portable),
        }
        return _stream_request(base, model, key, body, timeout=timeout)["content"].strip()

    t0_a = ask(0, 1.0, seed)
    t0_b = ask(0, 1.0, seed + 17)
    temp0_repeats = bool(t0_a and t0_a == t0_b)

    samples = [ask(temperature, top_p, seed + 100 + i) for i in range(4)]
    non_empty = [s for s in samples if s]
    sampled_diverse = len(set(non_empty)) >= 2
    return {
        "temp0_repeats": temp0_repeats,
        "sampled_diverse": sampled_diverse,
        "temp0_outputs": [t0_a, t0_b],
        "sampled_unique": len(set(non_empty)),
    }


def run_sampling(base, model, key, effort, settings, portable=False):
    """Measure stock-sampling (temp=1.0, top_p=1.0) single-stream & concurrent throughput plus contract check."""
    temp = float(settings.get("temperature", 1.0))
    top_p = float(settings.get("top_p", 1.0))
    seed = int(settings.get("seed", 20261224))
    decode_runs = int(settings.get("decode_runs", 3))
    decode_cap = int(settings.get("decode_cap", 1024))
    levels = [int(x) for x in settings.get("concurrency_levels", [1, 16, 32])]
    conc_out = int(settings.get("concurrency_output", 256))
    rounds = int(settings.get("rounds", 2))
    timeout = int(settings.get("timeout_s", 900))

    t0 = time.monotonic()
    contract = _contract_check(base, model, key, temp, top_p, seed, effort, portable, timeout)

    # Single-stream stock-sampling decode
    decode_rows = []
    for i in range(decode_runs):
        body = {
            "model": model,
            "messages": [{"role": "user", "content": f"Run {i}: {DECODE_PROMPT}"}],
            "max_tokens": decode_cap,
            "stream": True,
            "stream_options": {"include_usage": True},
            **chat_params(thinking=False, effort=effort, temperature=temp, top_p=top_p, seed=seed + i, portable=portable),
        }
        decode_rows.append(_stream_request(base, model, key, body, timeout=timeout))

    # Concurrent stock-sampling throughput
    conc_summary = {}
    conc_raw = {}
    for level in levels:
        round_aggs = []
        round_rows = []
        for r_idx in range(rounds):
            barrier = threading.Barrier(level)

            def worker(idx):
                body = {
                    "model": model,
                    "messages": [{"role": "user", "content": f"Sampled stream {r_idx}-{idx}: {DECODE_PROMPT}"}],
                    "max_tokens": conc_out,
                    "stream": True,
                    "stream_options": {"include_usage": True},
                    **chat_params(thinking=False, effort=effort, temperature=temp, top_p=top_p,
                                  seed=seed + r_idx * 1000 + idx, portable=portable),
                }
                barrier.wait()
                return _stream_request(base, model, key, body, timeout=timeout)

            rt0 = time.monotonic()
            with concurrent.futures.ThreadPoolExecutor(max_workers=level) as pool:
                rows = list(pool.map(worker, range(level)))
            rwall = time.monotonic() - rt0
            tokens = sum(r["completion_tokens"] for r in rows)
            agg = round(tokens / max(rwall, 1e-6), 2)
            rgaps = [g for r in rows for g in r.get("gaps_s", [])]
            rrates = [r["tokens_s"] for r in rows if r["tokens_s"] > 0]
            round_aggs.append(agg)
            round_rows.append({"round": r_idx + 1, "wall_s": round(rwall, 3),
                               "completion_tokens": tokens, "aggregate_tokens_s": agg,
                               **summarise_gaps(rgaps), "fairness": jains_fairness(rrates)})
        med_f = lambda field, digits=2: (
            round(median(r[field] for r in round_rows if r.get(field) is not None), digits)
            if any(r.get(field) is not None for r in round_rows) else None
        )
        conc_summary[str(level)] = {
            "aggregate_tokens_s": round(median(round_aggs), 2),
            "gap_p99_ms": med_f("gap_p99_ms", 2),
            "max_gap_s": med_f("max_gap_s", 4),
            "fairness": med_f("fairness", 4),
        }
        conc_raw[str(level)] = round_rows

    c1_tps = round(median(r["tokens_s"] for r in decode_rows), 2) if decode_rows else None
    dec_gaps = [g for r in decode_rows for g in r.get("gaps_s", [])]
    clean_decode = [{k: v for k, v in r.items() if k != "gaps_s"} for r in decode_rows]
    summary = {
        "temperature": temp,
        "top_p": top_p,
        "temp0_repeats": contract["temp0_repeats"],
        "sampled_diverse": contract["sampled_diverse"],
        "decode_tokens_s": c1_tps,
        **summarise_gaps(dec_gaps),
        "concurrency": conc_summary,
        "wall_s": round(time.monotonic() - t0, 2),
    }
    return summary, {"summary": summary, "contract": contract, "decode": clean_decode, "concurrency": conc_raw}
