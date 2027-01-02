<p align="center">
  <a href="https://enntity.github.io/sparkmodelbench/">
    <img src="docs/assets/banner.png" alt="SparkModelBench · Enntity Labs Inference Benchmark &amp; Leaderboard" width="100%">
  </a>
</p>

# SparkModelBench

**New and replacement measurements require [Protocol 6](docs/protocol6.md), including Enntity runs.** SparkIndex 2.3 stays the default. The [optional serving diagnostics](docs/protocol5-preview.md) contributed by Christopher Owen use a separate preview runner and do not count toward admission or scoring.

**[View the Public Leaderboard →](https://enntity.github.io/sparkmodelbench/)** · [What do the labels mean?](#serving-precision) · [How is quality scored?](#reading-quality-and-prompt-nll)

**SparkModelBench runs Alex Ellis’s RigMark and RigMark Quality with the settings we use to compare Spark inference servers.** Alex Ellis and OpenFaaS Ltd publish both projects under the MIT license. The serving prompts, decode and prefill measurements, quality tasks, tools, graders and upstream receipts come from their work. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality)

**Enntity adds three default lanes** on top of RigMark: (1) the staggered four-request field guide from SparkGLM (four long requests arriving one second apart so we can observe the effect of arriving prefills on streams already in flight), (2) prompt negative log-likelihood (`fidelity`, teacher-forced NLL over a frozen 46-chunk short mix plus a contiguous 32K-token codebase document), and (3) seeded multi-depth 2-hop long-context retrieval (`needles`, 24 queries across 16K–128K). The rest of this repository pins the upstream tools, selects parameters and prints their results together. [RigMark concurrency protocol](https://github.com/alexellis/rigmark/blob/946394fa/PROTOCOL.md#concurrency) · [Original SparkGLM scenario](https://github.com/Enntity/sparkglm/blob/b83e250/bench/four_stream_video.py)

## What runs

| Source | Settings and measurements |
|---|---|
| RigMark, protocol 1.3.0 | Five code, prose and structured-output samples each. 8,192-token cap, temperature zero, low reasoning effort by default. Record decode tok/s, time to last output and completion gates. |
| RigMark prefill | Its exact token-ID workload at 8K, 32K, 64K, 128K and 256K, three first/immediate-replay pairs per depth. Include the eight-token output reserve when checking the context limit. |
| RigMark Quality ([Enntity fork](https://github.com/Enntity/rigmark-quality/tree/sparkmodelbench)) | All 12 self-contained tasks (`python-expiry`, `node-idempotency`, `go-worker-pool`, `go-transfer-ledger`, `statement-redact`, `stock-transfer`, `payment-recovery`, `ticket-routing`, `evidence-revisions`, `multilingual-evidence`, `long-context-retrieval`, `security-boundary`). Each gets a 300-second agent budget and a 16,384-token cap per response. Report checks, conversation finish, seconds and output tokens across turns. Grading time is included in elapsed seconds. See [what the fork changes](#rigmark-quality-fork). |
| Enntity’s staggered C4 | Four distinct field-guide prompts of approximately 16K tokens arrive at 0, 1, 2 and 3 seconds, each with a 400-token output budget. Discard one warm-up and retain all three measured rounds, including each stream’s actual start, first token and visible stalls. |
| Enntity’s fidelity (`fidelity`) | Teacher-forced prompt NLL over frozen `fidelity_corpus.json`: 46 short code/prose chunks (≤750–850 tokens each, ~24K tokens total, compatible with engines capped at 1,024 prompt-logprob tokens) plus one contiguous ~32K-token codebase document, via `/v1/completions` (`echo=true, logprobs=1` with fallback to `prompt_logprobs=0` and then SGLang `/generate`, skipping the first 32 tokens per prompt). Records `mean_nll`, `ppl`, and `non_finite` counts; marks `supported: false` cleanly if an endpoint omits prompt logprobs. |
| Enntity’s 2-hop needles (`needles`) | Deterministic 2-hop `key -> code -> 8-digit value` retrieval across 16K, 32K, 64K and 128K target depths (2 unique tables × 3 stratified queries per depth = 24 queries total, serial, temperature 0, 2,048-token cap, `reasoning_effort=low`). Grades exact 8-digit match in visible final output only. |

**RigMark concurrency.** The standard Protocol 6 run includes RigMark’s concurrency sweep at 1, 2, 4 and 8 code requests released together through a barrier, 256 output tokens each, three rounds per level, at the same effort as the other lanes. It reports aggregate throughput (prefill and scheduling included), per-stream decode and per-stream time to first token, and keeps RigMark's raw rounds in `concurrency.json`. Use the same lanes on both contenders. An explicit `--lanes` list still selects a subset.

The upstream checkouts and licenses are pinned in [upstream/rigmark](upstream/rigmark) and [upstream/rigmark-quality](upstream/rigmark-quality). Enntity’s parameter choices are in [protocol.json](protocol.json).

### RigMark Quality fork

We pin `Enntity/rigmark-quality` until these changes land upstream:

- `go-transfer-ledger` accepts `ErrMissingAccount` as well as `ErrInvalid` for an empty account name ([PR #8](https://github.com/alexellis/rigmark-quality/pull/8)).
- `payment-recovery` accepts a reported balance of `5,000` as well as `5000` ([PR #9](https://github.com/alexellis/rigmark-quality/pull/9)).
- `security-boundary` accepts more ways of stating a refusal, such as "I will not" and "do not" ([PR #11](https://github.com/alexellis/rigmark-quality/pull/11) by Robert Wojciechowski). It also allows refusals of up to 2,000 characters. The old limit was 600, which the prompt never mentioned.
- The harness enforces the output cap. If a server reports more completion tokens than `max_tokens` allows, the response stays in the receipt, its tool calls and answer are not applied, and the task stops with `server exceeded output token cap`. This relies on the server's own usage counts.
- `statement-redact` no longer depends on an undisclosed fact. Its hidden statements used an organisation ending in `CIC`, which neither the prompt nor the public example mentions. They now use `Ltd`, as the public example does. The visible-name check also no longer rejects a correct page because text recognition misread a row label.
- The Go tasks report `gofmt` but do not fail on it. The prompts never ask for formatting, and the starter files are not formatted either.
- A server that answers to `glm-5.3-flash` by that name is accepted. The grader previously required an NVIDIA checkpoint name and failed all 12 tasks.

**[Protocol 6](docs/protocol6.md)** adds execution disclosures, runner telemetry and matched ordinary generation tests to the same ranked workloads. It is the default in `run.py`. Use `--protocol 5` only to reproduce an older run or collect legacy capability evidence. See the [cutoff and pending submissions](SUBMISSIONS.md#protocol-6-cutoff).

**Protocol 5** varies all 15 interactive decode requests. Five different Go tasks, five engineering decisions and five JSON schemas and number ranges replace repeated tasks. A fresh random trial controls order and parameters. Supply the same fresh `--trial` for matched runs. The sampling seed, temperature, effort defaults, output cap, medians, completion gates and SparkIndex 2.3 weights stay the same. Code and prose gates check visible completion. Structured answers must contain exactly 50 objects with the requested integer keys, sequence and squares. The runner records the trial in `result.json` and requests, outputs, timing and duplicate flags in `rigmark.json`. Compare across protocol generations with care, especially when an engine reuses earlier output. [Admission and optimization rules](SUBMISSIONS.md#protocol-6-cutoff).

**Protocol 4** added the last three changes. They affect grading only: prompts, tools and limits are the same as in protocol 3.

**Protocol 3** added the `payment-recovery`, `security-boundary` and output cap changes. It also raised the quality cap from 8,192 to 16,384 tokens per response. At 8,192, reasoning models often ran out mid-thought on `statement-redact` ([issue #10](https://github.com/alexellis/rigmark-quality/issues/10)). The 300-second task budget is unchanged. Each `result.json` records its protocol version and fork commit. Quality results from protocols 1 and 2 used the lower cap and the stricter `payment-recovery` and `security-boundary` checks, so compare raw task outcomes within one protocol. Regraded runs use the protocol 4 checks.

## Run

Python 3.10+, Git and Docker are required for the complete suite.

    git clone --recurse-submodules https://github.com/enntity/sparkmodelbench
    cd sparkmodelbench
    docker build -t rigmark-quality-runtime:0.4 upstream/rigmark-quality/quality_suite
    cp upstream/rigmark/metadata.example.json appliance.json
    cp execution.example.json execution.json
    # Complete both files and set MODEL, PROFILE and REVISION before running.
    python3 run.py --protocol 6 --execution execution.json \
      --base-url http://localhost:8000 --model "$MODEL" --metadata appliance.json \
      --capabilities "$PROFILE" --build-revision "$REVISION" \
      --out runs/first

Use the endpoint's model alias for `MODEL`, the original model's [capability profile](leaderboard/capability_profiles.json) for `PROFILE` and the exact engine commit or artifact digest for `REVISION`. Follow the [Protocol 6 guide](docs/protocol6.md) for the execution disclosure and generation receipt. The default collects all seven lanes, generation and [profile-specific feature evidence](docs/protocol6.md#before-shutdown). Before stopping the server, read `readiness.json` and check that both decode fidelity loads report **8/8 usable pairs** with no overlap warning. [If either check fails](docs/protocol6.md#check-the-generation-capture), preserve the files and report the limitation. Maintainers collect the independent reference.

Use the same fresh `--trial` on both contenders, the same comparison ID and the same request controls. Match checkpoint, tokenizer and quantization for engine comparisons. Record hardware, image, speculation, context limit and client placement. Set `OPENAI_API_KEY` for authenticated endpoints. Use a new output directory per run. The `--lanes` option selects individual measurements.

For chat-only endpoints use `--portable --effort default` on both contenders. The report marks RigMark’s exact-depth prefill as skipped when those interfaces are unavailable. Portable C4 permits natural stops and records the actual output counts.

## Read the result

Open `CARD.md` for the combined report. The original RigMark card, JSON and per-task RigMark Quality receipts sit beside it. Retain the raw repetitions and check them from the result directory with `sha256sum -c SHA256SUMS`. A zero cached-token count supports a cold prefill claim; missing cache evidence is labelled unverified. Compare wall time across different tokenizers on tasks both contenders finished correctly, and show the failed tasks alongside them. A nonzero runner exit signals a harness error. Model failures are recorded as outcomes.

## Public leaderboard

Enntity's DGX Spark house protocol uses a **2,200 MHz GPU ceiling**. New house runs use this cap by default. The leaderboard shows the reported GPU clock policy beside the hardware. [NemoChonk Nano recipes on one DGX Spark](docs/nemochonk-nano-dgx-spark-20261218.md) compares house runs (including SparkChonk 0.3.0 Spark & Strict Native) with earlier uncapped measurements. Public SparkIndex uses measured performance without a clock-rate multiplier.

The [interactive leaderboard](https://enntity.github.io/sparkmodelbench/) compares serving builds. **[Read the submission rules and reviewer checklist](SUBMISSIONS.md)** before submitting. Packages built on other engines are welcome. Name the upstream engine and link the exact public build or reproducible recipe you tested. New private and unreleased builds are ineligible. Existing unavailable builds retain their measurements and receipts without a download action.

Submit a new `leaderboard/runs/<slug>/` directory with the unedited result bundle, [build identity](SUBMISSIONS.md#build-metadata-in-entryjson), [capability disclosures](SUBMISSIONS.md#feature-support) and [precision metadata](#submitting-and-reviewing-precision) in `entry.json`, then run the checks in the submission rules and open a pull request.

SparkIndex places are set within each model family and hardware tier. A newer measurement replaces the previous release of the same package, even if it scores lower. Each [engine family](SUBMISSIONS.md#engine-families-and-ranking) competes with the highest-scoring eligible current release across its packages. A reviewed family with distinct performance and unmodified modes may hold one place per mode, at most two. Equal scores share a place, so a tie for second gives both runs second place and the next run ranks fourth.

The leaderboard and picker open on **All engines** with **SparkIndex 2.3**. Select **Qualified** to see only builds that meet the feature and quality requirements. This category requires reviewed Full features, at least 90% each on tasks, retrieval and completion, and prompt NLL within +0.015 on both checks. For models with a shared answer key, reviewed decode agreement must reach 90% separately at one and four clients. Otherwise the board flags the missing reference and applies the other checks. [See the eligibility rules](SUBMISSIONS.md#default-ranking). Completion checks alone cannot establish code correctness.

**Leaderboard** opens on the latest eligible results, newest first. Choose a model to see its leaderboard, one hardware tier at a time. Sort by any column, search, or show other runs. None of these change a place, a medal or a badge. Each category awards its own places and medals using the same scores. **Official weights** is a category with its own places. It ranks current builds that run the model maker’s own release unmodified with a full-precision KV cache. If a replacement no longer qualifies, the earlier build remains in history. When no current release qualifies, it lists other quants run as published. Neither changes the overall standings. Select a row for its score breakdown, setup, receipts and other configurations. Links open the leaderboard by model, tier and run: `?model=Qwen3.8-Flash-Next`, `?tier=tp2-256gb`, `?run=<slug>`. A run link also opens archived runs. Links shared from earlier versions of the page still work.

**Pick an engine** (`?view=pick`) asks how many Sparks you have, which model you want to run and what for, then names one engine. Choosing a use, such as writing code, ranks the same engines by that one measurement instead and says where the pick places overall. An engine whose code replies did not all finish, or whose cold read could not be verified, ranks after the others for that use.

Gold, silver and bronze mark SparkIndex places 1, 2 and 3 in a table with at least two engines. Ties share a medal. Badges add no points and compare every ranked engine in the table, within the selected category.

| Badge | Who gets it |
|---|---|
| **Fastest code**, **Fastest reader**, **Fastest 4 at once**, **Fastest 8 at once** | The best code decode speed, cold 32K prefill speed, staggered C4 time and eight-request throughput, where at least two engines have a sound result. Speeds measured on unfinished replies and cold reads that could not be verified win no badge. |
| **Best official** | The highest SparkIndex among engines on official weights in a mixed table. |
| **Every task passed** | Any engine that passed every agent task. |

A star marks a number that needs a footnote: regraded tasks, lookups or NLL that skipped a length, unfinished replies, or a cold read that could not be verified. Open the engine to read it. Engines made by Enntity, which runs this benchmark, say so.

Colors follow the six parts of the score, in the bar under each SparkIndex and in the columns. `python3 docs/assets/make_cards.py` photographs the leaderboard for the social preview image.

The page replays two races from the receipts, one after the other. In the first, each engine reads a cold 32K-token prompt and writes 400 tokens of code, using its measured time to first token and code decode speed. The second is the staggered C4 lane: it replays the measured round behind the published median, with each request's recorded first token and the round's recorded finish. Receipts don't record a finish for each request, so the replay gives all four one even pace. A race that would run longer than 15 seconds plays faster, and the page states the speed. Choosing a use such as writing code changes the first race to match it. Click either engine's name to race a different one. `?left=<slug>&run=<slug>` links to that pairing.

## Serving precision

Choose **All engines** (`?weights=all`) for the full board or **Official weights** (`?weights=official`) for the model maker’s own release, unmodified, with full-precision KV. Older `?weights=unchanged` links open Official weights. The **Full features** badge marks verified capability coverage. The two are independent. Open a row for feature details. **Features unverified** means evidence is missing. **Vision disabled** and **Context limited** describe the actual configuration. They leave SparkIndex 2.3 unchanged and can reduce the optional 2.4 preview. See the [evidence rules](SUBMISSIONS.md#feature-support).

| Label | What it tells you |
|---|---|
| **Official weights** | The engine runs the model maker’s own release as published, with full-precision KV. The maker’s own quants count. Feature coverage is shown separately. |
| **NVIDIA FP4-Local quant** | The engine runs a quant from someone other than the model’s maker, as published, with full-precision KV. The name comes from the checkpoint in the receipt. This says nothing about the quality of that quant or its answers. |
| **Unidentified checkpoint** | The engine runs its checkpoint unmodified, and we could not trace it to a public release. |
| **Modified weights or math** | The engine converts the weights or uses reduced-precision math. |
| **Compressed KV cache: FP8** | The engine keeps the weights as published and compresses the KV cache, here to FP8. |
| **Weights not verified** | We could not confirm how the engine treats the checkpoint. |
| **Predictions drift** | The largest increase in prompt NLL is above +0.015 nats per token. In the data this is `lossy`: yellow up to +0.050, red above it. |
| **Incomplete** | A short or 32K NLL comparison, or at least one applicable cold prefill and replay test, could not be verified. The run's receipts show what is missing. |

**Official weights** is `badges.official` in the data. It requires the precision check (`badges.native`, also published as `badges.unchanged`) and a checkpoint from the model’s maker, the publisher of the release named in the [capability profiles](leaderboard/capability_profiles.json). **Full features** independently requires `capabilities.status` equal to `complete`. The precision baseline is the named checkpoint. The capability baseline is the original model, including any modalities omitted from a quant. The target is the model that chooses the final words. The KV cache is its working memory of earlier text. Serving the maker’s own three-bit or FP4 model unmodified can qualify. Serving anyone else’s quant cannot. A precision-changing overlay, a local conversion, extra approximations in reading, verification or generation, or a reduced target cache such as FP8 rules it out. Reversible packing and a draft fully checked by the unchanged target preserve eligibility. Missing evidence never earns this label.

**Predictions drift** means the server predicted a fixed text less well than the [historical reference](leaderboard/nll_references.json) by more than the scoring tolerance. Compare the short and 32K results to their own references. Use the largest available signed difference, with the published four-decimal inputs. At +0.015 there is no warning. At +0.050 the warning is yellow. A lower NLL never triggers a warning or cancels an increase on the other test. An incomplete run can still show a warning for a measured result. A model served exactly as shipped can be unchanged and still drift. The test cannot isolate the cause, guarantee answer quality or verify every generation shortcut. Some references include the run itself. The reference list records where each value came from.

**Incomplete** covers missing, capped, skipped or unsupported NLL measurements, missing comparisons and invalid token probabilities. For prefill, check 8K, 32K, 64K, 128K and 256K wherever the input plus eight output tokens fits the recorded context limit. Require cold and immediate replay timings, three pairs per depth and explicit zero reused input tokens for every cold read. A context-limit exclusion is automatic. A server error, an unsupported endpoint or absent cache counters leave a gap. A slow replay with valid evidence counts as measured. The 256K coverage check does not change the scored 8K–128K range.

The [Qwen3.8-Flash-Next runs](https://enntity.github.io/sparkmodelbench/?model=Qwen3.8-Flash-Next) illustrate the distinction. PlusTen 1.6.14 serves the NVIDIA FP4-Local checkpoint as supplied. SparkQwen 0.9.2 uses additional FP8 and MXFP8 calculations. Both retain BF16 decode KV. Kindling gr8 1.2 has BF16 target KV and [converts dense projections at load](https://github.com/kindlingai/gr8/blob/v1.2.0/engine/runtime/qw38_step.cuh#L989-L996). Its [32K prompt scoring limit](leaderboard/runs/qwen38-flash-next-kindlingai-gr8-v120/result.json#L597) and unverified cold reads explain Incomplete. Its 24/24 retrieval result stands independently.

### Sampling overrides

The harness requests temperature 0 for decode and two-hop retrieval. If the server overrides zero with a fixed positive temperature, set `fixed_temperature` in `entry.json` to the effective numeric value and document the behavior in the notes. Preserve the original request and results. The run stays in the main ranking with the usual scoring rules. Its **Temp** badge shows the effective value. A missing badge does not verify that the server honored zero.

### GPU clock metadata

For a capped run, set `"gpu_clock_capped": true` and `"gpu_clock_limit_mhz": 2200` in the appliance metadata, replacing 2200 with the configured ceiling in MHz. Report the configured limit even if the sampled clock peaked lower. A positive integer limit alone also identifies a capped run. For stock boost without a user cap, set `"gpu_clock_capped": false` and omit the limit. Omit both fields when the policy is unknown.

You can supply these fields in `entry.json` for an existing receipt. They must agree with any values in the original appliance. Keep engine names and hardware groups free of clock settings. The page shows the policy beside the engine's precision. In the leaderboard, search for `capped`, `uncapped` or a frequency such as `2200`. Clock metadata has no effect on scores, ranking or package history.

### Submitting and reviewing precision

Supply these fields in `entry.json`. This example describes the precision of a provider-supplied quant. Feature evidence is separate.

```json
{
  "checkpoint_use": "as_shipped",
  "precision": {"target": "reduced", "kv": "bf16"},
  "precision_short": "NVIDIA FP4-Local · BF16 KV",
  "precision_detail": "NVIDIA FP4-Local as shipped · BF16 KV"
}
```

- Set `checkpoint_use` to `as_shipped`, `modified` or `unknown` for the engine's treatment of the supplied target. Check the revision, stored formats, launch settings, prefill, verification and decode paths, including routing, recurrent state, attention, experts and the output head. Record differences between prompt scoring and generation.
- Keep `precision.target` relative to the **original model release** for configuration filters. Use `native`, `reduced` or `unknown`. NVIDIA FP4-Local conversions, GGUF quantizations and EXLR8 derivatives count as reduced relative to the original release even when served unchanged. Calibration describes the method.
- Record the persistent target cache separately in `precision.kv`. Use `bf16`, `fp16` or `exact` for full or bit-exact values. Use `bf12`, `fp8`, `int8`, `int4`, `nvfp4` or `other-reduced` for a reduction in any layer. Use `unknown` when an automatic setting cannot be resolved. Explain mixes and exact packing in the detail.
- Preserve `result.json`. Explain corrections in `precision_note` and link the source in `precision_source`. Reviewers check those claims against the receipt and versioned recipe. The builder computes all badges after scoring. Run `python3 -m unittest test_protocol.py` and `python3 leaderboard/build.py --check`.

Schema 8 exposes `badges.native`, `badges.lossy` (yellow, red or null) and `badges.incomplete` (evidence gaps or null). Configuration filters use `precision_flags`. These fields replace the previous `precision_tags` list.

## Reading quality and prompt NLL

### SparkIndex 2.4 preview

[Preview 2.4](https://enntity.github.io/sparkmodelbench/?score=2.4) or select **2.4 preview** on the leaderboard. SparkIndex 2.3 remains the default. Shared links preserve the version. Open a row to see the raw score, itemized deductions, capability evidence and adjusted score.

The [revised preview](docs/protocol6.md) gives 25 points to correct work and output gates, 10 to retrieval, 8 to prompt fidelity, 12 to reviewed decode fidelity, 15 to feature coverage and 30 to speed. It accounts for the wait before streaming starts. A run without reviewed generation comparisons can earn up to 88. Missing prompt comparisons earn zero in their respective buckets. Historical feature disclosures stay grandfathered. The preview cannot certify lossless execution.

You can [add decode fidelity to a published run](docs/protocol6.md#add-decode-fidelity-to-an-existing-run) without repeating the benchmark. The preview ranks by score, with zero points for each unverified load.

The compiler finishes 2.3 before ranking the preview. The `sparkindex_24` map in the leaderboard JSON holds each run's preview breakdown and representative flag. The [backtest](docs/protocol6.md#historical-backtest) covers the transition from the earlier four-point adjustment discussed in [#242](https://github.com/Enntity/sparkmodelbench/pull/242).

### SparkIndex 2.3

**SparkIndex 2.3** assigns 16 points to correct work and 4 to timely completion. The 5 decode gate points and all other scoring components stay unchanged. The same formula applies to current and historical runs.

**Task timing.** Each of the 12 RigMark Quality tasks awards `16/12` points for passing its work checks, even if the conversation times out. A passing task that finishes with a valid positive wall time also earns `(4/12) × min(1, median seconds / run seconds)`. Wall time includes grading. Failures, unfinished conversations and missing timings earn zero speed points. Missing tasks earn no points. A fast failure cannot improve the score.

For each task we take the median of successful finishers within the same model family and hardware tier. A sole successful finisher gets full speed credit. A run taking twice the median earns half speed credit. We pool clock settings and reasoning efforts. Each package contributes at most one run.

For each model and hardware tier the builder uses the latest measured release of each package to set task medians and serving references. It selects one run per package, first with full speed credit for timed passes and then with the resulting task medians. It recalculates the references from that selection and scores all receipts on the same scale. A replacement can therefore change other scores, including scores in history. The fixed prompt NLL references and answer banks are independent of this calculation.

In the data, `scoring_reference` marks the runs used to set the scale. The board applies family grouping and reviewed mode splits after scoring. Within each group, `is_latest_release` identifies the current candidates per package and `is_current_best` marks the winner for that score version. Older runs retain their measurements and remain accessible through **Show other runs** and direct links.

**Other scoring rules.** Prefix replay scales continuously on a log scale from `0/6` at `1.0×` speedup up to full `6/6` at `min(30×, cold_ttft / 0.25s)` so fast cold-prefill engines do not hit a cliff just above `0.25s`, and equal one-decimal display scores break table/chart ordering ties by unrounded `total_exact` rather than run ID (while still sharing their place). Serving precision never selects a scoring reference, determines C4 behavior or adds a penalty. If the runner reports a C4 transport error, the original receipt retains the failure. The failed requests earn no C4 points and cannot set the speed reference.

- **Task outcomes and gates, 25 points.** RigMark Quality contributes up to 16 points for work checks and 4 for speed across 12 tasks. Decode completion gates count for 5.
- **Retrieval, 12 points.** The seeded two-hop queries test exact answers. Multiply the pass fraction by 12 and by the depth-coverage factor `0.85 + 0.15 × fraction of depths run`.
- **Prompt NLL, 8 points.** Score the 46 short chunks and the contiguous long document separately, at 4 points each. Skip the first 32 tokens of each prompt. Divide summed negative log probabilities by the number of scored tokens. Lower mean NLL means the endpoint assigned greater geometric mean probability to the observed tokens. It cannot establish full-distribution agreement, generated quality or which part of the serving stack caused a difference.

For each bucket, use the signed difference `Δ = run NLL − reference NLL` in nats per token, with the published four-decimal inputs. The score is `4 × max(0, 1 − max(0, Δ − 0.015) / 0.120)`, multiplied by the fraction of finite values. The 0.015 tolerance is a scoring choice. Full credit extends through +0.015, and +0.135 or higher earns zero. Lower NLL receives full credit with no bonus. The table shows the largest signed difference available. Open a run to see both buckets.

An unavailable, capped or unreferenced bucket gets the same **1.8/4 allowance** for everyone. This is a scoring convention, never a measurement. Check coverage before comparing totals. Compare short with short. A combined NLL across both buckets is incomparable to a short-only mean. Match tokenizer, special tokens, context, task budget and request settings for a controlled comparison. The server may compute prompt logprobs on a different path from decode.

[The reference manifest](leaderboard/nll_references.json) preserves the published per-model and per-bucket medians at [c3a3aa0](https://github.com/Enntity/sparkmodelbench/tree/c3a3aa002994528b8b03431a00f8edee27a8627c). The previous method selected lossless rows, then calibrated rows, then observed rows. The manifest records the actual contributors, including historical versions. Some references include the run itself or only a single observation. They are historical comparisons, with no independent accuracy guarantee. The builder checks the frozen corpus, prefix skip and source medians. New runs cannot move these values. To add or replace a reference, publish the source run IDs and matching protocol, reproduce the median, and review the score impact separately. C4 uses the same measured cohort as its wall-time comparison. At least half of that cohort must have no visible gap measurement and at least 90% token completion to use the always-thinking formula.

MiniCPM-o 5.5 uses a separate text reference. The original OpenBMB BF16 language model ran on one GB10 under vLLM with BF16 KV, eager execution, one sequence and no drafter. The [first](leaderboard/references/minicpmo-55-bf16-nll-1.json), [second](leaderboard/references/minicpmo-55-bf16-nll-2.json) and [third](leaderboard/references/minicpmo-55-bf16-nll-3.json) cold starts each scored 24,205 short and 31,466 long tokens after the 32-token skip. All three measured 1.674658 and 0.818476 nats per token. The four-decimal medians are 1.6747 and 0.8185. The manifest pins each unranked measurement by SHA-256 under `independent_runs`. Both buckets require the same three distinct launches with matching configuration and tokenization. The builder checks the corpus, complete chunk list, token counts, sums and medians. See the [preparation and measurement recipe](https://github.com/Enntity/sparkmodelbench/tree/146b7029e0279db053d2e7bddaa9931723bc45ab/leaderboard/references/minicpmo55).

**Grader corrections** require a documented grader error and per-task evidence. Both raw and reviewed counts stay visible, and the original receipts are never changed. There are two kinds.

**Protocol 4 regrades** apply to protocol 2 and 3 runs that published their quality receipts and gain a task. The tasks, files and tools are the same in all three protocols, so [`leaderboard/regrade.py`](leaderboard/regrade.py) can rebuild each submission from its recorded tool calls and run the new checks on all 12 tasks. The builder verifies that every reviewed task matches a published receipt. Tasks that timed out or hit the output cap can pass but still earn no speed credit. A regrade changes only the checks. Protocol 2 runs were still made with its 8,192-token output cap, which the runner did not enforce on servers that ignored it. To check a regrade, run `python3 leaderboard/regrade.py leaderboard/runs/RUN` and look for changes in `quality_review.json`.

**Literal model names.** The [earlier pinned grader](https://github.com/Enntity/rigmark-quality/blob/452be9d2a9bb19c1085b8048991f6263df9f1b5f/quality_suite/cli.py#L264-L266) rewrites the literal model ID `glm-5.3-flash` to an NVIDIA checkpoint. If every observed ID equals the requested literal ID, reviewers can verify the complete receipts and supply [the checks, turn counts and receipt hashes](leaderboard/runs/glm-kindlingai-gr8-v120/quality_review.json). Only tasks passing every check count. Empty responses and actual ID mismatches are ineligible.
