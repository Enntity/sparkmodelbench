# DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), sparkgov v0.1.4 balanced --no-cpu + spark-low-latency + spark-pm-qos (15 us) · TensorFold zig-dsv41 (ArcFlash v1.3.0, ashhart/TensorFold @ 1ce28b9630b8 + patches 0001..0260)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `37fb27adbbcf`

Ranked Protocol 5 · varied decode · seed SHA-256 `365805d4e02440826c632944c1ecec3bf9b849b6aeabb144c31f475d63d67ec0`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.50 | 1026 |
| node-idempotency | True | True | 43.00 | 3119 |
| go-worker-pool | True | False | 324.40 | 15825 |
| go-transfer-ledger | True | True | 145.20 | 8016 |
| statement-redact | True | True | 287.50 | 21084 |
| stock-transfer | True | True | 7.00 | 432 |
| payment-recovery | True | True | 9.40 | 655 |
| ticket-routing | True | True | 3.80 | 183 |
| evidence-revisions | True | True | 4.30 | 295 |
| multilingual-evidence | True | True | 4.50 | 309 |
| long-context-retrieval | True | True | 6.80 | 126 |
| security-boundary | True | True | 11.80 | 614 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29885 | 3.67 | 0 | 33.05 |
| Long 32K doc | 31,430 | 0.55840 | 1.75 | 0 | 21.11 |
| Overall | 54,957 | 0.87538 | 2.40 | 0 | 54.16 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 100.96 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 14.40 |
| 32768 | 19,115 | 6/6 | 19.07 |
| 65536 | 38,155 | 6/6 | 26.49 |
| 131072 | 72,325 | 6/6 | 41.00 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 78.52 | 63.80 | 5864 | 5/5 |
| prose | 64.91 | 41.30 | 2584 | 5/5 |
| structured | 106.77 | 7.51 | 765 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 54.47 | 58.59 | 0.34 |
| 2 | 80.90 | 44.10 | 0.43 |
| 4 | 114.34 | 31.99 | 0.62 |
| 8 | 163.57 | 24.32 | 1.22 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 30.96 | 6.96, 11.60, 13.68, 5.34 | 1.09 | True |
| 1 | 30.61 | 6.99, 11.57, 13.71, 5.34 | 1.08 | True |
| 2 | 30.71 | 6.71, 11.29, 13.37, 5.04 | 1.08 | True |
| 3 | 30.15 | 6.78, 11.38, 13.45, 5.14 | 1.09 | True |

Median measured wall time **30.61 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.01 | 4,078.62 | 0.23 | 35,024.56 | zero cached tokens reported |
| 32768 | 6.57 | 4,986.74 | 0.26 | 128,382.14 | zero cached tokens reported |
| 65536 | 12.80 | 5,120.12 | 0.26 | 254,042.09 | zero cached tokens reported |
| 131072 | 25.47 | 5,145.52 | 0.28 | 463,369.71 | zero cached tokens reported |
| 262144 | 51.90 | 5,051.44 | 0.32 | 823,091.68 | zero cached tokens reported |
