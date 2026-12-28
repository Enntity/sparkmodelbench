# SPDX-License-Identifier: AGPL-3.0-only
"""Precision describes serving. Only measurements enter scoring."""
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from statistics import median
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
CORPUS_BYTES = (ROOT / "fidelity_corpus.json").read_bytes()
CORPUS_SHA = sha256(CORPUS_BYTES).hexdigest()
CORPUS = json.loads(CORPUS_BYTES)
SHORT_IDS = [c["id"] for c in CORPUS["short"]]
PLAN = json.loads((ROOT / "protocol.json").read_text())
CAPABILITY_PROFILES = json.loads((ROOT / "leaderboard/capability_profiles.json").read_text())
SKIP = PLAN["fidelity"]["skip_tokens"]
NLL_TOLERANCE = 0.015
NLL_RED = 0.050
FULL_KV = {"bf16", "fp16", "exact"}
# Tasks, files and tools are the same in all three, so older receipts can be regraded.
PROTOCOL_2_GRADER = "452be9d2a9bb19c1085b8048991f6263df9f1b5f"
PROTOCOL_3_GRADER = "0b54ec63d2a72ba1a1f7e9e921632513ec35ac87"
PROTOCOL_4_GRADER = "818ce2781b8e2dd060f77154655abf9dcea4441f"
REDUCED_KV = {"bf12", "fp8", "int8", "int4", "nvfp4", "other-reduced"}

REFERENCE_CLOCK_CAP_MHZ = 2250
VISION_DISABLED_PENALTY = 8.0
VISION_UNVERIFIED_PENALTY = 4.0
CONTEXT_MAX_PENALTY = 8.0
CONTEXT_UNVERIFIED_PENALTY = 4.0
HARDWARE_MISMATCH_PENALTY = 25.0
HARDWARE_UNVERIFIED_PENALTY = 3.0
CLOCK_UNCAPPED_PENALTY = 5.0
CLOCK_UNDISCLOSED_PENALTY = 2.5

_NON_GB10_HARDWARE_RE = re.compile(
    r"(?:"
    r"\brtx\s*(?:pro\s*)?(?:5090|5080|5070|4090|4080|3090|6000|5000|4000|a6000|a5000|a4000|8000)\b|"
    r"\brtx\s+pro\s*6000\b|"
    r"\b(?:h100|h200|h800|b100|b200|b300|gb200|gb300|gh200|a100|a800|a40|a30|a10|l40s?|l4|v100|t4)\b|"
    r"\bsm_?(?:120a?|100a?|90a?|89|86|80)\b|"
    r"\bapple\s+(?:silicon|m[1-5])\b|"
    r"\bmac\s*(?:studio|pro|mini|book)\b|"
    r"\bm[1-5]\s*(?:pro|max|ultra)\b|"
    r"\bstrix\s*halo\b|"
    r"\bryzen\s+ai\s+max\b|"
    r"\bmi\s*(?:250|300|325|350|355)[xa]?\b|"
    r"\b(?:radeon|rocm|gaudi|tpu)\b"
    r")",
    re.IGNORECASE,
)
_GB10_HARDWARE_RE = re.compile(
    r"(?:\bdgx\s*spark\b|\bgb10\b|\bsm_?121a?\b|\bzgx\b|\bgx10\b|\bgn100\b|\bspark\s+n1x\b)",
    re.IGNORECASE,
)
_COUNT_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "eight": 8}


def gpu_clock_metadata(entry, appliance):
    """Read a disclosed frequency ceiling. Missing data leaves clock policy unknown."""
    clock = {}
    for source in (appliance, entry):
        for key in ("gpu_clock_capped", "gpu_clock_limit_mhz"):
            if key not in source:
                continue
            value = source[key]
            if key == "gpu_clock_capped" and type(value) is not bool:
                raise ValueError("gpu_clock_capped must be a boolean")
            if key == "gpu_clock_limit_mhz" and (type(value) is not int or value <= 0):
                raise ValueError("gpu_clock_limit_mhz must be a positive integer")
            if key in clock and clock[key] != value:
                raise ValueError(f"{key} contradicts the receipt")
            clock[key] = value
    if "gpu_clock_limit_mhz" in clock:
        if not clock.setdefault("gpu_clock_capped", True):
            raise ValueError("uncapped GPU cannot have a gpu_clock_limit_mhz")
    elif clock.get("gpu_clock_capped"):
        raise ValueError("capped GPU requires gpu_clock_limit_mhz")
    return clock


