# DeepSeek-V4.1-Flash-1214-BLACKFOLDX · SparkModelBench

4x NVIDIA DGX Spark (GB10 sm_121a, 128 GiB unified LPDDR5X each, 512 GiB total; kernel 6.17.0-1021-nvidia, driver 580.159.03) · BLACKFOLDX v1.0.0 (blackfold.cpp ac3a18a, C++20 / CUDA 13.0 sm_121a, blackfold-router + blackfold-worker --arch dsv41)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `4948c677f2cf`

Ranked Protocol 5 · varied decode · seed SHA-256 `a8b68f070a73f3da315acd1bf766dad9a578033de8aad875a2d052565e017ec5`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 7.90 | 970 |
| node-idempotency | True | True | 24.80 | 3137 |
| go-worker-pool | True | True | 249.40 | 25318 |
| go-transfer-ledger | True | True | 110.00 | 10309 |
| statement-redact | True | True | 262.40 | 29288 |
| stock-transfer | True | True | 3.50 | 398 |
| payment-recovery | True | True | 7.60 | 880 |
| ticket-routing | True | True | 2.20 | 216 |
| evidence-revisions | True | True | 2.30 | 296 |
| multilingual-evidence | True | True | 2.50 | 320 |
| long-context-retrieval | True | True | 2.20 | 170 |
| security-boundary | True | True | 8.30 | 778 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29381 | 3.65 | 0 | 25.57 |
| Long 32K doc | 31,430 | 0.55438 | 1.74 | 0 | 20.16 |
| Overall | 54,957 | 0.87093 | 2.39 | 0 | 45.73 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 92.77 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 12.30 |
| 32768 | 19,115 | 6/6 | 15.17 |
| 65536 | 38,155 | 6/6 | 24.37 |
| 131072 | 72,325 | 6/6 | 40.93 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 139.95 | 34.50 | 5015 | 5/5 |
| prose | 92.29 | 21.59 | 1999 | 5/5 |
| structured | 199.21 | 4.09 | 758 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 110.75 | 122.61 | 0.23 |
| 2 | 168.44 | 91.49 | 0.21 |
| 4 | 245.13 | 66.85 | 0.28 |
| 8 | 329.86 | 44.77 | 0.38 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 11.36 | 1.12, 1.11, 1.14, 1.14 | 1.03 | True |
| 1 | 11.25 | 0.98, 0.98, 1.00, 1.01 | 1.02 | True |
| 2 | 11.38 | 0.98, 0.98, 0.98, 1.02 | 1.04 | True |
| 3 | 11.11 | 0.98, 0.97, 0.99, 0.99 | 1.01 | True |

Median measured wall time **11.25 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.54 | 15,240.56 | 0.00 | 4,654,545.46 | zero cached tokens reported |
| 32768 | 1.85 | 17,699.03 | 0.00 | 14,499,115.04 | zero cached tokens reported |
| 65536 | 3.80 | 17,229.09 | 0.00 | 25,740,769.84 | zero cached tokens reported |
| 131072 | 7.70 | 17,026.97 | 0.00 | 40,429,364.59 | zero cached tokens reported |
| 262144 | 15.68 | 16,718.02 | 0.01 | 54,083,763.15 | zero cached tokens reported |
