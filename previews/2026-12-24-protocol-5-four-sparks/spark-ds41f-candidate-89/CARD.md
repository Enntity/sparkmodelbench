# deepseek-v4.1-flash · SparkModelBench

4x NVIDIA DGX Spark (GB10, 128 GB unified memory each, 512 GB total, 64K page kernel 7.0.0-1019-nvidia-64k) · christopherowen/spark-ds41f candidate-89 (commit 8c6383c8e, image spark-ds41f:exp-candidate-88-performance-r9e, vLLM f07ca06331e1 + 58 patches, TileLang 0.1.16 + 23 patches, SparkNet v0.9.4 + 12 patches, default tp4-ring)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Protocol 5 organizes 15 lanes into 6 capability groups: correctness & fidelity, agents & computer use, pacing & smoothness, concurrency & throughput, long context & KV cache, and API compliance.

Comparison `tp4-ring-p5-2026-12-24` · suite `fec85e331650`

## 1. Correctness & Fidelity

*Weight/math fidelity (prompt NLL), 0.0-ULP batch & prefix invariance, and stock sampling vs. temp=0 enforcement.*

### Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29418 | 3.65 | 0 | 14.62 |
| Long 32K doc | 31,430 | 0.55310 | 1.74 | 0 | 6.03 |
| Overall | 54,957 | 0.87036 | 2.39 | 0 | 20.65 |

### Batch-invariance & temp=0 determinism

Batch size: **16** · Solo repeat exact: **4/4** · Busy-batch invariant: **6/6** (incl. long cold-prefill: **2/2**) · Cold-vs-cached prefix invariant: **4/4** (incl. partial-prefix + uncached tail: **2/2**) · Pass: **True**.

### Stock sampling (temp=1.0, top_p=1.0)

Temp=0 honored: **True** · Sampled diverse: **True** · Single-stream decode: **120.33 tok/s** · ITL p99: **34.21 ms**.

| Sampled concurrency | Aggregate tok/s | ITL p99 (ms) | Fairness |
|---:|---:|---:|---:|
| 1 | 105.53 | 32.80 | 1.00 |
| 16 | 378.96 | 113.20 | 0.99 |
| 32 | 524.48 | 149.15 | 0.98 |

## 2. Agents & Computer Use

*End-to-end tool-calling agent tasks and high-res multimodal GUI computer use.*

### RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 8.90 | 1111 |
| node-idempotency | True | True | 22.90 | 3054 |
| go-worker-pool | True | True | 107.30 | 7723 |
| go-transfer-ledger | True | True | 94.40 | 7640 |
| statement-redact | False | False | 216.50 | 9319 |
| stock-transfer | True | True | 3.40 | 398 |
| payment-recovery | True | True | 5.60 | 699 |
| ticket-routing | True | True | 2.20 | 223 |
| evidence-revisions | True | True | 2.20 | 291 |
| multilingual-evidence | True | True | 2.30 | 309 |
| long-context-retrieval | True | True | 1.90 | 127 |
| security-boundary | True | True | 8.00 | 710 |

### Computer use

Resolution: **1920×1080** · Overall: **16/18** (88.9%) in 74.97 s.

| Track | Passed | Notes |
|---|---:|---|
| UI grounding | 6/6 | Single-frame pixel grounding |
| Multi-step GUI agent | 4/4 | Multi-turn screenshot + tool-call loop (10.24 s median) |
| Concurrent vision | 6/8 | 0.73 img/s (11.02 s) |

## 3. Pacing & Smoothness

*Interactive ITL p99, freeze gaps, jitter, SLO goodput, and prefill-decode interference.*

### Interactive pacing & smoothness (Poisson)

Rate: **1.5 req/s** · Measured: **169/169** · SLO goodput: **0.0%**.

| Metric | Value |
|---|---:|
| ITL p50 / p95 / p99 (ms) | 255.51 / 408.74 / 458.75 |
| Max freeze gap (s) | 0.52 |
| Jitter ratio (p99 / p50) | 1.80× |
| Smooth chunks (<=50 ms) | 1.3% |
| Stream fairness (Jain) | 0.84 |
| TTFT p50 / p95 (s) | 4.95 / 105.25 |

### Long-prefill interference & tail stall

Active decode streams: **16** · Cold prefill depth: **131,072** tokens.

