# Five engines on the same four Sparks, first Protocol 5 lanes

Matched records for reviewing the lanes proposed in #206. These are not ranked entries: nothing here is under `leaderboard/runs/`, and no score is given.

All five served `deepseek-ai/DeepSeek-V4.1-Flash-1214` at `8108c1f477ea` on the same four DGX Sparks (switchless ring, 64 KiB kernel 7.0.0-1019, GPU clocks uncapped), one after another on 24 December 2026, with the same prompts, limits and client. Each engine ran **once**, so small differences mean little. The runs were made by the author of spark-ds41f, one of the five.

> **Please don't post the candidate-89 numbers.** [candidate-89](https://github.com/christopherowen/spark-ds41f/releases/tag/candidate-89) is a pre-release of spark-ds41f, and its numbers can change before release. They are here only for reviewing the new lanes. Please don't quote, chart or share them anywhere else until the release that contains it is out. Numbers measured on a full spark-ds41f release are welcome at any time.

## Results

| | spark-ds41f candidate-89 | SparkSeek v0.7.0 | ds41-fast v0.18.0 | ALDRISE v2.0.1 | MiaAI dsgb10 v1.9.1 |
|---|---:|---:|---:|---:|---:|
| Quality tasks | 11/12 (8) | 11/12 | 11/12 | 12/12 | 10/12 |
| Computer use | 16/18 | 18/18 | 17/18 | 0/18 (7) | vision off (6) |
| Mean NLL, 54,957 tokens | 0.87036 | 0.87171 | 0.87145 | 0.87201 | no endpoint (2) |
| Needles to 256K, at 512K | 30/30, 5/6 | 30/30, 5/6 | 30/30, 5/6 | 30/30, 0/6 (3) | 30/30, 5/6 |
| Decode, code / prose / structured (tok/s) | 133 / 87 / 179 | 127 / 82 / 172 | 135 / 85 / 188 | 114 / 84 / 117 | 143 / 96 / 183 |
| 1 at once (tok/s) | 116 | 96 | 99 | 98 | 101 |
| 8 at once (tok/s) | 308 | 269 | 302 | 284 | 222 |
| 16 at once (tok/s) | 447 | 345 | 408 | 257 | 261 |
| 32 at once (tok/s) | 600 | 317 | 532 | 245 | 261 |
| 64 at once (tok/s) | 554 | 304 | 701 | 248 | 269 |
| Cold prefill, 32K (tok/s) | 17,598 | 16,989 | 17,188 | failed (1) | no endpoint (2) |
| Cold prefill, 512K (tok/s) | 17,659 | 16,537 | 17,225 | failed (1) | no endpoint (2) |
| Staggered C4, median wall (s) | 13.4 | 14.6 | 13.4 | 14.5 | 24.2 |
| Staggered C4, longest gap (s) | 0.20 | 1.12 | 1.17 | 1.04 | 0.09 |
| 192-session replay, first token cold / replayed (s) | 9.8 / 0.4 | 10.3 / 10.5 | 9.9 / 9.9 | 10.5 / 10.3 | stopped (4) |
| API checks | 11/11 | 11/11 | 10/11 | not run (5) | not measured (4) |

Quality used Protocol 4's limits (300 s and 16,384 output tokens per task), not the larger ones in #206.

1. **Our client's format, not a speed result.** ALDRISE v2.0.1 answers HTTP 400 to a prompt sent as token IDs when a space follows `"prompt":`, which is how Python writes JSON. This stopped the prefill lane and the long prompt in the interference lane.
2. This release has no `/v1/completions`, which the exact-depth prefill and NLL lanes need.
3. The 512K needles are about 289,000 tokens and were refused with HTTP 400. That fits this release's default limit of 270,336 tokens. The `context_limit` of 1,048,576 in this record is therefore wrong for what was served.
4. One of the four Sparks dropped out during the 192-session test, and the engine stopped; requests failed from the 110th session on. **We have not established why, and a fault in that Spark is not ruled out.** Its memory log ends early, with 2.0 GiB free at the lowest point. The API checks then ran against a stopped server, so the 0/11 in the record says nothing about the engine.
5. The benchmark client stopped before this lane began. The server was idle and healthy.
6. We started this engine with vision off, because our hosts lacked the Python packages it needs. All 18 image requests were refused. The 0/18 in the record is our setup.
7. Every request was answered, but no task passed. We have not established why, including whether the images reached the model.
8. The failed task, `statement-redact`, ended in an HTTP 500 from our own engine. In the other three failures of that task the model ran out of output tokens.

