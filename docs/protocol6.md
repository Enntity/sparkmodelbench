# Protocol 6 and the SparkIndex 2.4 preview

[Open the preview](https://enntity.github.io/sparkmodelbench/?score=2.4). All new measurements require Protocol 6. See the [cutoff for existing submissions](../SUBMISSIONS.md#protocol-6-cutoff). SparkIndex 2.3 stays the default score. The preview measures delivered capability, including the cost of waiting for a batched response. Optimization is welcome. Every engine, including Enntity's, uses the same formula. No score certifies mathematical equivalence.

Christopher Owen's [repeatability, concurrency and pacing work](https://github.com/Enntity/sparkmodelbench/pull/206) and [matched comparisons](https://github.com/Enntity/sparkmodelbench/pull/209) motivated separate controls for workload, generation and admission. The [17-lane diagnostics](protocol5-preview.md) remain available without score impact. [bertholomus's reproduction and telemetry proposal](https://github.com/Enntity/sparkmodelbench/pull/242) motivated explicit execution disclosures, observed clocks and itemized context and feature costs. We keep eligibility review separate from points.

## Capture a run

Start with the [standard prerequisites](../README.md#run), a clean commit and pinned submodules. Complete the appliance metadata and copy [execution.example.json](../execution.example.json) to execution.json. Describe the exact preset, including dynamic routing ranges, pruning, cache formats, auxiliary files and differences between prefill, traced and ordinary generation. Use "none" only where accurate. These are disclosures for reviewers. The harness cannot inspect hidden kernels.

```sh
python3 run.py --protocol 6 --execution execution.json \
  --base-url "$CANDIDATE_URL" --model "$MODEL" --metadata appliance.json \
  --capabilities "$PROFILE" --build-revision "$REVISION" \
  --out runs/candidate
```

Use a fresh trial. Pass the same fresh `--trial` to matched contenders. Keep the checkpoint, template, scheduler, flags, devices and endpoint fixed. Select the same controls for matched runs. The original Protocol 5 workloads run before generation checks. Supply a dedicated trusted endpoint and only its own OPENAI_API_KEY. Inspect all published text and metadata for sensitive material.

Protocol 6 records execution and scoped observations in result.json, plus generation.json with the exact result digest, tested revision, prompt identifiers, response text, finish reasons, usage, request timestamps, token traces when available and errors. Local nvidia-smi sampling every two seconds is best effort. A loopback URL can be forwarded and multiple nodes may serve a request. The runner's device list, driver and clock readings cannot establish cluster identity. Remote endpoints and missing telemetry cost zero. Preserve all C4 event files. The builder checks Protocol 6 timings against those events and exposes first-event and first-visible timestamps from round start alongside inter-event gaps. An ordinary first token can include reasoning.

## Before shutdown

Without `--lanes`, Protocol 6 runs decode, prefill, staggered C4, quality, retrieval, prompt fidelity and concurrency. An explicit list still selects lanes for diagnostics. The runner then collects generation and capability evidence on the same server. These extra requests are outside the speed measurements. The native context request can take several minutes.

Check the terminal summary and keep `readiness.json` with the checksummed bundle. It distinguishes missing or inconclusive captures, measured shortfalls and missing references. For a named variant, pass `--model-display` with the exact name you will put in `entry.json` so prompt diagnostics use the right baseline. The board always chooses its own reference from the submitted display name. Inspect any warnings while the server is up. Keep every attempt and document restrictions. Never replace a failed capture with a better one. A missing reference is work for the maintainers.

The [profile-specific checks](../leaderboard/feature_probes.py) in version 2 of `capabilities.json` include the following evidence where applicable.

- Reasoning controls use the same arithmetic question across modes, including thinking off, max or xhigh, numeric controls and native toggles. Thinking off also gets a separate fresh code to repeat. An incorrect calculation stays visible even when the switch worked and the code was repeated correctly. Qwen history checks vary `preserve_thinking` on the same synthetic prior turn. Compare the prompt token counts. A model may answer a simple question directly even with reasoning enabled. A reviewer must assess actual behavior, including ignored settings and inconclusive outputs.
- Video uses the same three colors in opposite orders. The runner tries frame lists and animated GIFs. Both directions must work on one transport for a positive local check. Audio uses two inline WAV clips with reversed pitch order. All fixtures are embedded. Neither a successful HTTP request nor an image probe alone establishes modality support.
- Text, multi-turn chat, tool calls and their results, native context, vision and applicable structured output remain in the same receipt. If an endpoint requires a different interface, preserve the failed exchanges and provide the [same-build supplement](../SUBMISSIONS.md#collect-evidence-for-full-features). Do not restart with different settings.

The report is advisory. Only the underlying evidence, trusted reference files and maintainer reviews can affect the board. Include the exact public recipe, template, tokenizer and launch settings. The runner cannot certify provenance, hidden serving behavior or hardware identity. A feature limitation can still be submitted to All engines. Neither this report nor a low score requests a rerun.

## Shared answer references

For [models with published answers](../leaderboard/references), the runner automatically uses `answers-v3` and saves `generation.json`. For an existing result, serve its original build, checkpoint, template, alias, hardware and settings, then run this once from a clean checkout.

```sh
python3 verify_answers.py "$SLUG" --base-url http://127.0.0.1:8000
```

Use the run directory name as `SLUG`. On a historical entry without a pinned revision, also supply `--build-revision` with the original full commit or image digest. The command checks the advertised alias and reads the original result and entry. It sends 32 ordinary chat requests, with two passes each at one and four clients. It needs only Python 3.11+ and the original running endpoint. No reference server, logprobs, speed run or submodule setup is required.

Look for **8/8 visible pairs** at both loads and no overlap warning. Keep the server up until both finish. A length stop, empty final channel, inline thinking or failed request cannot stand in for an answer. A separate reasoning channel is allowed and its contents are discarded. Preserve and disclose incomplete attempts. Never edit or replace an existing receipt. Submit the added `answers.json` with reproduction details, including the build, checkpoint and exact invocation. The original run and its checksums stay unchanged. The board maintainer reviews and rebuilds. A supplement does not change the measurement date or protocol.

### What this measures

Every engine for a given target faces the same eight tasks. Four short prompts cover Python evaluation, journal recovery, JSON escaping and ring buffer state. Four longer prompts use 768 records each. The final responses have independently checkable answers. This measures exact final-output fidelity on those tasks. It does not establish equivalence on arbitrary prose, hidden reasoning, longer completions or untested inputs. Open the score evidence on the board for the reference manifest, candidate replies and finish reasons. Incomplete pairs identify the task and cause. Public prompts can be memorized. Reviewers must check the launch and investigate special casing or repeated canned outputs before issuing credit.

Use the same reasoning level throughout a family. Qwen4, NemoChonk Nano and Muse Glimmer 1.5 use `reasoning_effort="low"`. [MiniCPM-o 5.5](../leaderboard/references/minicpmo55) uses the original BF16 language backbone for its text reference. For MiniCPM-o and MiniCPM5 15B, reference and candidate servers receive `chat_template_kwargs.enable_thinking=true`. Inkling uses the template's zero level. The original reference uses numeric `chat_template_kwargs.reasoning_effort=0.0` and the candidate request uses `"none"` because some APIs only accept strings. The pinned Inkling template explicitly renders both as `Thinking effort level: 0`. All allow 3,072 generated tokens, including any private reasoning.

The reference generates one answer at a time. There is no reference speed run. Each published file pins the original checkpoint, tokenizer and template files, runtime image, launch options, hardware, request bodies, visible answers and token bytes. [DeepSeek-V4.1-Flash-1214](../leaderboard/references/ds41f1214) uses DeepSeek’s Python inference code with its native chat encoder and thinking off. Use the linked offline recipe for its three processes. Candidate servers receive `chat_template_kwargs.enable_thinking=false`.

For HTTP references, reproduce the server with the listed image and command, using the pinned checkpoint directory at the listed path. Run one pass with `--trace`, then restart the server twice with identical settings and run a plain pass on each.

```sh
python3 reference_answers.py "$FAMILY" --base-url "$URL" --trace --out trace.jsonl
# Restart the reference server before each of the next two commands.
python3 reference_answers.py "$FAMILY" --base-url "$URL" --out pass2.jsonl
python3 reference_answers.py "$FAMILY" --base-url "$URL" --out pass3.jsonl
```

Every start must produce 8/8 exact, normally stopped answers against the independent key. The traced start must also reconstruct the entire visible text from contiguous generated token bytes. Keep failed attempts separate. Publish a new immutable file and digest for each approved revision. Never select an answer from a contender or mix starts across configurations.

For each candidate prompt, count complete initial reference tokens shared by **both** ordinary replies. Include one final stop match only when both replies equal the entire answer. Divide by the reference token count plus one. Average all eight fractions, awarding up to six points per load independently. Four-client credit requires overlapping client requests in every group on both passes. This proves outstanding requests, not internal GPU scheduling. A missing pair or overlap leaves the load unscored. Neither an unreviewed receipt nor a missing comparison earns points. There is no verification-first sort.

Reviewers check raw requests and outputs, hardware and build identity, the public launch, all earlier attempts and the reference digest. Run `python3 leaderboard/protocol6.py leaderboard/runs/"$SLUG" --review` on the trusted checkout with the submitted data. Only maintainers may add the resulting `review_key` to `leaderboard/answer_reviews.json` after review. Check the generated board and both per-load scores. Older reviewed evidence stays in effect while a supplement is pending. The prior per-run comparison workflow below remains available for families without a shared reference.

## Check the generation capture

The runner automatically collects decode fidelity evidence. Keep the server running until you see the serial and four-client checks. Each should report **8/8 usable pairs**. The four-client requests must also overlap. A warning means that load cannot score. The runner saves the evidence even when the check fails. This does not invalidate the ranked lanes.

For families without a shared reference, the probe `visible-v2`, sends `chat_template_kwargs.enable_thinking=false` on every ordinary and traced request, on both sides of the comparison. It omits `reasoning_effort` so a conflicting effort cannot turn thinking back on. These controls apply only to generation fidelity. The ranked workloads, output budgets and capability probes keep their own settings.

Some checkpoints require reasoning. For example, the Muse-Glimmer 1.5 template accepts low, medium, high or xhigh effort. The non-thinking request can still return reasoning only. Both loads then earn zero, with no need to resubmit the same evidence. A usable pair means the server returned visible text. It says nothing about semantic correctness or how closely the output matches the reference.

If a load fails, inspect `generation.json` for request errors, empty text, separate reasoning, length limits and timing. Check whether this exact model, template and server honor the non-thinking request. A reasoning-only response is unusable even if the server returned HTTP 200. Missing candidate log probabilities alone are fine. Preserve failed exchanges and disclose unsupported controls. Do not strip reasoning, increase the budget, change the server preset or splice together successful requests. A different build or serving configuration needs a new benchmark.

**Already submitted with the original probe?** We are collecting corrected captures for the affected runs. Earlier Protocol 6 captures remain valid evidence of the original attempt, including those already in review. Keep your original files. You do not need to repeat the benchmark. If the exact setup cannot be reproduced by a maintainer, we may ask for just the generation supplement below. Contributors never need to supply an independent reference.

## Add decode fidelity to an existing run

For models with a [shared reference](#shared-answer-references), use the single command above. The following steps cover the earlier probes.

Use the same public build, checkpoint, tokenizer, template, hardware, serving flags, model alias and appliance metadata as the published run. If the entry has no pinned revision, include evidence that a maintainer can use to identify the original build. If you cannot reproduce it, submit a fresh benchmark. If the run has a current `visible-v2` receipt, request review of that receipt first.

```sh
RUN="leaderboard/runs/$SLUG"
python3 run.py --protocol 6 --generation-only --supplement-result "$RUN/result.json" \
  --execution execution.json --build-revision "$REVISION" --metadata appliance.json \
  --base-url "$CANDIDATE_URL" --model "$MODEL" --out runs/supplement
```

Use a fresh output directory. This command collects serial and four-client generation evidence without repeating the ranked lanes or capability probes. It binds the receipt to the original result and checks any recorded build revision and Protocol 6 execution profile. Inspect the output for sensitive information. Copy the single output file into the original entry directory without overwriting anything.

- With an original `generation.json` from the first probe, the command writes `generation_supplement.json`. It binds the original file by SHA-256 as well as the result, execution profile and build revision.
- Without an earlier generation receipt, the command writes `generation.json`.

Preserve the original generation file, result, entry, date, protocol and checksums. Rebuild with `python3 leaderboard/build.py` and submit the receipt, updated leaderboard and reproduction details in a separate PR.

A maintainer verifies the match and collects the independent reference described below. Each unreviewed or unmeasured load earns zero. Reviewed agreement can add up to six points per load to the 2.4 score. Verification gives no ranking priority and cannot supply missing prompt evidence. SparkIndex 2.3 standings stay unchanged.

## Compare ordinary generation

These instructions apply to the earlier per-run probes. See [shared answer references](#shared-answer-references) for `answers-v3`.

The trial determines eight prompts in four domains at two lengths (plain or 768 synthetic context records, with 64 or 256 output tokens). Each load runs the same prompts twice through ordinary greedy chat, then once with top-five token log probabilities requested. Loads are serial and four simultaneous clients, 48 requests per endpoint. The harness captures request overlap. Server scheduling remains the engine's choice. The reference is separate so contributors need no second cluster.

Check the ordinary answer pairs and overlap first. If neither load qualifies, a reference cannot recover points. A maintainer collects an independent baseline in a copy of the submission with its entry.json. Use a trusted original checkpoint implementation, pinned tokenizer, matching chat template and generation settings, with target precision, cache dtype and reference launch recipe documented in the review. Match the reference build across competitors in a model variant. Use separate credentials. The reference command regenerates requests locally from the challenge. It selects the bound supplement when present. Never compare different probe versions or use a candidate as its own reference.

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

All historical runs keep their measured prompt, task, retrieval and serving evidence. No inferred decode passes. Open a row to see which loads were measured. The revised preview uses the completed 2.3 references, independently selects representatives by four-decimal scores, and shares displayed ties. Missing fidelity is never renormalized. This means a newly verified run can gain up to 12 points over older runs. Keep both versions visible during evidence collection.

## Historical backtest

Run `python3 leaderboard/build.py --require-families` then `python3 leaderboard/backtest24.py --csv /tmp/impact.csv` on this PR's original dataset. The script checks identical 2.3 inputs and outputs against [7795f10](https://github.com/Enntity/sparkmodelbench/commit/7795f1059db6fe66ace5d42981002f9770a76063) apart from the protocol version marker, then compares family selections and displayed places. A different dataset needs a matched base.

All 315 receipts across 138 entries and 22 boards retain their 2.3 scores. We replayed the available C4 event timelines for 111 runs. The remaining entries retain their recorded summaries where available. No historical entry has reviewed generation data. Seventy runs lack at least one prompt comparison. Relative to the earlier preview, 54 places and ten family representatives change. DeepSeek ×2 gains a shared first place and NemoChonk ×1 changes leader. Relative to 2.3, 60 places and 13 representatives change.

Enntity develops SparkChonk. On NemoChonk ×1 the revised preview scores its 0.8.0 run 86.6 and spark.cu v12 Crown 86.3. Both earn identical non-speed scores, including zero measured decode points. Changing the startup budget to one or four seconds retains the order. At eight seconds it reverses (87.5 versus 87.6). This small margin reflects latency weighting and cannot establish a fidelity difference.