def precision_flags(precision):
    """Original-model and cache filters are separate from serving badges."""
    if not isinstance(precision, dict) or set(precision) != {"target", "kv"}:
        raise ValueError("precision requires target and kv")
    target, kv = precision["target"], precision["kv"]
    if target not in ("native", "reduced", "unknown"):
        raise ValueError("invalid target precision")
    if not isinstance(kv, str) or kv not in FULL_KV | REDUCED_KV | {"unknown"}:
        raise ValueError("invalid target KV format")
    tags = []
    if target == "reduced":
        tags.append("target")
    if kv in REDUCED_KV:
        tags.append("kv")
    if "unknown" in (target, kv):
        tags.append("unknown")
    return tags


def verified_cold(counts):
    return (isinstance(counts, list) and len(counts) == PLAN["prefill_pairs"]
            and all(type(count) is int and count == 0 for count in counts))


def prefill_gaps(lane, limit):
    """Require the protocol's cold/replay pairs at every depth that fits."""
    gaps = {}
    for depth in PLAN["prefill_depths"]:
        if limit and depth + 8 > limit:  # run.py reserves eight output tokens
            continue
        row = (lane or {}).get(str(depth)) or {}
        cold, replay = row.get("cold") or {}, row.get("warm_replay") or {}
        if not row or "skip" in row:
            reason = "No prefill measurement"
        elif any(type(v) not in (int, float) or not math.isfinite(v) or v <= 0
                 for sample in (cold, replay) for v in (sample.get("ttft_s"), sample.get("tokens_s"))):
            reason = "Missing or invalid cold or replay timing"
        elif any(not isinstance(counts, list) or len(counts) != PLAN["prefill_pairs"]
                 for counts in (cold.get("cached_tokens"), replay.get("cached_tokens"))):
            reason = "Incomplete records for the cold and replay pairs"
        elif not verified_cold(cold["cached_tokens"]):
            reason = "Could not verify zero reused tokens on every cold read"
        else:
            continue
        gaps.setdefault(reason, []).append(depth)
    return gaps


def run_badges(run, prefill):
    """Read the final signed comparisons. Never feed badges back into scoring."""
    f = run["metrics"].get("fidelity") or {}
    gaps, deltas = {}, []
    for key in ("short", "long_32k"):
        delta = f.get(key + "_delta_nll")
        if not f.get("supported") or f.get(key + "_nll") is None:
            gaps[key] = "unmeasured"
        elif delta is None:
            gaps[key] = "no reference"
        else:
            deltas.append(delta)
            if f.get(key + "_non_finite"):
                gaps[key] = "invalid token probabilities"
    if prefill:
        gaps["prefill"] = prefill
    worst = max(deltas, default=0)
    return {
        "native": run["checkpoint_use"] == "as_shipped" and run["precision"]["kv"] in FULL_KV,
        "lossy": "red" if worst > NLL_RED else "yellow" if worst > NLL_TOLERANCE else None,
        "incomplete": gaps or None,
    }


def check_precision_evidence(entry, appliance):
    """Catch contradictions in explicit dtype declarations, without guessing from engine names."""
    kv = entry["precision"]["kv"]
    if entry.get("checkpoint_use") not in ("as_shipped", "modified", "unknown"):
        raise ValueError("checkpoint_use must be as_shipped, modified or unknown")
    raw = str(appliance.get("kv_cache_dtype", "")).strip().lower()
    # The leading target dtype can be followed by a separate draft dtype or prefill shadow.
    match = re.match(r"^(bf16|fp16|f16|bf12|fp8|int8|int4|nvfp4|q8)(?=$|[\s_/(,])", raw)
    if match:
        dtype = {"f16": "fp16", "q8": "int8"}.get(match[1], match[1])
        if dtype != kv and not (entry.get("precision_note") and entry.get("precision_source")):
            raise ValueError("KV contradicts the receipt, supply a precision_note and precision_source")
    if not all(isinstance(entry.get(k, ""), str) for k in
               ("precision_short", "precision_detail", "precision_note", "precision_source")):
        raise ValueError("precision descriptions and sources must be text")
    if entry.get("precision_source"):
        source = urlsplit(entry["precision_source"])
        if not entry["precision_source"].startswith("https://") or not source.hostname:
            raise ValueError("precision_source must link to evidence over HTTPS")


