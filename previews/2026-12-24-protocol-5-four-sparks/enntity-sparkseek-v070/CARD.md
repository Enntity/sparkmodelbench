# sparkseek · SparkModelBench

4x NVIDIA DGX Spark (GB10, 128 GB unified memory each, 512 GB total, 64K page kernel 7.0.0-1019-nvidia-64k) · Enntity/sparkseek v0.7.0 (commit be808df1c6, Atlas d6f367672, CUDA 13.5 SM121, default TP=4 closed RDMA ring)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Protocol 5 organizes 15 lanes into 6 capability groups: correctness & fidelity, agents & computer use, pacing & smoothness, concurrency & throughput, long context & KV cache, and API compliance.

Comparison `tp4-ring-p5-2026-12-24` · suite `fec85e331650`

## 1. Correctness & Fidelity

*Weight/math fidelity (prompt NLL), 0.0-ULP batch & prefix invariance, and stock sampling vs. temp=0 enforcement.*

### Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29367 | 3.65 | 0 | 25.04 |
| Long 32K doc | 31,430 | 0.55585 | 1.74 | 0 | 17.40 |
| Overall | 54,957 | 0.87171 | 2.39 | 0 | 42.44 |

### Batch-invariance & temp=0 determinism

Batch size: **16** · Solo repeat exact: **0/4** · Busy-batch invariant: **0/6** (incl. long cold-prefill: **0/2**) · Cold-vs-cached prefix invariant: **0/4** (incl. partial-prefix + uncached tail: **0/2**) · Pass: **False**.

### Stock sampling (temp=1.0, top_p=1.0)

Temp=0 honored: **True** · Sampled diverse: **True** · Single-stream decode: **92.54 tok/s** · ITL p99: **52.73 ms**.

| Sampled concurrency | Aggregate tok/s | ITL p99 (ms) | Fairness |
|---:|---:|---:|---:|
| 1 | 67.14 | 42.05 | 1.00 |
| 16 | 190.74 | 209.71 | 1.00 |
| 32 | 189.26 | 285.11 | 0.99 |

## 2. Agents & Computer Use

*End-to-end tool-calling agent tasks and high-res multimodal GUI computer use.*

### RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 9.50 | 1026 |
| node-idempotency | True | True | 16.60 | 1997 |
| go-worker-pool | True | True | 52.90 | 3617 |
| go-transfer-ledger | True | True | 53.30 | 4020 |
| statement-redact | False | False | 162.30 | 18335 |
| stock-transfer | True | True | 3.90 | 385 |
| payment-recovery | True | True | 6.40 | 711 |
| ticket-routing | True | True | 2.40 | 190 |
| evidence-revisions | True | True | 2.60 | 291 |
| multilingual-evidence | True | True | 3.10 | 308 |
| long-context-retrieval | True | True | 2.10 | 128 |
| security-boundary | True | True | 6.50 | 559 |

### Computer use

Resolution: **1920×1080** · Overall: **18/18** (100.0%) in 95.78 s.

| Track | Passed | Notes |
|---|---:|---|
| UI grounding | 6/6 | Single-frame pixel grounding |
| Multi-step GUI agent | 4/4 | Multi-turn screenshot + tool-call loop (14.04 s median) |
| Concurrent vision | 8/8 | 0.58 img/s (13.80 s) |

## 3. Pacing & Smoothness

*Interactive ITL p99, freeze gaps, jitter, SLO goodput, and prefill-decode interference.*

### Interactive pacing & smoothness (Poisson)

Rate: **1.5 req/s** · Measured: **169/169** · SLO goodput: **0.0%**.

| Metric | Value |
|---|---:|
| ITL p50 / p95 / p99 (ms) | 0.02 / 381.72 / 1,136.74 |
| Max freeze gap (s) | 1.15 |
| Jitter ratio (p99 / p50) | 1,136.74× |
| Smooth chunks (<=50 ms) | 57.9% |
| Stream fairness (Jain) | 0.93 |
| TTFT p50 / p95 (s) | 79.75 / 90.12 |

### Long-prefill interference & tail stall

Active decode streams: **16** · Cold prefill depth: **131,072** tokens.

