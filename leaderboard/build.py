#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Validate leaderboard runs and compile site/data/leaderboard.json."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
from statistics import median
import subprocess
import sys

if __package__:
    from . import build_access, capabilities, policy, decode5, sparkindex24, protocol6
else:
    import build_access, capabilities, policy, decode5, sparkindex24, protocol6

ROOT = Path(__file__).resolve().parent.parent
HISTORICAL = json.loads((ROOT / "leaderboard/pre5_results.json").read_text())
# These published and already submitted Protocol 5 receipts must still pass replay.
PROTOCOL5_RESULTS = json.loads((ROOT / "leaderboard/protocol5_results.json").read_text())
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
    "quality": 25,
    "fidelity": 20,
    "c4": 20,
    "prefill": 15,
    "decode": 12,
    "concurrency": 8,
}

# Excess prompt NLL in nats above each model's historical reference.
FIDELITY_DEADBAND_NATS = policy.NLL_TOLERANCE
FIDELITY_SPAN_NATS = 0.12
FIDELITY_UNVERIFIED_CREDIT = 0.45

# Conservative cold-prefill credit for chat-only endpoints lacking /v1/completions
# that still completed long-context C4 or 2-hop needle prompts.
PREFILL_UNVERIFIED_CREDIT = 0.25

# Replay cache scoring: full credit at <= 0.25s TTFT or >= 30x speedup,
# interpolated continuously on a log scale from 1.0x to min(30x, cold_ttft / 0.25s).
REPLAY_INSTANT_TTFT_S = 0.25
REPLAY_FULL_SPEEDUP = 30.0
PREFILL_SCORED_DEPTHS = ("8192", "32768", "65536", "131072")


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
    c4_agg = conc.get("4", {}).get("aggregate_tokens_s")
    c8_agg = conc.get("8", {}).get("aggregate_tokens_s")
    if c4_agg is not None and c8_agg is not None:
        return 0.4 * c4_agg + 0.6 * c8_agg
    if c8_agg is not None:
        return c8_agg
    return c4_agg


def _nll_bucket_score(mean_nll, ref_nll, non_finite=0, scored_tokens=0, max_pts=4.0):
    """Score excess prompt NLL. A lower mean earns no bonus or penalty."""
    if mean_nll is None or ref_nll is None:
        return max_pts * FIDELITY_UNVERIFIED_CREDIT
    excess = max(0.0, mean_nll - ref_nll - FIDELITY_DEADBAND_NATS)
    base = max_pts * max(0.0, 1.0 - excess / FIDELITY_SPAN_NATS)
    if non_finite and scored_tokens:
        finite_ratio = max(0.0, 1.0 - (non_finite / max(scored_tokens + non_finite, 1)))
        base *= finite_ratio
    return base


def compute_family_anchors(family_runs):
    """Compute per-model_family serving performance anchors for fair relative scoring."""
    dec_gms = []
    c4_walls = []
    c4_samples = []
    best_cold_by_depth = {}
    max_prefill_depths = 0
    conc_vals = []

    for r in family_runs:
        m = r["metrics"]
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

        cm = _conc_weighted(m.get("concurrency") or {})
        if cm:
            conc_vals.append(cm)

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
        if not run.get("scoring_reference", run["is_current_best"]):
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


