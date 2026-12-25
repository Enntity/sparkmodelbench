# SPDX-License-Identifier: AGPL-3.0-only
"""Extract public summaries only. Keep raw prompts and endpoint responses off the site."""
import argparse
import json
from pathlib import Path
import re

LANES = ("determinism", "sampling", "pacing", "prefill_stall")
SCREEN = {"pace": "pacing", "control": "prefill_stall", "stall": "prefill_stall",
          "determinism": "determinism", "sampling": "sampling"}


def additional(lane, rows):
    """Select numeric evidence only. Never copy error strings, task outputs or prompts."""
    values = {}

    def keep(label, value):
        if isinstance(value, (int, float)):
            values[label] = value

    if lane == "quality":
        keep("Tasks passed", sum(bool(r.get("passed")) for r in rows.values()))
        keep("Tasks", len(rows))
    elif lane == "fidelity":
        keep("Supported", rows.get("supported"))
        for bucket in ("short", "long_32k", "overall"):
            row = rows.get(bucket) or {}
            keep(bucket + " NLL", row.get("mean_nll"))
            keep(bucket + " tokens", row.get("scored_tokens"))
    elif lane in ("computer_use", "needles", "compliance"):
        keep("Passed", rows.get("passed"))
        keep("Total", rows.get("total"))
        if lane == "compliance":
            for check, passed in rows.get("checks", {}).items():
                keep(check, passed)
    elif lane == "bos_sink":
        keep("Broken", rows.get("broken"))
        keep("Replies", rows.get("replies"))
    elif lane == "rewrite":
        keep("Exact", rows.get("exact"))
        keep("Rounds", rows.get("rounds"))
        keep("Speedup", rows.get("speedup"))
    elif lane == "kv_retention":
        for key in ("working_set_tokens", "cache_hit_rate", "replay_speedup_median", "exact_replay_rate"):
            keep(key.replace("_", " "), rows.get(key))
    elif lane in ("decode", "concurrency", "sessions", "prefill", "c4"):
        for label, row in rows.items():
            if lane == "prefill":
                for key in ("cold", "warm_replay"):
                    keep(f"{label} {key} TTFT (s)", (row.get(key) or {}).get("ttft_s"))
            elif lane == "c4":
                keep(label + " complete", row.get("complete"))
                if row.get("complete"):
                    keep(label + " wall (s)", row.get("wall_s"))
            else:
                key = "tokens_s" if lane == "decode" else "aggregate_tokens_s"
                keep(label + " tok/s", row.get(key))
                keep(label + " completion rate", row.get("completion_rate"))
    return {"values": values} if values else {"skip": True}


def summaries(folder):
    full = folder / "result.json"
    if full.exists():
        run = json.loads(full.read_text())
        if run["protocol"]["version"] != 5 or not run.get("experimental") or run.get("dirty_allowed"):
            raise ValueError("Expected a clean Protocol 5 preview")
        for key in run["requested"]:
            plan = run["protocol"]
            settings = plan.get(key) or {k: v for k, v in plan.items()
                                        if k.startswith(("task_" if key == "quality" else key + "_",))}
            row = run["lanes"].get(key)
            if key in run.get("errors", {}):
                row = None
            elif row and key not in LANES:
                row = additional(key, row)
            yield measurement(key, key, settings, row, run["portable"], run["model"],
                              run["appliance"].get("context_limit"))
    else:
        for path in sorted(folder.glob("*.json")):
            item = json.loads(path.read_text())
            if item.get("profile") != "screen-v1":
                raise ValueError(f"Unknown screen receipt {path}")
            yield measurement(path.stem, SCREEN[path.stem.split("-")[0]], item["settings"],
                              item.get("summary"), item["portable"], item["model"], item["context"])


def measurement(name, lane, settings, summary, portable, model, context):
    item = dict(name=name, lane=lane, settings=settings, portable=portable, model=model, context=context)
    if not summary:
        return dict(item, error="Measurement failed")
    clean = dict(summary)
    if clean.get("why_not"):
        clean["why_not"] = "One or more invalid trials"
    if "skip" in clean:
        clean["skip"] = "Skipped"
    return dict(item, summary=clean)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    for field in ("id", "build", "note", "revision"):
        p.add_argument("--" + field, required=True)
    p.add_argument("--run", help="optional matching Protocol 4 run ID, after checking build and setup")
    args = p.parse_args()
    if not re.fullmatch("[a-z0-9-]+", args.id):
        p.error("invalid ID")
    rows = list(summaries(args.input))
    if not rows:
        p.error("no serving measurements found")
    report = dict(id=args.id, build=args.build, note=args.note, revision=args.revision, run=args.run,
                  profile="full" if (args.input / "result.json").exists() else "screen-v1", measurements=rows)
    target = Path(__file__).parent / "site/data/preview" / (args.id + ".json")
    target.parent.mkdir(exist_ok=True)
    with target.open("x") as output:
        output.write(json.dumps(report, indent=2, allow_nan=False) + "\n")
