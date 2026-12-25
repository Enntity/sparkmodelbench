# deepseek-v4.1-flash-1214 · SparkModelBench

4x NVIDIA DGX Spark (GB10, 128 GB unified memory each, 512 GB total, 64K page kernel 7.0.0-1019-nvidia-64k) · Aldrise/aldrise-dsv41-spark v2.0.1 (commit 4a33fee176, CUDA 13.0.88 build, configs/golden_w72_flags.json strict native default)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Protocol 5 organizes 15 lanes into 6 capability groups: correctness & fidelity, agents & computer use, pacing & smoothness, concurrency & throughput, long context & KV cache, and API compliance.

Comparison `tp4-ring-p5-2026-12-24` · suite `fec85e331650`

## 1. Correctness & Fidelity

*Weight/math fidelity (prompt NLL), 0.0-ULP batch & prefix invariance, and stock sampling vs. temp=0 enforcement.*

### Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29602 | 3.65 | 0 | 13.57 |
| Long 32K doc | 31,430 | 0.55461 | 1.74 | 0 | 3.96 |
| Overall | 54,957 | 0.87201 | 2.39 | 0 | 17.54 |

### Batch-invariance & temp=0 determinism

Batch size: **16** · Solo repeat exact: **0/4** · Busy-batch invariant: **0/6** (incl. long cold-prefill: **0/2**) · Cold-vs-cached prefix invariant: **0/4** (incl. partial-prefix + uncached tail: **0/2**) · Pass: **False**.

### Stock sampling (temp=1.0, top_p=1.0)

Temp=0 honored: **True** · Sampled diverse: **True** · Single-stream decode: **104.55 tok/s** · ITL p99: **82.73 ms**.

| Sampled concurrency | Aggregate tok/s | ITL p99 (ms) | Fairness |
|---:|---:|---:|---:|
| 1 | 84.59 | 54.39 | 1.00 |
| 16 | 239.23 | 199.11 | 0.99 |
| 32 | 235.11 | 197.96 | 0.99 |

## 2. Agents & Computer Use

*End-to-end tool-calling agent tasks and high-res multimodal GUI computer use.*

### RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.30 | 1011 |
| node-idempotency | True | True | 17.60 | 1921 |
| go-worker-pool | True | True | 77.20 | 6152 |
| go-transfer-ledger | True | True | 75.70 | 5813 |
| statement-redact | True | True | 174.90 | 17728 |
| stock-transfer | True | True | 3.80 | 380 |
| payment-recovery | True | True | 6.20 | 672 |
| ticket-routing | True | True | 2.30 | 197 |
| evidence-revisions | True | True | 2.40 | 259 |
| multilingual-evidence | True | True | 3.00 | 305 |
| long-context-retrieval | True | True | 1.90 | 93 |
| security-boundary | True | True | 6.50 | 551 |

### Computer use

Resolution: **1920×1080** · Overall: **0/18** (0.0%) in 192.20 s.

| Track | Passed | Notes |
|---|---:|---|
| UI grounding | 0/6 | Single-frame pixel grounding |
| Multi-step GUI agent | 0/4 | Multi-turn screenshot + tool-call loop (— s median) |
| Concurrent vision | 0/8 | 0.65 img/s (12.24 s) |

## 3. Pacing & Smoothness

*Interactive ITL p99, freeze gaps, jitter, SLO goodput, and prefill-decode interference.*

### Interactive pacing & smoothness (Poisson)

Rate: **1.5 req/s** · Measured: **169/169** · SLO goodput: **0.0%**.

| Metric | Value |
|---|---:|
| ITL p50 / p95 / p99 (ms) | 80.44 / 284.38 / 1,069.31 |
| Max freeze gap (s) | 1.10 |
| Jitter ratio (p99 / p50) | 13.29× |
| Smooth chunks (<=50 ms) | 0.1% |
| Stream fairness (Jain) | 0.93 |
| TTFT p50 / p95 (s) | 101.63 / 110.55 |

