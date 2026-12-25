<p align="center">
  <a href="https://enntity.github.io/sparkmodelbench/">
    <img src="docs/assets/banner.png" alt="SparkModelBench · Enntity Labs Inference Benchmark &amp; Leaderboard" width="100%">
  </a>
</p>

# SparkModelBench

**[View the Public Leaderboard →](https://enntity.github.io/sparkmodelbench/)** · [What do the labels mean?](#serving-precision) · [How is quality scored?](#reading-quality-and-prompt-nll)

**SparkModelBench runs Alex Ellis’s RigMark and RigMark Quality with the settings we use to compare Spark inference servers.** Alex Ellis and OpenFaaS Ltd publish both projects under the MIT license. The serving prompts, decode measurement, prefill text, quality tasks, tools, graders and upstream receipts come from their work. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality)

**Enntity adds three default lanes** on top of RigMark: (1) the staggered four-request field guide from SparkGLM (four long requests arriving one second apart so we can observe the effect of arriving prefills on streams already in flight), (2) prompt negative log-likelihood (`fidelity`, teacher-forced NLL over a frozen 46-chunk short mix plus a contiguous 32K-token codebase document), and (3) seeded multi-depth 2-hop long-context retrieval (`needles`, 24 queries across 16K–128K). The rest of this repository pins the upstream tools, selects parameters and prints their results together. [RigMark concurrency protocol](https://github.com/alexellis/rigmark/blob/946394fa/PROTOCOL.md#concurrency) · [Original SparkGLM scenario](https://github.com/Enntity/sparkglm/blob/b83e250/bench/four_stream_video.py)

## What runs

Protocol 5 organizes all 17 benchmark lanes into **6 capability groups** by what they expose about a serving setup (`lanes/`, `protocol.json`, `run.py --group`, `CARD.md`, and the leaderboard columns all use this same order):

| Group (`--group`) | Lane | What it exposes and measures |
|---|---|---|
| **1. Correctness & Fidelity** (`correctness`) | `fidelity` | Teacher-forced prompt NLL over frozen `fidelity_corpus.json`: 46 short code/prose chunks plus one contiguous ~32K-token codebase document. |
| | `determinism` | Compares `temperature=0` replies with the first one: sent again, inside a busy 16-request mixed batch (short decode probes + cold 6K chunked-prefill probes), and from the cache (full- and partial-prefix 12K continuations with a 2K uncached tail). Each pair is labelled same, reasoning changed, answer changed, unverified or failed, with the place where it first differs. A pair is unverified when the engine's counters do not show whether its cache was used. It is not a mismatch, but it earns no points. |
| | `sampling` | Measures decode and concurrent (`c1`, `c16`, `c32`) throughput, stream gaps and fairness at stock `temperature=1.0, top_p=1.0`. It also checks that sampling gives different replies and whether `temperature=0` repeats its reply. Two different replies at zero do not prove that the server ignored the setting, so they do not lower the speed points. |
| | `bos_sink` | DeepSeek-V4.1 only, unscored. 80 short greetings, greedy and sampled, thinking off and on, counting the replies that [break off into noise](#deepseek-v41-bos-sink-unscored). Skipped for every other model. |
| **2. Agents & Computer Use** (`agents`) | `quality` | All 12 self-contained RigMark Quality tasks ([Enntity fork](https://github.com/Enntity/rigmark-quality/tree/sparkmodelbench)): 30 minutes per task and up to 65,536 tokens per response. |
| | `computer_use` | Deterministic offline 1920×1080 and 2560×1440 desktop screenshots: (1) high-res UI pixel grounding, (2) 8-screen multi-turn screenshot → tool-call (`click`/`type_text`/`finish`) → updated-screenshot GUI wizard workflows, and (3) 8-way concurrent visual grounding throughput. |
| **3. Pacing & Smoothness** (`smoothness`) | `pacing` | Seeded Poisson mixed-arrival workload (1.5 req/s over 120 s + 15 s warmup, mixing 500-token and 24K prompts). It measures stream gaps (p50/p95/p99), the share of requests with a pause over 0.5 s, the longest freeze, jitter ratio (`p99/p50`), smooth-chunk share (`<=50 ms`), Jain's fairness, and goodput (`TTFT <= 1.0 s` short / `<= 3.0 s` long, stream gap p99 `<= 60 ms`). A stream gap is the pause between two pieces of streamed text, and one piece can hold several tokens. The answer's own first text and gaps are reported apart from the reasoning. Every request is sent on schedule, however slow the engine is, and the receipt records when. |
| | `prefill_stall` | Starts 16 decode streams, waits until they are writing (30 s at most), then sends a cold 131K prompt and short interactive probes (`1.0–7.0 s` offsets). It measures p99/max stream pauses and short-probe TTFT, only while the long prompt is being read. A repeat counts only if the engine accepts the long prompt, reports the right length and no reused input. Streams that were not writing and probes that failed lower the points in proportion. |
| | `c4` | Four distinct ~16K-token field-guide prompts arriving at 0, 1, 2 and 3 seconds (400-token output budget; 1 warmup + 3 measured rounds). |
| **4. Concurrency & Throughput** (`concurrency`) | `decode` | RigMark 1.3.0 single-stream baseline: five code, prose and structured-output samples each (8,192-token cap, `temperature=0`, explicit reasoning effort). |
| | `rewrite` | Unscored. [Decode speed on new text (cold) and on repeated text (warm)](#cold-and-warm-rewrites-unscored): three pairs, one request at a time, with the same file in both prompts. |
| | `concurrency` | RigMark concurrency sweep across 1, 2, 4, 8, 16, 32 and 64 concurrent code requests released together through a barrier (256 output tokens each, 3 rounds per level). |
| | `sessions` | 32 and 64 concurrent multi-turn long-context sessions (~8K prompt tokens, 2 turns, 256 output tokens/turn, 2 rounds) measuring completion rate, aggregate tok/s, TTFT p50/p95, stream gap p99, max gap, and Jain's fairness. |
| **5. Long Context & KV Cache** (`context`) | `prefill` | Time to first token on new prompts of 8K, 32K, 64K, 128K, 256K, 512K and 1M tokens, each replayed at once: three pairs per depth. [Sent as ordinary chat text and timed by us](#prefill-timing), so it needs no special route from the engine. |
| | `needles` | Deterministic 2-hop `key -> code -> 8-digit value` retrieval across 16K, 32K, 64K, 128K, 256K, 512K and 1M target depths (2 unique tables × 3 stratified queries per depth = 42 queries total). |
| | `kv_retention` | Warms 192 distinct 131K-token sessions (~25.2M-token working set, exceeding GPU-only KV pools), then replays the earliest 8 sessions to measure cache-hit retention, NVMe/KV offload replay speedup, and exact cold-vs-replay output parity. |
| **6. API & Feature Compliance** (`compliance`) | `compliance` | Live probes covering `text`, `chat`, `tools`, `streaming_tools`, `reasoning`, `thinking_toggle`, `vision`, full native `context`, strict `structured` JSON schema, `/v1/completions`, and `cached_tokens` reporting. |

**Optional: RigMark concurrency.** `--lanes ... concurrency` adds RigMark's own concurrency sweep: 1, 2, 4 and 8 code requests released together through a barrier, 256 output tokens each, three rounds per level, at the same effort as the other lanes. It reports aggregate throughput (prefill and scheduling included), per-stream decode and per-stream time to first token, and keeps RigMark's raw rounds in `concurrency.json`. It is RigMark's workload, not an Enntity addition, and it is not in the default suite. Name it on both contenders when you compare.

Any run can also record the [energy each lane uses and how hot the Sparks get](#measure-energy-and-heat). Energy per output token is worth 6 of SparkIndex's 100 points, and a run without it earns none of them.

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

**Protocol 5** raises the quality limits to 65,536 tokens per response and 30 minutes per task. DeepSeek's API [allows 64K output tokens by default](https://api-docs.deepseek.com/api/create-chat-completion) in thinking mode, and 30 minutes is RigMark Quality's own default. Under the old limits of 16,384 tokens and 300 seconds, reasoning models could still run out mid-thought on `statement-redact`. A response may use at most a third of the model's context window, so models below 196,608 tokens of context get a lower cap. Each task receipt records the limits it ran with. Compare quality results only between runs with the same limits.

**Protocol 4** adds the last three changes. They affect grading only: prompts, tools and limits are the same as in protocol 3.

**Protocol 3** added the `payment-recovery`, `security-boundary` and output cap changes. It also raised the quality cap from 8,192 to 16,384 tokens per response. At 8,192, reasoning models often ran out mid-thought on `statement-redact` ([issue #10](https://github.com/alexellis/rigmark-quality/issues/10)). The 300-second task budget is unchanged. Each `result.json` records its protocol version and fork commit. Quality results from protocols 1 and 2 used the lower cap and the stricter `payment-recovery` and `security-boundary` checks, so compare raw task outcomes within one protocol. Regraded runs use the protocol 4 checks.

## Run

Python 3.10+, Git and Docker are required for the complete suite.

    git clone --recurse-submodules https://github.com/enntity/sparkmodelbench
    cd sparkmodelbench
    docker build -t rigmark-quality-runtime:0.4 upstream/rigmark-quality/quality_suite
    cp upstream/rigmark/metadata.example.json appliance.json
    # Fill in the appliance metadata before running.
    python3 run.py --base-url http://localhost:8000 --model MODEL --metadata appliance.json --out runs/first

A full run takes over an hour. Its output also goes to `runs/first.log`, and it carries on if the terminal or SSH connection that started it goes away. Press Ctrl-C to stop it.

Use the same fresh `--trial` on both contenders, the same comparison ID and the same request controls. Match checkpoint, tokenizer and quantization for engine comparisons. Record hardware, image, speculation, context limit and client placement. Set `OPENAI_API_KEY` for authenticated endpoints. Use a new output directory per run. Use `--group` (e.g. `--group correctness smoothness`) to run one or more capability groups, or `--lanes` to select individual measurements. Optional unscored operational metadata can be recorded with `--cold-boot-s`, `--warm-boot-s`, `--boot-note`, and repeatable `--extra-feature` tags (e.g. `--extra-feature "LoRA" --extra-feature "No-restart abliteration"`).

### Cold and warm rewrites (unscored)

Some speculative drafters copy. When a reply repeats text from its own prompt, they propose what came next there and can accept many tokens in one step. Coding agents do this often: they return whole files with small edits. The `decode` prompts contain no file to copy from, so they miss most of that gain.

`rewrite` measures both cases. Each pair puts the same 1,000-token Python file in the prompt:

- **Cold:** write a different, unrelated file. There is little to copy.
- **Warm:** return the file with three small edits. Nearly all of it is a copy.

Repeated text is also easier to predict, so an engine that never copies can still be faster on warm. Compare engines on both speeds, not on the ratio alone.

The repeated text is inside the request. Sending the same prompt twice would warm a prompt cache instead. Speed counts from the first token, so prompt reading is left out. The card also shows how much of each reply was already in the request, and how many edited files came back exactly right. `temperature=0`, thinking off.

### Measure energy and heat

Protocol 5 also measures the energy each lane uses and how hot the Sparks get. Add `--power-node` once for every Spark that serves the model, as an SSH name that logs in without a password, or `local` for the machine running the benchmark:

    python3 run.py ... --power-node local --power-node spark2

The runner reads each Spark's power every second. `CARD.md` and `result.json` then show the average watts and energy of every lane that finished. Lanes that mainly write also get joules per 1,000 output tokens: `decode`, `concurrency`, `sessions`, `pacing`, `c4` and `quality`. That figure is left out when any request broke off or did not report its tokens. A lane counts from start to finish, so prompt reading, warm-up rounds and pauses between requests are included. `power.json` keeps the raw readings without host names.

Only system-wide power counts towards the score. Every Spark has a sensor for it, but DGX OS leaves it off. Turn it on once on each Spark, and again after a restart:

    scp lanes/power_sensor.py spark2:
    ssh -t spark2 sudo python3 power_sensor.py on

There is nothing to install. The helper attaches Linux's own `uio` module, which ships with DGX OS, to the memory page where the firmware keeps its power readings. The benchmark opens that page for reading only and changes no setting. `sudo python3 power_sensor.py off`, or a restart, undoes it. The helper stops without changing anything if the firmware's own tables do not list the reading where it expects it.

- **Already running a power driver?** Leave it. The runner uses [spark_hwmon](https://github.com/antheas/spark_hwmon) or [dgx-spark-power-control](https://github.com/christopherowen/dgx-spark-power-control) when one is loaded. They show the same sensor.
- **No such sensor?** Some other GB10 machines do not make it available. Put them on wall meters instead, and add `--power-meter` with a command that prints one meter's watts and exits. Repeat it until every machine is covered. A wall reading includes the power supply's loss, so it can cost a run a little but never flatter it.

With neither, the runner records **GPU only** power from `nvidia-smi`. An idle Spark that drew 30 W in total showed 4 W there. It leaves out the CPU, memory, network and power supply, so it is shown but earns no points. Never compare it with a system-wide figure.

The run stops before the first lane if a Spark or meter gives no reading. A lane shows no energy if readings stop for more than 10 seconds during it, or if the meters read less than the Sparks' own sensors.

The same option records the hottest GPU temperature in each lane and the longest any GPU spent slowed by heat, both from `nvidia-smi`. Temperature alone says little about an engine, because room, placement and fan settings move it. Time slowed by heat matters more: rerun a lane that lost time to it before comparing its speed.

**How it scores.** Energy efficiency is worth 6 of SparkIndex's 100 points: 3 for `decode`, one request at a time, and 3 for `concurrency`, bursts of up to 64.

    points = 3 × (lowest joules per output token in the model family / this run's) × (1 − share of time slowed by heat)

- Only wall and whole-system readings score, against each other. GPU-only readings earn nothing.
- Heat can only lower the score. A degree reading never does: it is shown, not scored.
- A run without system-wide power earns none of the 6 points, like any other test it skips.

### DeepSeek-V4.1 BOS sink (unscored)

In a short chat reply, DeepSeek-V4.1 can break off mid-sentence and continue as if a new document had begun: `Let me know if there⏎ there's anything else`, `How may I⏎I assist you`, or a jump into another script. One generated word has turned into an attention sink. Residual channel 2455, which the model uses for its begin-of-sequence (BOS) token, runs away at that word. The published weights do this under reference math, so an exact engine can still show it. Some engines detect the runaway channel and draw another word.

`bos_sink` sends eight short greetings, once at temperature 0 and several times at temperature 1, with thinking off and on. A reply counts as broken in either of these cases:

- **Token probabilities:** at some position the five likeliest tokens include a newline, `<` and `#`, and even the first has a log probability below −1.5. That is what the model predicts after a bare BOS token.
- **Visible damage:** a line broken inside a sentence, a leaked control tag, a script other than Latin in the answer, or an answer that stops mid-sentence on a newline.

A server without `logprobs` is judged on visible damage alone, which misses some cases, and the card says so. `bos_sink.json` keeps every reply. The lane is unscored: it covers one model family, and correcting the sink is a decoding choice that departs from the published weights.

For chat-only endpoints use `--portable --effort default` on both contenders. Prefill runs there too, since it uses the chat route. Portable C4 permits natural stops and records the actual output counts.

### Prefill timing

The clock is ours: it starts when the request is sent and stops at the first text that comes back. The time therefore includes the engine turning the text into tokens, as it does for a user.

RigMark's own prefill test needs `/tokenize`, token-ID prompts on `/v1/completions` and the non-standard `cache_salt` field. An engine missing any one of them got an error instead of a time. This lane sends the same RigMark text through `/v1/chat/completions` instead:

- **Size:** two short requests show how many tokens the text grows by. Each prompt is then sized to land up to 2% under the depth, and tokens per second use the count the engine reports. An engine whose count falls outside that range fails the lane, which catches a silently shortened prompt.
- **New prompts:** every first read opens with a new random line, so no engine can have seen it. If the engine reports reusing more than its own chat template, the lane fails.
- **Older runs** sent token IDs, which leaves out the engine's own tokenizing time. Their times can be slightly lower, most of all on replays.

## Read the result

Open `CARD.md` for the combined report. The original RigMark card, JSON and per-task RigMark Quality receipts sit beside it. Retain the raw repetitions and check them from the result directory with `sha256sum -c SHA256SUMS`. A cached-token count no larger than the chat template supports a cold prefill claim; missing cache evidence is labelled unverified. Compare wall time across different tokenizers on tasks both contenders finished correctly, and show the failed tasks alongside them. A nonzero runner exit signals a harness error. Model failures are recorded as outcomes.

## Public leaderboard

Enntity's DGX Spark house protocol uses a **2,200 MHz GPU ceiling**. New house runs use this cap by default. The leaderboard shows the reported GPU clock policy beside the hardware. [NemoChonk Nano recipes on one DGX Spark](docs/nemochonk-nano-dgx-spark-20261218.md) compares house runs (including SparkChonk 0.3.0 Spark & Strict Native) with earlier uncapped measurements. Public SparkIndex uses measured performance without a clock-rate multiplier.

The [interactive leaderboard](https://enntity.github.io/sparkmodelbench/) compares serving builds. **[Read the submission rules and reviewer checklist](SUBMISSIONS.md)** before submitting. Packages built on other engines are welcome. Name the upstream engine and link the exact public build or reproducible recipe you tested. New private and unreleased builds are ineligible. Existing unavailable builds retain their measurements and receipts without a download action.

Submit a new `leaderboard/runs/<slug>/` directory with the unedited result bundle, [build identity](SUBMISSIONS.md#build-metadata-in-entryjson), [capability disclosures](SUBMISSIONS.md#feature-support) and [precision metadata](#submitting-and-reviewing-precision) in `entry.json`, then run the checks in the submission rules and open a pull request.

SparkIndex places are set within each model family and hardware tier. Each package competes with its best run. Equal scores share a place, so a tie for second gives both runs second place and the next run ranks fourth.

**Leaderboard**, where the page opens, lists **Lossless** engines by default—builds serving the model's native published weights with reference math (no in-memory quantization of the main model) and full-precision or exact KV cache. Use the **Quantized** switch (`?weights=quantized`) to inspect quantized checkpoints, runtime weight/math quantization, or compressed KV cache builds. Private and unreleased builds are hidden by default (`?private=1` via the **Private builds** toggle reveals them). There is no mixed "All" view: Lossless and Quantized rank independently within each model and hardware tier. Choose a tier or model, sort by any column, search, or include older versions. None of these change a place, a medal or a badge. Select a row for its SparkIndex 3.0 eight-pillar breakdown, setup, receipts and earlier versions.

**Pick an engine** (`?view=pick`) asks how many Sparks you have, which model you want to run and what for, then names one engine. Choosing a use, such as writing code, ranks the same engines by that one measurement instead and says where the pick places overall. An engine whose code replies did not all finish, or whose cold read could not be verified, ranks after the others for that use.

Gold, silver and bronze mark SparkIndex places 1, 2 and 3 in a table with at least two engines. Ties share a medal. Badges add no points and compare every ranked engine in the table, or every unchanged one in the Unchanged category:

| Badge | Who gets it |
|---|---|
| **Fastest code**, **Fastest reader**, **Fastest 4 at once**, **Fastest 8 at once** | The best code decode speed, cold 32K prefill speed, staggered C4 time and eight-request throughput, where at least two engines have a sound result. Speeds measured on unfinished replies and cold reads that could not be verified win no badge. |
| **Best unchanged** | The highest SparkIndex among qualifying Unchanged entries in a mixed table. |
| **Every task passed** | Any engine that passed every agent task. |

A star marks a number that needs a footnote: regraded tasks, lookups or NLL that skipped a length, unfinished replies, or a cold read that could not be verified. Open the engine to read it. Engines made by Enntity, which runs this benchmark, say so.

Colors follow the six parts of the score, in the bar under each SparkIndex and in the columns. `python3 docs/assets/make_cards.py` photographs the leaderboard for the social preview image.

The page replays two races from the receipts, one after the other. In the first, each engine reads a cold 32K-token prompt and writes 400 tokens of code, using its measured time to first token and code decode speed. The second is the staggered C4 lane: it replays the measured round behind the published median, with each request's recorded first token and the round's recorded finish. Receipts don't record a finish for each request, so the replay gives all four one even pace. A race that would run longer than 15 seconds plays faster, and the page states the speed. Choosing a use such as writing code changes the first race to match it. Click either engine's name to race a different one. `?left=<slug>&run=<slug>` links to that pairing.

## Serving precision

Choose **All engines** for the full board, **Full features** (`?features=full`) for verified capability coverage or **Unchanged** (`?weights=unchanged`) for checkpoint fidelity and full-precision KV. The categories are independent. Open a row for feature details. **Features unverified** means evidence is missing. **Vision disabled** and **Context limited** describe the actual configuration. They do not change SparkIndex. See the [evidence rules](SUBMISSIONS.md#feature-support).

| Label | What it tells you |
|---|---|
| **Original weights, unchanged** | The engine runs the model’s own release as published, with full-precision KV. Feature coverage is shown separately. |
| **nvidia FP4-Local quant, unchanged** | The same, for a quant someone else published. The name comes from the checkpoint in the receipt. This says nothing about the quality of that quant or its answers. |
| **Altered weights or math** | The engine converts the weights or uses reduced-precision math. |
| **Compressed KV cache: FP8** | The engine keeps the weights as published and compresses the KV cache, here to FP8. |
| **Weights not verified** | We could not confirm how the engine treats the checkpoint. |
| **Predictions drift** | The largest increase in prompt NLL is above +0.015 nats per token. In the data this is `lossy`: yellow up to +0.050, red above it. |
| **Incomplete** | A short or 32K NLL comparison, or at least one applicable cold prefill and replay test, could not be verified. The run's receipts show what is missing. |

**Unchanged** is `badges.unchanged` in the data. It uses the precision check (`badges.native`) alone. **Full features** independently requires `capabilities.status` equal to `complete`. The precision baseline is the named checkpoint. The capability baseline is the original model, including any modalities omitted from a quant. The target is the model that chooses the final words. The KV cache is its working memory of earlier text. Serving a provider’s three-bit or FP4 model unchanged can qualify. A precision-changing overlay, a local conversion, extra approximations in reading, verification or generation, or a reduced target cache such as FP8 rules it out. Reversible packing and a draft fully checked by the unchanged target preserve eligibility. Missing evidence never earns this label.

**Predictions drift** means the server predicted a fixed text less well than the [historical reference](leaderboard/nll_references.json) by more than the scoring tolerance. Compare the short and 32K results to their own references. Use the largest available signed difference, with the published four-decimal inputs. At +0.015 there is no warning. At +0.050 the warning is yellow. A lower NLL never triggers a warning or cancels an increase on the other test. An incomplete run can still show a warning for a measured result. A model served exactly as shipped can be unchanged and still drift. The test cannot isolate the cause, guarantee answer quality or verify every generation shortcut. Some references include the run itself. The reference list records where each value came from.

**Incomplete** covers missing, capped, skipped or unsupported NLL measurements, missing comparisons and invalid token probabilities. For prefill, check 8K, 32K, 64K, 128K and 256K wherever the input plus eight output tokens fits the recorded context limit. Require cold and immediate replay timings, three pairs per depth and a reported reuse of nothing beyond the chat template for every cold read. A context-limit exclusion is automatic. A server error, an unsupported endpoint or absent cache counters leave a gap. A slow replay with valid evidence counts as measured. The 256K coverage check does not change the scored 8K–128K range.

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

**SparkIndex 3.0** adds nine parts into a score out of 100. The same formula applies to current and historical runs, and a test a run did not take earns nothing unless stated below. Runs from before Protocol 5 therefore score lower than they did under 2.3: they have no computer use, determinism, sampling, session, pacing, stall, retention or energy results.

| Part | Points | What earns them |
|---|---:|---|
| Quality | 16 | 10 for RigMark Quality work checks, 2.5 for finishing them quickly, 3.5 for decode completion gates |
| Computer use | 12 | 6 for finding things on screen, 4 for multi-step desktop tasks, 2 for eight images at once |
| Fidelity | 18 | 7 for two-hop retrieval, 4 for prompt NLL, 4 for repeatable output, 3 for stock sampling |
| Concurrency | 12 | 6 for short bursts of up to 64 requests, 6 for 32 and 64 long sessions |
| Smoothness | 12 | 4 for staggered C4, 4 for staying responsive during a 131K prompt, 4 for mixed arrivals |
| Long prompts | 12 | 5 for new prompts from 8K to 1M, 3 for immediate replays, 4 for keeping 192 sessions cached |
| Decode | 4 | Single-request speed, as the geometric mean of code, prose and structured output |
| Energy | 6 | [System-wide energy per output token](#measure-energy-and-heat) |
| Compliance | 8 | The share of API and feature checks that pass. Without that lane, the share of features verified in the capability review |

Speed and energy are scored against the best run in the same model family, and stalls and pacing against fixed targets. A concurrency sweep that stops at eight requests can earn at most 45% of the six burst points.

**Task timing.** Each of the 12 RigMark Quality tasks awards `10/12` points for passing its work checks, even if the conversation times out. A passing task that finishes with a valid positive wall time also earns `(2.5/12) × min(1, median seconds / run seconds)`. Wall time includes grading. Failures, unfinished conversations and missing timings earn zero speed points. Missing tasks earn no points. A fast failure cannot improve the score.

For each task we take the median of successful finishers within the same model family and hardware tier. A sole successful finisher gets full speed credit. A run taking twice the median earns half speed credit. We pool clock settings and reasoning efforts. Each package contributes at most one run.

The builder first selects one run per package with full speed credit for each timed pass. It uses those task medians to select the best runs again, then recalculates the published medians and serving references from the selected runs. Archived runs use the same references without contributing to them. If no current run finished a task successfully, a timed pass in history gets full speed credit.

**Other scoring rules.** Prefix replay scales continuously on a log scale from `0/3` at `1.0×` speedup up to full `3/3` at `min(30×, cold_ttft / 0.25s)` so fast cold-prefill engines do not hit a cliff just above `0.25s`, and equal one-decimal display scores break table/chart ordering ties by unrounded `total_exact` rather than run ID (while still sharing their place). Serving precision never selects a scoring reference, determines C4 behavior or adds a penalty. If the runner reports a C4 transport error, the original receipt retains the failure. The failed requests earn no C4 points and cannot set the speed reference.

- **Retrieval, 7 points.** The seeded two-hop queries test exact answers. Multiply the pass fraction by 7 and by the depth-coverage factor `0.75 + 0.25 × fraction of the seven depths run`.
- **Prompt NLL, 4 points.** Score the 46 short chunks and the contiguous long document separately, at 2 points each. Skip the first 32 tokens of each prompt. Divide summed negative log probabilities by the number of scored tokens. Lower mean NLL means the endpoint assigned greater geometric mean probability to the observed tokens. It cannot establish full-distribution agreement, generated quality or which part of the serving stack caused a difference.

For each bucket, use the signed difference `Δ = run NLL − reference NLL` in nats per token, with the published four-decimal inputs. The score is `2 × max(0, 1 − max(0, Δ − 0.015) / 0.120)`, multiplied by the fraction of finite values. The 0.015 tolerance is a scoring choice. Full credit extends through +0.015, and +0.135 or higher earns zero. Lower NLL receives full credit with no bonus. The table shows the largest signed difference available. Open a run to see both buckets.

An unavailable, capped or unreferenced bucket gets the same **0.9/2 allowance** for everyone. This is a scoring convention, never a measurement. Check coverage before comparing totals. Compare short with short. A combined NLL across both buckets is incomparable to a short-only mean. Match tokenizer, special tokens, context, task budget and request settings for a controlled comparison. The server may compute prompt logprobs on a different path from decode.

[The reference manifest](leaderboard/nll_references.json) preserves the published per-model and per-bucket medians at [c3a3aa0](https://github.com/Enntity/sparkmodelbench/tree/c3a3aa002994528b8b03431a00f8edee27a8627c). The previous method selected lossless rows, then calibrated rows, then observed rows. The manifest records the actual contributors, including historical versions. Some references include the run itself or only a single observation. They are historical comparisons, with no independent accuracy guarantee. The builder checks the frozen corpus, prefix skip and source medians. New runs cannot move these values. To add or replace a reference, publish the source run IDs and matching protocol, reproduce the median, and review the score impact separately. C4 uses the same measured cohort as its wall-time comparison. At least half of that cohort must have no visible gap measurement and at least 90% token completion to use the always-thinking formula.

**Grader corrections** require a documented grader error and per-task evidence. Both raw and reviewed counts stay visible, and the original receipts are never changed. There are two kinds.

**Protocol 4 regrades** apply to protocol 2 and 3 runs that published their quality receipts and gain a task. The tasks, files and tools are the same in all three protocols, so [`leaderboard/regrade.py`](leaderboard/regrade.py) can rebuild each submission from its recorded tool calls and run the new checks on all 12 tasks. The builder verifies that every reviewed task matches a published receipt. Tasks that timed out or hit the output cap can pass but still earn no speed credit. A regrade changes only the checks. Protocol 2 runs were still made with its 8,192-token output cap, which the runner did not enforce on servers that ignored it. To check a regrade, run `python3 leaderboard/regrade.py leaderboard/runs/RUN` and look for changes in `quality_review.json`.

**Literal model names.** The [earlier pinned grader](https://github.com/Enntity/rigmark-quality/blob/452be9d2a9bb19c1085b8048991f6263df9f1b5f/quality_suite/cli.py#L264-L266) rewrites the literal model ID `glm-5.3-flash` to an NVIDIA checkpoint. If every observed ID equals the requested literal ID, reviewers can verify the complete receipts and supply [the checks, turn counts and receipt hashes](leaderboard/runs/glm-kindlingai-gr8-v120/quality_review.json). Only tasks passing every check count. Empty responses and actual ID mismatches are ineligible.
