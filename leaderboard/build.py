#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Validate leaderboard runs and compile site/data/leaderboard.json."""
import argparse
import json
import math
from pathlib import Path
import re
from statistics import median
import sys

if __package__:
    from . import build_access, capabilities, policy
else:
    import build_access, capabilities, policy

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "leaderboard" / "runs"
OUT_PATH = ROOT / "site" / "data" / "leaderboard.json"

REQUIRED_ENTRY_FIELDS = (
    "id",
    "date",
    "model_family",
    "model_display",
    "engine_display",
    "engine_vendor",
    "hardware_short",
    "hardware_group",
    "precision_short",
    "precision",
    "precision_detail",
    "provenance",
)
VALID_PROVENANCE = {"enntity-verified", "community"}

SCORING_WEIGHTS = {
    "quality": 16,
    "computer_use": 12,
    "fidelity": 18,
    "concurrency": 12,
    "c4": 12,
    "prefill": 12,
    "decode": 4,
    "efficiency": 6,
    "compliance": 8,
}

# Energy per output token against the best in the model family, on the two lanes that
# measure one request at a time and bursts. Only system-wide power counts. GPU-only
# readings leave out the CPU, memory, network and power supply.
EFFICIENCY_LANES = ("decode", "concurrency")

# Excess prompt NLL in nats above each model's historical reference.
FIDELITY_DEADBAND_NATS = policy.NLL_TOLERANCE
FIDELITY_SPAN_NATS = 0.12
FIDELITY_UNVERIFIED_CREDIT = 0.45

# Conservative cold-prefill credit for runs without a prefill result
# that still completed long-context C4 or 2-hop needle prompts.
PREFILL_UNVERIFIED_CREDIT = 0.25

# Replay cache scoring: full credit at <= 0.25s TTFT or >= 30x speedup,
# interpolated continuously on a log scale from 1.0x to min(30x, cold_ttft / 0.25s).
REPLAY_INSTANT_TTFT_S = 0.25
REPLAY_FULL_SPEEDUP = 30.0
PREFILL_SCORED_DEPTHS = ("8192", "32768", "65536", "131072", "262144", "524288", "1048576")
COMPLIANCE_FEATURES = tuple(policy.PLAN.get("compliance", {}).get("features", (
    "text", "chat", "tools", "reasoning", "thinking_toggle",
    "vision", "context", "structured", "completions", "cached_tokens",
)))


def _round(v, digits=2):
    if v is None:
        return None
    return round(v, digits)


def _geomean(values):
    nums = [v for v in values if isinstance(v, (int, float)) and v > 0]
    if not nums:
        return None
    return math.exp(sum(math.log(x) for x in nums) / len(nums))


def _conc_weighted(conc):
    """Weighted short-prompt concurrency throughput; prefers 32/64 concurrent sessions when present."""
    c4_agg = (conc.get("4") or {}).get("aggregate_tokens_s")
    c8_agg = (conc.get("8") or {}).get("aggregate_tokens_s")
    c32_agg = (conc.get("32") or {}).get("aggregate_tokens_s")
    c64_agg = (conc.get("64") or {}).get("aggregate_tokens_s")
    if c32_agg is not None or c64_agg is not None:
        parts = []
        weights = []
        for val, w in ((c8_agg, 0.15), (c32_agg, 0.35), (c64_agg, 0.50)):
            if val is not None:
                parts.append(val * w)
                weights.append(w)
        return (sum(parts) / sum(weights), 1.0 if (c32_agg is not None and c64_agg is not None) else 0.75)
    if c4_agg is not None and c8_agg is not None:
        return (0.4 * c4_agg + 0.6 * c8_agg, 0.45)
    if c8_agg is not None:
        return (c8_agg, 0.45)
    if c4_agg is not None:
        return (c4_agg, 0.35)
    return (None, 0.0)


def _sessions_weighted(sessions):
    """Weighted long-session concurrency throughput across 32 and 64 multi-turn sessions, adjusted for stream fairness."""
    if not sessions:
        return None
    s32 = sessions.get("32") or {}
    s64 = sessions.get("64") or {}
    parts, weights = [], []
    for row, w in ((s32, 0.4), (s64, 0.6)):
        agg = row.get("aggregate_tokens_s")
        comp = row.get("completion_rate")
        fair = row.get("fairness")
        gap = row.get("gap_p99_ms")
        if agg is not None and comp is not None:
            fair_mult = (0.85 + 0.15 * min(1.0, max(0.0, fair))) if fair is not None else 1.0
            gap_mult = (0.85 + 0.15 * min(1.0, 150.0 / max(gap, 50.0))) if gap is not None else 1.0
            parts.append(agg * max(0.0, min(1.0, comp)) * fair_mult * gap_mult * w)
            weights.append(w)
    if not weights:
        return None
    cov = 1.0 if len(weights) == 2 else 0.6
    return (sum(parts) / sum(weights)) * cov


def _sampling_weighted(sampling):
    if not sampling:
        return None
    conc = sampling.get("concurrency") or {}
    c32 = (conc.get("32") or {}).get("aggregate_tokens_s")
    c16 = (conc.get("16") or {}).get("aggregate_tokens_s")
    dec = sampling.get("decode_tokens_s")
    parts, weights = [], []
    for val, w in ((dec, 0.3), (c16, 0.3), (c32, 0.4)):
        if val is not None:
            parts.append(val * w)
            weights.append(w)
    return (sum(parts) / sum(weights)) if weights else None


def _nll_bucket_score(mean_nll, ref_nll, non_finite=0, scored_tokens=0, max_pts=2.0):
    """Score excess prompt NLL. A lower mean earns no bonus or penalty."""
    if mean_nll is None or ref_nll is None:
        return max_pts * FIDELITY_UNVERIFIED_CREDIT
    excess = max(0.0, mean_nll - ref_nll - FIDELITY_DEADBAND_NATS)
    base = max_pts * max(0.0, 1.0 - excess / FIDELITY_SPAN_NATS)
    if non_finite and scored_tokens:
        finite_ratio = max(0.0, 1.0 - (non_finite / max(scored_tokens + non_finite, 1)))
        base *= finite_ratio
    return base


def _system_energy(energy):
    """The scored lanes' joules per 1,000 output tokens, or nothing for a GPU-only reading."""
    if not energy or energy["scope"] == "gpu":
        return {}
    return {lane: energy["joules_per_1k_output_tokens"][lane] for lane in EFFICIENCY_LANES
            if energy["joules_per_1k_output_tokens"].get(lane)}


