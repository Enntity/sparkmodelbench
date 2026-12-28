# DeepSeek-V4.1-Flash-1214-BLACKFOLDX · SparkModelBench

4x NVIDIA DGX Spark (GB10 sm_121a, 128 GiB unified LPDDR5X each, 512 GiB total; kernel 6.17.0-1021-nvidia, driver 580.159.03) · BLACKFOLDX (blackfold.cpp 0aa32f3, C++20 / CUDA 13.0 sm_121a, blackfold-router + blackfold-worker --arch dsv41)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `37fb27adbbcf`

Ranked Protocol 5 · varied decode · seed SHA-256 `b850ff1caba23f16dfc2387cd1c4d43d3d3c43e72c4b2e4cdec2f7c559a9e4eb`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.00 | 1387 |
| node-idempotency | True | True | 13.90 | 1638 |
| go-worker-pool | True | True | 184.80 | 14936 |
| go-transfer-ledger | True | True | 122.90 | 10294 |
| statement-redact | True | True | 280.80 | 29576 |
| stock-transfer | True | True | 3.40 | 360 |
| payment-recovery | True | True | 9.20 | 965 |
| ticket-routing | True | True | 2.70 | 241 |
| evidence-revisions | True | True | 2.80 | 294 |
| multilingual-evidence | True | True | 2.70 | 307 |
| long-context-retrieval | True | True | 2.40 | 141 |
| security-boundary | True | True | 9.90 | 838 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29369 | 3.65 | 0 | 25.37 |
| Long 32K doc | 31,430 | 0.55398 | 1.74 | 0 | 20.05 |
| Overall | 54,957 | 0.87065 | 2.39 | 0 | 45.42 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 91.31 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 10.14 |
| 32768 | 19,115 | 6/6 | 15.45 |
| 65536 | 38,155 | 6/6 | 25.98 |
| 131072 | 72,325 | 6/6 | 39.74 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 121.99 | 47.74 | 5799 | 5/5 |
| prose | 83.38 | 24.27 | 1957 | 5/5 |
| structured | 160.67 | 5.08 | 767 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 95.43 | 103.34 | 0.21 |
| 2 | 139.04 | 74.40 | 0.22 |
| 4 | 205.70 | 55.84 | 0.28 |
| 8 | 265.36 | 36.16 | 0.38 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 13.99 | 1.25, 1.38, 1.56, 1.73 | 1.19 | True |
| 1 | 13.95 | 1.15, 1.28, 1.46, 1.62 | 1.19 | True |
| 2 | 14.09 | 1.18, 1.31, 1.46, 1.62 | 1.17 | True |
| 3 | 14.21 | 1.16, 1.30, 1.47, 1.64 | 1.18 | True |

Median measured wall time **14.09 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.66 | 12,404.90 | 0.00 | 4,459,444.75 | zero cached tokens reported |
| 32768 | 2.22 | 14,744.03 | 0.00 | 14,505,533.42 | zero cached tokens reported |
| 65536 | 4.43 | 14,785.83 | 0.00 | 31,163,100.33 | zero cached tokens reported |
| 131072 | 9.08 | 14,438.61 | 0.00 | 41,809,250.40 | zero cached tokens reported |
| 262144 | 18.74 | 13,989.63 | 0.01 | 56,169,702.16 | zero cached tokens reported |
