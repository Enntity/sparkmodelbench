# SPDX-License-Identifier: AGPL-3.0-only
"""Short diagnostic profile for checking Protocol 5 across servers. Never ranked."""
import argparse
import json
import os
from pathlib import Path

from lanes import PLAN
from lanes.correctness import run_determinism, run_sampling
from lanes.smoothness import run_pacing, run_prefill_stall


def screen(base, model, context, out, portable=False):
    key = os.getenv("OPENAI_API_KEY", "")
    unit = json.loads((Path(__file__).parent / "upstream/rigmark/prompts.json").read_text())["prefill_unit"]
    out.mkdir(parents=True, exist_ok=False)

    def record(label, run, settings, *, stall=False):
        try:
            summary, raw = run(settings) if stall else run(base, model, key, "low", settings, portable=portable)
            receipt = {"summary": summary, "raw": raw}
        except (OSError, RuntimeError, ValueError, KeyError) as exc:
            receipt = {"error": str(exc)[:300]}
        receipt.update(profile="screen-v1", portable=portable, settings=settings, model=model, context=context)
        (out / f"{label}.json").write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n")
        print(label, receipt.get("summary", receipt.get("error")), flush=True)

    for rate in (0.25, 0.75, 1.5):
        record(f"pace-{rate}", run_pacing, dict(PLAN["pacing"], rate_rps=rate, warmup_s=3, duration_s=24,
                                               long_tokens=4096, output=96, timeout_s=120))
    record("determinism", run_determinism, dict(PLAN["determinism"], max_tokens=128, batch_size=8,
                                                 prefix_tokens=4096, long_batch_tokens=2048, timeout_s=120))
    for streams in (4, 8, 16):
        for control in (True, False):
            def measure(settings):
                return run_prefill_stall(base, model, key, context, "low", settings, unit, portable=portable)
            settings = dict(PLAN["prefill_stall"], control=control, decode_streams=streams,
                            prefill_depth=16384, decode_max_tokens=256, warmup_s=0.25,
                            probe_offsets_s=[0.1, 0.3, 0.6], repeats=1, start_timeout_s=5, timeout_s=120)
            record(f"{'control' if control else 'stall'}-{streams}", measure, settings, stall=True)
    record("sampling", run_sampling, dict(PLAN["sampling"], decode_runs=1, decode_cap=128,
                                          rounds=1, concurrency_levels=[1, 4], concurrency_output=64))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--context", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--portable", action="store_true")
    args = parser.parse_args()
    screen(args.base_url.rstrip("/"), args.model, args.context, args.out, args.portable)
