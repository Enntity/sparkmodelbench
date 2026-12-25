# SPDX-License-Identifier: AGPL-3.0-only
"""Batch-invariance, temp=0 determinism, and cold-vs-prefix-cached continuation invariance benchmark."""
import concurrent.futures
import hashlib
import json
import random
import threading
import time
import urllib.error
import urllib.request

from lanes.controls import chat_params

PROBES = (
    "Write a concise Python function implementing a thread-safe LRU cache with get and put.",
    "Explain step-by-step how Raft elects a leader and handles split votes in 120 words.",
    "Output a valid JSON object listing five European capitals with their rivers and populations.",
    "Write a short C function to compute CRC32 over a byte buffer without lookup tables.",
)


def _complete(base, model, key, prompt, max_tokens, seed, effort, portable=False, timeout=600):
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "stream": False,
        **chat_params(thinking=True, effort=effort, temperature=0, top_p=1, seed=seed, portable=portable),
    }
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(base + "/v1/chat/completions", json.dumps(body).encode("utf-8"), headers=headers)
    t0 = time.monotonic()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    elapsed = time.monotonic() - t0
    if isinstance(data, dict) and data.get("error"):
        raise RuntimeError(str(data["error"])[:200])
    choice = data["choices"][0]
    msg = choice.get("message") or {}
    reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""
    text = reasoning + "\n---\n" + (msg.get("content") or "")
    usage = data.get("usage") or {}
    details = usage.get("prompt_tokens_details") or {}
    return {
        "content": msg.get("content") or "",
        "reasoning": reasoning,
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "finish_reason": choice.get("finish_reason"),
        "prompt_tokens": usage.get("prompt_tokens"),
        "cached_tokens": details.get("cached_tokens", usage.get("cached_tokens")),
        "completion_tokens": usage.get("completion_tokens"),
        "wall_s": round(elapsed, 3),
    }


