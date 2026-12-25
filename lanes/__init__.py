# SPDX-License-Identifier: AGPL-3.0-only
"""Capability-grouped benchmark lanes for SparkModelBench Protocol 5."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAN = json.loads((ROOT / "protocol.json").read_text())

GROUPS = (
    {
        "id": "correctness",
        "label": "Correctness & Fidelity",
        "exposes": "Weight/math fidelity (prompt NLL), batch & prefix invariance at temp=0, and stock sampling",
        "lanes": ("fidelity", "determinism", "sampling", "bos_sink"),
    },
    {
        "id": "agents",
        "label": "Agents & Computer Use",
        "exposes": "End-to-end tool-calling agent tasks and high-res multimodal GUI computer use",
        "lanes": ("quality", "computer_use"),
    },
    {
        "id": "smoothness",
        "label": "Pacing & Smoothness",
        "exposes": "Interactive stream-gap p99, long pauses, jitter, SLO goodput, and prefill-decode interference",
        "lanes": ("pacing", "prefill_stall", "c4"),
    },
    {
        "id": "concurrency",
        "label": "Concurrency & Throughput",
        "exposes": "Single-stream decode, C1–C64 burst saturation, and 32/64 multi-turn long-context sessions",
        "lanes": ("decode", "rewrite", "concurrency", "sessions"),
    },
    {
        "id": "context",
        "label": "Long Context & KV Cache",
        "exposes": "1M prefill scaling, 16K–1M 2-hop recall, and >25M multi-session KV / NVMe offload retention",
        "lanes": ("prefill", "needles", "kv_retention"),
    },
    {
        "id": "compliance",
        "label": "API & Feature Compliance",
        "exposes": "Live OpenAI & agent API surface verification (vision, tools, streaming tools, reasoning, 1M context, schema, cache counters)",
        "lanes": ("compliance",),
    },
)

GROUP_IDS = tuple(g["id"] for g in GROUPS)
GROUPS_BY_ID = {g["id"]: g for g in GROUPS}
LANE_TO_GROUP = {lane: g["id"] for g in GROUPS for lane in g["lanes"]}
ALL_LANES = [lane for g in GROUPS for lane in g["lanes"]]

WORKLOAD_FILES = [
    "run.py",
    "protocol.json",
    "fidelity_corpus.json",
    "leaderboard/capabilities.py",
    "leaderboard/capability_profiles.json",
    "lanes/__init__.py",
    "lanes/controls.py",
    "lanes/stream.py",
    "lanes/energy.py",
    "lanes/power_sensor.py",
    "lanes/correctness/__init__.py",
    "lanes/correctness/fidelity.py",
    "lanes/correctness/determinism.py",
    "lanes/correctness/sampling.py",
    "lanes/correctness/bos_sink.py",
    "lanes/agents/__init__.py",
    "lanes/agents/computer_use.py",
    "lanes/smoothness/__init__.py",
    "lanes/smoothness/pacing.py",
    "lanes/smoothness/prefill_stall.py",
    "lanes/smoothness/field_guide.py",
    "lanes/concurrency/__init__.py",
    "lanes/concurrency/rewrite.py",
    "lanes/concurrency/sessions.py",
    "lanes/context/__init__.py",
    "lanes/context/prefill.py",
    "lanes/context/needles.py",
    "lanes/context/kv_retention.py",
    "lanes/compliance/__init__.py",
    "lanes/compliance/probes.py",
]


def resolve_lanes(lanes=None, groups=None):
    """Resolve CLI --lanes and/or --group selections into an ordered deduplicated lane list.

    If neither is supplied, returns the full Protocol 5 suite in canonical group order.
    If only --lanes is supplied, preserves the caller's order and rejects duplicate entries.
    If --group is supplied (alone or combined with --lanes), expands groups in canonical order
    and appends any additional explicit lanes without duplicates.
    """
    if not lanes and not groups:
        return list(ALL_LANES)
    if lanes and len(lanes) != len(set(lanes)):
        raise ValueError("each lane can be requested once")
    if groups and len(groups) != len(set(groups)):
        raise ValueError("each group can be requested once")
    if not groups:
        return list(lanes)
    ordered = []
    seen = set()
    for gid in groups:
        if gid not in GROUPS_BY_ID:
            raise ValueError(f"unknown group: {gid}")
        for lane in GROUPS_BY_ID[gid]["lanes"]:
            if lane not in seen:
                ordered.append(lane)
                seen.add(lane)
    for lane in (lanes or ()):
        if lane not in seen:
            ordered.append(lane)
            seen.add(lane)
    return ordered