def compute_family_anchors(family_runs):
    """Compute per-model_family serving performance anchors for fair relative scoring."""
    dec_gms = []
    c4_walls = []
    c4_samples = []
    best_cold_by_depth = {}
    max_prefill_depths = 0
    conc_vals = []
    session_vals = []
    cu_img_vals = []
    cu_agent_walls = []
    sampling_vals = []
    best_energy = {}

    for r in family_runs:
        m = r["metrics"]
        for lane, joules in _system_energy(r.get("energy")).items():
            best_energy[lane] = min(best_energy.get(lane, joules), joules)
        dec_gm = _geomean([m["decode"].get(k, {}).get("tokens_s") for k in ("code", "prose", "structured")])
        if dec_gm:
            dec_gms.append(dec_gm)

        c4 = m.get("c4")
        if c4 and c4.get("median_wall_s"):
            c4_walls.append(c4["median_wall_s"])
            c4_samples.append(c4)

        pf = m.get("prefill") or {}
        run_depths = 0
        for d in PREFILL_SCORED_DEPTHS:
            row = pf.get(d)
            if row and not row.get("skip") and row.get("cold_tokens_s"):
                run_depths += 1
                best_cold_by_depth[d] = max(best_cold_by_depth.get(d, 0.0), row["cold_tokens_s"])
        max_prefill_depths = max(max_prefill_depths, run_depths)

        cm, _ = _conc_weighted(m.get("concurrency") or {})
        if cm:
            conc_vals.append(cm)

        sm = _sessions_weighted(m.get("sessions"))
        if sm:
            session_vals.append(sm)

        cu = m.get("computer_use") or {}
        if cu.get("concurrent_images_s"):
            cu_img_vals.append(cu["concurrent_images_s"])
        if cu.get("agent_passed") and cu.get("agent_median_wall_s"):
            cu_agent_walls.append(cu["agent_median_wall_s"])

        smp = _sampling_weighted(m.get("sampling"))
        if smp:
            sampling_vals.append(smp)

    # Estimate always-thinking behavior from the same cohort as wall time.
    always_thinking_count = sum(
        1 for c in c4_samples
        if c.get("max_gap_s") is None and (c.get("token_completion_rate") or 0.0) >= 0.9
    )
    c4_always_thinking = bool(c4_samples) and (always_thinking_count * 2 >= len(c4_samples))

    return {
        "best_decode_gm": _round(max(dec_gms), 2) if dec_gms else None,
        "best_c4_wall_s": _round(min(c4_walls), 2) if c4_walls else None,
        "c4_always_thinking": c4_always_thinking,
        "best_cold_by_depth": {d: _round(v, 1) for d, v in best_cold_by_depth.items()},
        "max_prefill_depths": max_prefill_depths,
        "best_conc_weighted": _round(max(conc_vals), 2) if conc_vals else None,
        "best_sessions_weighted": _round(max(session_vals), 2) if session_vals else None,
        "best_cu_images_s": _round(max(cu_img_vals), 3) if cu_img_vals else None,
        "best_cu_agent_wall_s": _round(min(cu_agent_walls), 3) if cu_agent_walls else None,
        "best_sampling_weighted": _round(max(sampling_vals), 2) if sampling_vals else None,
        "best_energy": best_energy,
    }


QUALITY_TASKS = frozenset(policy.PLAN["quality_tasks"])


def timed_pass(task):
    seconds = task.get("wall_s")
    return (task["passed"] and task["finished"] and type(seconds) in (int, float)
            and 0 < seconds < math.inf)


def task_references(runs):
    """One current measurement per package, split by model, tier and task."""
    samples = {}
    for run in runs:
        if not run["is_current_best"]:
            continue
        group = (run["model_family"], run["tp_tier"])
        for task in run["metrics"]["quality"]["tasks"]:
            if timed_pass(task):
                samples.setdefault(group, {}).setdefault(task["task"], []).append(task["wall_s"])
    return {group: {name: (median(times), len(times)) for name, times in tasks.items()}
            for group, tasks in samples.items()}


def task_speed_fraction(task, reference):
    if not timed_pass(task):
        return 0.0
    # A sole finisher is its own median. An archived pass without a live
    # comparator also gets full credit rather than an arbitrary time limit.
    return min(1.0, reference / task["wall_s"]) if reference is not None else 1.0


