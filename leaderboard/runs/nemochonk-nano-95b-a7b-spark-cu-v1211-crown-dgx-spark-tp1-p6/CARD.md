# NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04.5 LTS, driver 580.178.04, Enntity/sparkgov 0.1.4 (balanced dynamic boost, 2205 MHz fail-safe floor) · andginja/spark.cu v12.1.1 (7163a1df20f5d0f5c342abe496795136007314bc, preset v12-crown)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `c0c4fedd1d1f`

Ranked Protocol 6 · varied decode · seed SHA-256 `a6b32de07f1c31ea69b6d12333dc1c5a87a09f97fa8286ed69a518001fc64217`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 9.10 | 894 |
| node-idempotency | True | True | 20.60 | 2029 |
| go-worker-pool | True | True | 120.20 | 8082 |
| go-transfer-ledger | True | True | 106.30 | 7138 |
| statement-redact | True | True | 59.60 | 5032 |
| stock-transfer | True | True | 2.60 | 226 |
| payment-recovery | True | True | 7.40 | 642 |
| ticket-routing | True | True | 1.70 | 127 |
| evidence-revisions | True | True | 2.00 | 193 |
| multilingual-evidence | True | True | 2.60 | 237 |
| long-context-retrieval | True | True | 2.30 | 73 |
| security-boundary | True | True | 5.90 | 587 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.46110 | 4.31 | 0 | 11.49 |
| Long 32K doc | 29,673 | 0.65797 | 1.93 | 0 | 7.92 |
| Overall | 52,384 | 1.00617 | 2.74 | 0 | 19.42 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 58.44 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 5.18 |
| 32768 | 19,100 | 6/6 | 7.35 |
| 65536 | 38,140 | 6/6 | 12.76 |
| 131072 | 72,310 | 6/6 | 33.15 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 110.61 | 27.53 | 3057 | 5/5 |
| prose | 102.77 | 22.94 | 2259 | 5/5 |
| structured | 273.70 | 3.94 | 994 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 93.62 | 98.79 | 0.15 |
| 2 | 146.56 | 77.36 | 0.17 |
| 4 | 246.37 | 65.37 | 0.19 |
| 8 | 363.44 | 48.44 | 0.25 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 14.81 | 1.51, 2.04, 2.59, 3.14 | 1.56 | True |
| 1 | 14.21 | 1.49, 2.03, 2.57, 3.12 | 1.54 | True |
| 2 | 14.20 | 1.48, 2.03, 2.57, 3.11 | 1.55 | True |
| 3 | 14.32 | 1.48, 2.02, 2.56, 3.11 | 1.55 | True |

Median measured wall time **14.21 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.79 | 10,370.55 | 0.01 | 1,352,931.46 | zero cached tokens reported |
| 32768 | 2.94 | 11,143.86 | 0.01 | 3,760,385.59 | zero cached tokens reported |
| 65536 | 6.02 | 10,879.58 | 0.01 | 5,018,454.71 | zero cached tokens reported |
| 131072 | 12.56 | 10,437.53 | 0.02 | 7,172,202.46 | zero cached tokens reported |
| 262144 | 28.82 | 9,094.79 | 0.03 | 9,468,467.82 | zero cached tokens reported |
