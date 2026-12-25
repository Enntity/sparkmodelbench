# SPDX-License-Identifier: AGPL-3.0-only
"""Multi-session KV cache retention & NVMe offload benchmark (working set >25M tokens + exact replay parity)."""
import concurrent.futures
import hashlib
import json
import random
from statistics import median
import time
import urllib.error
import urllib.request

from lanes.controls import chat_params


def _make_session_prefix(seed, session_idx, target_tokens):
    rng = random.Random(seed + session_idx * 4099)
    lines = max(32, target_tokens // 14)
    rows = "\n".join(
        f"kv-doc-{session_idx:03d}-line-{i:05d}: val={rng.randint(100000, 999999)} tag=T{i % 29}"
        for i in range(lines)
    )
    return f"Archive document {session_idx:03d} (seed {seed}):\n{rows}"


def _send_turn(base, model, key, prompt, max_tokens, seed, effort, portable, timeout=3600):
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
    ttft = None
    usage = {}
    chunks = []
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
                if txt and ttft is None:
                    ttft = time.monotonic() - t0
                if delta.get("content"):
                    chunks.append(delta["content"])
    wall = time.monotonic() - t0
    content = "".join(chunks)
    details = usage.get("prompt_tokens_details") or {}
    cached = details.get("cached_tokens")
    if cached is None:
        cached = usage.get("cached_tokens")
    return {
        "ttft_s": round(ttft if ttft is not None else wall, 4),
        "wall_s": round(wall, 3),
        "prompt_tokens": usage.get("prompt_tokens"),
        "cached_tokens": cached,
        "completion_tokens": usage.get("completion_tokens"),
        "output_sha256": hashlib.sha256(content.encode("utf-8")).hexdigest() if content else None,
    }


def run_kv_retention(base, model, key, context_limit, effort, settings, portable=False):
    """Warm N distinct long sessions (>25M tokens default), then replay earliest sessions for KV hit rate & exact parity."""
    session_tokens = int(settings.get("session_tokens", 131072))
    max_tokens = int(settings.get("output", 64))
    if context_limit and session_tokens + max_tokens + 128 > context_limit:
        summary = {"skip": f"session depth {session_tokens} exceeds context limit {context_limit}"}
        return summary, {"summary": summary, "warm": [], "replay": []}

    n_sessions = int(settings.get("sessions", 192))
    n_replay = min(n_sessions, int(settings.get("replay_sessions", 8)))
    warm_concurrency = max(1, int(settings.get("warm_concurrency", 4)))
    verify_exact = bool(settings.get("verify_exact_replay", True))
    seed = int(settings.get("seed", 20261224))
    timeout = int(settings.get("timeout_s", 3600))

    prompts_saved = {}
    warm_rows = []
    replay_rows = []
    t0 = time.monotonic()

    def _warm_one(idx, out_tokens):
        prefix = _make_session_prefix(seed, idx, session_tokens)
        prompt = f"{prefix}\n\nAcknowledge receipt of archive document {idx:03d} in one short line."
        if idx < n_replay:
            prompts_saved[idx] = prompt
        try:
            res = _send_turn(base, model, key, prompt, out_tokens, seed + idx, effort, portable, timeout=timeout)
            err = None
        except (OSError, ValueError, KeyError, RuntimeError, urllib.error.URLError) as exc:
            res = {"ttft_s": None, "wall_s": None, "prompt_tokens": None, "cached_tokens": None,
                   "completion_tokens": None, "output_sha256": None}
            err = str(exc)[:200]
        return {"session": idx, **res, "error": err}

    # Phase 1a: Warm the first n_replay baseline sessions serially with full output for clean cold TTFT & SHA-256.
    for idx in range(n_replay):
        warm_rows.append(_warm_one(idx, max_tokens))

    # Phase 1b: Warm the remaining eviction-filler sessions concurrently with max_tokens=1 to fill the >25M working set.
    filler_indices = list(range(n_replay, n_sessions))
    if filler_indices:
        if warm_concurrency > 1:
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(warm_concurrency, len(filler_indices))) as pool:
                warm_rows.extend(pool.map(lambda i: _warm_one(i, 1), filler_indices))
        else:
            for idx in filler_indices:
                warm_rows.append(_warm_one(idx, 1))

    # Phase 2: Replay the exact earliest prompts to test NVMe/KV retention AND cold-vs-replay output parity.
    hit_ratios = []
    speedups = []
    replay_ttfts = []
    exact_matches = 0
    cold_ttfts = [r["ttft_s"] for r in warm_rows[:n_replay] if r.get("ttft_s")]

    for idx in range(n_replay):
        prompt = prompts_saved[idx]
        try:
            res = _send_turn(base, model, key, prompt, max_tokens, seed + idx, effort, portable, timeout=timeout)
            err = None
        except (OSError, ValueError, KeyError, RuntimeError, urllib.error.URLError) as exc:
            res = {"ttft_s": None, "wall_s": None, "prompt_tokens": None, "cached_tokens": None,
                   "completion_tokens": None, "output_sha256": None}
            err = str(exc)[:200]
        pt = res.get("prompt_tokens")
        ct = res.get("cached_tokens")
        hit_ratio = (ct / pt) if isinstance(pt, int) and pt > 0 and isinstance(ct, int) else None
        if hit_ratio is not None:
            hit_ratios.append(min(1.0, max(0.0, hit_ratio)))
        cold_t = warm_rows[idx].get("ttft_s")
        rep_t = res.get("ttft_s")
        if rep_t is not None:
            replay_ttfts.append(rep_t)
        speedup = (cold_t / max(rep_t, 0.001)) if (cold_t and rep_t) else None
        if speedup is not None:
            speedups.append(speedup)
        cold_sha = warm_rows[idx].get("output_sha256")
        rep_sha = res.get("output_sha256")
        cache_hit_verified = bool(hit_ratio is not None and hit_ratio > 0.5)
        exact_ok = bool(verify_exact and cache_hit_verified and cold_sha and rep_sha and cold_sha == rep_sha)
        if exact_ok:
            exact_matches += 1
        replay_rows.append({
            "session": idx,
            **res,
            "cold_ttft_s": cold_t,
            "cold_output_sha256": cold_sha,
            "cache_hit_verified": cache_hit_verified,
            "exact_replay": exact_ok,
            "hit_ratio": round(hit_ratio, 4) if hit_ratio is not None else None,
            "speedup": round(speedup, 2) if speedup is not None else None,
            "error": err,
        })

    working_set_tokens = sum(r["prompt_tokens"] for r in warm_rows if isinstance(r.get("prompt_tokens"), int))
    summary = {
        "sessions": n_sessions,
        "session_tokens": session_tokens,
        "replay_sessions": n_replay,
        "working_set_tokens": working_set_tokens or n_sessions * session_tokens,
        "cache_hit_rate": round(median(hit_ratios), 4) if hit_ratios else None,
        "cold_ttft_median_s": round(median(cold_ttfts), 3) if cold_ttfts else None,
        "replay_ttft_median_s": round(median(replay_ttfts), 3) if replay_ttfts else None,
        "replay_speedup_median": round(median(speedups), 2) if speedups else None,
        "exact_replay_passed": exact_matches if verify_exact else None,
        "exact_replay_rate": round(exact_matches / n_replay, 4) if (verify_exact and n_replay) else None,
        "cache_counters_reported": len(hit_ratios) == n_replay,
        "wall_s": round(time.monotonic() - t0, 2),
    }
    return summary, {"summary": summary, "warm": warm_rows, "replay": replay_rows}
