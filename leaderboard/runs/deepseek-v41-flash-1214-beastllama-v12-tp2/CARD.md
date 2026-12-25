# BeastLlama-dsv41-1214 · SparkModelBench

2x NVIDIA DGX Spark GB10, 128 GB unified LPDDR5x per system, stock GPU clocks, clock cap reset on both · BeastLlama TensorFold Zig v1.2 (r0e1), public repo tag v1.2 (d626848), rebuilt binaries dc77c7ba/460c218f

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `736e3fdae0b8`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 27.00 | 1573 |
| node-idempotency | True | True | 49.80 | 3020 |
| go-worker-pool | True | True | 162.70 | 7739 |
| go-transfer-ledger | True | True | 151.00 | 8478 |
| statement-redact | True | False | 304.40 | 17430 |
| stock-transfer | True | True | 11.30 | 528 |
| payment-recovery | True | True | 11.70 | 680 |
| ticket-routing | True | True | 4.90 | 185 |
| evidence-revisions | True | True | 4.80 | 258 |
| multilingual-evidence | True | True | 6.20 | 337 |
| long-context-retrieval | True | True | 4.70 | 93 |
| security-boundary | True | True | 9.00 | 447 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30222 | 3.68 | 0 | 76.94 |
| Long 32K doc | 31,430 | 0.55840 | 1.75 | 0 | 73.06 |
| Overall | 54,957 | 0.87683 | 2.40 | 0 | 150.00 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 103.14 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 13.05 |
| 32768 | 19,115 | 6/6 | 16.76 |
| 65536 | 38,155 | 6/6 | 29.63 |
| 131072 | 72,325 | 6/6 | 43.70 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 72.68 | 76.81 | 5575 | 5/5 |
| prose | 48.84 | 39.73 | 1923 | 5/5 |
| structured | 136.94 | 5.33 | 702 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 54.59 | 59.31 | 0.40 |
| 2 | 75.28 | 45.21 | 0.54 |
| 4 | 102.30 | 30.84 | 1.48 |
| 8 | 137.62 | 20.20 | 2.02 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 32.41 | 3.22, 6.76, 10.97, 15.13 | 0.32 | True |
| 1 | 31.98 | 3.18, 6.71, 10.67, 14.84 | 0.16 | True |
| 2 | 32.63 | 3.18, 6.71, 10.56, 14.99 | 0.30 | True |
| 3 | 31.65 | 3.18, 6.68, 10.55, 14.94 | 0.25 | True |

Median measured wall time **31.98 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.91 | 4,282.63 | 0.00 | 4,201,025.64 | zero cached tokens reported |
| 32768 | 6.02 | 5,441.17 | 0.00 | 10,489,116.52 | zero cached tokens reported |
| 65536 | 12.21 | 5,367.24 | 0.01 | 8,814,525.89 | zero cached tokens reported |
| 131072 | 24.29 | 5,395.89 | 0.01 | 12,787,512.20 | zero cached tokens reported |
| 262144 | 50.82 | 5,158.03 | 0.02 | 13,802,137.63 | zero cached tokens reported |