def compute_composite(metrics, fidelity_anchor=None, family_anchor=None, task_refs=None, capabilities_info=None,
                      energy=None, heat=None):
    """Compute transparent 0-100 SparkIndex 3.0 composite score across 9 pillars.

    - quality (16 pts): 10 * task checks + 2.5 * task speed + 3.5 * decode gates
    - computer_use (12 pts): 6 * UI grounding + 4 * multi-turn GUI agent + 2 * concurrent vision
    - fidelity (18 pts): 7 * 2-hop needles (16K..1M) + 2 * short NLL + 2 * 32K NLL
                         + 4 * batch-invariance determinism + 3 * stock sampling (temp=1.0, top_p=1.0)
    - concurrency (12 pts): 6 * short concurrency (up to C32/C64) + 6 * long-session concurrency (C32/C64)
    - c4 (12 pts): 4 * staggered C4 + 4 * long-prefill interference / tail-stall (131K cold prefill) + 4 * paced arrivals
    - prefill (12 pts): 5 * cold prefill (8K..1M) + 3 * immediate replay + 4 * multi-session KV retention
    - decode (4 pts): single-stream geomean(code, prose, structured)
    - efficiency (6 pts): 3 * single-stream + 3 * burst system-wide energy per output token, less the share of time slowed by heat
    - compliance (8 pts): scored API & full-feature compliance checks
    """
    fam = family_anchor or {}

    # 1. Agentic Quality & Output Gates (16)
    q = metrics["quality"]
    task_refs = task_refs or {}
    p_checks = 10.0 * q["passed"] / len(QUALITY_TASKS)
    p_speed = 2.5 * sum(
        task_speed_fraction(t, task_refs.get(t["task"], (None, 0))[0])
        for t in q.get("tasks", [])
    ) / len(QUALITY_TASKS)
    g_rate = (metrics["gates_passed"] / metrics["gates_total"]) if metrics["gates_total"] else 0.0
    p_gates = 3.5 * g_rate
    p_quality = p_checks + p_speed + p_gates

    # 2. Computer Use (12)
    cu = metrics.get("computer_use") or {}
    if cu and cu.get("total"):
        g_cu = (cu.get("grounding_passed", 0) / cu["grounding_total"]) if cu.get("grounding_total") else 0.0
        a_cu = (cu.get("agent_passed", 0) / cu["agent_total"]) if cu.get("agent_total") else 0.0
        c_cu = (cu.get("concurrent_passed", 0) / cu["concurrent_total"]) if cu.get("concurrent_total") else 0.0
        img_s = cu.get("concurrent_images_s") or 0.0
        best_img_s = fam.get("best_cu_images_s") or img_s
        speed_r = min(1.0, img_s / max(best_img_s, 1e-6)) if img_s else 0.0
        agent_wall = cu.get("agent_median_wall_s")
        best_agent_wall = fam.get("best_cu_agent_wall_s") or agent_wall
        agent_speed_r = (
            min(1.0, best_agent_wall / max(agent_wall, 0.05))
            if (agent_wall and best_agent_wall) else 1.0
        )
        p_cu_ground = 6.0 * g_cu
        p_cu_agent = 2.5 * a_cu + 1.5 * a_cu * agent_speed_r
        p_cu_conc = 2.0 * c_cu * (0.5 + 0.5 * speed_r)
        p_computer_use = p_cu_ground + p_cu_agent + p_cu_conc
    else:
        p_cu_ground = p_cu_agent = p_cu_conc = p_computer_use = 0.0

    # 3. Long-Context Recall, Prompt NLL, Determinism & Sampling (18)
    needles = metrics.get("needles")
    if needles and needles.get("total"):
        depths_total = max(int(needles.get("depths_total") or 7), 7)
        depths_run = int(needles.get("depths_run") or 0)
        cov_factor = 0.75 + 0.25 * min(1.0, depths_run / depths_total)
        p_needles = 7.0 * (needles["passed"] / needles["total"]) * cov_factor
    else:
        p_needles = 0.0

    fid = metrics.get("fidelity") or {}
    anchor = fidelity_anchor or {}
    if fid.get("supported"):
        p_fid_short = _nll_bucket_score(
            fid.get("short_nll"),
            anchor.get("short_nll"),
            non_finite=fid.get("short_non_finite", 0),
            scored_tokens=fid.get("short_tokens", 0),
            max_pts=2.0,
        )
        p_fid_long = _nll_bucket_score(
            fid.get("long_32k_nll"),
            anchor.get("long_32k_nll"),
            non_finite=fid.get("long_32k_non_finite", 0),
            scored_tokens=fid.get("long_32k_tokens", 0),
            max_pts=2.0,
        )
    else:
        p_fid_short = 2.0 * FIDELITY_UNVERIFIED_CREDIT
        p_fid_long = 2.0 * FIDELITY_UNVERIFIED_CREDIT

    det = metrics.get("determinism") or {}
    if det and det.get("prompts"):
        # Shares of every pair sent: one the engine's counters cannot verify is no mismatch, but earns nothing.
        p_det = (1.0 * det["repeat_exact_passed"] / det["prompts"]
                 + 1.5 * det["batch_invariant_passed"] / max(det.get("batch_invariant_total") or 0, 1)
                 + 1.5 * (det.get("prefix_invariant_passed") or 0) / max(det.get("prefix_invariant_total") or 0, 1))
    else:
        p_det = 0.0

    smp = metrics.get("sampling") or {}
    if smp:
        contract_pts = (0.5 if smp.get("temp0_repeats") else 0.0) + (0.5 if smp.get("sampled_diverse") else 0.0)
        smp_w = _sampling_weighted(smp)
        best_smp = fam.get("best_sampling_weighted") or smp_w
        tps_pts = 2.0 * min(1.0, smp_w / max(best_smp, 1e-6)) if (smp_w and best_smp) else 0.0
        p_sampling = contract_pts + tps_pts
    else:
        p_sampling = 0.0

    p_fidelity = p_needles + p_fid_short + p_fid_long + p_det + p_sampling

    # 4. High-Concurrency Scaling: Short + Long Multi-Turn Sessions at C32/C64 (12)
    cm, cm_cov = _conc_weighted(metrics["concurrency"])
    best_conc = fam.get("best_conc_weighted") or cm
    p_conc_short = 6.0 * min(1.0, cm / max(best_conc, 1e-6)) * cm_cov if (cm and best_conc) else 0.0

    sm = _sessions_weighted(metrics.get("sessions"))
    best_sess = fam.get("best_sessions_weighted") or sm
    p_conc_sessions = 6.0 * min(1.0, sm / max(best_sess, 1e-6)) if (sm and best_sess) else 0.0
    p_conc = p_conc_short + p_conc_sessions

    # 5. Staggered C4, Long-Prefill Tail-Stall & Interactive Pacing/Smoothness (12 = 4 C4 + 4 Stall + 4 Pacing)
    c4 = metrics["c4"]
    best_wall = fam.get("best_c4_wall_s")
    always_thinking = bool(fam.get("c4_always_thinking"))
    c4_wall_pts = 0.0
    c4_gap_pts = 0.0
    c4_comp_pts = 0.0
    if c4 and c4.get("median_wall_s"):
        wall = max(c4["median_wall_s"], 0.1)
        ref_wall = best_wall if best_wall else wall
        wall_ratio = min(1.0, ref_wall / wall)
        if always_thinking:
            tok_rate = c4.get("token_completion_rate")
            if tok_rate is None:
                tok_rate = 1.0 if c4.get("all_complete") else 0.0
            c4_wall_pts = 3.4 * wall_ratio
            c4_comp_pts = 0.6 * min(1.0, max(0.0, tok_rate))
        else:
            c4_wall_pts = 2.8 * wall_ratio
            gap = c4.get("max_gap_s")
            c4_gap_pts = 0.6 * min(1.0, 0.5 / max(gap, 0.05)) if gap is not None else 0.0
            vis_rate = c4.get("visible_completion_rate")
            if c4.get("all_complete"):
                c4_comp_pts = 0.6
            elif vis_rate is not None:
                c4_comp_pts = 0.6 * min(1.0, max(0.0, vis_rate))

    ps = metrics.get("prefill_stall") or {}
    if ps and not ps.get("skip"):
        p99 = ps.get("decode_p99_stall_s")
        probe_p50 = ps.get("probe_ttft_p50_s")
        # Each half counts only for the share of streams that were running and of short requests that were answered.
        overlap, answered = float(ps.get("decode_overlap_rate") or 0.0), float(ps.get("probe_answer_rate") or 0.0)
        stall_dec_pts = 2.0 * min(1.0, 0.25 / max(p99, 0.05)) * overlap if p99 is not None else 0.0
        stall_probe_pts = 2.0 * min(1.0, 0.50 / max(probe_p50, 0.05)) * answered if probe_p50 is not None else 0.0
        p_stall = stall_dec_pts + stall_probe_pts
    else:
        p_stall = 0.0

    pc = metrics.get("pacing") or {}
    if pc and pc.get("measured_requests"):
        gp = float(pc.get("goodput_rate") or 0.0)
        gap = pc.get("gap_p99_ms")
        sm = float(pc.get("smooth_share") or 0.0)
        fr = float(pc.get("fairness") or 0.0)
        gap_pts = 1.5 * min(1.0, 25.0 / max(gap, 5.0)) if gap is not None else 0.0
        p_pacing = 1.5 * min(1.0, max(0.0, gp)) + gap_pts + 0.5 * min(1.0, max(0.0, sm)) + 0.5 * min(1.0, max(0.0, fr))
    else:
        p_pacing = 0.0
    p_c4 = c4_wall_pts + c4_gap_pts + c4_comp_pts + p_stall + p_pacing

    # 6. Long-Context Prefill (up to 1M), Prefix Replay & Multi-Session KV Retention (12 = 5 + 3 + 4)
    pf = metrics["prefill"]
    best_cold = fam.get("best_cold_by_depth") or {}
    max_depths = max(int(fam.get("max_prefill_depths") or 0), len(PREFILL_SCORED_DEPTHS))
    cold_ratios = []
    for d in PREFILL_SCORED_DEPTHS:
        row = pf.get(d)
        if row and not row.get("skip") and row.get("cold_tokens_s"):
            denom = best_cold.get(d) or row["cold_tokens_s"]
            cold_ratios.append(min(1.0, row["cold_tokens_s"] / max(denom, 1e-6)))

    cold_unverified = False
    if cold_ratios:
        cov = 0.70 + 0.30 * min(1.0, len(cold_ratios) / max_depths)
        cold_pts = 5.0 * (sum(cold_ratios) / len(cold_ratios)) * cov
    else:
        has_long_proof = bool((c4 and c4.get("median_wall_s")) or (needles and needles.get("total")))
        cold_unverified = has_long_proof
        cold_pts = 5.0 * PREFILL_UNVERIFIED_CREDIT if has_long_proof else 0.0

    replay_pts = 0.0
    replay_speedup = None
    for d in ("32768", "8192"):
        row = pf.get(d) or {}
        if not row.get("skip") and row.get("replay_ttft_s") is not None and row.get("cold_ttft_s"):
            rep_t = row["replay_ttft_s"]
            cold_t = row["cold_ttft_s"]
            speedup = cold_t / max(rep_t, 0.001)
            replay_speedup = _round(speedup, 1)
            if speedup > 1.0:
                target_speedup = min(REPLAY_FULL_SPEEDUP, cold_t / REPLAY_INSTANT_TTFT_S)
                if target_speedup <= 1.0:
                    target_speedup = REPLAY_FULL_SPEEDUP
                replay_pts = 3.0 * min(1.0, max(0.0, math.log(speedup) / math.log(target_speedup)))
            break

    kv = metrics.get("kv_retention") or {}
    if kv and not kv.get("skip"):
        hit = kv.get("cache_hit_rate")
        sp = kv.get("replay_speedup_median")
        exact_rep = kv.get("exact_replay_rate")
        hit_clamped = min(1.0, max(0.0, hit)) if hit is not None else 0.0
        if exact_rep is not None:
            hit_pts = 1.75 * hit_clamped
            sp_pts = (1.25 * min(1.0, max(0.0, math.log(sp) / math.log(10.0)))) if (sp and sp > 1.0 and hit_clamped > 0.0) else 0.0
            ex_pts = 1.0 * min(1.0, max(0.0, exact_rep)) * hit_clamped
            p_kv_ret = hit_pts + sp_pts + ex_pts
        else:
            hit_pts = 2.5 * hit_clamped
            sp_pts = (1.5 * min(1.0, max(0.0, math.log(sp) / math.log(10.0)))) if (sp and sp > 1.0 and hit_clamped > 0.0) else 0.0
            p_kv_ret = hit_pts + sp_pts
    else:
        p_kv_ret = 0.0
    p_prefill = cold_pts + replay_pts + p_kv_ret

    # 7. Interactive Decode (4)
    dec = metrics["decode"]
    dec_gm = _geomean([dec.get(k, {}).get("tokens_s") for k in ("code", "prose", "structured")])
    best_dec = fam.get("best_decode_gm") or dec_gm
    p_decode = 4.0 * min(1.0, dec_gm / max(best_dec, 1e-6)) if (dec_gm and best_dec) else 0.0

    # 8. Energy per Output Token (6). Heat only ever lowers it: a cool run is the normal case.
    p_energy = dict.fromkeys(EFFICIENCY_LANES, 0.0)
    cool_share = 1.0 - min(1.0, (heat or {}).get("slowed_share", 0.0))
    for lane, joules in _system_energy(energy).items():
        best = (fam.get("best_energy") or {}).get(lane, joules)
        p_energy[lane] = 3.0 * min(1.0, best / joules) * cool_share
    p_efficiency = sum(p_energy.values())

    # 9. Scored API & Full-Feature Compliance (8)
    cmp = metrics.get("compliance") or {}
    if cmp and cmp.get("total"):
        p_compliance = 8.0 * (cmp["passed"] / cmp["total"])
    elif capabilities_info and capabilities_info.get("features"):
        verified = sum(1 for v in capabilities_info["features"].values() if v == "verified")
        p_compliance = 8.0 * min(1.0, verified / max(len(COMPLIANCE_FEATURES), 1))
    else:
        p_compliance = 0.0

    total = p_quality + p_computer_use + p_fidelity + p_conc + p_c4 + p_prefill + p_decode + p_efficiency + p_compliance
    return {
        "total": round(total, 1),
        "total_exact": round(total, 4),
        "pillars": {
            "quality": round(p_quality, 1),
            "computer_use": round(p_computer_use, 1),
            "fidelity": round(p_fidelity, 1),
            "concurrency": round(p_conc, 1),
            "c4": round(p_c4, 1),
            "prefill": round(p_prefill, 1),
            "decode": round(p_decode, 1),
            "efficiency": round(p_efficiency, 1),
            "compliance": round(p_compliance, 1),
        },
        "subscores": {
            "task_checks": round(p_checks, 4),
            "task_speed": round(p_speed, 4),
            "decode_gates": round(p_gates, 4),
            "cu_grounding": round(p_cu_ground, 2),
            "cu_agent": round(p_cu_agent, 2),
            "cu_concurrent": round(p_cu_conc, 2),
            "needles": round(p_needles, 1),
            "fidelity_short": round(p_fid_short, 1),
            "fidelity_32k": round(p_fid_long, 1),
            "determinism": round(p_det, 2),
            "sampling": round(p_sampling, 2),
            "conc_short": round(p_conc_short, 2),
            "conc_sessions": round(p_conc_sessions, 2),
            "c4_wall": round(c4_wall_pts, 1),
            "c4_gap": round(c4_gap_pts, 1),
            "c4_complete": round(c4_comp_pts, 1),
            "c4_always_thinking": always_thinking,
            "prefill_stall": round(p_stall, 2),
            "pacing": round(p_pacing, 2),
            "cold_prefill": round(cold_pts, 1),
            "cold_prefill_unverified": cold_unverified,
            "replay": round(replay_pts, 1),
            "replay_speedup": replay_speedup,
            "kv_retention": round(p_kv_ret, 2),
            "energy_decode": round(p_energy["decode"], 2),
            "energy_concurrency": round(p_energy["concurrency"], 2),
            "compliance": round(p_compliance, 2),
        },
    }


