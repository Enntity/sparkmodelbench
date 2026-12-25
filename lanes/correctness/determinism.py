# SPDX-License-Identifier: AGPL-3.0-only
"""Batch-invariance, temp=0 determinism, and cold-vs-prefix-cached continuation invariance benchmark.

Every pair of replies gets one of these outcomes:

- same: reasoning and answer are identical;
- reasoning changed: the answer is identical, the reasoning is not;
- answer changed;
- unverified: the engine's counters do not show that the cache was used (or, for a cold prompt, not used),
  so the pair proves nothing either way;
- failed: a request failed or returned no text.
"""
import concurrent.futures
import hashlib
import json
import random
import threading
import time
import urllib.error
import urllib.request

from lanes.controls import chat_params

OUTCOMES = ("same", "reasoning changed", "answer changed", "unverified", "failed")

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
    usage = data.get("usage") or {}
    details = usage.get("prompt_tokens_details") or {}
    return {
        "content": msg.get("content") or "",
        "reasoning": reasoning,
        "finish_reason": choice.get("finish_reason"),
        "prompt_tokens": usage.get("prompt_tokens"),
        "cached_tokens": details.get("cached_tokens", usage.get("cached_tokens")),
        "completion_tokens": usage.get("completion_tokens"),
        "wall_s": round(elapsed, 3),
    }


def _compare(first, second, verified=True):
    """Say how the second reply to a prompt differs from the first, and where the difference starts."""
    if not first or not second or not (first["reasoning"] or first["content"]) or not (second["reasoning"] or second["content"]):
        return {"outcome": "failed", "reasoning_same": None, "answer_same": None, "differs_at": None}
    same = {part: first[part] == second[part] for part in ("reasoning", "content")}
    differs_at = None
    for part, name in (("reasoning", "reasoning"), ("content", "answer")):
        if not same[part]:
            a, b = first[part], second[part]
            at = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            differs_at = {"part": name, "character": at}
            break
    outcome = ("unverified" if not verified else "answer changed" if not same["content"]
               else "same" if same["reasoning"] else "reasoning changed")
    return {"outcome": outcome, "reasoning_same": same["reasoning"], "answer_same": same["content"],
            "differs_at": differs_at}


def _hashes(name, reply):
    """Hash reasoning and answer apart, so a receipt shows which one moved."""
    return {f"{name}_{part}_sha256": hashlib.sha256(reply[field].encode("utf-8")).hexdigest() if reply else None
            for part, field in (("reasoning", "reasoning"), ("answer", "content"))}


def _tally(cases):
    return {outcome: sum(1 for c in cases if c["outcome"] == outcome) for outcome in OUTCOMES}


