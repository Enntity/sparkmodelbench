# SPDX-License-Identifier: AGPL-3.0-only
"""Interactive pacing & smoothness benchmark: Poisson mixed-arrival ITL, jitter, freeze gaps, and goodput."""
import concurrent.futures
import json
import math
import random
from statistics import median
import time
import urllib.error
import urllib.request

from lanes.controls import chat_params


def percentile(values, pct):
    if not values:
        return None
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(round((pct / 100.0) * (len(s) - 1)))))
    return s[idx]


def summarise_itl(gaps_s, smooth_budget_s=0.050):
    """Compute inter-token latency (ITL) smoothness metrics from inter-chunk gaps in seconds."""
    if not gaps_s:
        return {
            "itl_p50_ms": None,
            "itl_p95_ms": None,
            "itl_p99_ms": None,
            "max_gap_s": None,
            "jitter_ratio": None,
            "smooth_share": None,
        }
    p50 = percentile(gaps_s, 50)
    p95 = percentile(gaps_s, 95)
    p99 = percentile(gaps_s, 99)
    mx = max(gaps_s)
    smooth = sum(1 for g in gaps_s if g <= smooth_budget_s) / len(gaps_s)
    return {
        "itl_p50_ms": round(p50 * 1000.0, 2),
        "itl_p95_ms": round(p95 * 1000.0, 2),
        "itl_p99_ms": round(p99 * 1000.0, 2),
        "max_gap_s": round(mx, 4),
        "jitter_ratio": round(p99 / max(p50, 0.001), 2),
        "smooth_share": round(smooth, 4),
    }


def jains_fairness(values):
    """Jain's fairness index in (0, 1]; 1.0 means all streams received equal decode pacing."""
    pos = [v for v in values if isinstance(v, (int, float)) and v > 0]
    if not pos:
        return None
    s1 = sum(pos)
    s2 = sum(v * v for v in pos)
    if s2 <= 0:
        return None
    return round((s1 * s1) / (len(pos) * s2), 4)


