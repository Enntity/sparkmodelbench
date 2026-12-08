# qwen3.8-flash-next · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · blazux/qwen3.8-Flash-DGX @ 26370b82b603ef12f5714393d551de0b223ed6e6, patched vLLM 0.33.0

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `blazux-flashnext-mtp-fast-tp1` · suite `ceaba76cb731`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 30.20 | 1146 |
| node-idempotency | True | True | 103.60 | 4691 |
| go-worker-pool | False | False | 318.00 | 9507 |
| go-transfer-ledger | True | True | 288.20 | 11476 |
| statement-redact | False | True | 153.00 | 5973 |
| stock-transfer | True | True | 14.60 | 627 |
| payment-recovery | True | True | 14.90 | 667 |
| ticket-routing | True | True | 8.60 | 348 |
| evidence-revisions | True | True | 7.50 | 318 |
| multilingual-evidence | True | True | 7.70 | 343 |
| long-context-retrieval | True | True | 11.90 | 286 |
| security-boundary | True | True | 11.70 | 449 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.43759 | 4.21 | 0 | 21.26 |
| Long 32K doc | 31,466 | 0.62004 | 1.86 | 0 | 13.76 |
| Overall | 55,671 | 0.97550 | 2.65 | 0 | 35.03 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 251.33 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 26.00 |
| 32768 | 38,171 | 6/6 | 39.28 |
| 65536 | 76,251 | 6/6 | 69.43 |
| 131072 | 144,591 | 6/6 | 116.62 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 55.80 | 34.39 | 1887 | 5/5 |
| prose | 35.66 | 37.19 | 1315 | 5/5 |
| structured | 60.57 | 10.15 | 599 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 44.80 | 47.02 | 0.28 |
| 2 | 71.44 | 38.21 | 0.34 |
| 4 | 112.80 | 30.55 | 0.52 |
| 8 | 181.82 | 24.74 | 0.62 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 44.59 | 15.99, 18.58, 22.76, 23.32 | 5.18 | True |
| 1 | 44.20 | 14.28, 18.31, 22.47, 23.03 | 5.16 | True |
| 2 | 44.99 | 14.28, 18.30, 22.46, 23.02 | 5.16 | True |
| 3 | 44.03 | 14.28, 18.30, 22.44, 23.01 | 5.15 | True |

Median measured wall time **44.20 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.71 | 3,025.84 | 0.70 | 11,641.03 | zero cached tokens reported |
| 32768 | 11.13 | 2,944.47 | 0.62 | 52,598.38 | zero cached tokens reported |
| 65536 | 22.21 | 2,950.97 | 0.48 | 135,664.23 | zero cached tokens reported |
| 131072 | 46.47 | 2,820.81 | 0.75 | 175,622.98 | zero cached tokens reported |
| 262144 | 95.70 | 2,739.18 | 0.73 | 359,516.54 | zero cached tokens reported |
