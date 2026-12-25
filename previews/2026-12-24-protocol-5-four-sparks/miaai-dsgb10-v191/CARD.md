# DeepSeek-V4.1-Flash-1214 · SparkModelBench

4x NVIDIA DGX Spark (GB10, 128 GB unified memory each, 512 GB total, 64K page kernel 7.0.0-1019-nvidia-64k) · MiaAI-Lab/DeepSeek-V4.1-Flash-1214-4x-DGX-Sparks v1.9.1 (commit 42bba0ee57, CUDA 13.0.88 build, default switchless ring ./start-switchless.sh)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Protocol 5 organizes 15 lanes into 6 capability groups: correctness & fidelity, agents & computer use, pacing & smoothness, concurrency & throughput, long context & KV cache, and API compliance.

Comparison `tp4-ring-p5-2026-12-24` · suite `fec85e331650`

## 1. Correctness & Fidelity

*Weight/math fidelity (prompt NLL), 0.0-ULP batch & prefix invariance, and stock sampling vs. temp=0 enforcement.*

### Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

Unsupported: echo: HTTP 404: Not Found; prompt_logprobs: HTTP 404: Not Found; sglang_generate: HTTP 404: Not Found.

### Batch-invariance & temp=0 determinism

Batch size: **16** · Solo repeat exact: **4/4** · Busy-batch invariant: **5/6** (incl. long cold-prefill: **1/2**) · Cold-vs-cached prefix invariant: **0/4** (incl. partial-prefix + uncached tail: **0/2**) · Pass: **False**.

### Stock sampling (temp=1.0, top_p=1.0)

Temp=0 honored: **True** · Sampled diverse: **True** · Single-stream decode: **126.81 tok/s** · ITL p99: **22.27 ms**.

| Sampled concurrency | Aggregate tok/s | ITL p99 (ms) | Fairness |
|---:|---:|---:|---:|
| 1 | 110.74 | 21.16 | 1.00 |
| 16 | 287.03 | 84.22 | 0.99 |
| 32 | 256.86 | 3,676.21 | 0.98 |

## 2. Agents & Computer Use

*End-to-end tool-calling agent tasks and high-res multimodal GUI computer use.*

### RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 7.30 | 956 |
| node-idempotency | True | True | 17.20 | 2395 |
| go-worker-pool | False | True | 79.70 | 7649 |
| go-transfer-ledger | True | True | 54.80 | 4856 |
| statement-redact | False | False | 183.20 | 23390 |
| stock-transfer | True | True | 3.20 | 389 |
| payment-recovery | True | True | 5.70 | 764 |
| ticket-routing | True | True | 1.80 | 184 |
| evidence-revisions | True | True | 2.00 | 258 |
| multilingual-evidence | True | True | 2.30 | 308 |
| long-context-retrieval | True | True | 2.00 | 128 |
| security-boundary | True | True | 6.70 | 686 |

### Computer use

Resolution: **1920×1080** · Overall: **0/18** (0.0%) in 0.01 s.

| Track | Passed | Notes |
|---|---:|---|
| UI grounding | 0/6 | Single-frame pixel grounding |
| Multi-step GUI agent | 0/4 | Multi-turn screenshot + tool-call loop (— s median) |
| Concurrent vision | 0/8 | 659.21 img/s (0.01 s) |

## 3. Pacing & Smoothness

*Interactive ITL p99, freeze gaps, jitter, SLO goodput, and prefill-decode interference.*

### Interactive pacing & smoothness (Poisson)

Rate: **1.5 req/s** · Measured: **169/169** · SLO goodput: **0.0%**.

| Metric | Value |
|---|---:|
| ITL p50 / p95 / p99 (ms) | 63.75 / 84.14 / 98.57 |
| Max freeze gap (s) | 235.98 |
| Jitter ratio (p99 / p50) | 1.55× |
| Smooth chunks (<=50 ms) | 23.8% |
| Stream fairness (Jain) | 0.25 |
| TTFT p50 / p95 (s) | 0.77 / 204.78 |

### Long-prefill interference & tail stall

Active decode streams: **16** · Cold prefill depth: **131,072** tokens.

