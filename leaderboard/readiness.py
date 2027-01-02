# SPDX-License-Identifier: AGPL-3.0-only
"""Advisory postflight for a fresh run. Never read by the leaderboard scorer."""
import json
from pathlib import Path

from . import capabilities, protocol6, responses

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
    if lanes.get("c4") and "c4" not in result["errors"]:
        try:
            protocol6.timeline(folder, result)
        except (ValueError, KeyError, IndexError, TypeError, OSError):
            missing.append("check C4 event receipts")
    for feature in profile["requires"]:
        if not receipt["checks"].get(feature):
            missing.append(f"{feature} skipped or unavailable")
        elif not capabilities.replay(feature, receipt, result["model"], context):
            missing.append(f"{feature} needs review or supplemental evidence")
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
    for key in ("short", "long_32k"):
        fid = lanes.get("fidelity", {})
        row = fid.get(key) or {}
        if key not in anchors:
            references.append(f"{key} prompt reference unavailable for {display}")
        if not fid.get("supported") or row.get("mean_nll") is None or row.get("non_finite"):
            missing.append(f"{key} prompt logprobs missing or non-finite")
        elif key in anchors:
            delta = round(round(row["mean_nll"], 4) - anchors[key]["nll"], 4)
            if delta > .015:
                below.append(f"{key} prompt delta {delta:+.4f} exceeds +0.015")

    source = folder / "generation.json"
    if name in responses.BANKS:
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
        references.append("no shared decode key yet (not a Qualified blocker)")
        checks = protocol6.readiness(json.loads(source.read_text())["generation"])
        summary["decode"] = checks
        for load, row in checks.items():
            if row["paired"] != row["expected"] or not row["overlap"]:
                missing.append(f"{load} client decode incomplete or missing overlap")
    return summary


def show(summary):
    print("Qualified / SparkIndex 2.4 evidence check · provisional, maintainer review required")
    for key, label in (("evidence_gaps", "Check before shutdown"), ("below_threshold", "Measured limitation"),
                       ("reference_gaps", "Reference pending")):
        for issue in summary[key]:
            print(f"  {label} · {issue}")
    print("Keep every attempt. Disclose limits. Missing references alone need no rerun.")
