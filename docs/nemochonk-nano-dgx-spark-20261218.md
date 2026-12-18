# NemoChonk Nano on one DGX Spark

December 18, 2026 · 95B-A7B Preview · TP1 · 128 GB GB10 · SparkModelBench 2.1

## Six recipes at 2,200 MHz

The Enntity house protocol leaves the GPU clock range at 300–2,200 MHz throughout a run. We verified the ceiling with three-second GPU telemetry. All six runs used the same [Mistral checkpoint](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/734979ee6f2e51b194a223139ce58b00f7a6dde2), low reasoning effort, a shared trial and all seven requested lanes. Each recipe ran on one Spark with a fresh server. SparkChonk and ChonkEngine shared one unit in turn. The other four ran in sequence on a second unit. These six recipes were shortlisted from published single-Spark results. Their original performance claims used different workloads.

The **Matched** column runs the [SparkIndex formula](../leaderboard/build.py) with serving references computed from just the six house runs. The **Board** column uses the current package leaders across Nano hardware at publication, including uncapped and laptop runs. Both use the same quality and fidelity rules. No clock multiplier is applied. Raw code, prose and structured speeds are medians in tokens/s. C8 measures total tokens/s across eight simultaneous code requests.

| Recipe and card | Matched | Board | Code | Prose | Structured | C8 | Quality | Retrieval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [SparkChonk 0.2.0-rc.1](../leaderboard/runs/nemochonk-nano-95b-a7b-sparkchonk-020-rc1-dgx-spark-tp1-2200/CARD.md) | 82.7 | 80.4 | 67.6 | 62.9 | 78.9 | 120.7 | 11/12 | 24/24 |
| [ChonkEngine v7](../leaderboard/runs/nemochonk-nano-95b-a7b-chonkengine-v7-d856f63-dgx-spark-tp1-2200/CARD.md) | 78.5 | 76.3 | 81.6 | 81.3 | 110.1 | 179.6 | 11/12 | 24/24 |
| [ar33s08 Humming](../leaderboard/runs/nemochonk-nano-95b-a7b-ar33s08-humming-897793c-dgx-spark-tp1-2200/CARD.md) | 67.1 | 66.1 | 64.6 | 57.8 | 80.3 | 178.2 | 11/12 | 24/24 |
| [tonyd2wild E32](../leaderboard/runs/nemochonk-nano-95b-a7b-tonyd2wild-e32-340d87d-dgx-spark-tp1-2200/CARD.md) | 63.8 | 62.8 | 63.4 | 51.3 | 86.4 | 165.1 | 9/12 | 24/24 |
| [Sparkles M5](../leaderboard/runs/nemochonk-nano-95b-a7b-sparkles-fd0f4c3-dgx-spark-tp1-2200/CARD.md) | 53.3 | 50.8 | 62.7 | 59.0 | 91.4 | 151.7 | Incomplete | 24/24 |
| [Basalt MTP3¹](../leaderboard/runs/nemochonk-nano-95b-a7b-basalt-0ec719e-dgx-spark-tp1-2200/CARD.md) | 49.0 | 47.7 | 56.7 | 52.8 | 70.4 | 98.6 | 1/12 | 22/24 |

| Original receipt | Decode checks | Full C4 rounds | 32K cold prefill, tok/s | Short NLL | 32K NLL |
| --- | ---: | ---: | ---: | ---: | ---: |
| [SparkChonk 0.2.0-rc.1](../leaderboard/runs/nemochonk-nano-95b-a7b-sparkchonk-020-rc1-dgx-spark-tp1-2200/result.json) | 15/15 | 3/3 | 4,765 | 1.5073 | 0.6851 |
| [ChonkEngine v7](../leaderboard/runs/nemochonk-nano-95b-a7b-chonkengine-v7-d856f63-dgx-spark-tp1-2200/result.json) | 15/15 | 3/3 | — | — | — |
| [ar33s08 Humming](../leaderboard/runs/nemochonk-nano-95b-a7b-ar33s08-humming-897793c-dgx-spark-tp1-2200/result.json) | 15/15 | — | 2,498∗ | 1.4592 | 0.6517 |
| [tonyd2wild E32](../leaderboard/runs/nemochonk-nano-95b-a7b-tonyd2wild-e32-340d87d-dgx-spark-tp1-2200/result.json) | 15/15 | — | 3,155∗ | 1.4665 | 0.6526 |
| [Sparkles M5](../leaderboard/runs/nemochonk-nano-95b-a7b-sparkles-fd0f4c3-dgx-spark-tp1-2200/result.json) | 15/15 | 0/3 | — | — | — |
| [Basalt MTP3¹](../leaderboard/runs/nemochonk-nano-95b-a7b-basalt-0ec719e-dgx-spark-tp1-2200/result.json) | 15/15 | 3/3 | — | — | — |

A dash means the metric was unavailable. An asterisk marks prefill with unverified cache state. The server omitted token reuse counts. C4 counts rounds in which all four staggered streams completed. Prompt NLL measures prompt probabilities on a fixed corpus. See each card for context depths and proof of cache reuse.

## Earlier uncapped runs

Each row links to the earlier run at stock boost. The changes compare the house measurement with that uncapped run. Decode uses the geometric mean of the three generation speeds. The final column subtracts the uncapped public score from the capped public score using the same board references.

