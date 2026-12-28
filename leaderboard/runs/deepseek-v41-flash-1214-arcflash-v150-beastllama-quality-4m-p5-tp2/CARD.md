# DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), sparkgov v0.1.4 balanced --no-cpu + spark-low-latency + spark-pm-qos (15 us) · TensorFold zig-dsv41 (ArcFlash v1.5.0, ashhart/TensorFold @ 1ce28b9630b8 + patches 0001..0277)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `5d728152df6b`

Ranked Protocol 5 · varied decode · seed SHA-256 `54100c223924dad9dba4d0859e8a639d002729686a884fbf42199b1729286c94`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 13.70 | 1026 |
| node-idempotency | True | True | 39.60 | 3018 |
| go-worker-pool | True | True | 306.60 | 18367 |
| go-transfer-ledger | True | True | 125.40 | 7346 |
| statement-redact | True | False | 303.10 | 16209 |
| stock-transfer | True | True | 6.60 | 432 |
| payment-recovery | True | True | 9.10 | 655 |
| ticket-routing | True | True | 3.50 | 183 |
| evidence-revisions | True | True | 4.00 | 295 |
| multilingual-evidence | True | True | 4.20 | 309 |
| long-context-retrieval | True | True | 5.40 | 126 |
| security-boundary | True | True | 11.10 | 614 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29885 | 3.67 | 0 | 31.49 |
| Long 32K doc | 31,430 | 0.55840 | 1.75 | 0 | 20.46 |
| Overall | 54,957 | 0.87538 | 2.40 | 0 | 51.95 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 92.51 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 13.42 |
| 32768 | 19,115 | 6/6 | 17.64 |
| 65536 | 38,155 | 6/6 | 24.24 |
| 131072 | 72,325 | 6/6 | 37.21 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 91.22 | 66.92 | 5550 | 5/5 |
| prose | 53.63 | 51.38 | 2795 | 5/5 |
| structured | 110.01 | 7.35 | 776 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 57.47 | 61.68 | 0.32 |
| 2 | 83.36 | 45.56 | 0.41 |
| 4 | 124.35 | 34.35 | 0.59 |
| 8 | 174.57 | 25.50 | 0.92 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 29.62 | 6.34, 6.61, 12.48, 8.63 | 1.00 | True |
| 1 | 28.81 | 6.08, 6.34, 12.26, 8.38 | 1.00 | True |
| 2 | 29.01 | 6.09, 6.40, 12.32, 8.44 | 1.04 | True |
| 3 | 28.74 | 6.09, 6.34, 12.20, 8.33 | 0.99 | True |

Median measured wall time **28.81 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.94 | 4,234.39 | 0.11 | 75,360.61 | zero cached tokens reported |
| 32768 | 6.39 | 5,125.75 | 0.11 | 287,516.78 | zero cached tokens reported |
| 65536 | 11.71 | 5,594.90 | 0.12 | 552,724.57 | zero cached tokens reported |
| 131072 | 23.35 | 5,614.42 | 0.12 | 1,083,696.43 | zero cached tokens reported |
| 262144 | 47.07 | 5,569.27 | 0.13 | 1,981,151.61 | zero cached tokens reported |