def _build_prefix(seed, idx, target_tokens):
    rng = random.Random(seed + idx * 7919)
    lines = max(32, target_tokens // 14)
    body = "\n".join(
        f"det-prefix-{idx}-{i:05d}: metric={rng.randint(1000, 9999)} shard=S{i % 13} state=active"
        for i in range(lines)
    )
    return f"Deterministic reference corpus {idx} (seed {seed}):\n{body}\n"


def _build_tail(seed, idx, target_tokens):
    rng = random.Random(seed + idx * 104729)
    lines = max(16, target_tokens // 14)
    body = "\n".join(
        f"det-tail-{idx}-{i:05d}: delta={rng.randint(10000, 99999)} bucket=B{i % 17} flag=ok"
        for i in range(lines)
    )
    return f"Continuation addendum {idx}:\n{body}\n"


def run_determinism(base, model, key, effort, settings, portable=False):
    """Compare temp=0 outputs: solo vs solo repeat, solo vs busy batch (short + long cold prefill),
    and cold vs full- and partial-prefix cached continuations."""
    n_prompts = min(int(settings.get("prompts", 4)), len(PROBES))
    n_long_batch = max(0, min(int(settings.get("long_batch_prompts", min(2, n_prompts))), len(PROBES)))
    long_batch_tokens = int(settings.get("long_batch_tokens", 6144))
    batch_size = max(n_prompts + n_long_batch, int(settings.get("batch_size", 16)))
    prefix_tokens = int(settings.get("prefix_tokens", 12288))
    partial_tail_tokens = int(settings.get("partial_tail_tokens", 2048))
    max_tokens = int(settings.get("max_tokens", 1024))
    seed = int(settings.get("seed", 20261224))
    timeout = int(settings.get("timeout_s", 600))

    prompts = list(PROBES[:n_prompts])
    long_batch_prompts = [
        f"{_build_prefix(seed + 30000, idx, long_batch_tokens)}\n"
        f"Batch prefill task {idx}: using the corpus above, answer concisely: {PROBES[idx]}"
        for idx in range(n_long_batch)
    ]
    solo_a = []
    solo_b = []
    t0 = time.monotonic()

    # 1. Solo baseline (c=1) for short probes
    for idx, prompt in enumerate(prompts):
        solo_a.append(_complete(base, model, key, prompt, max_tokens, seed + idx, effort, portable=portable, timeout=timeout))

    # 2. Solo repeat (c=1) — checks run-to-run determinism and catches temp=0 clamping
    for idx, prompt in enumerate(prompts):
        solo_b.append(_complete(base, model, key, prompt, max_tokens, seed + idx, effort, portable=portable, timeout=timeout))

    # 3. Embedded in busy mixed batch (c=batch_size: short probes + fresh cold long-prefill probes + varied fillers)
    barrier = threading.Barrier(batch_size)

    def batch_worker(slot):
        if slot < n_prompts:
            kind = "short_probe"
            probe_idx = slot
            prompt = prompts[probe_idx]
            s = seed + probe_idx
            mt = max_tokens
        elif slot < n_prompts + n_long_batch:
            kind = "long_probe"
            probe_idx = slot - n_prompts
            prompt = long_batch_prompts[probe_idx]
            s = seed + 500 + probe_idx
            mt = max_tokens
        else:
            kind = "filler"
            probe_idx = None
            pad = " ".join(f"item-{slot}-{j}" for j in range(40 * (1 + (slot % 4))))
            prompt = f"Background traffic {slot}: {pad}\nSummarize the numbered items above briefly."
            s = seed + 1000 + slot
            mt = max_tokens + (slot % 3) * 32
        barrier.wait()
        try:
            res = _complete(base, model, key, prompt, mt, s, effort, portable=portable, timeout=timeout)
            return {"slot": slot, "kind": kind, "probe_idx": probe_idx, "result": res, "error": None}
        except (OSError, ValueError, KeyError, RuntimeError, urllib.error.URLError) as exc:
            return {"slot": slot, "kind": kind, "probe_idx": probe_idx, "result": None, "error": str(exc)[:200]}

    with concurrent.futures.ThreadPoolExecutor(max_workers=batch_size) as pool:
        batch_rows = list(pool.map(batch_worker, range(batch_size)))

    batched_short = {row["probe_idx"]: row for row in batch_rows if row["kind"] == "short_probe"}
    batched_long = {row["probe_idx"]: row for row in batch_rows if row["kind"] == "long_probe"}

    # 3b. Solo baseline for the long-prefill probes (launched cold in step 3, compared against c=1 here)
    long_batch_cases = []
    long_batch_matches = 0
    for idx, prompt in enumerate(long_batch_prompts):
        b_row = batched_long.get(idx) or {}
        b_res = b_row.get("result")
        try:
            s_res = _complete(base, model, key, prompt, max_tokens, seed + 500 + idx, effort, portable=portable, timeout=timeout)
            s_err = None
        except (OSError, ValueError, KeyError, RuntimeError, urllib.error.URLError) as exc:
            s_res = None
            s_err = str(exc)[:200]
        b_ct = b_res["cached_tokens"] if b_res else None
        cold_in_batch = bool(b_res and (b_ct is None or b_ct == 0))
        has_out = bool(s_res and (s_res["content"] or s_res["reasoning"]))
        lb_ok = bool(b_res and s_res and has_out and cold_in_batch and b_res["sha256"] == s_res["sha256"])
        if lb_ok:
            long_batch_matches += 1
        long_batch_cases.append({
            "probe_index": idx,
            "batch_sha256": b_res["sha256"] if b_res else None,
            "solo_sha256": s_res["sha256"] if s_res else None,
            "batch_cached_tokens": b_ct,
            "solo_cached_tokens": s_res["cached_tokens"] if s_res else None,
            "cold_in_batch": cold_in_batch,
            "batch_invariant": lb_ok,
            "batch_error": b_row.get("error"),
            "solo_error": s_err,
        })

    # 4a. Cold vs full-prompt prefix-cached continuation invariance (12K prompt)
    prefix_cases = []
    full_prefix_matches = 0
    n_prefix = min(2, n_prompts)
    for idx in range(n_prefix):
        prefix_cold = _build_prefix(seed + 50000, idx, prefix_tokens)
        prompt_target = (
            f"{prefix_cold}\nFinal task: using the corpus label above, answer concisely: {prompts[idx]}"
        )
        try:
            cold_res = _complete(base, model, key, prompt_target, max_tokens, seed + 200 + idx, effort, portable=portable, timeout=timeout)
            cached_res = _complete(base, model, key, prompt_target, max_tokens, seed + 200 + idx, effort, portable=portable, timeout=timeout)
            cold_has_out = bool(cold_res["content"] or cold_res["reasoning"])
            cold_ct = cold_res["cached_tokens"]
            rep_ct = cached_res["cached_tokens"]
            cache_hit_verified = bool(isinstance(rep_ct, int) and rep_ct > 0 and (cold_ct is None or cold_ct == 0))
            p_ok = bool(cold_has_out and cache_hit_verified and cold_res["sha256"] == cached_res["sha256"])
            p_err = None if cache_hit_verified else "replay did not report cached_tokens > 0 after cold pass"
        except (OSError, ValueError, KeyError, RuntimeError, urllib.error.URLError) as exc:
            cold_res = cached_res = None
            cache_hit_verified = False
            p_ok, p_err = False, str(exc)[:200]
        if p_ok:
            full_prefix_matches += 1
        prefix_cases.append({
            "index": idx,
            "mode": "full_prefix",
            "cold_sha256": cold_res["sha256"] if cold_res else None,
            "cached_sha256": cached_res["sha256"] if cached_res else None,
            "cold_cached_tokens": cold_res["cached_tokens"] if cold_res else None,
            "replay_cached_tokens": cached_res["cached_tokens"] if cached_res else None,
            "cache_hit_verified": cache_hit_verified,
            "prefix_invariant": p_ok,
            "error": p_err,
        })

    # 4b. Partial-prefix cached + uncached chunked tail invariance (warm prefix only, then partial-hit + 2K uncached tail vs full-cached)
    partial_prefix_cases = []
    partial_prefix_matches = 0
    n_partial = min(2, n_prompts)
    for idx in range(n_partial):
        shared_prefix = _build_prefix(seed + 80000, idx, prefix_tokens)
        warmup_prompt = f"{shared_prefix}\n{_build_tail(seed + 90000, idx, 64)}\nAcknowledge receipt in one word."
        target_tail = _build_tail(seed + 95000, idx, partial_tail_tokens)
        partial_prompt = (
            f"{shared_prefix}\n{target_tail}\n"
            f"Final task: using both the corpus and continuation addendum above, answer concisely: {prompts[idx]}"
        )
        try:
            warm_res = _complete(base, model, key, warmup_prompt, 1, seed + 300 + idx, effort, portable=portable, timeout=timeout)
            partial_res = _complete(base, model, key, partial_prompt, max_tokens, seed + 400 + idx, effort, portable=portable, timeout=timeout)
            full_res = _complete(base, model, key, partial_prompt, max_tokens, seed + 400 + idx, effort, portable=portable, timeout=timeout)
            has_out = bool(partial_res["content"] or partial_res["reasoning"])
            p_ct = partial_res["cached_tokens"]
            p_pt = partial_res["prompt_tokens"]
            f_ct = full_res["cached_tokens"]
            partial_hit_verified = bool(
                isinstance(p_ct, int) and p_ct > 0
                and isinstance(p_pt, int) and p_pt > p_ct
            )
            full_hit_verified = bool(isinstance(f_ct, int) and isinstance(p_ct, int) and f_ct > p_ct)
            cache_hit_verified = partial_hit_verified and full_hit_verified
            pp_ok = bool(has_out and cache_hit_verified and partial_res["sha256"] == full_res["sha256"])
            if not partial_hit_verified:
                pp_err = "partial-prefix pass did not report 0 < cached_tokens < prompt_tokens"
            elif not full_hit_verified:
                pp_err = "full-cached replay did not increase cached_tokens beyond partial-prefix pass"
            else:
                pp_err = None
        except (OSError, ValueError, KeyError, RuntimeError, urllib.error.URLError) as exc:
            warm_res = partial_res = full_res = None
            partial_hit_verified = full_hit_verified = cache_hit_verified = False
            pp_ok, pp_err = False, str(exc)[:200]
        if pp_ok:
            partial_prefix_matches += 1
        partial_prefix_cases.append({
            "index": idx,
            "mode": "partial_prefix",
            "warmup_cached_tokens": warm_res["cached_tokens"] if warm_res else None,
            "partial_prompt_tokens": partial_res["prompt_tokens"] if partial_res else None,
            "partial_cached_tokens": partial_res["cached_tokens"] if partial_res else None,
            "full_cached_tokens": full_res["cached_tokens"] if full_res else None,
            "partial_sha256": partial_res["sha256"] if partial_res else None,
            "full_sha256": full_res["sha256"] if full_res else None,
            "partial_hit_verified": partial_hit_verified,
            "full_hit_verified": full_hit_verified,
            "cache_hit_verified": cache_hit_verified,
            "prefix_invariant": pp_ok,
            "error": pp_err,
        })

    repeat_matches = 0
    short_batch_matches = 0
    cases = []
    for idx in range(n_prompts):
        a = solo_a[idx]
        b = solo_b[idx]
        c_row = batched_short.get(idx) or {}
        c = c_row.get("result")
        has_out = bool(a["content"] or a["reasoning"])
        rep_ok = bool(has_out and a["sha256"] == b["sha256"])
        bat_ok = bool(c and has_out and a["sha256"] == c["sha256"])
        if rep_ok:
            repeat_matches += 1
        if bat_ok:
            short_batch_matches += 1
        cases.append({
            "prompt_index": idx,
            "solo_sha256": a["sha256"],
            "repeat_sha256": b["sha256"],
            "batch_sha256": c["sha256"] if c else None,
            "repeat_exact": rep_ok,
            "batch_invariant": bat_ok,
            "batch_error": c_row.get("error"),
        })

    batch_matches = short_batch_matches + long_batch_matches
    batch_total = n_prompts + n_long_batch
    prefix_matches = full_prefix_matches + partial_prefix_matches
    prefix_total = n_prefix + n_partial
    all_prefix_verified = (
        all(pc["cache_hit_verified"] for pc in prefix_cases)
        and all(pc["cache_hit_verified"] for pc in partial_prefix_cases)
    ) if (prefix_cases or partial_prefix_cases) else False

    wall = round(time.monotonic() - t0, 2)
    summary = {
        "prompts": n_prompts,
        "batch_size": batch_size,
        "repeat_exact_passed": repeat_matches,
        "batch_invariant_passed": batch_matches,
        "batch_invariant_total": batch_total,
        "short_batch_invariant_passed": short_batch_matches,
        "long_batch_invariant_passed": long_batch_matches,
        "long_batch_invariant_total": n_long_batch,
        "prefix_invariant_passed": prefix_matches,
        "prefix_invariant_total": prefix_total,
        "full_prefix_invariant_passed": full_prefix_matches,
        "full_prefix_invariant_total": n_prefix,
        "partial_prefix_invariant_passed": partial_prefix_matches,
        "partial_prefix_invariant_total": n_partial,
        "prefix_cache_verified": all_prefix_verified,
        "repeat_exact_rate": round(repeat_matches / n_prompts, 4) if n_prompts else 0.0,
        "batch_invariant_rate": round(batch_matches / batch_total, 4) if batch_total else 0.0,
        "prefix_invariant_rate": round(prefix_matches / prefix_total, 4) if prefix_total else 0.0,
        "batch_invariant": (batch_matches == batch_total and repeat_matches == n_prompts and prefix_matches == prefix_total),
        "wall_s": wall,
    }
    return summary, {
        "summary": summary,
        "cases": cases,
        "long_batch_cases": long_batch_cases,
        "prefix_cases": prefix_cases,
        "partial_prefix_cases": partial_prefix_cases,
    }
