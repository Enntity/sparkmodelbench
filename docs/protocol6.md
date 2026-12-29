# Protocol 6 and the SparkIndex 2.4 preview

[Open the preview](https://enntity.github.io/sparkmodelbench/?score=2.4). SparkIndex 2.3 stays the default. The preview measures delivered capability, including the cost of waiting for a batched response. Optimization is welcome. Every engine, including Enntity's, uses the same formula. No score certifies mathematical equivalence.

Christopher Owen's [repeatability, concurrency and pacing work](https://github.com/Enntity/sparkmodelbench/pull/206) and [matched comparisons](https://github.com/Enntity/sparkmodelbench/pull/209) motivated separate controls for workload, generation and admission. The [17-lane diagnostics](protocol5-preview.md) remain available without score impact. [bertholomus's reproduction and telemetry proposal](https://github.com/Enntity/sparkmodelbench/pull/242) motivated explicit execution disclosures, observed clocks and itemized context and feature costs. We keep eligibility review separate from points.

## Capture a run

Start with the [standard prerequisites](../README.md#run), a clean commit and pinned submodules. Complete the appliance metadata and copy [execution.example.json](../execution.example.json) to execution.json. Describe the exact preset, including dynamic routing ranges, pruning, cache formats, auxiliary files and differences between prefill, traced and ordinary generation. Use "none" only where accurate. These are disclosures for reviewers. The harness cannot inspect hidden kernels.

```sh
python3 run.py --protocol 6 --execution execution.json \
  --base-url "$CANDIDATE_URL" --model "$MODEL" --metadata appliance.json \
  --capabilities "$PROFILE" --build-revision "$REVISION" \
  --lanes decode prefill c4 quality needles fidelity concurrency --out runs/candidate
```

Use a fresh trial. Pass the same fresh `--trial` to matched contenders. Keep the checkpoint, template, scheduler, flags, devices and endpoint fixed. Select the same controls for matched runs. The original Protocol 5 workloads run before generation checks. Supply a dedicated trusted endpoint and only its own OPENAI_API_KEY. Inspect all published text and metadata for sensitive material.

Protocol 6 records execution and scoped observations in result.json, plus generation.json with the exact result digest, tested revision, prompt identifiers, response text, finish reasons, usage, request timestamps, token traces when available and errors. Local nvidia-smi sampling every two seconds is best effort. A loopback URL can be forwarded and multiple nodes may serve a request. The runner's device list, driver and clock readings cannot establish cluster identity. Remote endpoints and missing telemetry cost zero. Preserve all C4 event files. The builder checks Protocol 6 timings against those events and exposes first-event and first-visible timestamps from round start alongside inter-event gaps. An ordinary first token can include reasoning.

## Add decode fidelity to an existing run

You can submit a separate PR for an existing entry. Reproduce the exact build, checkpoint, tokenizer, template, serving flags, hardware and configuration. Use the original model alias and appliance metadata. For an older entry without a pinned revision, provide evidence that lets a maintainer verify the build. If you cannot establish that match, submit a fresh benchmark.

```sh
RUN="leaderboard/runs/$SLUG"
python3 run.py --protocol 6 --generation-only --supplement-result "$RUN/result.json" \
  --execution execution.json --build-revision "$REVISION" --metadata appliance.json \
  --base-url "$CANDIDATE_URL" --model "$MODEL" --out runs/supplement
```

This runs only the serial and four-client generation comparisons against the candidate. It uses the original trial or a challenge derived from the original result. Inspect the output for sensitive material. Add `runs/supplement/generation.json` to the existing entry directory as `generation.json` and rebuild with `python3 leaderboard/build.py`. Keep the original result, protocol, entry, date and checksums intact. Include the rebuilt leaderboard data and reproduction evidence in the PR. If the entry already has a candidate receipt, request a reference review of that receipt first. Never combine tests from different runs.

The maintainer runs the comparison below in a copy of the updated entry directory. After checking the evidence, the maintainer adds the independent reference and review digest, rebuilds and checks the preview standings before merging. This updates only the preview. It cannot replace missing prompt NLL tests. To also collect capability probes, replace `--generation-only` with `--capabilities "$PROFILE"` and follow the [separate review process](../SUBMISSIONS.md).

## Compare ordinary generation

The trial determines eight prompts in four domains at two lengths (plain or 768 synthetic context records, with 64 or 256 output tokens). Each load runs the same prompts twice through ordinary greedy chat, then once with top-five token log probabilities requested. Loads are serial and four simultaneous clients, 48 requests per endpoint. The harness captures request overlap. Server scheduling remains the engine's choice. The reference is separate so contributors need no second cluster.

A maintainer collects an independent baseline in a copy of the submission with its entry.json. Use a trusted original checkpoint implementation, pinned tokenizer, matching chat template and generation settings, with target precision, cache dtype and reference launch recipe documented in the review. Match the reference build across competitors in a model variant. Use separate credentials. The reference command regenerates requests locally from the challenge.

```sh
python3 -m leaderboard.protocol6 runs/candidate --base-url "$REFERENCE_URL" \
  --model "$REFERENCE_MODEL" --revision "$ENGINE_AND_CHECKPOINT_REVISIONS"
python3 -m leaderboard.protocol6 runs/candidate --review
```

Inspect the actual receipts, errors, sampled outputs, reference identity, disclosure and any trace differences. Publish generation_reference.json and the reference launch details. A maintainer independently checks the receipt and records the printed per-entry digest in [generation_reviews.json](../leaderboard/generation_reviews.json). A changed entry, result, revision, disclosure, nonce or reference requires renewed review. A digest binds the review to the evidence. It cannot authenticate the operator or prove a backend ran particular kernels. Do not accept submitter-provided approval. Investigate contradictory hardware or artifacts under [submission review](../SUBMISSIONS.md).

**Scored comparison.** For each prompt, reconstruct the reference's generated bytes from its token trace. Count the initial reference tokens shared by both ordinary reference repeats and that trace. Require at least half the requested output budget and 90% of the trace to be stable. Compare both ordinary candidate responses with that stable prefix. Credit the fraction of complete reference tokens matched before the first divergence, averaged equally over eight prompts. Each load earns up to six points. All eight reference and candidate pairs must qualify and ordinary four-client calls must overlap in each batch. Missing or unstable evidence leaves the load unmeasured and earns zero. Observed zero agreement and absent evidence have different labels.

The candidate trace never substitutes for ordinary generation. Diagnostics include exact repeat rate, ordinary versus traced text agreement, reference-token log probability degradation where observable and total variation on the shared tokens plus one residual bucket. Comparisons stop when the token histories diverge. These partial distributions cannot establish full-vocabulary KL or equivalence. The score is sensitive to early alternative wordings and template changes. It measures greedy continuation fidelity, not semantic correctness. Empty, failed or separately reasoning-bearing outputs and missing byte-level reference traces can prevent scoring. An unsupported candidate trace alone does not prevent ordinary comparison. Use repeat trials and review near ties before interpreting a difference.

## Score out of 100

| Component | Points | Calculation |
|---|---:|---|
| Correctness | 25 | 20 × passed tasks / 12 plus the five 2.3 output gate points |
| Retrieval | 10 | Scale the published 12-point retrieval result, retaining depth coverage |
| Prompt fidelity | 8 | Four per bucket under the existing +0.015 tolerance and 0.120 decline. Missing, invalid or unreferenced buckets earn zero |
| Decode fidelity | 12 | Six per reviewed ordinary generation comparison |
| Feature coverage | 15 | Start at 15. Subtract three each for confirmed restrictions on applicable vision, tools and reasoning. Subtract two per context halving, interpolated continuously down to 128K, maximum six. Missing feature evidence is grandfathered |
| Performance | 30 | 10 staggered C4, 8 prefill/replay, 6 decode, 4 concurrency, 2 task speed. Scale the published 2.3 components except C4 |

C4 uses the same per-model wall reference. Before scaling by ½, award eight points × best wall / median wall (capped at eight), five × the mean of min(1, 2 seconds / wait) for the 12 measured requests, four × min(1, 2 seconds / worst visible gap), and three × the fraction of complete rounds. The two-second budget matches the existing gap allowance. Warmups are excluded. Missing waits get zero. Transport failures have no C4 score. Reasoning-only families retain the established token-completion rule and use 12 wall points in place of wall plus visible continuity.

All historical runs keep their measured prompt, task, retrieval and serving evidence. No inferred decode passes. Open a row to see which loads were measured. The revised preview uses the completed 2.3 references.

**Ranking.** Runs with reviewed, scoreable serial and four-client results rank first. All other runs form a second group, including partial and pending reviews. Either group can include any protocol version. A measured zero counts as evidence and earns zero points. This priority reflects test coverage, regardless of agreement, feature status or weight source. It also applies when choosing the representative for each family and mode. Within each group, use the four-decimal score to choose representatives and share places for equal displayed scores. Leaderboard column sorts operate within each group. The latest feed stays chronological and use-specific picks retain their own metrics.

Missing fidelity is never renormalized. This means a newly verified run can gain up to 12 points over older runs. Keep both versions visible during evidence collection.

## Historical backtest

Run `python3 leaderboard/build.py --require-families` then `python3 leaderboard/backtest24.py --csv /tmp/impact.csv` on this PR's original dataset. The script checks identical 2.3 inputs and outputs against [7795f10](https://github.com/Enntity/sparkmodelbench/commit/7795f1059db6fe66ace5d42981002f9770a76063) apart from the protocol version marker, then compares family selections and displayed places. A different dataset needs a matched base.

All 315 receipts across 138 entries and 22 boards retain their 2.3 scores. We replayed the available C4 event timelines for 111 runs. The remaining entries retain their recorded summaries where available. No historical entry has reviewed generation data. Seventy runs lack at least one prompt comparison. Relative to the earlier preview, 54 places and ten family representatives change. DeepSeek ×2 gains a shared first place and NemoChonk ×1 changes leader. Relative to 2.3, 60 places and 13 representatives change.

Enntity develops SparkChonk. On NemoChonk ×1 the revised preview scores its 0.8.0 run 86.6 and spark.cu v12 Crown 86.3. Both earn identical non-speed scores, including zero measured decode points. Changing the startup budget to one or four seconds retains the order. At eight seconds it reverses (87.5 versus 87.6). This small margin reflects latency weighting and cannot establish a fidelity difference.