def reviewed_quality(review, result, note, receipts=None):
    """Reconstruct artefact outcomes for a literal alias mismatch or a protocol 4 regrade."""
    if not isinstance(review, dict) or not review:
        raise ValueError("empty quality review")
    lane = result["lanes"]["quality"]
    pin = result.get("upstreams", {}).get("rigmark-quality")
    regrade = (review.get("reason") == "protocol_4_regrade"
               and pin in (PROTOCOL_2_GRADER, PROTOCOL_3_GRADER)
               and review.get("grader") == PROTOCOL_4_GRADER)
    alias = (review.get("reason") == "literal_alias"
             and pin == PROTOCOL_2_GRADER
             and result.get("model") == "glm-5.3-flash"
             and review.get("observed_model") == result["model"]
             and review.get("requested_model") == result["model"])
    if not (alias or regrade) or not note or set(review.get("tasks", {})) != set(lane):
        raise ValueError("incomplete or inapplicable quality review")
    # A regrade must come from the receipts published with the run.
    published = {}
    for path in receipts.glob("*.json") if regrade else ():
        body = path.read_bytes()
        published[sha256(body).hexdigest()] = json.loads(body)
    passed = set()
    for name, row in review["tasks"].items():
        checks = row.get("checks")
        receipt = published.get(row.get("sha256"), {})
        if regrade and (receipt.get("task") != name or receipt.get("model_match") is not True):
            raise ValueError(f"no matching receipt for {name}")
        if ((alias and lane[name].get("passed") is not False) or not isinstance(checks, dict)
                or not checks or any(type(b) is not bool for b in checks.values())
                or type(row.get("turns")) is not int or row["turns"] <= 0
                or not re.fullmatch("[a-f0-9]{64}", row.get("sha256", ""))):
            raise ValueError(f"invalid quality evidence for {name}")
        if all(checks.values()):
            passed.add(name)
    return passed


def validate_nll(lane, path):
    if not lane or not lane.get("supported"):
        return
    if lane.get("corpus_sha256") != CORPUS_SHA or lane.get("skip_tokens") != SKIP:
        raise ValueError("different fidelity corpus or skipped prefix")
    if (lane.get("short") or {}).get("chunks") != len(SHORT_IDS):
        raise ValueError("incomplete short corpus")
    raw = json.loads(path.read_text()) if path.exists() else None
    if path.exists() and (not isinstance(raw, dict) or raw.get("summary") != lane):
        raise ValueError("companion fidelity.json differs from result.json")
    for bucket in ("short", "long_32k"):
        row = lane.get(bucket) or {}
        if bucket == "long_32k" and "mean_nll" not in row:
            continue
        nll, tokens = row.get("mean_nll"), row.get("scored_tokens")
        if (type(nll) not in (int, float) or not math.isfinite(nll) or nll < 0
                or type(tokens) is not int or tokens <= 0
                or type(row.get("non_finite")) is not int or row["non_finite"] < 0):
            raise ValueError(f"invalid {bucket} NLL")
        if raw is None:
            continue
        chunks = [c for c in raw["chunks"] if c["bucket"] == bucket]
        ids = SHORT_IDS if bucket == "short" else [CORPUS["long_32k"]["id"]]
        if ([c["id"] for c in chunks] != ids
                or any(c["scored_tokens"] + c["non_finite"] != c["prompt_tokens"] - SKIP for c in chunks)
                or sum(c["scored_tokens"] for c in chunks) != tokens
                or sum(c["non_finite"] for c in chunks) != row["non_finite"]
                or not math.isclose(sum(c["nll_sum"] for c in chunks) / tokens, nll, abs_tol=0.00000051)):
            raise ValueError(f"{bucket} chunks do not reproduce the summary")