def _rate(tally):
    """Share of identical pairs among those that could be judged, or None when none could."""
    judged = sum(tally.values()) - tally["unverified"]
    return round(tally["same"] / judged, 4) if judged else None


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
        long_batch_cases.append({
            "probe_index": idx,
            **_compare(b_res, s_res, cold_in_batch),
            **_hashes("batch", b_res),
            **_hashes("solo", s_res),
            "batch_cached_tokens": b_ct,
            "solo_cached_tokens": s_res["cached_tokens"] if s_res else None,
            "cold_in_batch": cold_in_batch,
            "batch_error": b_row.get("error"),
            "solo_error": s_err,
        })

    # 4a. Cold vs full-prompt prefix-cached continuation invariance (12K prompt)
    prefix_cases = []
    n_prefix = min(2, n_prompts)
    for idx in range(n_prefix):
        prefix_cold = _build_prefix(seed + 50000, idx, prefix_tokens)
        prompt_target = (
            f"{prefix_cold}\nFinal task: using the corpus label above, answer concisely: {prompts[idx]}"
        )
        try:
            cold_res = _complete(base, model, key, prompt_target, max_tokens, seed + 200 + idx, effort, portable=portable, timeout=timeout)
            cached_res = _complete(base, model, key, prompt_target, max_tokens, seed + 200 + idx, effort, portable=portable, timeout=timeout)
            cold_ct = cold_res["cached_tokens"]
            rep_ct = cached_res["cached_tokens"]
            cache_hit_verified = bool(isinstance(rep_ct, int) and rep_ct > 0 and (cold_ct is None or cold_ct == 0))
            p_err = None if cache_hit_verified else "replay did not report cached_tokens > 0 after cold pass"
        except (OSError, ValueError, KeyError, RuntimeError, urllib.error.URLError) as exc:
            cold_res = cached_res = None
            cache_hit_verified = False
            p_err = str(exc)[:200]
        prefix_cases.append({
            "index": idx,
            "mode": "full_prefix",
            **_compare(cold_res, cached_res, cache_hit_verified),
            **_hashes("cold", cold_res),
            **_hashes("cached", cached_res),
            "cold_cached_tokens": cold_res["cached_tokens"] if cold_res else None,
            "replay_cached_tokens": cached_res["cached_tokens"] if cached_res else None,
            "cache_hit_verified": cache_hit_verified,
            "error": p_err,
        })

    # 4b. Partial-prefix cached + uncached chunked tail invariance (warm prefix only, then partial-hit + 2K uncached tail vs full-cached)
    partial_prefix_cases = []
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
            p_ct = partial_res["cached_tokens"]
            p_pt = partial_res["prompt_tokens"]
            f_ct = full_res["cached_tokens"]
            partial_hit_verified = bool(
                isinstance(p_ct, int) and p_ct > 0
                and isinstance(p_pt, int) and p_pt > p_ct
            )
            full_hit_verified = bool(isinstance(f_ct, int) and isinstance(p_ct, int) and f_ct > p_ct)
            cache_hit_verified = partial_hit_verified and full_hit_verified
            if not partial_hit_verified:
                pp_err = "partial-prefix pass did not report 0 < cached_tokens < prompt_tokens"
            elif not full_hit_verified:
                pp_err = "full-cached replay did not increase cached_tokens beyond partial-prefix pass"
            else:
                pp_err = None
        except (OSError, ValueError, KeyError, RuntimeError, urllib.error.URLError) as exc:
            warm_res = partial_res = full_res = None
            partial_hit_verified = full_hit_verified = cache_hit_verified = False
            pp_err = str(exc)[:200]
        partial_prefix_cases.append({
            "index": idx,
            "mode": "partial_prefix",
            **_compare(partial_res, full_res, cache_hit_verified),
            **_hashes("partial", partial_res),
            **_hashes("full", full_res),
            "warmup_cached_tokens": warm_res["cached_tokens"] if warm_res else None,
            "partial_prompt_tokens": partial_res["prompt_tokens"] if partial_res else None,
            "partial_cached_tokens": partial_res["cached_tokens"] if partial_res else None,
            "full_cached_tokens": full_res["cached_tokens"] if full_res else None,
            "partial_hit_verified": partial_hit_verified,
            "full_hit_verified": full_hit_verified,
            "cache_hit_verified": cache_hit_verified,
            "error": pp_err,
        })

    cases = []
    for idx in range(n_prompts):
        a = solo_a[idx]
        b = solo_b[idx]
        c_row = batched_short.get(idx) or {}
        c = c_row.get("result")
        cases.append({
            "prompt_index": idx,
            "repeat": _compare(a, b),
            "batch": _compare(a, c),
            **_hashes("solo", a),
            **_hashes("repeat", b),
            **_hashes("batch", c),
            "batch_error": c_row.get("error"),
        })

    short_batch = _tally([c["batch"] for c in cases])
    long_batch = _tally(long_batch_cases)
    outcomes = {
        "repeat": _tally([c["repeat"] for c in cases]),
        "batch": _tally([c["batch"] for c in cases] + long_batch_cases),
        "prefix": _tally(prefix_cases + partial_prefix_cases),
    }
    different = any(t["reasoning changed"] or t["answer changed"] or t["failed"] for t in outcomes.values())
    unproven = any(t["unverified"] for t in outcomes.values())
    all_prefix_verified = (
        all(pc["cache_hit_verified"] for pc in prefix_cases)
        and all(pc["cache_hit_verified"] for pc in partial_prefix_cases)
    ) if (prefix_cases or partial_prefix_cases) else False

    wall = round(time.monotonic() - t0, 2)
    summary = {
        "prompts": n_prompts,
        "batch_size": batch_size,
        "outcomes": outcomes,
        "repeat_exact_passed": outcomes["repeat"]["same"],
        "batch_invariant_passed": outcomes["batch"]["same"],
        "batch_invariant_total": n_prompts + n_long_batch,
        "short_batch_invariant_passed": short_batch["same"],
        "long_batch_invariant_passed": long_batch["same"],
        "long_batch_invariant_total": n_long_batch,
        "prefix_invariant_passed": outcomes["prefix"]["same"],
        "prefix_invariant_total": n_prefix + n_partial,
        "full_prefix_invariant_passed": _tally(prefix_cases)["same"],
        "full_prefix_invariant_total": n_prefix,
        "partial_prefix_invariant_passed": _tally(partial_prefix_cases)["same"],
        "partial_prefix_invariant_total": n_partial,
        "prefix_cache_verified": all_prefix_verified,
        "repeat_exact_rate": _rate(outcomes["repeat"]),
        "batch_invariant_rate": _rate(outcomes["batch"]),
        "prefix_invariant_rate": _rate(outcomes["prefix"]),
        # None: nothing differed, but some pairs could not be judged
        "batch_invariant": False if different else None if unproven else True,
        "wall_s": wall,
    }
    return summary, {
        "summary": summary,
        "cases": cases,
        "long_batch_cases": long_batch_cases,
        "prefix_cases": prefix_cases,
        "partial_prefix_cases": partial_prefix_cases,
    }