### Long-prefill interference & tail stall

Active decode streams: **16** · Cold prefill depth: **131,072** tokens.

| Metric | Value |
|---|---:|
| Decode p99 stall (s) | 0.10 |
| Decode max stall (s) | 0.21 |
| Short probe TTFT p50 (s) | 129.08 |
| Short probe TTFT p95 (s) | 132.73 |
| Cold prefill TTFT (s) | — |

### SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 14.62 | 1.10, 1.15, 1.21, 1.27 | 1.08 | True |
| 1 | 14.51 | 0.96, 0.98, 0.99, 1.00 | 1.03 | True |
| 2 | 14.25 | 0.96, 0.99, 1.00, 1.00 | 1.02 | True |
| 3 | 14.60 | 0.96, 0.98, 0.99, 1.00 | 1.04 | True |

Median measured wall time **14.51 s**.

## 4. Concurrency & Throughput

*Single-stream decode, C1–C64 burst saturation, and 32/64 multi-turn long-context sessions.*

### RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 114.20 | 54.51 | 6277 | 5/5 |
| prose | 83.55 | 20.82 | 1679 | 5/5 |
| structured | 116.81 | 6.11 | 687 | 5/5 |

### RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 97.74 | 106.56 | 0.23 |
| 2 | 125.47 | 68.44 | 0.32 |
| 4 | 186.74 | 51.06 | 0.34 |
| 8 | 283.96 | 37.70 | 0.42 |
| 16 | 256.60 | 34.33 | 3.60 |
| 32 | 245.47 | 32.46 | 12.37 |
| 64 | 247.75 | 32.44 | 29.77 |

### High-concurrency multi-turn sessions (32 / 64)

| Sessions | Completion | Aggregate tok/s | TTFT p50 (s) | TTFT p95 (s) | ITL p99 (ms) | Max gap (s) | Fairness | Wall (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 32 | 100.0% | 134.28 | 41.33 | 45.30 | 975.48 | 0.99 | 0.97 | 110.50 |
| 64 | 100.0% | 135.07 | 93.39 | 102.09 | 972.75 | 0.99 | 0.97 | 220.73 |

## 5. Long Context & KV Cache

*1M prefill scaling, 16K–1M 2-hop recall, and >25M multi-session KV / NVMe offload retention.*

### RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

### Enntity · long-context 2-hop needles

Overall: **30/36** (83.33%) in 157.40 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 8.60 |
| 32768 | 19,115 | 6/6 | 15.43 |
| 65536 | 38,155 | 6/6 | 22.52 |
| 131072 | 72,325 | 6/6 | 36.49 |
| 262144 | 144,575 | 6/6 | 74.36 |
| 524288 | — | 0/6 | 0.00 |
| 1048576 | — | skipped (context limit (1048576) including output reserve) | — |

### Multi-session KV retention & NVMe offload

Sessions warmed: **192** × **131,072** tokens (working set **32,360,640** tokens).

| Metric | Value |
|---|---:|
| Replay cache hit rate | 0.0% |
| Cold TTFT median (s) | 10.48 |
| Replay TTFT median (s) | 10.30 |
| Replay speedup | 1.02× |
| Exact cold-vs-replay parity | 0.0% |

## Operations & Extra Features

*Unscored operational metadata: startup times and additional stack capabilities.*

### Boot times

| Mode | Seconds |
|---|---:|
| Cold boot | 27.38 |
| Warm boot | 31.93 |

Note: Default strict-native tp4-ring config (configs/golden_w72_flags.json, DSV41_PF_MOE_FP4=0); full 4-node reboot between cold and warm boot

### Extra features supported

- **Switchless multi-node**
- **Anthropic Messages API**

**prefill harness error** — HTTP Error 400: Bad Request
**compliance harness error** — hung >2h during compliance lane probes (killed after SSH timeout)