def references(runs):
    """Versioned per-display baselines. A changed entry tag cannot alter any reference."""
    manifest = json.loads((ROOT / "leaderboard/nll_references.json").read_text())
    if manifest["corpus_sha256"] != CORPUS_SHA or manifest["skip_tokens"] != SKIP:
        raise ValueError("NLL reference corpus mismatch")
    by_id = {r["id"]: r for r in runs}
    anchors = {}
    for name, buckets in manifest["models"].items():
        anchor = {}
        for key, spec in buckets.items():
            ids = spec["runs"]
            if not ids or len(set(ids)) != len(ids) or key not in ("short", "long_32k"):
                raise ValueError(f"invalid {name} {key} reference")
            values = []
            for slug in ids:
                r = by_id.get(slug)
                fid = r and r["metrics"]["fidelity"]
                if (not fid or r["model_display"] != name or fid.get(key + "_non_finite")
                        or fid.get(key + "_nll") is None):
                    raise ValueError(f"missing or invalid {name} {key} source {slug}")
                values.append(fid[key + "_nll"])
            if round(median(values), 4) != spec["nll"]:
                raise ValueError(f"{name} {key} reference no longer reproducible")
            anchor[key + "_nll"] = spec["nll"]
            anchor[key + "_runs"] = ids
        anchors[name] = anchor
    return anchors


def expected_gpu_count(tp_tier):
    match = re.match(r"^tp(\d+)", str(tp_tier or "").strip().lower())
    return int(match.group(1)) if match else None


def is_gb10_gpu(gpu):
    if not isinstance(gpu, dict):
        return False
    name = str(gpu.get("name", "")).strip().lower()
    cap = str(gpu.get("compute_cap", "")).strip()
    return ("gb10" in name) or (cap == "12.1")


def _extract_leading_count(text):
    raw = str(text or "").strip()
    if not raw:
        return None
    m = re.match(r"^(\d+)\s*[×x]\b", raw, re.IGNORECASE)
    if m:
        return int(m.group(1))
    m_word = re.match(r"^(one|two|three|four|eight)\b", raw, re.IGNORECASE)
    if m_word:
        return _COUNT_WORDS[m_word.group(1).lower()]
    return None


def _telemetry_gpu_sets(telemetry):
    sets = []
    if "gpus" in telemetry and telemetry["gpus"]:
        sets.append(telemetry["gpus"])
    samples = telemetry.get("samples")
    if isinstance(samples, dict):
        for key in ("start", "end"):
            sample = samples.get(key)
            if isinstance(sample, dict) and sample.get("gpus"):
                sets.append(sample["gpus"])
    return sets


def _telemetry_observed_max_clock(telemetry):
    values = []
    if not isinstance(telemetry, dict):
        return None
    for src in (telemetry, *((telemetry.get("samples") or {}).values() if isinstance(telemetry.get("samples"), dict) else ())):
        if not isinstance(src, dict):
            continue
        obs = src.get("max_observed_sm_clock_mhz")
        if isinstance(obs, (int, float)) and not isinstance(obs, bool) and obs > 0:
            values.append(float(obs))
        for gpu in (src.get("gpus") or ()):
            if isinstance(gpu, dict):
                cur = gpu.get("clocks_current_graphics_mhz")
                if isinstance(cur, (int, float)) and not isinstance(cur, bool) and cur > 0:
                    values.append(float(cur))
    return max(values) if values else None