def receipt_lines(entry_text, result_text):
    """Deep-link to the original JSON without rewriting a submitted receipt."""
    lines = {}
    for number, line in enumerate(entry_text.splitlines(), 1):
        match = re.match(r'^\s*"(precision|checkpoint_use)"\s*:', line)
        if match:
            lines[match[1]] = number
    # Some keys (e.g. c4) also appear in the protocol before lanes.
    for number, line in enumerate(result_text.splitlines(), 1):
        match = re.match(r'^\s*"(appliance|lanes|decode|quality|needles|fidelity|prefill|c4|errors)"\s*:\s*\{', line)
        if match and (match[1] in ("appliance", "lanes") or "lanes" in lines):
            lines.setdefault(match[1], number)
    return lines  # Compact JSON can always link to the file itself.


def load_and_validate_run(run_dir: Path):
    errors = []
    entry_path = run_dir / "entry.json"
    result_path = run_dir / "result.json"
    conc_path = run_dir / "concurrency.json"

    if not entry_path.is_file():
        return None, [f"{run_dir.name}: missing entry.json"]
    if not result_path.is_file():
        return None, [f"{run_dir.name}: missing result.json"]

    entry_text = entry_path.read_text()
    result_bytes = result_path.read_bytes()
    result_text = result_bytes.decode()
    entry = json.loads(entry_text)
    result = json.loads(result_text)

    for field in REQUIRED_ENTRY_FIELDS:
        if not entry.get(field):
            errors.append(f"{run_dir.name}: entry.json missing required field '{field}'")

    if entry.get("id") != run_dir.name:
        errors.append(f"{run_dir.name}: entry.json id '{entry.get('id')}' != directory name")

    if entry.get("provenance") not in VALID_PROVENANCE:
        errors.append(f"{run_dir.name}: invalid provenance '{entry.get('provenance')}'")

    if "fixed_temperature" in entry:
        temp = entry["fixed_temperature"]
        if type(temp) not in (float, int) or not 0 < temp < math.inf:
            errors.append(f"{run_dir.name}: fixed_temperature must be a finite positive number")

    if "lanes" not in result or not isinstance(result.get("appliance"), dict):
        errors.append(f"{run_dir.name}: result.json missing 'lanes' or 'appliance'")
        return None, errors

    if any(k in entry for k in ("fidelity", "fidelity_label", "precision_tags", "badges",
                                "native", "lossy", "incomplete", "quality_passed_override", "quality_passed_tasks")):
        errors.append(f"{run_dir.name}: direct badge and task-count overrides are not allowed")
    try:
        build_info = build_access.metadata(entry, result_bytes, result["appliance"].get("serving_engine", ""))
        clock = policy.gpu_clock_metadata(entry, result["appliance"])
        boot_info = policy.boot_times_metadata(entry, result)
        energy_info = policy.energy_metadata(entry, result)
        extra_feat_info = policy.extra_features_metadata(entry, result)
        flags = policy.precision_flags(entry.get("precision"))
        policy.check_precision_evidence(entry, result["appliance"])
        policy.validate_nll(result["lanes"].get("fidelity"), run_dir / "fidelity.json")
        review = run_dir / "quality_review.json"
        reviewed = (policy.reviewed_quality(json.loads(review.read_text()), result, entry.get("quality_note"),
                                            run_dir / "quality")
                    if review.is_file() else None)
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        errors.append(f"{run_dir.name}: {exc}")
    if errors:
        return None, errors

    lanes = dict(result["lanes"])
    if "concurrency" not in lanes and conc_path.is_file():
        conc_data = json.loads(conc_path.read_text())
        if "lanes" in conc_data and "concurrency" in conc_data["lanes"]:
            lanes["concurrency"] = conc_data["lanes"]["concurrency"]
        elif isinstance(conc_data, dict) and isinstance(conc_data.get("1"), dict) and "aggregate_tokens_s" in conc_data["1"]:
            lanes["concurrency"] = conc_data

    appliance = result["appliance"]

    # Decode summary
    decode_lane = lanes.get("decode", {})
    decode = {}
    gates_passed = 0
    gates_total = 0
    for workload in ("code", "prose", "structured"):
        row = decode_lane.get(workload)
        if row:
            g = row.get("gate", {})
            gp = int(g.get("passed", 0))
            gt = int(g.get("total", 0))
            gates_passed += gp
            gates_total += gt
            decode[workload] = {
                "tokens_s": _round(row.get("tokens_s"), 2),
                "last_s": _round(row.get("last_s"), 2),
                "output_tokens": int(round(median(row["output_tokens"]))) if row.get("output_tokens") else None,
                "gate_passed": gp,
                "gate_total": gt,
            }

    # Prefill summary
    prefill_lane = lanes.get("prefill", {})
    prefill = {}
    cold_cache_verified_all = True
    any_prefill = False
    for depth_key, row in prefill_lane.items():
        depth = str(depth_key)
        if "skip" in row:
            prefill[depth] = {"skip": row["skip"]}
        else:
            any_prefill = True
            cold = row.get("cold") or {}
            replay = row.get("warm_replay") or {}
            verified = policy.verified_cold(row, depth)
            if not verified:
                cold_cache_verified_all = False
            prefill[depth] = {
                "cold_ttft_s": _round(cold.get("ttft_s"), 3),
                "cold_tokens_s": _round(cold.get("tokens_s"), 1),
                "replay_ttft_s": _round(replay.get("ttft_s"), 3),
                "replay_tokens_s": _round(replay.get("tokens_s"), 1),
                "cold_cache_verified": verified,
            }

    # Staggered C4 summary
    c4_lane = lanes.get("c4", {})
    c4_rounds = []
    measured_walls = []
    measured_gaps = []
    measured_all_complete = True
    measured_streams_total = 0
    measured_streams_tok_done = 0
    measured_streams_vis_done = 0
    for name, row in c4_lane.items():
        streams = row.get("streams", [])
        gaps = [s["max_visible_gap_s"] for s in streams if s.get("max_visible_gap_s") is not None]
        max_gap = max(gaps) if gaps else None
        complete = bool(row.get("complete"))
        c4_rounds.append({
            "round": name,
            "wall_s": _round(row.get("wall_s"), 2),
            "ttfts_s": [_round(s.get("ttft_s"), 2) for s in streams],
            "max_gap_s": _round(max_gap, 2),
            "complete": complete,
        })
        if name != "warmup":
            if row.get("wall_s") is not None:
                measured_walls.append(row["wall_s"])
            if max_gap is not None:
                measured_gaps.append(max_gap)
            if not complete:
                measured_all_complete = False
            for s in streams:
                measured_streams_total += 1
                ct = (s.get("usage") or {}).get("completion_tokens") or 0
                if ct >= 350 or (complete and ct == 0):
                    measured_streams_tok_done += 1
                if s.get("max_visible_gap_s") is not None or complete:
                    measured_streams_vis_done += 1

    c4_summary = None
    # A transport error times the failed requests, not four streams of generation.
    if c4_rounds and not (result.get("errors") or {}).get("c4"):
        c4_summary = {
            "median_wall_s": _round(median(measured_walls), 2) if measured_walls else None,
            "max_gap_s": _round(max(measured_gaps), 2) if measured_gaps else None,
            "all_complete": measured_all_complete,
            "token_completion_rate": _round(measured_streams_tok_done / measured_streams_total, 4) if measured_streams_total else None,
            "visible_completion_rate": _round(measured_streams_vis_done / measured_streams_total, 4) if measured_streams_total else None,
            "rounds": c4_rounds,
        }

    # Quality summary
    quality_lane = lanes.get("quality", {})
    quality_tasks = []
    q_passed = 0
    q_total = 0
    q_wall_total = 0.0
    for task_name, row in quality_lane.items():
        if task_name not in QUALITY_TASKS:
            errors.append(f"{run_dir.name}: unknown quality task {task_name}")
            continue
        q_total += 1
        raw_passed = row.get("passed") is True
        if raw_passed:
            q_passed += 1
        eff_passed = (task_name in reviewed) if reviewed is not None else raw_passed
        wall = row.get("wall_s")
        if type(wall) in (int, float) and 0 <= wall < math.inf:
            q_wall_total += wall
        else:
            wall = None
        quality_tasks.append({
            "task": task_name,
            "passed": eff_passed,
            "raw_passed": raw_passed,
            "finished": row.get("finished") is True,
            "wall_s": _round(wall, 2),
            "tokens": row.get("tokens"),
            "failure": row.get("failure"),
        })

    quality_summary = {
        "passed": sum(t["passed"] for t in quality_tasks),
        "raw_passed": q_passed,
        "total": q_total,
        "total_wall_s": _round(q_wall_total, 1) if q_total else None,
        "has_footnote": reviewed is not None,
        "tasks": quality_tasks,
    }

    # Long-context 2-hop needles summary
    needles_lane = lanes.get("needles")
    needles_summary = None
    if isinstance(needles_lane, dict) and needles_lane:
        depths_out = {}
        depths_run = 0
        depths_total = 0
        for depth_key, row in (needles_lane.get("depths") or {}).items():
            depths_total += 1
            if "skip" in row:
                depths_out[str(depth_key)] = {"skip": row["skip"]}
            else:
                depths_run += 1
                depths_out[str(depth_key)] = {
                    "passed": int(row.get("passed", 0)),
                    "total": int(row.get("total", 0)),
                    "prompt_tokens_median": row.get("prompt_tokens_median"),
                    "wall_s": _round(row.get("wall_s"), 2),
                }
        needles_summary = {
            "passed": int(needles_lane.get("passed", 0)),
            "total": int(needles_lane.get("total", 0)),
            "pass_rate": _round(needles_lane.get("pass_rate"), 4),
            "depths_run": depths_run,
            "depths_total": depths_total or 4,
            "wall_s": _round(needles_lane.get("wall_s"), 2),
            "depths": depths_out,
        }

    # Teacher-forced prompt NLL summary
    fid_lane = lanes.get("fidelity")
    fidelity_summary = None
    if isinstance(fid_lane, dict) and fid_lane:
        if fid_lane.get("supported"):
            short = fid_lane.get("short") or {}
            long32 = fid_lane.get("long_32k") or {}
            overall = fid_lane.get("overall") or {}
            if "mean_nll" in long32:
                long_status = "verified"
                long_note = None
            elif "skip" in long32:
                long_status = "skipped"
                long_note = str(long32["skip"])
            elif "error" in long32:
                long_status = "capped"
                long_note = str(long32["error"])
            else:
                long_status = "unsupported"
                long_note = None
            fidelity_summary = {
                "supported": True,
                "api_mode": fid_lane.get("api_mode"),
                "corpus_sha256": str(fid_lane.get("corpus_sha256", ""))[:12],
                "short_nll": _round(short.get("mean_nll"), 4),
                "short_ppl": _round(short.get("ppl"), 4),
                "short_tokens": short.get("scored_tokens"),
                "short_non_finite": int(short.get("non_finite", 0)),
                "short_delta_nll": None,
                "long_32k_status": long_status,
                "long_32k_note": long_note,
                "long_32k_nll": _round(long32.get("mean_nll"), 4),
                "long_32k_ppl": _round(long32.get("ppl"), 4),
                "long_32k_tokens": long32.get("scored_tokens"),
                "long_32k_non_finite": int(long32.get("non_finite", 0)),
                "long_32k_delta_nll": None,
                "overall_nll": _round(overall.get("mean_nll"), 4),
                "overall_ppl": _round(overall.get("ppl"), 4),
                "non_finite": int(overall.get("non_finite", 0)),
                "wall_s": _round(overall.get("wall_s"), 2),
            }
        else:
            fidelity_summary = {
                "supported": False,
                "reason": fid_lane.get("reason", "unsupported"),
                "corpus_sha256": str(fid_lane.get("corpus_sha256", ""))[:12],
                "short_nll": None,
                "short_delta_nll": None,
                "long_32k_status": "unsupported",
                "long_32k_note": fid_lane.get("reason", "unsupported"),
                "long_32k_nll": None,
                "long_32k_delta_nll": None,
                "overall_nll": None,
                "non_finite": 0,
            }

    # Concurrency summary
    conc_lane = lanes.get("concurrency", {})
    concurrency = {}
    for level_key, row in conc_lane.items():
        concurrency[str(level_key)] = {
            "aggregate_tokens_s": _round(row.get("aggregate_tokens_s"), 2),
            "stream_tokens_s": _round(row.get("stream_tokens_s"), 2),
            "stream_ttft_s": _round(row.get("stream_ttft_s"), 2),
        }

    # High-concurrency multi-turn sessions summary (32 / 64)
    sessions_lane = lanes.get("sessions")
    sessions_summary = None
    if isinstance(sessions_lane, dict) and sessions_lane:
        sessions_summary = {}
        for lvl, row in sessions_lane.items():
            if isinstance(row, dict):
                sessions_summary[str(lvl)] = {
                    "aggregate_tokens_s": _round(row.get("aggregate_tokens_s"), 2),
                    "completion_rate": _round(row.get("completion_rate"), 4),
                    "ttft_p50_s": _round(row.get("ttft_p50_s"), 3),
                    "ttft_p95_s": _round(row.get("ttft_p95_s"), 3),
                    "gap_p50_ms": _round(row.get("gap_p50_ms"), 2),
                    "gap_p95_ms": _round(row.get("gap_p95_ms"), 2),
                    "gap_p99_ms": _round(row.get("gap_p99_ms"), 2),
                    "max_gap_s": _round(row.get("max_gap_s"), 4),
                    "jitter_ratio": _round(row.get("jitter_ratio"), 2),
                    "smooth_share": _round(row.get("smooth_share"), 4),
                    "fairness": _round(row.get("fairness"), 4),
                    "wall_s": _round(row.get("wall_s"), 2),
                }

    # Computer use summary
    cu_lane = lanes.get("computer_use")
    computer_use_summary = None
    if isinstance(cu_lane, dict) and cu_lane:
        computer_use_summary = {
            "resolution": cu_lane.get("resolution"),
            "grounding_passed": int(cu_lane.get("grounding_passed", 0)),
            "grounding_total": int(cu_lane.get("grounding_total", 0)),
            "agent_passed": int(cu_lane.get("agent_passed", 0)),
            "agent_total": int(cu_lane.get("agent_total", 0)),
            "agent_median_wall_s": _round(cu_lane.get("agent_median_wall_s"), 3),
            "agent_cached_tokens": cu_lane.get("agent_cached_tokens"),
            "concurrent_passed": int(cu_lane.get("concurrent_passed", 0)),
            "concurrent_total": int(cu_lane.get("concurrent_total", 0)),
            "concurrent_images_s": _round(cu_lane.get("concurrent_images_s"), 3),
            "passed": int(cu_lane.get("passed", 0)),
            "total": int(cu_lane.get("total", 0)),
            "pass_rate": _round(cu_lane.get("pass_rate"), 4),
            "wall_s": _round(cu_lane.get("wall_s"), 2),
        }

    # Determinism & batch-invariance summary
    det_lane = lanes.get("determinism")
    determinism_summary = None
    if isinstance(det_lane, dict) and det_lane:
        determinism_summary = {
            "prompts": int(det_lane.get("prompts", 0)),
            "batch_size": int(det_lane.get("batch_size", 0)),
            "repeat_exact_passed": int(det_lane.get("repeat_exact_passed", 0)),
            "batch_invariant_passed": int(det_lane.get("batch_invariant_passed", 0)),
            "batch_invariant_total": int(det_lane.get("batch_invariant_total", det_lane.get("prompts", 0))),
            "long_batch_invariant_passed": det_lane.get("long_batch_invariant_passed"),
            "long_batch_invariant_total": det_lane.get("long_batch_invariant_total"),
            "prefix_invariant_passed": det_lane.get("prefix_invariant_passed"),
            "prefix_invariant_total": det_lane.get("prefix_invariant_total"),
            "partial_prefix_invariant_passed": det_lane.get("partial_prefix_invariant_passed"),
            "partial_prefix_invariant_total": det_lane.get("partial_prefix_invariant_total"),
            "repeat_exact_rate": _round(det_lane.get("repeat_exact_rate"), 4),
            "batch_invariant_rate": _round(det_lane.get("batch_invariant_rate"), 4),
            "prefix_invariant_rate": _round(det_lane.get("prefix_invariant_rate"), 4),
            "batch_invariant": det_lane.get("batch_invariant"),
            "outcomes": det_lane.get("outcomes"),
            "wall_s": _round(det_lane.get("wall_s"), 2),
        }

    # DeepSeek-V4.1 BOS sink (unscored)
    snk_lane = lanes.get("bos_sink")
    bos_sink_summary = None
    if isinstance(snk_lane, dict) and "replies" in snk_lane:
        bos_sink_summary = {
            "replies": int(snk_lane["replies"]),
            "broken": int(snk_lane["broken"]),
            "greedy_replies": int(snk_lane["greedy"]["replies"]),
            "greedy_broken": int(snk_lane["greedy"]["broken"]),
            "evidence": snk_lane["evidence"],
        }

    # Cold and warm rewrites (unscored)
    rw_lane = lanes.get("rewrite")
    rewrite_summary = None
    if isinstance(rw_lane, dict) and "warm" in rw_lane:
        rewrite_summary = {
            "cold_tokens_s": _round(rw_lane["cold"]["tokens_s"], 2),
            "warm_tokens_s": _round(rw_lane["warm"]["tokens_s"], 2),
            "speedup": _round(rw_lane["speedup"], 2),
            "exact": int(rw_lane["exact"]),
            "rounds": int(rw_lane["rounds"]),
        }

    # Long-prefill interference / tail-stall summary
    ps_lane = lanes.get("prefill_stall")
    prefill_stall_summary = None
    if isinstance(ps_lane, dict) and ps_lane:
        if "skip" in ps_lane:
            prefill_stall_summary = {"skip": ps_lane["skip"]}
        else:
            prefill_stall_summary = {
                "decode_streams": ps_lane.get("decode_streams"),
                "prefill_depth": ps_lane.get("prefill_depth"),
                "repeats": ps_lane.get("repeats"),
                "valid_repeats": ps_lane.get("valid_repeats"),
                "why_not": ps_lane.get("why_not"),
                "decode_overlap_rate": _round(ps_lane.get("decode_overlap_rate"), 4),
                "probes_sent": ps_lane.get("probes_sent"),
                "probes_answered": ps_lane.get("probes_answered"),
                "probe_answer_rate": _round(ps_lane.get("probe_answer_rate"), 4),
                "cold_prompt_tokens": ps_lane.get("cold_prompt_tokens"),
                "cold_verified": bool(ps_lane.get("cold_verified", False)),
                "decode_p99_stall_s": _round(ps_lane.get("decode_p99_stall_s"), 4),
                "decode_max_stall_s": _round(ps_lane.get("decode_max_stall_s"), 4),
                "probe_ttft_p50_s": _round(ps_lane.get("probe_ttft_p50_s"), 4),
                "probe_ttft_p95_s": _round(ps_lane.get("probe_ttft_p95_s"), 4),
                "cold_prefill_ttft_s": _round(ps_lane.get("cold_prefill_ttft_s"), 3),
            }

    # Interactive pacing & smoothness summary (Poisson mixed arrivals)
    pc_lane = lanes.get("pacing")
    pacing_summary = None
    if isinstance(pc_lane, dict) and pc_lane:
        pacing_summary = {
            "rate_rps": pc_lane.get("rate_rps"),
            "measured_requests": pc_lane.get("measured_requests"),
            "completed_requests": pc_lane.get("completed_requests"),
            "goodput_rate": _round(pc_lane.get("goodput_rate"), 4),
            "ttft_p50_s": _round(pc_lane.get("ttft_p50_s"), 4),
            "ttft_p95_s": _round(pc_lane.get("ttft_p95_s"), 4),
            "short_ttft_p95_s": _round(pc_lane.get("short_ttft_p95_s"), 4),
            "long_ttft_p95_s": _round(pc_lane.get("long_ttft_p95_s"), 4),
            "smooth_budget_ms": pc_lane.get("smooth_budget_ms"),
            "gap_p50_ms": _round(pc_lane.get("gap_p50_ms"), 2),
            "gap_p95_ms": _round(pc_lane.get("gap_p95_ms"), 2),
            "gap_p99_ms": _round(pc_lane.get("gap_p99_ms"), 2),
            "max_gap_s": _round(pc_lane.get("max_gap_s"), 4),
            "long_pause_s": pc_lane.get("long_pause_s"),
            "long_pause_share": _round(pc_lane.get("long_pause_share"), 4),
            "answer_requests": pc_lane.get("answer_requests"),
            "answer_ttft_p95_s": _round(pc_lane.get("answer_ttft_p95_s"), 4),
            "answer_gap_p99_ms": _round(pc_lane.get("answer_gap_p99_ms"), 2),
            "max_send_delay_s": _round(pc_lane.get("max_send_delay_s"), 3),
            "jitter_ratio": _round(pc_lane.get("jitter_ratio"), 2),
            "smooth_share": _round(pc_lane.get("smooth_share"), 4),
            "fairness": _round(pc_lane.get("fairness"), 4),
            "median_stream_tokens_s": _round(pc_lane.get("median_stream_tokens_s"), 2),
            "wall_s": _round(pc_lane.get("wall_s"), 2),
        }

    # Multi-session KV retention & NVMe offload summary
    kv_lane = lanes.get("kv_retention")
    kv_retention_summary = None
    if isinstance(kv_lane, dict) and kv_lane:
        if "skip" in kv_lane:
            kv_retention_summary = {"skip": kv_lane["skip"]}
        else:
            kv_retention_summary = {
                "sessions": kv_lane.get("sessions"),
                "session_tokens": kv_lane.get("session_tokens"),
                "working_set_tokens": kv_lane.get("working_set_tokens"),
                "cache_hit_rate": _round(kv_lane.get("cache_hit_rate"), 4),
                "cold_ttft_median_s": _round(kv_lane.get("cold_ttft_median_s"), 3),
                "replay_ttft_median_s": _round(kv_lane.get("replay_ttft_median_s"), 3),
                "replay_speedup_median": _round(kv_lane.get("replay_speedup_median"), 2),
                "exact_replay_passed": kv_lane.get("exact_replay_passed"),
                "exact_replay_rate": _round(kv_lane.get("exact_replay_rate"), 4),
                "cache_counters_reported": bool(kv_lane.get("cache_counters_reported", False)),
            }

    # Lossless stock-sampling summary
    smp_lane = lanes.get("sampling")
    sampling_summary = None
    if isinstance(smp_lane, dict) and smp_lane:
        sampling_summary = {
            "temperature": smp_lane.get("temperature"),
            "top_p": smp_lane.get("top_p"),
            "temp0_repeats": bool(smp_lane.get("temp0_repeats", False)),
            "sampled_diverse": bool(smp_lane.get("sampled_diverse", False)),
            "decode_tokens_s": _round(smp_lane.get("decode_tokens_s"), 2),
            "concurrency": smp_lane.get("concurrency") or {},
            "wall_s": _round(smp_lane.get("wall_s"), 2),
        }

    # Scored API & feature compliance summary
    cmp_lane = lanes.get("compliance")
    compliance_summary = None
    if isinstance(cmp_lane, dict) and cmp_lane:
        compliance_summary = {
            "passed": int(cmp_lane.get("passed", 0)),
            "total": int(cmp_lane.get("total", 0)),
            "pass_rate": _round(cmp_lane.get("pass_rate"), 4),
            "checks": cmp_lane.get("checks") or {},
            "context_tested": cmp_lane.get("context_tested"),
        }

    metrics = {
        "decode": decode,
        "gates_passed": gates_passed,
        "gates_total": gates_total,
        "prefill": prefill,
        "cold_cache_verified": any_prefill and cold_cache_verified_all,
        "c4": c4_summary,
        "quality": quality_summary,
        "needles": needles_summary,
        "fidelity": fidelity_summary,
        "concurrency": concurrency,
        "sessions": sessions_summary,
        "computer_use": computer_use_summary,
        "determinism": determinism_summary,
        **({"bos_sink": bos_sink_summary} if bos_sink_summary else {}),
        **({"rewrite": rewrite_summary} if rewrite_summary else {}),
        "prefill_stall": prefill_stall_summary,
        "pacing": pacing_summary,
        "kv_retention": kv_retention_summary,
        "sampling": sampling_summary,
        "compliance": compliance_summary,
    }

    try:
        support = capabilities.assess(run_dir, entry, result, result_bytes, build_info["build_access"] != "public", gates_passed)
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
        return None, [f"{run_dir.name}: {exc}"]
    compiled = {
        "capabilities": support,
        "id": entry["id"],
        "receipt_lines": receipt_lines(entry_text, result_text),
        "package": entry.get("package") or entry["id"],
        "is_current_best": True,
        "superseded_by": None,
        "history_count": 0,
        "date": entry["date"],
        "model_family": entry["model_family"],
        "model_display": entry["model_display"],
        "engine_display": entry["engine_display"],
        "engine_vendor": entry["engine_vendor"],
        "engine_tag": entry.get("engine_tag", ""),
        "hardware_short": entry["hardware_short"],
        "hardware_group": entry["hardware_group"],
        **clock,
        **boot_info,
        **energy_info,
        **extra_feat_info,
        "tp_tier": entry.get("tp_tier", "tp1-128gb"),
        "tp_tier_label": entry.get("tp_tier_label", "TP=1 · 128 GB Class"),
        "min_memory_gb": entry.get("min_memory_gb", 64),
        "memory_range": entry.get("memory_range", ""),
        "precision_short": entry["precision_short"],
        "precision": entry["precision"],
        **({"fixed_temperature": entry["fixed_temperature"]} if "fixed_temperature" in entry else {}),
        "precision_flags": flags,
        "checkpoint_use": entry["checkpoint_use"],
        "_prefill_gaps": policy.prefill_gaps(
            prefill_lane,
            appliance.get("context_limit"),
            (result.get("protocol") or {}).get("prefill_depths"),
        ),
        "precision_detail": entry["precision_detail"],
        "precision_source": entry.get("precision_source", ""),
        "precision_note": entry.get("precision_note", ""),
        "provenance": entry["provenance"],
        **build_info,
        "card_url": entry.get("card_url", ""),
        "notes": entry.get("notes", ""),
        "quality_note": entry.get("quality_note", ""),
        "suite": str(result.get("suite", ""))[:12],
        "v2_backfill": result.get("v2_backfill"),
        "comparison_id": result.get("comparison_id", ""),
        "effort": result.get("effort", "low"),
        "portable": bool(result.get("portable", False)),
        "context_limit": appliance.get("context_limit"),
        "errors": result.get("errors", {}),
        "appliance": appliance,
        "composite": None,
        "metrics": metrics,
    }
    return compiled, errors


