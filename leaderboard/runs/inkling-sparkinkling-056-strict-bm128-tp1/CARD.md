# inkling-2-mini-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified, Ubuntu 24.04.5, driver 580.196.07, sparkgov 0.1.3 balanced, dynamic clocks) · SparkInkling 0.5.6 (Strict) with BM128 launcher @ e5a8ccf70a4b586e61f2f98364dd18e5df4b80d3, Enntity/atlas 393c70853863e2d3c96aa96d78edb1d87c6ec3bf

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `974ee636f9ad`

Ranked Protocol 6 · varied decode · seed SHA-256 `9d5ec7d6c8c3c43a23d202f56fcecdbc35ac4c4980832ace3e1c3ae60096de62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.60 | 1035 |
| node-idempotency | True | True | 36.80 | 2530 |
| go-worker-pool | True | True | 86.20 | 2906 |
| go-transfer-ledger | True | True | 70.70 | 3100 |
| statement-redact | True | True | 45.40 | 2217 |
| stock-transfer | True | True | 4.30 | 261 |
| payment-recovery | True | True | 5.20 | 371 |
| ticket-routing | True | True | 3.20 | 167 |
| evidence-revisions | True | True | 5.80 | 416 |
| multilingual-evidence | True | True | 5.60 | 396 |
| long-context-retrieval | True | True | 6.10 | 215 |
| security-boundary | True | True | 8.40 | 444 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 29,490 | 1.09603 | 2.99 | 0 | 46.62 |
| Long 32K doc | 42,107 | 0.44309 | 1.56 | 0 | 55.62 |
| Overall | 71,597 | 0.71203 | 2.04 | 0 | 102.24 |

## Enntity · long-context 2-hop needles

Overall: **21/24** (87.50%) in 380.15 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 20.10 |
| 32768 | 19,104 | 6/6 | 25.01 |
| 65536 | 38,144 | 6/6 | 45.30 |
| 131072 | 72,314 | 3/6 | 289.74 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 69.30 | 50.01 | 3355 | 5/5 |
| prose | 44.29 | 29.98 | 1354 | 5/5 |
| structured | 105.61 | 10.51 | 1070 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 48.75 | 51.04 | 0.25 |
| 2 | 73.83 | 39.35 | 0.40 |
| 4 | 92.12 | 25.08 | 0.92 |
| 8 | 157.79 | 21.63 | 0.78 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 28.59 | —, —, —, 18.85 | 0.13 | False |
| 1 | 29.93 | —, —, —, 21.03 | 0.14 | False |
| 2 | 30.00 | 27.67, —, —, 19.11 | 0.13 | False |
| 3 | 29.15 | —, —, —, — | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.23 | 6,645.60 | 0.11 | 71,900.65 | zero cached tokens reported |
| 32768 | 5.45 | 6,008.94 | 0.12 | 263,917.53 | zero cached tokens reported |
| 65536 | 12.41 | 5,282.59 | 0.14 | 482,449.94 | zero cached tokens reported |
| 131072 | 30.74 | 4,264.12 | 0.17 | 764,821.21 | zero cached tokens reported |
| 262144 | 85.82 | 3,054.61 | 0.25 | 1,065,275.25 | zero cached tokens reported |