def _make_prompt(seed, idx, is_long, long_tokens):
    rng = random.Random(seed + idx * 104729)
    if is_long:
        lines = max(32, long_tokens // 14)
        body = "\n".join(
            f"pace-doc-{idx:04d}-row-{i:04d}: val={rng.randint(1000, 9999)} lane=L{i % 19}"
            for i in range(lines)
        )
        return f"Context packet {idx}:\n{body}\n\nProvide a concise numbered breakdown of the top themes."
    pad = " ".join(f"topic-{idx}-{j}" for j in range(90))
    return f"Interactive turn {idx} ({pad}): write a clean numbered checklist of best practices."


def _stream_paced_request(base, model, key, prompt, max_tokens, seed, effort, portable, smooth_budget_s=0.050, timeout=600):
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
                if delta.get("content") or delta.get("reasoning_content") or delta.get("reasoning"):
                    times.append(time.monotonic())
                if choice.get("finish_reason"):
                    finish_reason = choice["finish_reason"]
    wall = time.monotonic() - t0
    ttft = (times[0] - t0) if times else None
    gaps = [b - a for a, b in zip(times, times[1:])]
    comp = int(usage.get("completion_tokens") or 0)
    decode_s = max(wall - (ttft or 0.0), 1e-6)
    return {
        "ttft_s": round(ttft, 4) if ttft is not None else None,
        "wall_s": round(wall, 3),
        "completion_tokens": comp,
        "decode_tokens_s": round(comp / decode_s, 2) if comp else 0.0,
        "finish_reason": finish_reason,
        "gaps_s": gaps,
        **summarise_itl(gaps, smooth_budget_s=smooth_budget_s),
    }


def run_pacing(base, model, key, effort, settings, portable=False):
    """Run a seeded Poisson mixed-arrival workload to measure interactive pacing, smoothness, and SLO goodput."""
    seed = int(settings.get("seed", 20261224))
    rate_rps = float(settings.get("rate_rps", 1.5))
    warmup_s = float(settings.get("warmup_s", 15.0))
    duration_s = float(settings.get("duration_s", 120.0))
    long_share = float(settings.get("long_share", 0.25))
    long_tokens = int(settings.get("long_tokens", 24576))
    max_tokens = int(settings.get("output", 256))
    legacy_ttft = settings.get("slo_ttft_s")
    slo_short_ttft_s = float(settings.get("slo_short_ttft_s", legacy_ttft if legacy_ttft is not None else 1.0))
    slo_long_ttft_s = float(settings.get("slo_long_ttft_s", legacy_ttft if legacy_ttft is not None else 3.0))
    slo_itl_p99_ms = float(settings.get("slo_itl_p99_ms", 60.0))
    smooth_budget_ms = float(settings.get("smooth_budget_ms", 50.0))
    smooth_budget_s = smooth_budget_ms / 1000.0
    timeout = int(settings.get("timeout_s", 600))

    # Build a deterministic Poisson arrival schedule over warmup_s + duration_s.
    rng = random.Random(seed)
    total_window = warmup_s + duration_s
    arrivals = []
    t = 0.0
    idx = 0
    while t < total_window:
        dt = -math.log(max(1e-9, 1.0 - rng.random())) / max(rate_rps, 1e-6)
        t += dt
        if t >= total_window:
            break
        arrivals.append((idx, t, rng.random() < long_share, t < warmup_s))
        idx += 1
    if not any(not is_w for _, _, _, is_w in arrivals):
        arrivals.append((idx, warmup_s, False, False))

    start_epoch = time.monotonic()

    def worker(item):
        req_idx, offset_s, is_long, is_warmup = item
        wait = (start_epoch + offset_s) - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        prompt = _make_prompt(seed, req_idx, is_long, long_tokens)
        try:
            res = _stream_paced_request(
                base, model, key, prompt, max_tokens, seed + req_idx, effort, portable,
                smooth_budget_s=smooth_budget_s, timeout=timeout,
            )
            complete = bool(res["completion_tokens"] > 0 and res["finish_reason"] in ("stop", "length"))
            err = None
        except (OSError, ValueError, KeyError, RuntimeError, urllib.error.URLError) as exc:
            res = {"ttft_s": None, "wall_s": None, "completion_tokens": 0, "decode_tokens_s": 0.0,
                   "finish_reason": None, "gaps_s": [], **summarise_itl([], smooth_budget_s=smooth_budget_s)}
            complete = False
            err = str(exc)[:200]
        itl_p99 = res["itl_p99_ms"]
        ttft_budget = slo_long_ttft_s if is_long else slo_short_ttft_s
        slo_met = bool(
            complete
            and res["ttft_s"] is not None and res["ttft_s"] <= ttft_budget
            and (itl_p99 is None or itl_p99 <= slo_itl_p99_ms)
        )
        return {
            "request": req_idx,
            "scheduled_s": round(offset_s, 3),
            "is_long": is_long,
            "warmup": is_warmup,
            "complete": complete,
            "slo_met": slo_met,
            "error": err,
            **{k: v for k, v in res.items() if k != "gaps_s"},
            "_gaps_s": res["gaps_s"],
        }

    max_workers = min(64, max(4, len(arrivals)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        rows = list(pool.map(worker, arrivals))

    measured = [r for r in rows if not r["warmup"]]
    all_gaps = [g for r in measured for g in r["_gaps_s"]]
    ttfts = [r["ttft_s"] for r in measured if r["ttft_s"] is not None]
    short_ttfts = [r["ttft_s"] for r in measured if not r["is_long"] and r["ttft_s"] is not None]
    long_ttfts = [r["ttft_s"] for r in measured if r["is_long"] and r["ttft_s"] is not None]
    rates = [r["decode_tokens_s"] for r in measured if r["complete"] and r["decode_tokens_s"] > 0]
    completed = sum(1 for r in measured if r["complete"])
    slo_ok = sum(1 for r in measured if r["slo_met"])
    itl_agg = summarise_itl(all_gaps, smooth_budget_s=smooth_budget_s)
    wall = round(time.monotonic() - start_epoch, 2)

    clean_rows = [{k: v for k, v in r.items() if k != "_gaps_s"} for r in rows]
    summary = {
        "rate_rps": rate_rps,
        "measured_requests": len(measured),
        "completed_requests": completed,
        "goodput_rate": round(slo_ok / len(measured), 4) if measured else 0.0,
        "slo_short_ttft_s": slo_short_ttft_s,
        "slo_long_ttft_s": slo_long_ttft_s,
        "slo_itl_p99_ms": slo_itl_p99_ms,
        "smooth_budget_ms": smooth_budget_ms,
        "ttft_p50_s": round(percentile(ttfts, 50), 4) if ttfts else None,
        "ttft_p95_s": round(percentile(ttfts, 95), 4) if ttfts else None,
        "short_ttft_p95_s": round(percentile(short_ttfts, 95), 4) if short_ttfts else None,
        "long_ttft_p95_s": round(percentile(long_ttfts, 95), 4) if long_ttfts else None,
        **itl_agg,
        "fairness": jains_fairness(rates),
        "median_stream_tokens_s": round(median(rates), 2) if rates else None,
        "wall_s": wall,
    }
    return summary, {"summary": summary, "requests": clean_rows}