| Metric | Value |
|---|---:|
| Decode p99 stall (s) | 0.28 |
| Decode max stall (s) | 1.18 |
| Short probe TTFT p50 (s) | 106.61 |
| Short probe TTFT p95 (s) | 114.39 |
| Cold prefill TTFT (s) | 126.13 |

### SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 14.57 | 1.14, 1.25, 1.36, 1.46 | 1.13 | True |
| 1 | 14.64 | 1.08, 1.17, 1.27, 1.37 | 1.12 | True |
| 2 | 14.82 | 1.08, 1.16, 1.26, 1.36 | 1.12 | True |
| 3 | 14.52 | 1.07, 1.15, 1.25, 1.36 | 1.11 | True |

Median measured wall time **14.64 s**.

## 4. Concurrency & Throughput

*Single-stream decode, C1–C64 burst saturation, and 32/64 multi-turn long-context sessions.*

### RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 127.48 | 40.42 | 5138 | 5/5 |
| prose | 82.30 | 18.58 | 1534 | 5/5 |
| structured | 172.02 | 4.18 | 686 | 5/5 |

### RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 96.18 | 103.44 | 0.19 |
| 2 | 139.51 | 79.67 | 0.24 |
| 4 | 200.13 | 54.41 | 0.31 |
| 8 | 269.20 | 38.11 | 0.43 |
| 16 | 345.40 | 23.74 | 0.75 |
| 32 | 317.44 | 21.42 | 5.41 |
| 64 | 303.82 | 19.28 | 19.00 |

### High-concurrency multi-turn sessions (32 / 64)

| Sessions | Completion | Aggregate tok/s | TTFT p50 (s) | TTFT p95 (s) | ITL p99 (ms) | Max gap (s) | Fairness | Wall (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 32 | 100.0% | 180.60 | 17.87 | 38.21 | 1,029.88 | 1.04 | 0.97 | 82.98 |
| 64 | 100.0% | 217.25 | 47.59 | 62.12 | 1,018.12 | 1.04 | 0.98 | 138.56 |

## 5. Long Context & KV Cache

*1M prefill scaling, 16K–1M 2-hop recall, and >25M multi-session KV / NVMe offload retention.*

### RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.61 | 13,395.21 | 0.01 | 1,107,775.52 | zero cached tokens reported |
| 32768 | 1.93 | 16,988.90 | 0.01 | 2,889,084.82 | zero cached tokens reported |
| 65536 | 3.77 | 17,372.87 | 0.02 | 3,979,355.15 | zero cached tokens reported |
| 131072 | 7.53 | 17,401.86 | 0.08 | 1,572,436.30 | zero cached tokens reported |
| 262144 | 15.29 | 17,144.37 | 0.16 | 1,648,041.04 | zero cached tokens reported |
| 524288 | 31.70 | 16,537.11 | 0.33 | 1,590,795.45 | zero cached tokens reported |

Outside the declared context limit including output reserve: 1048576.

### Enntity · long-context 2-hop needles

Overall: **35/36** (97.22%) in 199.64 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 6.09 |
| 32768 | 19,115 | 6/6 | 8.56 |
| 65536 | 38,155 | 6/6 | 13.03 |
| 131072 | 72,325 | 6/6 | 25.36 |
| 262144 | 144,575 | 6/6 | 30.84 |
| 524288 | 289,075 | 5/6 | 115.76 |
| 1048576 | — | skipped (context limit (1048576) including output reserve) | — |

### Multi-session KV retention & NVMe offload

Sessions warmed: **192** × **131,072** tokens (working set **32,360,640** tokens).

| Metric | Value |
|---|---:|
| Replay cache hit rate | 0.0% |
| Cold TTFT median (s) | 10.35 |
| Replay TTFT median (s) | 10.47 |
| Replay speedup | 0.99× |
| Exact cold-vs-replay parity | 0.0% |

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
| Cold boot | 81.47 |
| Warm boot | 109.85 |

Note: Default tp4-ring config (LAN bootstrap 10.0.1.71/enP7s7); full 4-node reboot between cold and warm boot

### Extra features supported

- **Switchless multi-node**
- **NVMe KV offload**
