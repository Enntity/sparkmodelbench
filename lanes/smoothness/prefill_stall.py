# SPDX-License-Identifier: AGPL-3.0-only
"""Long-prefill interference benchmark: measure decode tail-stalls and short-request TTFT during a cold 131K prefill."""
import concurrent.futures
import json
from statistics import median
import threading
import time
import urllib.error
import urllib.request

from lanes.controls import chat_params


def _percentile(values, pct):
    if not values:
        return None
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(round((pct / 100.0) * (len(s) - 1)))))
    return s[idx]


def _make_long_prompt(salt, depth_tokens):
    lines = max(64, depth_tokens // 12)
    body = "\n".join(f"stall-{salt}-{i:06d}: alpha beta gamma delta epsilon" for i in range(lines))
    return f"Unique cold prompt {salt}:\n{body}\n\nReply with one short sentence summarizing the label prefix."


def _stream_gaps(base, model, key, prompt, max_tokens, seed, effort, portable, timeout=900):
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
        **chat_params(thinking=False, effort=effort, temperature=0, top_p=1, seed=seed, portable=portable),
    }
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(base + "/v1/chat/completions", json.dumps(body).encode("utf-8"), headers=headers)
    t0 = time.monotonic()
    times = []
    usage = {}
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
                if delta.get("content") or delta.get("reasoning_content") or delta.get("reasoning"):
                    times.append(time.monotonic())
    gaps = [b - a for a, b in zip(times, times[1:])]
    return {
        "ttft_s": round(times[0] - t0, 4) if times else None,
        "wall_s": round(time.monotonic() - t0, 3),
        "token_events": len(times),
        "timestamps": times,
        "gaps_s": gaps,
        "max_gap_s": round(max(gaps), 4) if gaps else None,
        "p99_gap_s": round(_percentile(gaps, 99), 4) if gaps else None,
        "usage": usage,
    }


