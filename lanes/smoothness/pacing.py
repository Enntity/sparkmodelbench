# SPDX-License-Identifier: AGPL-3.0-only
"""Interactive pacing & smoothness benchmark: Poisson mixed-arrival stream gaps, jitter, freezes, and goodput.

A stream gap is the pause between two pieces of streamed text, as a client sees it. One piece can hold
several tokens, so this is not the time per token. Gaps cover reasoning and answer together; the answer's
own first text and gaps are reported beside them.
"""
import concurrent.futures
import math
import random
from statistics import median
import time

from lanes.stream import percentile, stream_chat


def summarise_gaps(gaps_s, smooth_budget_s=0.050):
    """Summarise the pauses, in seconds, between the pieces of text a client received."""
    if not gaps_s:
        return {
            "gap_p50_ms": None,
            "gap_p95_ms": None,
            "gap_p99_ms": None,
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
        "gap_p50_ms": round(p50 * 1000.0, 2),
        "gap_p95_ms": round(p95 * 1000.0, 2),
        "gap_p99_ms": round(p99 * 1000.0, 2),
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
    slo_gap_p99_ms = float(settings.get("slo_gap_p99_ms", 60.0))
    smooth_budget_ms = float(settings.get("smooth_budget_ms", 50.0))
    smooth_budget_s = smooth_budget_ms / 1000.0
    long_pause_s = float(settings.get("long_pause_s", 0.5))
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

    prompts = [_make_prompt(seed, req_idx, is_long, long_tokens) for req_idx, _, is_long, _ in arrivals]
    start_epoch = time.monotonic()

    def worker(item):
        req_idx, offset_s, is_long, is_warmup = item
        wait = (start_epoch + offset_s) - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        sent_s = time.monotonic() - start_epoch
        try:
            res = stream_chat(base, model, key, prompts[req_idx], max_tokens, seed + req_idx, effort, portable, timeout)
            err = None
        except (OSError, ValueError, KeyError, RuntimeError) as exc:
            res = {"ttft_s": None, "answer_ttft_s": None, "wall_s": None, "gaps_s": [], "answer_gaps_s": [],
                   "finish_reason": None, "usage": {}}
            err = str(exc)[:200]
        tokens = int(res["usage"].get("completion_tokens") or 0)
        complete = bool(tokens > 0 and res["finish_reason"] in ("stop", "length"))
        gaps = summarise_gaps(res["gaps_s"], smooth_budget_s=smooth_budget_s)
        gap_p99 = gaps["gap_p99_ms"]
        ttft_budget = slo_long_ttft_s if is_long else slo_short_ttft_s
        slo_met = bool(
            complete
            and res["ttft_s"] is not None and res["ttft_s"] <= ttft_budget
            and (gap_p99 is None or gap_p99 <= slo_gap_p99_ms)
        )
        return {
            "request": req_idx,
            "scheduled_s": round(offset_s, 3),
            "sent_s": round(sent_s, 3),
            "is_long": is_long,
            "warmup": is_warmup,
            "complete": complete,
            "slo_met": slo_met,
            "error": err,
            **{k: res[k] for k in ("ttft_s", "answer_ttft_s", "wall_s", "finish_reason")},
            "completion_tokens": tokens,
            "decode_tokens_s": round(tokens / max(res["wall_s"] - (res["ttft_s"] or 0.0), 1e-6), 2) if tokens else 0.0,
            **gaps,
            "_gaps_s": res["gaps_s"],
            "_answer_gaps_s": res["answer_gaps_s"],
        }

    # One thread per request: with fewer, a slow engine would keep requests waiting in this client, unmeasured.
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(arrivals)) as pool:
        rows = list(pool.map(worker, arrivals))

    measured = [r for r in rows if not r["warmup"]]
    all_gaps = [g for r in measured for g in r["_gaps_s"]]
    answer_gaps = [g for r in measured for g in r["_answer_gaps_s"]]
    answer_ttfts = [r["answer_ttft_s"] for r in measured if r["answer_ttft_s"] is not None]
    streamed = [r for r in measured if r["ttft_s"] is not None]
    paused = sum(1 for r in streamed if (r["max_gap_s"] or 0.0) > long_pause_s)
    ttfts = [r["ttft_s"] for r in measured if r["ttft_s"] is not None]
    short_ttfts = [r["ttft_s"] for r in measured if not r["is_long"] and r["ttft_s"] is not None]
    long_ttfts = [r["ttft_s"] for r in measured if r["is_long"] and r["ttft_s"] is not None]
    rates = [r["decode_tokens_s"] for r in measured if r["complete"] and r["decode_tokens_s"] > 0]
    completed = sum(1 for r in measured if r["complete"])
    slo_ok = sum(1 for r in measured if r["slo_met"])
    gap_agg = summarise_gaps(all_gaps, smooth_budget_s=smooth_budget_s)
    wall = round(time.monotonic() - start_epoch, 2)

    clean_rows = [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows]
    summary = {
        "rate_rps": rate_rps,
        "measured_requests": len(measured),
        "completed_requests": completed,
        "goodput_rate": round(slo_ok / len(measured), 4) if measured else 0.0,
        "slo_short_ttft_s": slo_short_ttft_s,
        "slo_long_ttft_s": slo_long_ttft_s,
        "slo_gap_p99_ms": slo_gap_p99_ms,
        "smooth_budget_ms": smooth_budget_ms,
        "ttft_p50_s": round(percentile(ttfts, 50), 4) if ttfts else None,
        "ttft_p95_s": round(percentile(ttfts, 95), 4) if ttfts else None,
        "short_ttft_p95_s": round(percentile(short_ttfts, 95), 4) if short_ttfts else None,
        "long_ttft_p95_s": round(percentile(long_ttfts, 95), 4) if long_ttfts else None,
        **gap_agg,
        "long_pause_s": long_pause_s,
        "long_pause_share": round(paused / len(streamed), 4) if streamed else None,
        "answer_requests": len(answer_ttfts),
        "answer_ttft_p95_s": round(percentile(answer_ttfts, 95), 4) if answer_ttfts else None,
        "answer_gap_p99_ms": round(percentile(answer_gaps, 99) * 1000.0, 2) if answer_gaps else None,
        "max_send_delay_s": round(max(r["sent_s"] - r["scheduled_s"] for r in rows), 3),
        "fairness": jains_fairness(rates),
        "median_stream_tokens_s": round(median(rates), 2) if rates else None,
        "wall_s": wall,
    }
    return summary, {"summary": summary, "requests": clean_rows}
