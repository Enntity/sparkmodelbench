# SPDX-License-Identifier: AGPL-3.0-only
"""Advisory postflight for a fresh run. Never read by the leaderboard scorer."""
import json
from pathlib import Path

from . import capabilities, policy, protocol6, responses

LANES = ("decode", "prefill", "c4", "quality", "needles", "fidelity", "concurrency")
DISPLAY = {"MiniCPM-o-5.5": "MiniCPM-o 5.5", "Nemotron 3.5 Bolt 74B-A9B": "Nemotron 3.5 Bolt 74B-A9B (24GB)"}


def report(folder, display=None):
    raw = (folder / "result.json").read_bytes()
    result = json.loads(raw)
    lanes = result["lanes"]
    receipt = json.loads((folder / "capabilities.json").read_text())
    name = receipt["profile"]
    profile = capabilities.PROFILES[name]
    context = profile["context"]
    missing, below, references = [], [], []
    summary = dict(result_sha256=capabilities.digest(raw), profile=name, build_revision=receipt["build_revision"],
                   review_required=True, evidence_gaps=missing, below_threshold=below, reference_gaps=references)
    for lane in LANES:
        if lane in result["errors"] or not lanes.get(lane):
            missing.append(f"{lane} lane failed or omitted")
    if lanes.get("prefill") and not any("cold" in r for r in lanes["prefill"].values()):
        missing.append("no exact prefill measurements")
    if lanes.get("c4") and not (folder / "c4-0.json").is_file():
        missing.append("missing C4 warmup")
    if lanes.get("c4") and "c4" not in result["errors"]:
        try:
            protocol6.timeline(folder, result)
        except (ValueError, KeyError, IndexError, TypeError, OSError):
            missing.append("check C4 event receipts")
    summary["features"] = {}
    summary["review_notes"] = []
    for feature in profile["requires"]:
        if not receipt["checks"].get(feature):
            summary["features"][feature] = "skipped"
            missing.append(f"{feature} skipped or unavailable")
        elif not capabilities.replay(feature, receipt, result["model"], context):
            summary["features"][feature] = "check evidence"
            missing.append(f"{feature} needs review or supplemental evidence")
        else:
            summary["features"][feature] = "probe passed"
            if receipt["version"] == 2 and feature in capabilities.EXTENDED:
                _, notes = capabilities.feature_probes.inspect(feature, receipt, result["model"], capabilities.image_url)
                summary["review_notes"].extend(f"{feature} {note}" for note in notes)
    if not context:
        references.append("native context unknown")
    elif (result["appliance"].get("context_limit") or 0) < context:
        below.append(f"context below {context} tokens")

    def threshold(label, good, total):
        if not total or good < total * .9:
            below.append(f"{label} {good}/{total} (requires 90%)")

    if lanes.get("quality"):
        tasks = result["protocol"]["quality_tasks"]
        threshold("tasks", sum(bool(lanes["quality"].get(t, {}).get("passed")) for t in tasks), len(tasks))
    if lanes.get("needles"):
        n = lanes["needles"]
        depths = {str(row["depth"]) for row in result["protocol"]["needles"]["depths"]}
        if any("skip" in n["depths"].get(d, {"skip": True}) for d in depths):
            missing.append("retrieval needs every depth")
        threshold("retrieval", n["passed"], n["total"])
    if lanes.get("decode"):
        gates = [lanes["decode"].get(k, {}).get("gate", {}) for k in ("code", "prose", "structured")]
        if any(not g.get("total") for g in gates):
            missing.append("completion needs all three workloads")
        threshold("completion", sum(g.get("passed", 0) for g in gates), sum(g.get("total", 0) for g in gates))

    display = display or DISPLAY.get(name, name)
    summary["prompt_reference_display"] = display
    manifest = json.loads(Path(__file__).with_name("nll_references.json").read_text())
    anchors = manifest["models"].get(display, {})
    summary["prompt_deltas"] = {}
    for key in ("short", "long_32k"):
        fid = lanes.get("fidelity", {})
        row = fid.get(key) or {}
        if key not in anchors:
            references.append(f"{key} prompt reference unavailable for {display}")
        if not fid.get("supported") or row.get("mean_nll") is None or row.get("non_finite"):
            missing.append(f"{key} prompt logprobs missing or non-finite")
        elif key in anchors:
            delta = round(round(row["mean_nll"], 4) - anchors[key]["nll"], 4)
            summary["prompt_deltas"][key] = delta
            if delta > policy.NLL_TOLERANCE:
                below.append(f"{key} prompt delta {delta:+.4f} exceeds +0.015")

    source = folder / "generation.json"
    generation = json.loads(source.read_text())
    if generation.get("probe") == responses.PROBE:
        entry = dict(id="", model_family=name, build_revision=receipt["build_revision"])
        data = protocol6.answers_evidence(source, raw, entry, result)
        summary["decode"] = data["profiles"]
        for load, row in data["profiles"].items():
            score = row["agreement"]
            if score is None:
                missing.append(f"{load} client decode needs 8/8 pairs and overlap at four clients")
            elif score < .9:
                below.append(f"{load} client decode agreement {score:.2%} below 90%")
    else:
        if name in responses.BANKS:
            missing.append("existing decode capture uses a different probe, check for an answers-v3 supplement")
        else:
            references.append("no shared decode key yet (other Qualified checks apply)")
        checks = protocol6.readiness(generation["generation"])
        summary["decode"] = checks
        for load, row in checks.items():
            if row["paired"] != row["expected"] or not row["overlap"]:
                missing.append(f"{load} client decode incomplete or missing overlap")
    return summary


def show(summary):
    print("Qualified / SparkIndex 2.4 evidence check · provisional, maintainer review required")
    print("  Prompt baseline ·", summary["prompt_reference_display"], summary["prompt_deltas"])
    for load, row in summary["decode"].items():
        if row.get("agreement") is not None:
            print(f"  {load} client decode agreement · {row['agreement']:.2%}")
    for key, label in (("evidence_gaps", "Check before shutdown"), ("below_threshold", "Measured limitation"),
                       ("reference_gaps", "Reference pending"), ("review_notes", "Inspect exchanges")):
        for issue in summary[key]:
            print(f"  {label} · {issue}")
    print("Keep every attempt. Disclose limits. Missing references alone need no rerun.")