| Metric | Value |
|---|---:|
| Decode p99 stall (s) | 0.12 |
| Decode max stall (s) | 6.20 |
| Short probe TTFT p50 (s) | 1.39 |
| Short probe TTFT p95 (s) | 2.01 |
| Cold prefill TTFT (s) | 181.08 |

### SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 24.32 | 1.15, 7.18, 13.03, 16.02 | 0.09 | True |
| 1 | 24.37 | 1.15, 7.18, 12.97, 16.01 | 0.09 | True |
| 2 | 24.18 | 1.15, 7.41, 12.87, 16.01 | 0.09 | True |
| 3 | 24.19 | 1.15, 7.17, 12.85, 16.01 | 0.09 | True |

Median measured wall time **24.19 s**.

## 4. Concurrency & Throughput

*Single-stream decode, C1–C64 burst saturation, and 32/64 multi-turn long-context sessions.*

### RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 143.13 | 38.07 | 5258 | 5/5 |
| prose | 96.39 | 23.59 | 2254 | 5/5 |
| structured | 183.46 | 3.92 | 690 | 5/5 |

### RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 101.46 | 108.64 | 0.18 |
| 2 | 137.95 | 78.02 | 0.31 |
| 4 | 183.00 | 54.12 | 0.64 |
| 8 | 222.49 | 35.61 | 1.39 |
| 16 | 260.65 | 21.37 | 2.97 |
| 32 | 260.93 | 10.38 | 3.21 |
| 64 | 269.29 | 5.08 | 6.35 |

### High-concurrency multi-turn sessions (32 / 64)

| Sessions | Completion | Aggregate tok/s | TTFT p50 (s) | TTFT p95 (s) | ITL p99 (ms) | Max gap (s) | Fairness | Wall (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 32 | 100.0% | 92.53 | 2.69 | 134.68 | 118.02 | 97.35 | 0.56 | 161.78 |
| 64 | 100.0% | 132.07 | 2.26 | 118.05 | 443.88 | 142.46 | 0.84 | 225.76 |

## 5. Long Context & KV Cache

*1M prefill scaling, 16K–1M 2-hop recall, and >25M multi-session KV / NVMe offload retention.*

### RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

### Enntity · long-context 2-hop needles

Overall: **35/36** (97.22%) in 151.06 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 5.72 |
| 32768 | 19,115 | 6/6 | 7.56 |
| 65536 | 38,155 | 6/6 | 13.76 |
| 131072 | 72,325 | 6/6 | 18.44 |
| 262144 | 144,575 | 6/6 | 31.55 |
| 524288 | 289,075 | 5/6 | 74.03 |
| 1048576 | — | skipped (context limit (1048576) including output reserve) | — |

### Multi-session KV retention & NVMe offload

Sessions warmed: **192** × **131,072** tokens (working set **18,371,405** tokens).

| Metric | Value |
|---|---:|
| Replay cache hit rate | — |
| Cold TTFT median (s) | 11.56 |
| Replay TTFT median (s) | — |
| Replay speedup | —× |
| Exact cold-vs-replay parity | 0.0% |

## 6. API & Feature Compliance

*Live OpenAI & agent API surface verification (vision, tools, streaming tools, reasoning, 1M context, schema, cache counters).*

### API & full-feature compliance

Passed: **0/11** (0.0%).

| Check | Result |
|---|---|
| text | fail |
| chat | fail |
| tools | fail |
| streaming_tools | fail |
| reasoning | fail |
| thinking_toggle | fail |
| vision | fail |
| context | fail |
| structured | fail |
| completions | fail |
| cached_tokens | fail |

## Operations & Extra Features

*Unscored operational metadata: startup times and additional stack capabilities.*

### Boot times

| Mode | Seconds |
|---|---:|
| Cold boot | 23.01 |
| Warm boot | 23.15 |

Note: Default switchless ring config (./start-switchless.sh, VISION=0 due to no host PyTorch/PyAV venv); full 4-node reboot between cold and warm boot

### Extra features supported

- **Switchless multi-node**
- **Anthropic Messages API**
- **Session resumption on restart**
- **NVMe KV offload**

**prefill harness error** — HTTP Error 404: Not Found