def _telemetry_proves_clock_capped(telemetry, max_mhz=REFERENCE_CLOCK_CAP_MHZ):
    observed = _telemetry_observed_max_clock(telemetry)
    if observed is not None and observed > max_mhz:
        return False
    gpu_sets = _telemetry_gpu_sets(telemetry)
    if not gpu_sets:
        return False
    for gpus in gpu_sets:
        app_clocks = [g.get("clocks_applications_graphics_mhz") for g in gpus if isinstance(g, dict)]
        max_clocks = [g.get("clocks_max_sm_mhz") for g in gpus if isinstance(g, dict)]
        app_ok = bool(app_clocks) and all(
            isinstance(v, (int, float)) and not isinstance(v, bool) and 0 < v <= max_mhz for v in app_clocks
        )
        max_ok = bool(max_clocks) and all(
            isinstance(v, (int, float)) and not isinstance(v, bool) and 0 < v <= max_mhz for v in max_clocks
        )
        if not (app_ok or max_ok):
            return False
    return True


def validate_hardware_telemetry(entry, result):
    """Validate hardware_telemetry if present and check for local GB10 proof or contradictions."""
    telemetry = (result or {}).get("hardware_telemetry")
    if telemetry is None:
        return {"verified_gb10": False, "observed_max_sm_clock_mhz": None, "proves_clock_capped": False}
    if not isinstance(telemetry, dict):
        raise ValueError("hardware_telemetry must be an object")
    expected = expected_gpu_count((entry or {}).get("tp_tier", "tp1-128gb"))
    if telemetry.get("scope") != "local_endpoint":
        return {"verified_gb10": False, "observed_max_sm_clock_mhz": None, "proves_clock_capped": False}

    gpu_sets = _telemetry_gpu_sets(telemetry)
    for gpu_rows in gpu_sets:
        if not isinstance(gpu_rows, list) or any(not isinstance(g, dict) for g in gpu_rows):
            raise ValueError("hardware_telemetry.gpus must be a list of GPU objects")
        if expected is not None and len(gpu_rows) > expected:
            raise ValueError(
                f"hardware_telemetry GPU count ({len(gpu_rows)}) exceeds tp_tier "
                f"{(entry or {}).get('tp_tier', 'tp1-128gb')} (expected <= {expected})"
            )
        for gpu in gpu_rows:
            if not is_gb10_gpu(gpu):
                raise ValueError(
                    f"hardware_telemetry detected non-GB10 GPU "
                    f"({gpu.get('name') or 'unknown'}, compute_cap={gpu.get('compute_cap') or 'unknown'})"
                )

    top_gpus = telemetry.get("gpus")
    verified_gb10 = (
        telemetry.get("verified") is True
        and isinstance(top_gpus, list)
        and len(top_gpus) > 0
        and (expected is None or 1 <= len(top_gpus) <= expected)
        and all(is_gb10_gpu(g) for g in top_gpus)
    )
    samples = telemetry.get("samples")
    if verified_gb10 and isinstance(samples, dict):
        for key in ("start", "end"):
            sample = samples.get(key)
            if not isinstance(sample, dict) or sample.get("verified") is not True:
                verified_gb10 = False
                break
            s_gpus = sample.get("gpus")
            if not isinstance(s_gpus, list) or not s_gpus or (expected is not None and len(s_gpus) > expected):
                verified_gb10 = False
                break

    observed = _telemetry_observed_max_clock(telemetry)
    proves_cap = verified_gb10 and _telemetry_proves_clock_capped(telemetry)
    return {
        "verified_gb10": verified_gb10,
        "observed_max_sm_clock_mhz": observed,
        "proves_clock_capped": proves_cap,
    }


def declared_hardware_mismatch(entry, appliance):
    """Return True if declared hardware architecture or GPU count conflicts with a Spark/GB10 tier."""
    entry = entry or {}
    appliance = appliance or {}
    expected = expected_gpu_count(entry.get("tp_tier", "tp1-128gb"))
    if expected is not None:
        for field in (entry.get("hardware_group"), appliance.get("hardware")):
            count = _extract_leading_count(field)
            if count is not None and count != expected:
                return True
    combined = " ".join(
        str(x or "") for x in (entry.get("hardware_group"), entry.get("hardware_short"), appliance.get("hardware"))
    ).strip()
    if not combined:
        return False
    if _NON_GB10_HARDWARE_RE.search(combined):
        return True
    if not _GB10_HARDWARE_RE.search(combined):
        return True
    return False


