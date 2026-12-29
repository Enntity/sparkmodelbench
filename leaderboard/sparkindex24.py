# SPDX-License-Identifier: AGPL-3.0-only
"""Optional SparkIndex 2.4 projection of the completed 2.3 board."""
import math

UNIT = 2 / 3  # Half of one 16/12 task check.
FEATURES = ("vision", "tools", "reasoning")


def adjusted(run):
    # assess() restricts features to the reviewed model profile and resolves
    # historical disclosures. An inconclusive probe alone never incurs a cost.
    profile = run["capabilities"]
    costs = {key: UNIT for key in FEATURES
             if profile["features"].get(key) in ("disabled", "unsupported", "limited")}
    native, limit = profile["context"], run["context_limit"]
    if native and type(limit) is int and 0 < limit < native:
        halvings = math.log2(native / max(131072, limit))
        if halvings > 0:
            costs["context"] = UNIT * min(3, halvings)
    raw = run["composite"]["total_exact"]
    score = max(0, raw - min(4, math.fsum(costs.values())))
    return {"total": round(score, 1) if costs else run["composite"]["total"], "total_exact": round(score, 4),
            "deductions": {k: round(v, 6) for k, v in costs.items()}}