def build(check_only=False):
    if not RUNS_DIR.is_dir():
        print(f"Error: {RUNS_DIR} does not exist", file=sys.stderr)
        return 1

    all_errors = []
    runs = []
    for run_dir in sorted(p for p in RUNS_DIR.iterdir() if p.is_dir()):
        compiled, errs = load_and_validate_run(run_dir)
        all_errors.extend(errs)
        if compiled:
            runs.append(compiled)

    if all_errors:
        for err in all_errors:
            print(f"VALIDATION ERROR: {err}", file=sys.stderr)
        return 1

    try:
        fidelity_anchors = policy.references(runs)
    except ValueError as exc:
        print(f"VALIDATION ERROR: {exc}", file=sys.stderr)
        return 1

    def _score_runs(references, active_only_anchors=False):
        by_family = {}
        for r in runs:
            if active_only_anchors and not r.get("is_current_best", True):
                continue
            by_family.setdefault(r["model_family"], []).append(r)
        fam_anchors = {
            fam: compute_family_anchors(fam_runs)
            for fam, fam_runs in sorted(by_family.items())
        }
        for r in runs:
            anc = fidelity_anchors.get(r["model_display"], {})
            fam_anc = fam_anchors.get(r["model_family"], {})
            fid = r["metrics"].get("fidelity")
            if fid and fid.get("supported"):
                if fid.get("short_nll") is not None and anc.get("short_nll") is not None:
                    fid["short_delta_nll"] = _round(fid["short_nll"] - anc["short_nll"], 4)
                if fid.get("long_32k_nll") is not None and anc.get("long_32k_nll") is not None:
                    fid["long_32k_delta_nll"] = _round(fid["long_32k_nll"] - anc["long_32k_nll"], 4)
            refs = references.get((r["model_family"], r["tp_tier"]), {})
            r["composite"] = compute_composite(r["metrics"], anc, fam_anc, refs, r.get("capabilities"),
                                               r.get("energy"), r.get("heat"))
            if active_only_anchors:
                for task in r["metrics"]["quality"]["tasks"]:
                    seconds, count = refs.get(task["task"], (None, 0))
                    task["median_s"] = seconds
                    task["reference_count"] = count
                    task["speed_fraction"] = round(task_speed_fraction(task, seconds), 6)
        return fam_anchors

    by_package = {}
    for r in runs:
        pkg_key = (r["model_family"], r["tp_tier"], r["package"])
        by_package.setdefault(pkg_key, []).append(r)

    def _exact_total(run):
        comp = run["composite"]
        return comp.get("total_exact", comp["total"])

    def _select_packages():
        for pkg_runs in by_package.values():
            winner = max(pkg_runs, key=lambda r: (_exact_total(r), r["date"], r["id"]))
            for r in pkg_runs:
                r["history_count"] = len(pkg_runs) - 1
                r["is_current_best"] = r is winner
                r["superseded_by"] = None if r is winner else winner["id"]

    # Seed the cohort without comparing times. A package with many archived
    # versions must not get extra votes in the first set of task medians.
    _score_runs({})
    _select_packages()
    _score_runs(task_references(runs))
    _select_packages()

    # Publish current and historical runs on the same active-only scale.
    family_anchors = _score_runs(task_references(runs), active_only_anchors=True)

    for run in runs:
        badges = run["badges"] = policy.run_badges(run, run.pop("_prefill_gaps"))
        badges["unchanged"] = badges["native"]

    runs.sort(key=lambda r: (not r["is_current_best"], -_exact_total(r), r["id"]))

    families = sorted({r["model_family"] for r in runs})
    hardware_groups = sorted({r["hardware_group"] for r in runs})
    tier_lookup = {}
    for r in runs:
        t = r["tp_tier"]
        if t not in tier_lookup:
            tier_lookup[t] = {
                "id": t,
                "label": r["tp_tier_label"],
                "min_memory_gb": r["min_memory_gb"],
            }
        else:
            tier_lookup[t]["min_memory_gb"] = min(tier_lookup[t]["min_memory_gb"], r["min_memory_gb"])
    tiers = sorted(tier_lookup.values(), key=lambda x: (-x["min_memory_gb"], x["id"]))

    active_count = sum(1 for r in runs if r["is_current_best"])
    reference_text = (ROOT / "leaderboard/nll_references.json").read_text()
    reference_lines = {
        match[1]: number for number, line in enumerate(reference_text.splitlines(), 1)
        if (match := re.match(r'^\s*"([^"]+)"\s*:\s*\{', line)) and match[1] in fidelity_anchors
    }
    payload = {
        "schema_version": 9,
        "badge_thresholds": {"yellow_above": policy.NLL_TOLERANCE, "red_above": policy.NLL_RED},
        "reference_lines": reference_lines,
        "scoring_version": "3.0",
        "protocol_version": json.loads((ROOT / "protocol.json").read_text())["version"],
        "scoring_weights": SCORING_WEIGHTS,
        "fidelity_anchors": fidelity_anchors,
        "family_anchors": family_anchors,
        "run_count": len(runs),
        "active_run_count": active_count,
        "tiers": tiers,
        "model_families": families,
        "hardware_groups": hardware_groups,
        "runs": runs,
    }

    if not check_only:
        OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        OUT_PATH.write_text(json.dumps(payload, indent=2) + "\n")
        print(f"Wrote {len(runs)} runs to {OUT_PATH.relative_to(ROOT)}")
    else:
        print(f"Validated {len(runs)} runs cleanly.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate only without writing output")
    args = parser.parse_args()
    return build(check_only=args.check)


if __name__ == "__main__":
    sys.exit(main())
