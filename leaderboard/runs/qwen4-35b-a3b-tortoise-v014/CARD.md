# Qwen/Qwen4-35B-A3B-NVFP4 · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121, 128 GB unified LPDDR5X) · Tortoise (qwen4-engine v0.1.3+ @ bcdf6aa, native Rust + CUDA 13.0 sm_121)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `3ecf4b941f73`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 14.30 | 955 |
| node-idempotency | True | True | 36.60 | 2806 |
| go-worker-pool | True | True | 105.20 | 5595 |
| go-transfer-ledger | True | True | 73.70 | 3204 |
| statement-redact | False | False | 108.50 | 8498 |
| stock-transfer | True | True | 6.80 | 393 |
| payment-recovery | True | True | 11.60 | 707 |
| ticket-routing | True | True | 4.10 | 237 |
| evidence-revisions | True | True | 4.50 | 277 |
| multilingual-evidence | True | True | 6.10 | 405 |
| long-context-retrieval | True | True | 7.60 | 148 |
| security-boundary | False | True | 11.30 | 818 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.41480 | 4.12 | 0 | 40.93 |
| Long 32K doc | 31,466 | 0.73499 | 2.09 | 0 | 33.73 |
| Overall | 55,671 | 1.03056 | 2.80 | 0 | 74.66 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 465.90 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 33.68 |
| 32768 | 38,153 | 6/6 | 62.86 |
| 65536 | 76,233 | 6/6 | 124.44 |
| 131072 | 144,573 | 6/6 | 244.92 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 86.84 | 65.30 | 5609 | 5/5 |
| prose | 76.66 | 14.65 | 1100 | 5/5 |
| structured | 92.44 | 8.63 | 773 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 74.86 | 81.94 | 0.31 |
| 2 | 95.40 | 51.52 | 0.35 |
| 4 | 133.41 | 36.71 | 0.72 |
| 8 | 181.84 | 24.56 | 0.88 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 36.00 | 6.66, 16.64, 21.79, 7.90 | 0.90 | True |
| 1 | 35.45 | 6.43, 16.31, 21.63, 7.74 | 0.91 | True |
| 2 | 35.26 | 6.49, 16.39, 21.41, 7.80 | 0.89 | True |
| 3 | 35.22 | 6.51, 16.33, 21.38, 7.84 | 0.90 | True |

Median measured wall time **35.26 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.16 | 3,796.09 | 0.02 | 343,091.68 | zero cached tokens reported |
| 32768 | 8.20 | 3,997.93 | 0.02 | 1,496,460.70 | zero cached tokens reported |
| 65536 | 16.66 | 3,933.87 | 0.03 | 2,457,384.98 | zero cached tokens reported |
| 131072 | 35.07 | 3,737.28 | 0.04 | 3,220,046.68 | zero cached tokens reported |
| 262144 | 76.36 | 3,433.12 | 0.06 | 4,123,057.56 | zero cached tokens reported |