def compute_composite(metrics, fidelity_anchor=None, family_anchor=None, task_refs=None):
    """Compute transparent 0-100 SparkIndex composite score with 6 pillars.

    45% Task Outcomes, Speed, Gates, Long-Context Recall & Prompt NLL:
      - Agentic Quality & Gates (25 pts): 16 * (12-task quality pass rate) + 4 * mean task speed credit
            + 5 * (15 decode completion gates pass rate)
      - Long-Context Recall & Prompt NLL (20 pts):
            12 * (2-hop needles pass rate) * (0.85 + 0.15 * depths_run / depths_total)
            + 4 * short prompt-logprob fidelity (ΔNLL <= 0.015 full; 0 at 0.135; 1.8 if unverified)
            + 4 * 32K prompt-logprob fidelity (ΔNLL <= 0.015 full; 0 at 0.135; 1.8 if unverified)

    55% Per-Model Normalized Serving Performance:
      - Real-World Staggered C4 (20 pts):
            Standard families: 14 * (best_wall / wall) + 3 * min(1, 2.0s / max_gap_s)
                + 3 * visible_completion_rate
            Always-thinking families (inferred from measured streams):
                17 * (best_wall / wall) + 3 * token_completion_rate
      - Long-Context Prefill & Replay (15 pts):
            9 * mean(cold_d / best_cold_d across depths run) * (0.85 + 0.15 * depths_run / max_depths)
                (or 25% = 2.25 conservative credit on chat-only engines that passed long-context lanes)
            + 6 * log_speedup_score(cold_ttft / replay_ttft; full 6 at <=0.25s or >=30x,
                interpolated smoothly on log scale from 1x to min(30x, cold_ttft / 0.25s))
      - Interactive Decode (12 pts): 12 * (geomean(code, prose, struct) / best_family_geomean)
      - Multi-Stream Concurrency (8 pts): 8 * ((0.4*C4 + 0.6*C8) / best_family_conc)
    """
    fam = family_anchor or {}

    # 1. Agentic Quality & Output Gates (25)
    q = metrics["quality"]
    task_refs = task_refs or {}
    p_checks = 16.0 * q["passed"] / len(QUALITY_TASKS)
    p_speed = 4.0 * sum(
        task_speed_fraction(t, task_refs.get(t["task"], (None, 0))[0])
        for t in q.get("tasks", [])
    ) / len(QUALITY_TASKS)
    g_rate = (metrics["gates_passed"] / metrics["gates_total"]) if metrics["gates_total"] else 0.0
    p_quality = p_checks + p_speed + 5.0 * g_rate

    # 2. Long-Context Recall & Prompt NLL (20)
    needles = metrics.get("needles")
    if needles and needles.get("total"):
        depths_total = max(int(needles.get("depths_total") or 4), 1)
        depths_run = int(needles.get("depths_run") or 0)
        cov_factor = 0.85 + 0.15 * min(1.0, depths_run / depths_total)
        p_needles = 12.0 * (needles["passed"] / needles["total"]) * cov_factor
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
            max_pts=4.0,
        )
        p_fid_long = _nll_bucket_score(
            fid.get("long_32k_nll"),
            anchor.get("long_32k_nll"),
            non_finite=fid.get("long_32k_non_finite", 0),
            scored_tokens=fid.get("long_32k_tokens", 0),
            max_pts=4.0,
        )
    else:
        p_fid_short = 4.0 * FIDELITY_UNVERIFIED_CREDIT
        p_fid_long = 4.0 * FIDELITY_UNVERIFIED_CREDIT
    p_fidelity = p_needles + p_fid_short + p_fid_long

    # 3. Real-World Staggered C4 (20)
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
            c4_wall_pts = 17.0 * wall_ratio
            c4_comp_pts = 3.0 * min(1.0, max(0.0, tok_rate))
        else:
            c4_wall_pts = 14.0 * wall_ratio
            gap = c4.get("max_gap_s")
            c4_gap_pts = 3.0 * min(1.0, 2.0 / max(gap, 0.1)) if gap is not None else 0.0
            vis_rate = c4.get("visible_completion_rate")
            if c4.get("all_complete"):
                c4_comp_pts = 3.0
            elif vis_rate is not None:
                c4_comp_pts = 3.0 * min(1.0, max(0.0, vis_rate))
        p_c4 = c4_wall_pts + c4_gap_pts + c4_comp_pts
    else:
        p_c4 = 0.0

    # 4. Long-Context Prefill & Prefix Replay (15 = 9 cold + 6 replay)
    pf = metrics["prefill"]
    best_cold = fam.get("best_cold_by_depth") or {}
    max_depths = max(int(fam.get("max_prefill_depths") or 0), 1)
    cold_ratios = []
    for d in PREFILL_SCORED_DEPTHS:
        row = pf.get(d)
        if row and not row.get("skip") and row.get("cold_tokens_s"):
            denom = best_cold.get(d) or row["cold_tokens_s"]
            cold_ratios.append(min(1.0, row["cold_tokens_s"] / max(denom, 1e-6)))

    cold_unverified = False
    if cold_ratios:
        cov = 0.85 + 0.15 * min(1.0, len(cold_ratios) / max_depths)
        cold_pts = 9.0 * (sum(cold_ratios) / len(cold_ratios)) * cov
    else:
        has_long_proof = bool((c4 and c4.get("median_wall_s")) or (needles and needles.get("total")))
        cold_unverified = has_long_proof
        cold_pts = 9.0 * PREFILL_UNVERIFIED_CREDIT if has_long_proof else 0.0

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
                # Target speedup for full 6/6 credit is whichever is reached first:
                # 30x speedup or 0.25s absolute replay TTFT, avoiding a step cliff at 0.25s.
                target_speedup = min(REPLAY_FULL_SPEEDUP, cold_t / REPLAY_INSTANT_TTFT_S)
                if target_speedup <= 1.0:
                    target_speedup = REPLAY_FULL_SPEEDUP
                replay_pts = 6.0 * min(1.0, max(0.0, math.log(speedup) / math.log(target_speedup)))
            break
    p_prefill = cold_pts + replay_pts

    # 5. Interactive Decode (12)
    dec = metrics["decode"]
    dec_gm = _geomean([dec.get(k, {}).get("tokens_s") for k in ("code", "prose", "structured")])
    best_dec = fam.get("best_decode_gm") or dec_gm
    p_decode = 12.0 * min(1.0, dec_gm / max(best_dec, 1e-6)) if (dec_gm and best_dec) else 0.0

    # 6. Multi-Stream Concurrency (8)
    cm = _conc_weighted(metrics["concurrency"])
    best_conc = fam.get("best_conc_weighted") or cm
    p_conc = 8.0 * min(1.0, cm / max(best_conc, 1e-6)) if (cm and best_conc) else 0.0

    total = p_quality + p_fidelity + p_c4 + p_prefill + p_decode + p_conc
    return {
        "total": round(total, 1),
        "total_exact": round(total, 4),
        "pillars": {
            "quality": round(p_quality, 1),
            "fidelity": round(p_fidelity, 1),
            "c4": round(p_c4, 1),
            "prefill": round(p_prefill, 1),
            "decode": round(p_decode, 1),
            "concurrency": round(p_conc, 1),
        },
        "subscores": {
            "task_checks": round(p_checks, 4),
            "task_speed": round(p_speed, 4),
            "decode_gates": round(5.0 * g_rate, 4),
            "needles": round(p_needles, 1),
            "fidelity_short": round(p_fid_short, 1),
            "fidelity_32k": round(p_fid_long, 1),
            "c4_wall": round(c4_wall_pts, 1),
            "c4_gap": round(c4_gap_pts, 1),
            "c4_complete": round(c4_comp_pts, 1),
            "c4_always_thinking": always_thinking,
            "cold_prefill": round(cold_pts, 1),
            "cold_prefill_unverified": cold_unverified,
            "replay": round(replay_pts, 1),
            "replay_speedup": replay_speedup,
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


def load_and_validate_run(run_dir: Path, require_attempts=False):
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
    historical = HISTORICAL.get(run_dir.name)
    if historical:
        if historical != hashlib.sha256(result_bytes).hexdigest():
            return None, [f"{run_dir.name}: historical result.json changed"]
    else:
        try:
            if result["protocol"]["version"] == 5:
                if PROTOCOL5_RESULTS.get(run_dir.name) != hashlib.sha256(result_bytes).hexdigest():
                    return None, [f"{run_dir.name}: new or replaced measurements require Protocol 6. "
                                  "Only unchanged Protocol 5 receipts submitted before the cutoff qualify."]
            decode5.validate(run_dir, result)
        except (KeyError, IndexError, TypeError, ValueError, OSError, OverflowError) as exc:
            return None, [f"{run_dir.name}: invalid ranked receipt. New measurements require Protocol 6 ({exc})"]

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
            observed = cold.get("cached_tokens") or []
            verified = policy.verified_cold(observed)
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
    }

    try:
        support = capabilities.assess(run_dir, entry, result, result_bytes, build_info["build_access"] != "public",
                                      gates_passed, require_attempts or result["protocol"]["version"] == 6)
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
        return None, [f"{run_dir.name}: {exc}"]
    try:
        evidence = protocol6.evidence(run_dir, result_bytes, entry, result)
    except (TypeError, ValueError, KeyError, AttributeError, OSError, OverflowError) as exc:
        return None, [f"{run_dir.name}: generation evidence: {exc}"]
    compiled = {
        "_evidence": evidence,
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
        "tp_tier": entry.get("tp_tier", "tp1-128gb"),
        "tp_tier_label": entry.get("tp_tier_label", "TP=1 · 128 GB Class"),
        "min_memory_gb": entry.get("min_memory_gb", 64),
        "memory_range": entry.get("memory_range", ""),
        "precision_short": entry["precision_short"],
        "precision": entry["precision"],
        **({"fixed_temperature": entry["fixed_temperature"]} if "fixed_temperature" in entry else {}),
        "precision_flags": flags,
        "checkpoint_use": entry["checkpoint_use"],
        "_prefill_gaps": policy.prefill_gaps(prefill_lane, appliance.get("context_limit")),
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


def release_version_key(engine_display: str):
    """Extract a sortable release version from engine_display for same-day release ordering.

    Returns (kind, version_tuple, is_final, rc_num):
      - Semver-like X.Y.Z or X.Y (optional leading v, optional -rc.N / rcN): kind=2
      - Single-number release tag like v4, v7, r8: kind=1
      - No recognizable version tag: kind=0
    """
    # Ignore dependency versions and precision labels in the setup description.
    text = re.split(r"[·(]", engine_display or "", maxsplit=1)[0]
    m = re.search(r"(?i)(?:^|[\s(])v?(\d+\.\d+(?:\.\d+)?)(?:[-. ]?rc\.?(\d+))?(?![\w.])", text)
    if m:
        parts = tuple(int(p) for p in m.group(1).split("."))
        if len(parts) == 2:
            parts = parts + (0,)
        if m.group(2) is not None:
            return (2, parts, 0, int(m.group(2)))
        return (2, parts, 1, 0)
    m = re.search(r"(?i)(?:^|[\s(])(?:v|r)(\d+)(?![\w.])", text)
    if m:
        return (1, (int(m.group(1)), 0, 0), 1, 0)
    return (0, (), 1, 0)


def latest_release_key(run):
    """Order releases of the same package chronologically: newer date wins, then higher same-day version."""
    return (run["date"], release_version_key(run.get("engine_display", "")))


def latest_package_peers(runs):
    """Keep only the latest release(s) per package within a peer group.

    A newer release date, or a higher same-day release version, retires older versions
    of the same package regardless of score. Legacy runs sharing the exact same date
    and release version remain tied and are ordered by score.
    """
    by_pkg = {}
    for run in runs:
        by_pkg.setdefault(run["package"], []).append(run)
    eligible = []
    for pkg_runs in by_pkg.values():
        newest = max(latest_release_key(r) for r in pkg_runs)
        eligible.extend(r for r in pkg_runs if latest_release_key(r) == newest)
    return eligible


def rank_families(runs, registry, require_families=False):
    """Apply board policy after scoring. Entry metadata cannot create a mode."""
    packages = registry["packages"]
    split = set(registry["precision_modes"])
    if not split <= set(packages.values()) or not all(
            isinstance(name, str) and name.strip() for name in packages.values()):
        raise ValueError("Invalid engine family registry")
    groups = {}
    for run in runs:
        package = run["package"]
        if package not in packages and require_families:
            raise ValueError(f"Missing maintainer family review for {package}")
        family = packages.get(package, package)  # provisional in contributor previews
        mode = "default"
        if family in split:
            mode = "unchanged" if run["badges"]["unchanged"] else "performance"
        run.update(engine_family=family, ranking_mode=mode,
                   scoring_reference=run["is_current_best"])
        key = run["model_family"], run["tp_tier"], family, mode
        groups.setdefault(key, []).append(run)
    for peers in groups.values():
        eligible = latest_package_peers(peers)
        eligible_ids = {r["id"] for r in eligible}
        winner = max(eligible, key=lambda r: (r["composite"]["total_exact"], r["date"], r["id"]))
        for run in peers:
            run.update(is_latest_release=run["id"] in eligible_ids,
                       is_current_best=run is winner, history_count=len(peers) - 1,
                       superseded_by=None if run is winner else winner["id"])


def preview_24(runs, registry, anchors, evidence):
    """Rerank copies only after all 2.3 references and scores are final."""
    candidates = [dict(r, composite=sparkindex24.adjusted(r, anchors[r["model_family"]], evidence[r["id"]]))
                  for r in runs]
    rank_families(candidates, registry)
    return {r["id"]: {**r["composite"], "is_current_best": r["is_current_best"]}
            for r in candidates}


def build(check_only=False, require_families=False, evidence_since=None):
    if not RUNS_DIR.is_dir():
        print(f"Error: {RUNS_DIR} does not exist", file=sys.stderr)
        return 1

    # Only new measurements need probe attempts. Supplements to historical
    # receipts and changes to the scoring code do not reset this boundary.
    changed = set()
    if evidence_since:
        # Submitted receipts cannot grant themselves a legacy exception.
        frozen = subprocess.check_output(
            ["git", "diff", "--name-only", "--diff-filter=MDT", "--no-renames", evidence_since, "--",
             "leaderboard/pre5_results.json", "leaderboard/protocol5_results.json"], cwd=ROOT, text=True)
        if frozen:
            print(f"VALIDATION ERROR: frozen protocol receipts changed: {frozen.strip()}", file=sys.stderr)
            return 1
        # A corrected capture sits beside the original, even for an older protocol.
        originals = subprocess.check_output(
            ["git", "diff", "--name-only", "--diff-filter=MDT", "--no-renames", evidence_since, "--",
             "leaderboard/runs/*/generation.json", "leaderboard/runs/*/answers.json",
             "leaderboard/references/*.json"], cwd=ROOT, text=True)
        if originals:
            print(f"VALIDATION ERROR: preserve the original generation receipt: {originals.strip()}", file=sys.stderr)
            return 1
        paths = subprocess.check_output(
            ["git", "diff", "--name-only", "-z", evidence_since, "--", "leaderboard/runs/*/result.json"],
            cwd=ROOT, text=True)
        changed = {Path(path).parent.name for path in paths.split("\0") if path}
    all_errors = []
    runs = []
    for run_dir in sorted(p for p in RUNS_DIR.iterdir() if p.is_dir()):
        compiled, errs = load_and_validate_run(run_dir, run_dir.name in changed)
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
            r["composite"] = compute_composite(r["metrics"], anc, fam_anc, refs)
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

    latest_by_package = {key: latest_package_peers(peers) for key, peers in by_package.items()}
    latest_ids = {r["id"] for peers in latest_by_package.values() for r in peers}
    for r in runs:
        r["is_current_best"] = r["id"] in latest_ids

    def _exact_total(run):
        comp = run["composite"]
        return comp.get("total_exact", comp["total"])

    def _select_packages():
        for pkg_key, pkg_runs in by_package.items():
            candidates = latest_by_package[pkg_key]
            winner = max(candidates, key=lambda r: (_exact_total(r), r["date"], r["id"]))
            for r in pkg_runs:
                r["history_count"] = len(pkg_runs) - 1
                r["is_current_best"] = r is winner
                r["superseded_by"] = None if r is winner else winner["id"]

    # Seed the cohort without comparing times, using only latest releases as anchors so
    # superseded versions never distort serving anchors or win package selection.
    _score_runs({}, active_only_anchors=True)
    _select_packages()
    _score_runs(task_references(runs), active_only_anchors=True)
    _select_packages()

    # Publish current and historical runs on the same active-only scale.
    family_anchors = _score_runs(task_references(runs), active_only_anchors=True)

    for run in runs:
        badges = run["badges"] = policy.run_badges(run, run.pop("_prefill_gaps"))
        badges["unchanged"] = badges["native"]
        badges["official"] = capabilities.official_weights(run)

    registry = json.loads((ROOT / "leaderboard/engine_families.json").read_text())
    try:
        rank_families(runs, registry, require_families)
    except ValueError as exc:
        print(f"VALIDATION ERROR: {exc}", file=sys.stderr)
        return 1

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
    evidence = {r["id"]: r.pop("_evidence") for r in runs}
    payload = {
        "schema_version": 8,
        "badge_thresholds": {"yellow_above": policy.NLL_TOLERANCE, "red_above": policy.NLL_RED},
        "reference_lines": reference_lines,
        "answer_reference_models": sorted(protocol6.responses.BANKS),
        "scoring_version": "2.3",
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
        "sparkindex_24": preview_24(runs, registry, family_anchors, evidence),
    }

    reports = []
    for path in sorted((ROOT / "site/data/preview").glob("*.json")):
        report = json.loads(path.read_text())
        if (not re.fullmatch(r"[a-z0-9-]+", path.stem) or report.get("id") != path.stem
                or not report.get("measurements") or not report.get("build") or not report.get("note")
                or (report.get("run") and not any(r["id"] == report["run"] for r in runs))):
            raise ValueError(f"Invalid preview report: {path}")
        reports.append({**report, "measurements": [
            {k: v for k, v in m.items() if k in ("lane", "name", "summary", "error")}
            for m in report["measurements"]]})
    if reports:
        payload["previews"] = reports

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
    parser.add_argument("--require-families", action="store_true",
                        help="Require maintainer family assignments for publication")
    parser.add_argument("--evidence-since", metavar="REV",
                        help="Require check attempts for measurements added or replaced since REV")
    args = parser.parse_args()
    return build(check_only=args.check, require_families=args.require_families,
                 evidence_since=args.evidence_since)


if __name__ == "__main__":
    sys.exit(main())
