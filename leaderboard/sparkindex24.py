# SPDX-License-Identifier: AGPL-3.0-only
"""Independent preview. Only consumes completed 2.3 measurements and references."""
import math
from statistics import median


def rank_key(score):
    """Both reviewed loads take priority, even when measured agreement is zero."""
    return score.get("measured_decode") == 2, score["total_exact"]


def coverage(run):
    profile = run["capabilities"]
    costs = {k: 3 for k in ("vision", "tools", "reasoning")
             if profile["features"].get(k) in ("disabled", "unsupported", "limited")}
    native, limit = profile["context"], run["context_limit"]
    if native and type(limit) is int and 0 < limit < native:
        halvings = math.log2(native / max(131072, limit))
        if halvings > 0:
            costs["context"] = 2 * min(3, halvings)
    return costs


def staggered(c4, anchor, startup):
    """8 wall, 5 first token, 4 continuity, 3 completion before scaling."""
    empty = dict(wall=0, first=0, continuity=0, completion=0)
    if not c4 or not c4.get("median_wall_s"):
        return empty, []
    rounds = [r for r in c4["rounds"] if r["round"] != "warmup"]
    if len(rounds) != 3 or any(len(r["ttfts_s"]) != 4 for r in rounds):
        return empty, []
    times = [t for r in rounds for t in r["ttfts_s"]]
    valid = lambda x: type(x) in (float, int) and 0 <= x < math.inf
    medians = [round(median(col), 3) if all(map(valid, col)) else None
               for col in zip(*(r["ttfts_s"] for r in rounds))]
    first = sum(min(1, startup / max(t, 0.01)) for t in times if valid(t)) / len(times)
    gap = c4.get("max_gap_s")
    wall = c4["median_wall_s"]
    ratio = min(1, (anchor.get("best_c4_wall_s") or wall) / wall)
    complete = sum(r["complete"] for r in rounds) / len(rounds)
    if anchor.get("c4_always_thinking"):
        # No visible-gap comparison for reasoning-only output. Retain startup.
        return dict(wall=12 * ratio, first=5 * first, continuity=0,
                    completion=3 * (c4.get("token_completion_rate") or 0)), medians
    return dict(wall=8 * ratio, first=5 * first,
                continuity=4 * min(1, 2 / max(0.01, gap)) if valid(gap) else 0,
                completion=3 * complete), medians


def adjusted(run, anchor, evidence, *, startup=2):
    m = run["metrics"]
    score = run["composite"]
    subs, pillars = score["subscores"], score["pillars"]
    f = m.get("fidelity") or {}
    prompt = {}
    for name in ("short", "long_32k"):
        delta = f.get(name + "_delta_nll")
        if (f.get("supported") and delta is not None and f.get(name + "_tokens")
                and not f.get(name + "_non_finite")
                and (name == "short" or f.get("long_32k_status") == "verified")):
            prompt[name] = 4 * max(0, 1 - max(0, delta - 0.015) / 0.120)
    gen = evidence.get("generation") or {}
    reviewed = gen.get("status") == "reviewed"
    matched = [v["agreement"] for v in gen.get("profiles", {}).values()
               if reviewed and v["agreement"] is not None]
    costs = coverage(run)
    c4, ttft = staggered(m.get("c4"), anchor, startup)
    # Use the same published time scales, including task-speed credit.
    speed = (math.fsum(c4.values()) / 2 + pillars["prefill"] * 8 / 15
             + (pillars["decode"] + pillars["concurrency"] + subs["task_speed"]) / 2)
    parts = dict(quality=20 * m["quality"]["passed"] / 12 + subs["decode_gates"],
                 lookup=10 * subs["needles"] / 12, prompt=sum(prompt.values()),
                 generation=6 * sum(matched), features=15 - sum(costs.values()), speed=speed)
    total = math.fsum(parts.values())
    return dict(total=round(total, 1), total_exact=round(total, 4),
                pillars={k: round(v, 4) for k, v in parts.items()},
                deductions={k: round(v, 4) for k, v in costs.items()},
                measured_prompt=list(prompt), measured_decode=len(matched),
                c4={k: round(v, 4) for k, v in c4.items()}, ttft=ttft, **evidence)