## Smoothness and determinism, from the first version of these lanes

| | spark-ds41f candidate-89 | SparkSeek v0.7.0 | ds41-fast v0.18.0 | ALDRISE v2.0.1 | MiaAI dsgb10 v1.9.1 |
|---|---:|---:|---:|---:|---:|
| Long prompt, first token (s) | 28 | 126 | 49 | refused, HTTP 400 (1) | 181 |
| p99 gap in the 16 streams (s) | 0.42 | 0.28 | 0.12 | 0.10 (not valid) | 0.12 |
| Short probes, median first token (s) | 0.6 | 106.6 | 1.9 | 129.1 (not valid) | 1.4 |
| Mixed arrivals, requests meeting every target | 0/169 | 0/169 | 0/169 | 0/169 | 0/169 |
| Mixed arrivals, p95 first token, short / long (s) | 8.3 / 108 | 89.4 / 91 | 1.9 / 117 | 109.8 / 111 | 1.0 / 214 |
| Mixed arrivals, p99 stream gap (ms) | 459 | 1,137 | 997 | 1,069 | 99 |
| Sent over 1 s late, worst delay | 22/169, 4 s | 98/169, 104 s | 120/169, 69 s | 94/169, 110 s | 125/169, 540 s |
| Determinism: repeat, batch, prefix | 4/4, 6/6, 4/4 | 0/4, 0/6, 0/4 | 4/4, 6/6, 4/4 | 0/4, 0/6, 0/4 | 4/4, 5/6, 0/4 |

The reviewer's comments on #206 apply to these figures, and #206 has since changed the lanes. They are here as test cases, not as results to rank:

- **A refused long prompt.** ALDRISE's long prompt failed both times, yet the first version still reported a gap and probe times. They describe 16 streams running alone.
- **Full slots.** The lane holds 16 streams open. SparkSeek was started with 16 slots and ALDRISE with 8, so their probes waited for a slot.
- **Client queueing.** The client had 64 workers, so requests waited unseen once all were busy. The first-token times leave that wait out. The last-but-one row estimates it by replaying each record's schedule and request times through 64 workers.
- **Gaps** are between streamed chunks, reasoning included. A chunk can hold several tokens.
- **Determinism** compared reasoning and answer together, and counted a cache hit the engine did not report as a mismatch.

The names of the gap fields also changed, so the board builder in #206 does not read these lanes from these records.

## What ran

| Folder | Build | Requests at once |
|---|---|---:|
| `spark-ds41f-candidate-89` | [christopherowen/spark-ds41f, candidate-89](https://github.com/christopherowen/spark-ds41f/releases/tag/candidate-89) | 32 |
| `enntity-sparkseek-v070` | Enntity/sparkseek v0.7.0, `be808df1c6` | 16 |
| `knapcio-ds41-fast-v0180` | knapcio/ds41-fast v0.18.0, `45a2f1b4c0` | 64 |
| `aldrise-v201` | Aldrise/aldrise-dsv41-spark v2.0.1, `4a33fee176` | 8 |
| `miaai-dsgb10-v191` | MiaAI-Lab/DeepSeek-V4.1-Flash-1214-4x-DGX-Sparks v1.9.1, `42bba0ee57` | 16 |

**candidate-89 is a pre-release.** Its numbers are not release-qualified, and its image is not published, so it would not qualify for the board. The other builds are the versions we had that day; some have newer releases.

Each folder holds the benchmark's own output with its `SHA256SUMS`, plus our log of free memory per Spark (`mem_telemetry.json`). Settings, image digests and start-up times are under `appliance` and `boot_times` in `result.json`.

One label was corrected by hand; nothing else was edited. ALDRISE's `result.json` and `CARD.md` first said that the API checks hung for over two hours. That was wrong (note 5). The first version is in `aldrise-v201/as-first-recorded/`.

The records name benchmark commit `fec85e3`, but the new lanes were uncommitted at the time. `benchmark-code.patch` applied to `fec85e3` gives the exact code that ran.