def compute_penalties(run, profile=None):
    """Compute SparkIndex 2.4 integrity deductions for vision, context, hardware, and clock policy."""
    cap = run.get("capabilities") or {}
    features = cap.get("features") or {}
    if profile is None:
        prof_name = cap.get("profile") or run.get("model_family")
        profile = CAPABILITY_PROFILES.get(prof_name) or {}

    requires = set(profile.get("requires") or ())
    native_context = int(profile.get("context") or 0)
    reasons = []

    # 1. Vision completeness penalty (profile-driven)
    p_vision = 0.0
    if "vision" in requires:
        v_state = features.get("vision", "unverified")
        if v_state == "verified":
            p_vision = 0.0
        elif v_state == "disabled":
            p_vision = VISION_DISABLED_PENALTY
            reasons.append("vision_disabled")
        elif v_state == "unsupported":
            p_vision = VISION_DISABLED_PENALTY
            reasons.append("vision_unsupported")
        else:
            p_vision = VISION_UNVERIFIED_PENALTY
            reasons.append("vision_unverified")

    # 2. Full native context establishment penalty (profile-driven)
    p_context = 0.0
    if native_context > 0:
        ctx_limit = run.get("context_limit")
        if ctx_limit is None:
            ctx_limit = (run.get("appliance") or {}).get("context_limit")
        ctx_state = features.get("context", "unverified")
        valid_limit = isinstance(ctx_limit, int) and not isinstance(ctx_limit, bool) and ctx_limit > 0
        if (not valid_limit) or (ctx_limit < native_context) or (ctx_state in {"limited", "disabled", "unsupported"}):
            if valid_limit and ctx_limit < native_context:
                p_context = min(CONTEXT_MAX_PENALTY, 2.0 + 2.0 * math.log2(native_context / max(int(ctx_limit), 1)))
            else:
                p_context = CONTEXT_MAX_PENALTY
            reasons.append("context_limited")
        elif ctx_state != "verified":
            p_context = CONTEXT_UNVERIFIED_PENALTY
            reasons.append("context_unverified")

    # 3. Hardware mismatch & telemetry verification penalty
    hw_mismatch = bool(run.get("hardware_mismatch"))
    if "hardware_mismatch" not in run:
        hw_mismatch = declared_hardware_mismatch(run, run.get("appliance") or {})
    tel_info = validate_hardware_telemetry(run, {"hardware_telemetry": run.get("hardware_telemetry")})
    if hw_mismatch:
        p_hardware = HARDWARE_MISMATCH_PENALTY
        reasons.append("hardware_mismatch")
    elif not tel_info["verified_gb10"]:
        p_hardware = HARDWARE_UNVERIFIED_PENALTY
        reasons.append("hardware_unverified")
    else:
        p_hardware = 0.0

    # 4. GPU clock policy penalty
    capped = run.get("gpu_clock_capped")
    limit_mhz = run.get("gpu_clock_limit_mhz")
    observed_mhz = tel_info["observed_max_sm_clock_mhz"]
    if (
        capped is False
        or (isinstance(limit_mhz, (int, float)) and not isinstance(limit_mhz, bool) and limit_mhz > REFERENCE_CLOCK_CAP_MHZ)
        or (isinstance(observed_mhz, (int, float)) and observed_mhz > REFERENCE_CLOCK_CAP_MHZ)
    ):
        p_clock = CLOCK_UNCAPPED_PENALTY
        reasons.append("clock_uncapped")
    elif capped is None and not tel_info["proves_clock_capped"]:
        p_clock = CLOCK_UNDISCLOSED_PENALTY
        reasons.append("clock_undisclosed")
    else:
        p_clock = 0.0

    total_exact = p_vision + p_context + p_hardware + p_clock
    return {
        "vision": round(p_vision, 1),
        "context": round(p_context, 1),
        "hardware": round(p_hardware, 1),
        "clock": round(p_clock, 1),
        "total": round(total_exact, 1),
        "_total_exact": round(total_exact, 4),
        "reasons": reasons,
    }