def run_prefill_stall(base, model, key, context_limit, effort, settings, salt="stall", portable=False):
    """Hold active decode streams while injecting a cold long prompt and short interactive TTFT probes."""
    depth = int(settings.get("prefill_depth", 131072))
    if context_limit and depth + 64 > context_limit:
        summary = {"skip": f"prefill depth {depth} exceeds context limit {context_limit}"}
        return summary, {"summary": summary, "repeats": []}

    decode_streams = int(settings.get("decode_streams", 16))
    probe_offsets = [float(x) for x in settings.get("probe_offsets_s", [2, 5, 8, 11, 14])]
    probe_tokens = int(settings.get("probe_tokens", 500))
    probe_max_tokens = int(settings.get("probe_max_tokens", 16))
    decode_max_tokens = int(settings.get("decode_max_tokens", 2048))
    warmup_s = float(settings.get("warmup_s", 3.0))
    repeats = int(settings.get("repeats", 2))
    timeout = int(settings.get("timeout_s", 900))

    repeat_rows = []
    all_p99_stalls = []
    all_max_stalls = []
    all_probe_ttfts = []
    all_cold_ttfts = []

    for rep in range(repeats):
        prefill_started = threading.Event()
        prefill_done = threading.Event()
        window = {}

        def decode_worker(i):
            prompt = (
                f"Background decode stream {salt}-{rep}-{i}: write a long numbered technical glossary of "
                f"networking and GPU systems concepts starting at 1 and continuing without stopping."
            )
            try:
                res = _stream_gaps(base, model, key, prompt, decode_max_tokens, 20261224 + rep * 100 + i, effort, portable, timeout=timeout)
                return {"stream": i, **res, "error": None}
            except (OSError, ValueError, KeyError, RuntimeError, urllib.error.URLError) as exc:
                return {"stream": i, "timestamps": [], "gaps_s": [], "max_gap_s": None, "p99_gap_s": None,
                        "error": str(exc)[:200]}

        def cold_prefill_worker():
            time.sleep(warmup_s)
            prompt = _make_long_prompt(f"{salt}-{rep}", depth)
            window["start"] = time.monotonic()
            prefill_started.set()
            try:
                res = _stream_gaps(base, model, key, prompt, 16, 20261224 + rep * 100 + 99, effort, portable, timeout=timeout)
                window["end"] = time.monotonic()
                return {**res, "error": None}
            except (OSError, ValueError, KeyError, RuntimeError, urllib.error.URLError) as exc:
                window["end"] = time.monotonic()
                return {"ttft_s": None, "wall_s": None, "usage": {}, "error": str(exc)[:200]}
            finally:
                prefill_done.set()

        def probe_worker(idx, offset_s):
            prefill_started.wait(timeout=warmup_s + 30)
            target = window.get("start", time.monotonic()) + offset_s
            wait = target - time.monotonic()
            if wait > 0:
                # Don't block forever if the cold prefill already finished.
                prefill_done.wait(timeout=wait)
            if prefill_done.is_set() and idx > 0:
                return {"probe": idx, "offset_s": offset_s, "skipped": True, "ttft_s": None, "error": None}
            pad = " ".join(f"probe-{rep}-{idx}-{j}" for j in range(max(16, probe_tokens // 4)))
            prompt = f"{pad}\nReply with the single word READY."
            try:
                res = _stream_gaps(base, model, key, prompt, probe_max_tokens, 20261224 + rep * 100 + 50 + idx, effort, portable, timeout=timeout)
                return {"probe": idx, "offset_s": offset_s, "skipped": False, "ttft_s": res["ttft_s"],
                        "wall_s": res["wall_s"], "error": None}
            except (OSError, ValueError, KeyError, RuntimeError, urllib.error.URLError) as exc:
                return {"probe": idx, "offset_s": offset_s, "skipped": False, "ttft_s": None,
                        "error": str(exc)[:200]}

        with concurrent.futures.ThreadPoolExecutor(max_workers=decode_streams + len(probe_offsets) + 2) as pool:
            dec_futs = [pool.submit(decode_worker, i) for i in range(decode_streams)]
            pf_fut = pool.submit(cold_prefill_worker)
            pr_futs = [pool.submit(probe_worker, idx, off) for idx, off in enumerate(probe_offsets)]
            pf_res = pf_fut.result()
            pr_res = [f.result() for f in pr_futs]
            dec_res = [f.result() for f in dec_futs]

        # Collect decode inter-token gaps overlapping the cold prefill window (or all gaps if short).
        w_start = window.get("start", 0.0)
        w_end = window.get("end", float("inf"))
        window_gaps = []
        fallback_gaps = []
        for d in dec_res:
            ts = d.get("timestamps") or []
            for a, b in zip(ts, ts[1:]):
                gap = b - a
                fallback_gaps.append(gap)
                if b >= w_start and a <= w_end:
                    window_gaps.append(gap)
        gaps = window_gaps or fallback_gaps
        p99_stall = round(_percentile(gaps, 99), 4) if gaps else None
        max_stall = round(max(gaps), 4) if gaps else None
        probe_ttfts = [p["ttft_s"] for p in pr_res if p.get("ttft_s") is not None]
        if p99_stall is not None:
            all_p99_stalls.append(p99_stall)
        if max_stall is not None:
            all_max_stalls.append(max_stall)
        all_probe_ttfts.extend(probe_ttfts)
        if pf_res.get("ttft_s") is not None:
            all_cold_ttfts.append(pf_res["ttft_s"])

        repeat_rows.append({
            "repeat": rep + 1,
            "cold_prefill_ttft_s": pf_res.get("ttft_s"),
            "cold_prefill_error": pf_res.get("error"),
            "decode_p99_stall_s": p99_stall,
            "decode_max_stall_s": max_stall,
            "probe_ttfts_s": probe_ttfts,
            "probes": pr_res,
            "decode_streams_ok": sum(1 for d in dec_res if not d.get("error")),
        })

    summary = {
        "decode_streams": decode_streams,
        "prefill_depth": depth,
        "repeats": repeats,
        "decode_p99_stall_s": round(median(all_p99_stalls), 4) if all_p99_stalls else None,
        "decode_max_stall_s": round(median(all_max_stalls), 4) if all_max_stalls else None,
        "probe_ttft_p50_s": round(_percentile(all_probe_ttfts, 50), 4) if all_probe_ttfts else None,
        "probe_ttft_p95_s": round(_percentile(all_probe_ttfts, 95), 4) if all_probe_ttfts else None,
        "cold_prefill_ttft_s": round(median(all_cold_ttfts), 3) if all_cold_ttfts else None,
    }
    return summary, {"summary": summary, "repeats": repeat_rows}
