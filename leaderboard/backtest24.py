# SPDX-License-Identifier: AGPL-3.0-only
"""Compare the published preview with the revised preview on matching data."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

if __package__:
    from .build import latest_package_peers
    from .sparkindex24 import adjusted
else:
    from build import latest_package_peers
    from sparkindex24 import adjusted

ROOT = Path(__file__).resolve().parents[1]
DATA = "site/data/leaderboard.json"


def standings(runs, scores):
    groups = {}
    for run in runs:
        key = tuple(run[k] for k in ("model_family", "tp_tier", "engine_family", "ranking_mode"))
        groups.setdefault(key, []).append(run)
    best = {}
    for key, peers in groups.items():
        for run in latest_package_peers(peers):
            score = scores[run["id"]]
            item = (score["total_exact"], run["date"], run["id"], score["total"])
            if key not in best or item > best[key]:
                best[key] = item
    if {v[2] for v in best.values()} != {k for k, v in scores.items() if v["is_current_best"]}:
        raise ValueError("stored representative differs from reranked results")
    return {k: (v[2], v[3], 1 + sum(j[:2] == k[:2] and w[3] > v[3] for j, w in best.items()))
            for k, v in best.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="7795f1059db6fe66ace5d42981002f9770a76063")
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    base = json.loads(subprocess.check_output(["git", "show", f"{args.base}:{DATA}"], cwd=ROOT))
    data = json.loads((ROOT / DATA).read_text())
    prior = base.pop("sparkindex_24")
    scores = data.pop("sparkindex_24")
    data["protocol_version"] = base["protocol_version"]
    if data != base:
        raise ValueError("2.3 or the input dataset changed. Compare the same receipts.")
    runs = data["runs"]
    default = standings(runs, {r["id"]: dict(r["composite"], is_current_best=r["is_current_best"]) for r in runs})
    old = standings(runs, prior)
    new = standings(runs, scores)
    print(len(runs), "runs,", len(new), "entries,", len({k[:2] for k in new}), "boards")
    print("Decode loads measured:", sum(v["measured_decode"] for v in scores.values()))
    print("Missing prompt buckets:", sum(2-len(v["measured_prompt"]) for v in scores.values()))
    for label, baseline in [("2.3", default), ("earlier preview", old)]:
        print(label, "representatives changed", sum(new[k][0] != baseline[k][0] for k in new),
              "places changed", sum(new[k][2] != baseline[k][2] for k in new))
        for board in sorted({k[:2] for k in new}):
            def leaders(table):
                return sorted(k[2:] for k, value in table.items() if k[:2] == board and value[2] == 1)
            if leaders(new) != leaders(baseline):
                print(board, leaders(baseline), "->", leaders(new))
    if args.csv:
        with args.csv.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["model", "tier", "family", "mode"] +
                            [v+"_"+field for v in ("default", "old", "new") for field in ("id", "score", "place")])
            for k in sorted(new, key=lambda k: (k[:2], new[k][2], k)):
                writer.writerow([*k, *default[k], *old[k], *new[k]])
    for seconds in (1, 2, 4, 8):
        variants = {}
        for r in runs:
            score = adjusted(r, data["family_anchors"][r["model_family"]], {}, startup=seconds)
            variants[r["id"]] = score
        if any(v["measured_decode"] for v in scores.values()):
            raise ValueError("the historical sensitivity sweep assumes no decode evidence")
        top = {}
        for r in runs:
            board = (r["model_family"], r["tp_tier"])
            top[board] = max(top.get(board, 0), variants[r["id"]]["total"])
        print(seconds, "s startup, NemoChonk TP1 leaders:",
              [(r["id"], variants[r["id"]]["total"]) for r in runs
               if r["model_family"].startswith("NemoChonk") and r["tp_tier"].startswith("tp1-")
               and variants[r["id"]]["total"] == top[r["model_family"], r["tp_tier"]]])


if __name__ == "__main__":
    main()
