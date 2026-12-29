# DeepSeek-V4.1-Flash-1214-BLACKFOLDX · SparkModelBench

4x NVIDIA DGX Spark (GB10 sm_121a, 128 GiB unified LPDDR5X each, 512 GiB total; kernel 6.17.0-1021-nvidia, driver 580.159.03) · BLACKFOLDX v0.9.9 (blackfold.cpp 1ffcb78, C++20 / CUDA 13.0 sm_121a, blackfold-router + blackfold-worker --arch dsv41)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `37fb27adbbcf`

Ranked Protocol 5 · varied decode · seed SHA-256 `3f40996f628838490bd593afde6fb9effe0305704d148dc99f8028b79617c341`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 8.40 | 945 |
| node-idempotency | True | True | 19.70 | 2280 |
| go-worker-pool | True | True | 213.30 | 20118 |
| go-transfer-ledger | True | True | 130.80 | 11576 |
| statement-redact | True | True | 191.80 | 21919 |
| stock-transfer | True | True | 3.50 | 392 |
| payment-recovery | True | True | 7.40 | 828 |
| ticket-routing | True | True | 2.70 | 253 |
| evidence-revisions | True | True | 2.50 | 298 |
| multilingual-evidence | True | True | 3.50 | 397 |
| long-context-retrieval | True | True | 2.30 | 169 |
| security-boundary | True | True | 6.80 | 599 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29440 | 3.65 | 0 | 25.40 |
| Long 32K doc | 31,430 | 0.55377 | 1.74 | 0 | 20.10 |
| Overall | 54,957 | 0.87083 | 2.39 | 0 | 45.50 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 99.44 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 12.11 |
| 32768 | 19,115 | 6/6 | 15.49 |
| 65536 | 38,155 | 6/6 | 28.96 |
| 131072 | 72,325 | 6/6 | 42.88 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 133.09 | 31.54 | 4023 | 5/5 |
| prose | 87.21 | 24.37 | 2081 | 5/5 |
| structured | 181.90 | 4.36 | 756 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 101.46 | 109.15 | 0.19 |
| 2 | 166.68 | 95.08 | 0.22 |
| 4 | 223.43 | 64.53 | 0.28 |
| 8 | 301.17 | 40.88 | 0.37 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 12.58 | 1.10, 1.08, 1.07, 1.05 | 1.02 | True |
| 1 | 11.98 | 1.01, 0.99, 0.97, 0.98 | 1.01 | True |
| 2 | 11.89 | 1.02, 0.99, 0.97, 1.01 | 1.02 | True |
| 3 | 12.02 | 1.02, 0.99, 0.97, 0.99 | 0.99 | True |

Median measured wall time **11.98 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.61 | 13,501.24 | 0.00 | 4,879,094.70 | zero cached tokens reported |
| 32768 | 1.95 | 16,815.05 | 0.00 | 10,110,459.73 | zero cached tokens reported |
| 65536 | 3.94 | 16,616.55 | 0.00 | 23,684,857.25 | zero cached tokens reported |
| 131072 | 7.79 | 16,828.88 | 0.00 | 40,107,711.14 | zero cached tokens reported |
| 262144 | 15.85 | 16,539.22 | 0.01 | 48,401,772.53 | zero cached tokens reported |