| Metric | Value |
|---|---:|
| Decode p99 stall (s) | 0.42 |
| Decode max stall (s) | 0.44 |
| Short probe TTFT p50 (s) | 0.62 |
| Short probe TTFT p95 (s) | 0.73 |
| Cold prefill TTFT (s) | 28.08 |

### SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 13.33 | 1.04, 1.38, 1.74, 2.13 | 0.20 | True |
| 1 | 13.29 | 1.04, 1.38, 1.73, 2.13 | 0.19 | True |
| 2 | 13.36 | 1.04, 1.37, 1.72, 2.12 | 0.19 | True |
| 3 | 13.64 | 1.04, 1.36, 1.72, 2.10 | 0.20 | True |

Median measured wall time **13.36 s**.

## 4. Concurrency & Throughput

*Single-stream decode, C1–C64 burst saturation, and 32/64 multi-turn long-context sessions.*

### RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 133.34 | 38.67 | 5128 | 5/5 |
| prose | 87.13 | 19.81 | 1707 | 5/5 |
| structured | 178.95 | 4.02 | 684 | 5/5 |

### RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 116.06 | 128.31 | 0.23 |
| 2 | 150.08 | 82.40 | 0.27 |
| 4 | 214.84 | 60.99 | 0.33 |
| 8 | 307.60 | 44.65 | 0.42 |
| 16 | 447.32 | 31.26 | 0.65 |
| 32 | 600.05 | 21.83 | 1.27 |
| 64 | 553.75 | 19.32 | 5.74 |

### High-concurrency multi-turn sessions (32 / 64)

| Sessions | Completion | Aggregate tok/s | TTFT p50 (s) | TTFT p95 (s) | ITL p99 (ms) | Max gap (s) | Fairness | Wall (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 32 | 100.0% | 216.71 | 2.31 | 51.11 | 368.49 | 0.39 | 0.86 | 68.85 |
| 64 | 100.0% | 338.82 | 1.24 | 64.19 | 314.35 | 0.43 | 0.92 | 88.07 |

## 5. Long Context & KV Cache

*1M prefill scaling, 16K–1M 2-hop recall, and >25M multi-session KV / NVMe offload retention.*

### RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.58 | 14,173.92 | 0.04 | 194,528.88 | zero cached tokens reported |
| 32768 | 1.86 | 17,598.27 | 0.05 | 675,628.87 | zero cached tokens reported |
| 65536 | 3.60 | 18,187.20 | 0.05 | 1,235,316.29 | zero cached tokens reported |
| 131072 | 7.16 | 18,314.40 | 0.06 | 2,141,209.53 | zero cached tokens reported |
| 262144 | 14.41 | 18,196.85 | 0.08 | 3,360,045.12 | zero cached tokens reported |
| 524288 | 29.69 | 17,658.66 | 0.12 | 4,449,680.04 | zero cached tokens reported |

Outside the declared context limit including output reserve: 1048576.

### Enntity · long-context 2-hop needles

Overall: **35/36** (97.22%) in 129.62 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 6.09 |
| 32768 | 19,115 | 6/6 | 7.73 |
| 65536 | 38,155 | 6/6 | 11.45 |
| 131072 | 72,325 | 6/6 | 16.91 |
| 262144 | 144,575 | 6/6 | 26.48 |
| 524288 | 289,075 | 5/6 | 60.96 |
| 1048576 | — | skipped (context limit (1048576) including output reserve) | — |

### Multi-session KV retention & NVMe offload

Sessions warmed: **192** × **131,072** tokens (working set **32,360,640** tokens).

| Metric | Value |
|---|---:|
| Replay cache hit rate | 99.8% |
| Cold TTFT median (s) | 9.77 |
| Replay TTFT median (s) | 0.43 |
| Replay speedup | 22.56× |
| Exact cold-vs-replay parity | 100.0% |

## 6. API & Feature Compliance

*Live OpenAI & agent API surface verification (vision, tools, streaming tools, reasoning, 1M context, schema, cache counters).*

### API & full-feature compliance

Passed: **11/11** (100.0%).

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
| cached_tokens | pass |

## Operations & Extra Features

*Unscored operational metadata: startup times and additional stack capabilities.*

### Boot times

| Mode | Seconds |
|---|---:|
| Cold boot | 1,093.50 |
| Warm boot | 106.52 |

Note: Default tp4-ring config; full 4-node reboot between cold and warm boot

### Extra features supported

- **Switchless multi-node**
- **NVMe KV offload**
- **Session resumption on restart**
- **No-restart abliteration / per-request steering**
- **Fine-tuning**
