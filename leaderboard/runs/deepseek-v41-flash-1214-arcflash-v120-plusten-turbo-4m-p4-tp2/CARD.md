# DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), stock unlocked GPU clocks, sparkgov v0.1.4 balanced --no-cpu + host low-latency tuning (NVMe APST off, 15 us PM QoS) · TensorFold zig-dsv41 (wojo/ArcFlash-DSV41-1214-4M-2x-Spark v1.2.0 @ 403d8660a2f1, 0001..0220)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `7a75b800f0b0`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.60 | 930 |
| node-idempotency | True | True | 22.70 | 2137 |
| go-worker-pool | True | True | 114.50 | 8139 |
| go-transfer-ledger | True | True | 91.50 | 6643 |
| statement-redact | False | False | 205.80 | 16757 |
| stock-transfer | True | True | 5.60 | 456 |
| payment-recovery | True | True | 8.40 | 733 |
| ticket-routing | True | True | 3.00 | 181 |
| evidence-revisions | True | True | 3.10 | 262 |
| multilingual-evidence | True | True | 4.00 | 312 |
| long-context-retrieval | True | True | 4.80 | 132 |
| security-boundary | True | True | 6.90 | 437 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30574 | 3.69 | 0 | 32.62 |
| Long 32K doc | 31,430 | 0.56249 | 1.75 | 0 | 19.73 |
| Overall | 54,957 | 0.88067 | 2.41 | 0 | 52.35 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 86.97 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 10.20 |
| 32768 | 19,115 | 6/6 | 14.21 |
| 65536 | 38,155 | 6/6 | 24.40 |
| 131072 | 72,325 | 6/6 | 38.16 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 103.37 | 46.94 | 4960 | 5/5 |
| prose | 61.76 | 25.95 | 1551 | 5/5 |
| structured | 136.66 | 5.50 | 705 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 68.50 | 75.68 | 0.37 |
| 2 | 96.84 | 55.52 | 0.60 |
| 4 | 134.56 | 38.55 | 0.93 |
| 8 | 183.04 | 26.46 | 1.45 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 26.95 | 3.53, 11.09, 14.14, 5.19 | 0.98 | True |
| 1 | 27.51 | 3.27, 11.58, 14.55, 5.77 | 1.54 | True |
| 2 | 26.58 | 3.19, 10.71, 13.65, 4.86 | 0.97 | True |
| 3 | 26.68 | 3.18, 10.60, 13.59, 4.83 | 0.97 | True |

Median measured wall time **26.68 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.90 | 4,302.56 | 0.21 | 38,661.93 | zero cached tokens reported |
| 32768 | 5.97 | 5,484.72 | 0.22 | 148,030.36 | zero cached tokens reported |
| 65536 | 11.51 | 5,695.84 | 0.23 | 279,060.66 | zero cached tokens reported |
| 131072 | 23.12 | 5,670.01 | 0.26 | 505,634.15 | zero cached tokens reported |
| 262144 | 47.07 | 5,568.80 | 0.31 | 853,869.78 | zero cached tokens reported |
