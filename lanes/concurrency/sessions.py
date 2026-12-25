# SPDX-License-Identifier: AGPL-3.0-only
"""High-concurrency multi-turn long-context sessions benchmark (32 and 64 concurrent sessions)."""
import concurrent.futures
import json
import random
from statistics import median
import threading
import time
import urllib.error
import urllib.request

from lanes.smoothness.pacing import jains_fairness, summarise_gaps
from lanes.controls import chat_params


def _percentile(values, pct):
    if not values:
        return None
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(round((pct / 100.0) * (len(s) - 1)))))
    return s[idx]


def _stream_chat(base, model, key, payload, timeout=900):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(base + "/v1/chat/completions", json.dumps(payload).encode("utf-8"), headers=headers)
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
    elapsed = time.monotonic() - t0
    gaps = [b - a for a, b in zip(times, times[1:])]
    comp = usage.get("completion_tokens") or 0
    decode_s = max(elapsed - (first or 0.0), 1e-6)
    return {
        "content": "".join(chunks),
        "ttft_s": first,
        "wall_s": elapsed,
        "finish_reason": finish_reason,
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": comp,
        "decode_tokens_s": round(comp / decode_s, 2) if comp else 0.0,
        "gaps_s": gaps,
        "cached_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens"),
    }


def _session_context(seed, session_id, target_tokens):
    rng = random.Random(seed + session_id * 997)
    lines = max(32, target_tokens // 14)
    body = "\n".join(
        f"sess-{session_id:03d}-row-{i:04d}: metric={rng.randint(1000, 9999)} zone=Z{i % 17} status=ok"
        for i in range(lines)
    )
    return f"Session {session_id} dossier:\n{body}"


def run_sessions(base, model, key, effort, settings, portable=False):
    """Run 32 and 64 concurrent multi-turn long-context sessions."""
    levels = [int(x) for x in settings["levels"]]
    target_tokens = int(settings.get("prompt_tokens_target", 4096))
    turns = int(settings.get("turns", 2))
    output_tokens = int(settings.get("output", 256))
    rounds = int(settings.get("rounds", 2))
    seed = int(settings.get("seed", 20261224))
    timeout = int(settings.get("timeout_s", 900))

    summary = {}
    raw = {"levels": {}}

    for level in levels:
        round_rows = []
        for r_idx in range(rounds):
            barrier = threading.Barrier(level)

            def run_one(s_idx):
                ctx = _session_context(seed + r_idx * 100000, s_idx, target_tokens)
                messages = [{
                    "role": "user",
                    "content": (
                        f"{ctx}\n\nSummarize the key metrics for session {s_idx} as a concise numbered list."
                    ),
                }]
                turn_ttfts = []
                turn_gaps = []
                turn_rates = []
                total_comp = 0
                ok = True
                err = None
                t_session = time.monotonic()
                barrier.wait()
                for t_idx in range(turns):
                    body = {
                        "model": model,
                        "messages": messages,
                        "max_tokens": output_tokens,
                        "stream": True,
                        "stream_options": {"include_usage": True},
                        **chat_params(thinking=False, effort=effort, temperature=0, top_p=1,
                                      seed=seed + s_idx + t_idx, portable=portable),
                    }
                    try:
                        res = _stream_chat(base, model, key, body, timeout=timeout)
                        if res["ttft_s"] is not None:
                            turn_ttfts.append(res["ttft_s"])
                        turn_gaps.extend(res["gaps_s"])
                        if res["decode_tokens_s"] > 0:
                            turn_rates.append(res["decode_tokens_s"])
                        total_comp += res["completion_tokens"]
                        if res["completion_tokens"] <= 0 or res["finish_reason"] not in ("stop", "length"):
                            ok = False
                            break
                        messages.append({"role": "assistant", "content": res["content"] or "Summary recorded."})
                        messages.append({
                            "role": "user",
                            "content": f"Turn {t_idx + 2}: list three anomalies or highlights from session {s_idx}.",
                        })
                    except (OSError, ValueError, KeyError, RuntimeError, urllib.error.URLError) as exc:
                        ok = False
                        err = str(exc)[:200]
                        break
                return {
                    "session": s_idx,
                    "complete": ok,
                    "completion_tokens": total_comp,
                    "decode_tokens_s": round(median(turn_rates), 2) if turn_rates else 0.0,
                    "ttfts_s": [round(x, 3) for x in turn_ttfts],
                    "_gaps_s": turn_gaps,
                    **summarise_gaps(turn_gaps),
                    "wall_s": round(time.monotonic() - t_session, 3),
                    "error": err,
                }

            t0 = time.monotonic()
            with concurrent.futures.ThreadPoolExecutor(max_workers=level) as pool:
                sessions = list(pool.map(run_one, range(level)))
            wall = time.monotonic() - t0
            completed = sum(1 for s in sessions if s["complete"])
            comp_tokens = sum(s["completion_tokens"] for s in sessions)
            all_ttfts = [t for s in sessions for t in s["ttfts_s"]]
            all_gaps = [g for s in sessions for g in s["_gaps_s"]]
            stream_rates = [s["decode_tokens_s"] for s in sessions if s["complete"] and s["decode_tokens_s"] > 0]
            clean_sessions = [{k: v for k, v in s.items() if k != "_gaps_s"} for s in sessions]
            round_rows.append({
                "round": r_idx + 1,
                "wall_s": round(wall, 3),
                "completed_sessions": completed,
                "total_sessions": level,
                "completion_rate": round(completed / level, 4) if level else 0.0,
                "completion_tokens": comp_tokens,
                "aggregate_tokens_s": round(comp_tokens / max(wall, 1e-6), 2),
                "ttft_p50_s": round(_percentile(all_ttfts, 50), 3) if all_ttfts else None,
                "ttft_p95_s": round(_percentile(all_ttfts, 95), 3) if all_ttfts else None,
                **summarise_gaps(all_gaps),
                "fairness": jains_fairness(stream_rates),
                "sessions": clean_sessions,
            })

        key_s = str(level)
        raw["levels"][key_s] = round_rows
        med_opt = lambda field, digits=2: (
            round(median(r[field] for r in round_rows if r.get(field) is not None), digits)
            if any(r.get(field) is not None for r in round_rows) else None
        )
        summary[key_s] = {
            "aggregate_tokens_s": round(median(r["aggregate_tokens_s"] for r in round_rows), 2),
            "completion_rate": round(median(r["completion_rate"] for r in round_rows), 4),
            "ttft_p50_s": med_opt("ttft_p50_s", 3),
            "ttft_p95_s": med_opt("ttft_p95_s", 3),
            "gap_p50_ms": med_opt("gap_p50_ms", 2),
            "gap_p95_ms": med_opt("gap_p95_ms", 2),
            "gap_p99_ms": med_opt("gap_p99_ms", 2),
            "max_gap_s": med_opt("max_gap_s", 4),
            "jitter_ratio": med_opt("jitter_ratio", 2),
            "smooth_share": med_opt("smooth_share", 4),
            "fairness": med_opt("fairness", 4),
            "wall_s": round(median(r["wall_s"] for r in round_rows), 2),
        }
    raw["summary"] = summary
    return summary, raw
