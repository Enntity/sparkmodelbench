# glm-5.3-flash-nvfp4 · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each) · tonyd2wild/GLM-5.3-Flash-NVFP4-DFlash2-2x-DGX-Spark @ d061f26 runs/2026-09-29-knapcio-tp2 (start_tp2.sh + env.tp2-low) over knapcio/GLM-5.3-Flash-4x-DGX-Spark-TP4 @ 770d115; patched vLLM

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `glm-tonyd2wild-knapcio-tp2` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 14.10 | 566 |
| node-idempotency | True | True | 22.20 | 1006 |
| go-worker-pool | True | True | 60.40 | 1429 |
| go-transfer-ledger | True | True | 75.20 | 1851 |
| statement-redact | False | False | 304.40 | 9865 |
| stock-transfer | True | True | 5.70 | 149 |
| payment-recovery | True | True | 7.20 | 267 |
| ticket-routing | True | True | 3.50 | 93 |
| evidence-revisions | True | True | 3.40 | 96 |
| multilingual-evidence | True | True | 4.10 | 139 |
| long-context-retrieval | True | True | 11.20 | 32 |
| security-boundary | True | True | 10.30 | 359 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,380 | 1.52648 | 4.60 | 0 | 28.75 |
| Long 32K doc | 28,868 | 0.69232 | 2.00 | 0 | 20.97 |
| Overall | 51,248 | 1.05660 | 2.88 | 0 | 49.72 |

## Enntity · long-context 2-hop needles

Overall: **23/24** (95.83%) in 312.49 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 13,281 | 6/6 | 32.99 |
| 32768 | 26,436 | 5/6 | 49.09 |
| 65536 | 52,880 | 6/6 | 81.14 |
| 131072 | 100,064 | 6/6 | 149.27 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 63.63 | 32.49 | 1999 | 5/5 |
| prose | 33.72 | 29.85 | 1004 | 5/5 |
| structured | 83.97 | 5.68 | 446 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 45.55 | 48.98 | 0.42 |
| 2 | 62.14 | 34.52 | 0.65 |
| 4 | 95.72 | 26.26 | 0.82 |
| 8 | 100.95 | 21.84 | 1.16 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 69.42 | 15.56, 25.50, 36.20, 48.32 | 3.21 | True |
| 1 | 68.18 | 15.57, 25.55, 36.17, 48.15 | 3.19 | True |
| 2 | 69.03 | 15.59, 25.64, 36.31, 48.36 | 3.17 | True |
| 3 | 68.75 | 15.53, 25.33, 35.97, 47.99 | 3.18 | True |

Median measured wall time **68.75 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 5.63 | 1,455.38 | 2.53 | 3,240.46 | unverified |
| 32768 | 21.70 | 1,510.28 | 0.51 | 64,758.38 | unverified |
| 65536 | 43.23 | 1,516.15 | 0.88 | 74,932.20 | unverified |
| 131072 | 87.05 | 1,505.71 | 1.58 | 82,741.10 | unverified |

Outside the declared context limit including output reserve: 262144.
