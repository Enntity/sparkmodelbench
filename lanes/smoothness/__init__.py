# SPDX-License-Identifier: AGPL-3.0-only
"""Pacing & Smoothness lanes: Poisson stream gaps/goodput, 131K prefill stall, and staggered C4."""
from lanes.smoothness.field_guide import capture
from lanes.smoothness.pacing import jains_fairness, run_pacing, summarise_gaps
from lanes.smoothness.prefill_stall import run_prefill_stall

__all__ = ["capture", "jains_fairness", "run_pacing", "run_prefill_stall", "summarise_gaps"]
