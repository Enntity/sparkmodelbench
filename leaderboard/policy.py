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
SKIP = PLAN["fidelity"]["skip_tokens"]
NLL_TOLERANCE = 0.015
NLL_RED = 0.050
FULL_KV = {"bf16", "fp16", "exact"}
# Tasks, files and tools are the same in all three, so older receipts can be regraded.
PROTOCOL_2_GRADER = "452be9d2a9bb19c1085b8048991f6263df9f1b5f"
PROTOCOL_3_GRADER = "0b54ec63d2a72ba1a1f7e9e921632513ec35ac87"
PROTOCOL_4_GRADER = "818ce2781b8e2dd060f77154655abf9dcea4441f"
REDUCED_KV = {"bf12", "fp8", "int8", "int4", "nvfp4", "other-reduced"}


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


def independent_nll(slug, digest):
    """Check a pinned prompt-only measurement without ranking it as an engine."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]+", slug):
        raise ValueError("invalid NLL source ID")
    path = ROOT / "leaderboard/references" / (slug + ".json")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"NLL source digest mismatch for {slug}")
    receipt = json.loads(raw)
    if (receipt["id"] != slug or not receipt["checkpoint"]
            or not receipt["hardware"] or not receipt["precision"] or not receipt["runtime"]
            or not isinstance(receipt["command"], list) or not receipt["command"]
            or not re.fullmatch(r"[0-9a-f]{40}", receipt["suite"])
            or not re.fullmatch(r"[0-9a-f]{40}", receipt["revision"])
            or not re.fullmatch(r".+@sha256:[0-9a-f]{64}", receipt["image"])
            or not re.fullmatch(r"[0-9a-f]{64}", receipt["launch"])):
        raise ValueError(f"incomplete NLL source identity for {slug}")
    lane = receipt["summary"]
    if (lane.get("supported") is not True or "mean_nll" not in (lane.get("long_32k") or {})
            or len(receipt["chunks"]) != len(SHORT_IDS) + 1):
        raise ValueError(f"incomplete NLL source for {slug}")
    validate_nll(lane, path)
    for chunk in receipt["chunks"]:
        if (chunk["non_finite"] != 0 or type(chunk["scored_tokens"]) is not int
                or chunk["scored_tokens"] <= 0 or type(chunk["prompt_tokens"]) is not int
                or not math.isfinite(chunk["nll_sum"]) or chunk["nll_sum"] < 0):
            raise ValueError(f"invalid NLL source chunk for {slug}")
    return receipt


def validate_independent_starts(name, buckets, independent):
    """Both prompt medians must use the same three cold starts of one configuration."""
    selected = {slug for spec in buckets.values() for slug in spec["runs"] if slug in independent}
    if not selected:
        return
    if (set(buckets) != {"short", "long_32k"} or len(selected) != 3
            or any(set(spec["runs"]) != selected for spec in buckets.values())):
        raise ValueError(f"{name} needs the same three independent starts in both buckets")
    fields = ("checkpoint", "revision", "suite", "runtime", "image", "command",
              "hardware", "precision")
    first = independent[next(iter(selected))]
    for slug in selected:
        source = independent[slug]
        if any(source[k] != first[k] for k in fields):
            raise ValueError(f"inconsistent NLL launch configuration for {name}")
        if any((x["id"], x["prompt_tokens"], x["scored_tokens"]) !=
               (y["id"], y["prompt_tokens"], y["scored_tokens"])
               for x, y in zip(first["chunks"], source["chunks"], strict=True)):
            raise ValueError(f"inconsistent NLL tokenization for {name}")


def references(runs):
    """Versioned per-display baselines. A changed entry tag cannot alter any reference."""
    manifest = json.loads((ROOT / "leaderboard/nll_references.json").read_text())
    if manifest["corpus_sha256"] != CORPUS_SHA or manifest["skip_tokens"] != SKIP:
        raise ValueError("NLL reference corpus mismatch")
    by_id = {r["id"]: r for r in runs}
    independent = {}
    launches = set()
    for slug, pin in manifest.get("independent_runs", {}).items():
        source = independent_nll(slug, pin)
        if slug in by_id or source["launch"] in launches:
            raise ValueError(f"duplicate NLL source for {slug}")
        launches.add(source["launch"])
        independent[slug] = source
    anchors = {}
    for name, buckets in manifest["models"].items():
        validate_independent_starts(name, buckets, independent)
        anchor = {}
        for key, spec in buckets.items():
            ids = spec["runs"]
            if not ids or len(set(ids)) != len(ids) or key not in ("short", "long_32k"):
                raise ValueError(f"invalid {name} {key} reference")
            values = []
            for slug in ids:
                if slug in independent:
                    source = independent[slug]
                    if source["model_display"] != name:
                        raise ValueError(f"wrong model for NLL source {slug}")
                    values.append(round(source["summary"][key]["mean_nll"], 4))
                    continue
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