| Uncapped card | Code | Prose | Structured | C8 | Quality | Retrieval | Decode change | C8 change | Board change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [SparkChonk 0.2.0-rc.1](../leaderboard/runs/nemochonk-nano-95b-a7b-sparkchonk-020-rc1-dgx-spark-tp1/CARD.md) | 70.4 | 64.3 | 81.3 | 127.7 | 10/12 | 24/24 | -3.1% | -5.5% | +0.7 |
| [ChonkEngine v7](../leaderboard/runs/nemochonk-nano-95b-a7b-chonkengine-v7-d856f63-dgx-spark-tp1/CARD.md) | 82.4 | 83.8 | 113.9 | 187.0 | 11/12 | 24/24 | -2.4% | -4.0% | -1.0 |
| [Sparkles M5](../leaderboard/runs/nemochonk-nano-95b-a7b-sparkles-fd0f4c3-dgx-spark-tp1/CARD.md) | 63.0 | 58.9 | 93.2 | 179.4 | Incomplete | 24/24 | -0.8% | -15.5% | -3.0 |
| [Basalt MTP3¹](../leaderboard/runs/nemochonk-nano-95b-a7b-basalt-0ec719e-dgx-spark-tp1/CARD.md) | 58.1 | 52.5 | 72.0 | 97.4 | 1/12 | 22/24 | -1.3% | +1.2% | -0.4 |

These are observed run differences. SparkChonk and ChonkEngine changed physical Sparks and driver builds between runs. SparkChonk used the same binary. ChonkEngine was rebuilt from the same source revision. Sparkles and Basalt used the same unit for both. Generation lengths, tool success and scheduling also varied. A single pair per recipe cannot identify a general correction for the clock cap. The E32 host went offline during the first attempt. Humming was stopped during decode when the clock policy changed. Neither interrupted attempt yielded a complete receipt.

## Coverage and reproducibility

¹ Basalt used the publisher-matching pack and the original CUDA engine. The Python frontend dropped the final newline in merges.txt before splitting and used its existing token-ID path after a native tokenizer crash. The original frontend could not complete warmup.

Both Basalt runs returned HTTP 400 on 11 of 12 quality tasks. Only the security-boundary task completed. The scores reflect the serving API as well as the model.

Humming and E32 returned HTTP 400 for every standard staggered C4 request. In isolation, each server accepted a request with ignore_eos and rejected the same request with chat_template_kwargs set. The Mistral tokenizer does not support that field. The scoreboard excludes these failed timings from both points and speed references. The original errors stay in each primary receipt. The two supplementary portable tests below do not contribute points.

The portable Sparkles and Basalt runs lack exact prefill and prompt log probabilities. ChonkEngine returned HTTP 404 for exact prefill and did not supply prompt log probabilities. The public formula accounts for missing measurements.

The uncapped Sparkles quality grader stopped twice while parsing a payment-recovery tool call. The [diagnostic table](../leaderboard/runs/nemochonk-nano-95b-a7b-sparkles-fd0f4c3-dgx-spark-tp1/DIAGNOSTICS.md) includes the initial run and separate follow-up tasks.

[ar33s08 Humming portable C4](../leaderboard/runs/nemochonk-nano-95b-a7b-ar33s08-humming-897793c-dgx-spark-tp1-2200/portable-CARD.md) saw 0/12 measured streams with a first visible token. The portable client omits both ignore_eos and chat_template_kwargs.

[tonyd2wild E32 portable C4](../leaderboard/runs/nemochonk-nano-95b-a7b-tonyd2wild-e32-340d87d-dgx-spark-tp1-2200/portable-CARD.md) saw 0/12 measured streams with a first visible token. The portable client omits both ignore_eos and chat_template_kwargs.

The house run stopped on the same task with the same JSON parsing error. [House diagnostics](../leaderboard/runs/nemochonk-nano-95b-a7b-sparkles-fd0f4c3-dgx-spark-tp1-2200/DIAGNOSTICS.md) list the six recorded outcomes and the five separate follow-up tests. Neither set of follow-up tests contributes to the board scores.

To reproduce the matched column, build the leaderboard data, then run the following from the repository root. The six IDs are fixed by this comparison.

```python
import json
from pathlib import Path
from leaderboard.build import compute_family_anchors, compute_composite

data = json.loads(Path("site/data/leaderboard.json").read_text())
ids = [
    "nemochonk-nano-95b-a7b-ar33s08-humming-897793c-dgx-spark-tp1-2200",
    "nemochonk-nano-95b-a7b-basalt-0ec719e-dgx-spark-tp1-2200",
    "nemochonk-nano-95b-a7b-chonkengine-v7-d856f63-dgx-spark-tp1-2200",
    "nemochonk-nano-95b-a7b-sparkchonk-020-rc1-dgx-spark-tp1-2200",
    "nemochonk-nano-95b-a7b-sparkles-fd0f4c3-dgx-spark-tp1-2200",
    "nemochonk-nano-95b-a7b-tonyd2wild-e32-340d87d-dgx-spark-tp1-2200"
]
runs = [r for r in data["runs"] if r["id"] in ids]
assert len(runs) == 6
anchors = compute_family_anchors(runs)
for run in runs:
    ref = data["fidelity_anchors"].get(run["model_display"], {})
    score = compute_composite(run["metrics"], ref, anchors)
    print(run["engine_display"], score["total"])
```
