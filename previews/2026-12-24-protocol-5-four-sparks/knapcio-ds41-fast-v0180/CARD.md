# deepseek-v4.1-flash-1214 · SparkModelBench

4x NVIDIA DGX Spark (GB10, 128 GB unified memory each, 512 GB total, 64K page kernel 7.0.0-1019-nvidia-64k) · knapcio/ds41-fast v0.18.0 (commit 45a2f1b4c0, CUDA 13.0.88 build with dgx-spark-networking v0.8.0, default TP=4 switchless ring)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Protocol 5 organizes 15 lanes into 6 capability groups: correctness & fidelity, agents & computer use, pacing & smoothness, concurrency & throughput, long context & KV cache, and API compliance.

Comparison `tp4-ring-p5-2026-12-24` · suite `fec85e331650`

## 1. Correctness & Fidelity

*Weight/math fidelity (prompt NLL), 0.0-ULP batch & prefix invariance, and stock sampling vs. temp=0 enforcement.*

### Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29618 | 3.66 | 0 | 16.39 |
| Long 32K doc | 31,430 | 0.55353 | 1.74 | 0 | 5.06 |
| Overall | 54,957 | 0.87145 | 2.39 | 0 | 21.45 |

### Batch-invariance & temp=0 determinism

Batch size: **16** · Solo repeat exact: **4/4** · Busy-batch invariant: **6/6** (incl. long cold-prefill: **2/2**) · Cold-vs-cached prefix invariant: **4/4** (incl. partial-prefix + uncached tail: **2/2**) · Pass: **True**.

### Stock sampling (temp=1.0, top_p=1.0)

Temp=0 honored: **True** · Sampled diverse: **True** · Single-stream decode: **120.22 tok/s** · ITL p99: **39.84 ms**.

| Sampled concurrency | Aggregate tok/s | ITL p99 (ms) | Fairness |
|---:|---:|---:|---:|
| 1 | 109.15 | 37.13 | 1.00 |
| 16 | 373.95 | 120.71 | 0.99 |
| 32 | 483.82 | 163.75 | 0.99 |

## 2. Agents & Computer Use

*End-to-end tool-calling agent tasks and high-res multimodal GUI computer use.*

### RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.90 | 1273 |
| node-idempotency | True | True | 18.40 | 2474 |
| go-worker-pool | True | True | 75.10 | 6704 |
| go-transfer-ledger | True | True | 63.40 | 5568 |
| statement-redact | False | False | 144.60 | 16916 |
| stock-transfer | True | True | 3.50 | 386 |
| payment-recovery | True | True | 6.20 | 726 |
| ticket-routing | True | True | 2.40 | 199 |
| evidence-revisions | True | True | 2.20 | 258 |
| multilingual-evidence | True | True | 2.70 | 308 |
| long-context-retrieval | True | True | 1.80 | 98 |
| security-boundary | True | True | 6.70 | 631 |

### Computer use

Resolution: **1920×1080** · Overall: **17/18** (94.4%) in 73.66 s.

| Track | Passed | Notes |
|---|---:|---|
| UI grounding | 6/6 | Single-frame pixel grounding |
| Multi-step GUI agent | 4/4 | Multi-turn screenshot + tool-call loop (9.38 s median) |
| Concurrent vision | 7/8 | 0.62 img/s (12.80 s) |

## 3. Pacing & Smoothness

*Interactive ITL p99, freeze gaps, jitter, SLO goodput, and prefill-decode interference.*

### Interactive pacing & smoothness (Poisson)

Rate: **1.5 req/s** · Measured: **169/169** · SLO goodput: **0.0%**.

| Metric | Value |
|---|---:|
| ITL p50 / p95 / p99 (ms) | 200.81 / 368.61 / 996.90 |
| Max freeze gap (s) | 1.72 |
| Jitter ratio (p99 / p50) | 4.96× |
| Smooth chunks (<=50 ms) | 0.1% |
| Stream fairness (Jain) | 0.86 |
| TTFT p50 / p95 (s) | 1.17 / 111.82 |

### Long-prefill interference & tail stall

Active decode streams: **16** · Cold prefill depth: **131,072** tokens.

| Metric | Value |
|---|---:|
| Decode p99 stall (s) | 0.12 |
| Decode max stall (s) | 0.23 |
| Short probe TTFT p50 (s) | 1.92 |
| Short probe TTFT p95 (s) | 2.80 |
| Cold prefill TTFT (s) | 49.15 |

### SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 13.55 | 1.08, 1.16, 1.27, 1.39 | 1.17 | True |
| 1 | 13.87 | 1.07, 1.15, 1.27, 1.39 | 1.17 | True |
| 2 | 13.25 | 1.08, 1.16, 1.26, 1.38 | 1.16 | True |
| 3 | 13.39 | 1.07, 1.15, 1.26, 1.37 | 1.17 | True |

Median measured wall time **13.39 s**.

## 4. Concurrency & Throughput

*Single-stream decode, C1–C64 burst saturation, and 32/64 multi-turn long-context sessions.*

### RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 134.85 | 39.59 | 5310 | 5/5 |
| prose | 84.88 | 21.08 | 1820 | 5/5 |
| structured | 187.98 | 3.87 | 689 | 5/5 |

### RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 98.50 | 106.93 | 0.21 |
| 2 | 132.68 | 73.01 | 0.26 |
| 4 | 203.40 | 55.73 | 0.35 |
| 8 | 302.22 | 41.56 | 0.35 |
| 16 | 407.53 | 28.21 | 0.45 |
| 32 | 531.98 | 18.06 | 0.88 |
| 64 | 700.55 | 12.15 | 1.34 |

### High-concurrency multi-turn sessions (32 / 64)

| Sessions | Completion | Aggregate tok/s | TTFT p50 (s) | TTFT p95 (s) | ITL p99 (ms) | Max gap (s) | Fairness | Wall (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 32 | 100.0% | 217.91 | 2.02 | 29.47 | 1,043.52 | 1.53 | 0.96 | 68.10 |
| 64 | 100.0% | 195.64 | 8.84 | 61.47 | 1,189.99 | 2.37 | 0.90 | 150.96 |

## 5. Long Context & KV Cache

*1M prefill scaling, 16K–1M 2-hop recall, and >25M multi-session KV / NVMe offload retention.*

### RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.65 | 12,607.46 | 0.00 | 2,164,332.89 | zero cached tokens reported |
| 32768 | 1.91 | 17,187.56 | 0.01 | 6,261,800.12 | zero cached tokens reported |
| 65536 | 3.67 | 17,872.97 | 0.01 | 10,198,568.32 | zero cached tokens reported |
| 131072 | 7.25 | 18,065.27 | 0.01 | 14,901,318.78 | zero cached tokens reported |
| 262144 | 14.67 | 17,865.08 | 0.01 | 24,102,979.04 | zero cached tokens reported |
| 524288 | 30.44 | 17,224.71 | 0.02 | 28,155,738.14 | zero cached tokens reported |

Outside the declared context limit including output reserve: 1048576.

### Enntity · long-context 2-hop needles

Overall: **35/36** (97.22%) in 139.92 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 7.59 |
| 32768 | 19,115 | 6/6 | 10.66 |
| 65536 | 38,155 | 6/6 | 13.11 |
| 131072 | 72,325 | 6/6 | 16.49 |
| 262144 | 144,575 | 6/6 | 27.17 |
| 524288 | 289,075 | 5/6 | 64.90 |
| 1048576 | — | skipped (context limit (1048576) including output reserve) | — |

### Multi-session KV retention & NVMe offload

Sessions warmed: **192** × **131,072** tokens (working set **32,360,640** tokens).

| Metric | Value |
|---|---:|
| Replay cache hit rate | 0.0% |
| Cold TTFT median (s) | 9.87 |
| Replay TTFT median (s) | 9.88 |
| Replay speedup | 1.00× |
| Exact cold-vs-replay parity | 0.0% |

## 6. API & Feature Compliance

*Live OpenAI & agent API surface verification (vision, tools, streaming tools, reasoning, 1M context, schema, cache counters).*

### API & full-feature compliance

Passed: **10/11** (90.9%).

| Check | Result |
|---|---|
| text | pass |
| chat | pass |
| tools | pass |
| streaming_tools | pass |
| reasoning | pass |
| thinking_toggle | pass |
| vision | pass |
| context | pass |
| structured | pass |
| completions | pass |
| cached_tokens | fail |

## Operations & Extra Features

*Unscored operational metadata: startup times and additional stack capabilities.*

### Boot times

| Mode | Seconds |
|---|---:|
| Cold boot | 95.38 |
| Warm boot | 81.15 |

Note: Default tp4-ring config (CUDA 13.0.88 + sparknet v0.8.0); full 4-node reboot between cold and warm boot

### Extra features supported

- **Switchless multi-node**
- **Anthropic Messages API**
- **OpenResponses / CustomTool**
