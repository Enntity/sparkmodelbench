# DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), stock unlocked GPU clocks, sparkgov v0.1.4 balanced --no-cpu + host low-latency tuning (NVMe APST off, 15 us PM QoS) · TensorFold zig-dsv41 (wojo/ArcFlash-DSV41-1214-4M-2x-Spark v1.2.0 @ e5a371a5d6a1, 0001..0220)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `7a75b800f0b0`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 16.20 | 1064 |
| node-idempotency | True | True | 47.50 | 3409 |
| go-worker-pool | True | True | 297.70 | 17535 |
| go-transfer-ledger | True | True | 131.30 | 7611 |
| statement-redact | True | False | 303.90 | 10233 |
| stock-transfer | True | True | 6.70 | 432 |
| payment-recovery | True | True | 9.20 | 655 |
| ticket-routing | True | True | 3.40 | 183 |
| evidence-revisions | True | True | 4.20 | 295 |
| multilingual-evidence | True | True | 4.30 | 309 |
| long-context-retrieval | True | True | 5.70 | 126 |
| security-boundary | True | True | 11.50 | 614 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29885 | 3.67 | 0 | 35.38 |
| Long 32K doc | 31,430 | 0.55840 | 1.75 | 0 | 22.49 |
| Overall | 54,957 | 0.87538 | 2.40 | 0 | 57.87 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 109.86 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 13.47 |
| 32768 | 19,115 | 6/6 | 18.96 |
| 65536 | 38,155 | 6/6 | 29.65 |
| 131072 | 72,325 | 6/6 | 47.78 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 76.99 | 76.19 | 5995 | 5/5 |
| prose | 50.27 | 38.74 | 2299 | 5/5 |
| structured | 108.72 | 6.74 | 693 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 54.49 | 59.35 | 0.40 |
| 2 | 78.78 | 43.58 | 0.53 |
| 4 | 113.01 | 31.45 | 0.88 |
| 8 | 154.06 | 22.94 | 1.52 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 31.10 | 7.20, 11.88, 14.06, 5.54 | 1.04 | True |
| 1 | 30.75 | 6.89, 11.57, 13.72, 5.26 | 1.04 | True |
| 2 | 31.48 | 7.90, 8.37, 14.53, 10.87 | 1.12 | True |
| 3 | 30.93 | 6.97, 11.61, 13.74, 5.42 | 1.04 | True |

Median measured wall time **30.93 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.05 | 3,989.82 | 0.23 | 36,215.74 | zero cached tokens reported |
| 32768 | 6.87 | 4,767.01 | 0.26 | 126,115.65 | zero cached tokens reported |
| 65536 | 13.36 | 4,905.63 | 0.29 | 227,640.13 | zero cached tokens reported |
| 131072 | 26.74 | 4,902.06 | 0.29 | 451,617.35 | zero cached tokens reported |
| 262144 | 54.76 | 4,787.24 | 0.33 | 801,428.33 | zero cached tokens reported |
