# qwen3.8-27b · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · 0xBakeer 4-bit DGX Spark recipe 0037fb19c3d7c4b3c240208c0d6cea41ad17395f, vLLM v0.27.1

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `bakeer-27b-vllm-dspark7-tp1` · suite `ff4a2cf93328`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 62.40 | 1625 |
| node-idempotency | False | True | 99.90 | 3437 |
| go-worker-pool | False | False | 316.20 | 289 |
| go-transfer-ledger | False | False | 254.10 | 8369 |
| statement-redact | False | False | 194.30 | 8405 |
| stock-transfer | True | True | 19.60 | 464 |
| payment-recovery | True | True | 29.40 | 694 |
| ticket-routing | True | True | 14.80 | 319 |
| evidence-revisions | True | True | 15.60 | 296 |
| multilingual-evidence | True | True | 16.50 | 315 |
| long-context-retrieval | True | True | 28.80 | 341 |
| security-boundary | False | True | 29.00 | 661 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.35346 | 3.87 | 0 | 22.00 |
| Long 32K doc | 31,466 | 0.62369 | 1.87 | 0 | 43.03 |
| Overall | 55,671 | 0.94098 | 2.56 | 0 | 65.03 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 989.63 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 63.23 |
| 32768 | 38,171 | 6/6 | 119.09 |
| 65536 | 76,251 | 6/6 | 254.82 |
| 131072 | 144,591 | 6/6 | 552.49 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 36.17 | 97.58 | 3548 | 5/5 |
| prose | 15.40 | 97.61 | 1485 | 5/5 |
| structured | 53.01 | 20.25 | 1068 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 21.43 | 21.94 | 0.42 |
| 2 | 39.24 | 20.72 | 0.53 |
| 4 | 68.40 | 18.16 | 0.63 |
| 8 | 109.00 | 15.28 | 0.97 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 117.10 | 55.35, 81.83, 82.83, 82.13 | 17.62 | True |
| 1 | 117.11 | 55.08, 81.56, 82.57, 81.73 | 17.65 | True |
| 2 | 126.25 | 55.13, 81.62, 88.01, 88.11 | 17.66 | True |
| 3 | 118.18 | 56.78, 83.24, 84.20, 83.40 | 17.32 | True |

Median measured wall time **118.18 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 4.91 | 1,669.71 | 1.85 | 4,421.45 | unverified |
| 32768 | 41.62 | 787.34 | 2.33 | 14,089.39 | unverified |
| 65536 | 91.16 | 718.93 | 2.92 | 22,420.04 | unverified |
| 131072 | 220.03 | 595.69 | 3.91 | 33,556.99 | unverified |

Outside the declared context limit including output reserve: 262144.
