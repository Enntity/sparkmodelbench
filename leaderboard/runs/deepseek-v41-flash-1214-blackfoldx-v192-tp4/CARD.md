# DeepSeek-V4.1-Flash-1214-BLACKFOLDX · SparkModelBench

4x NVIDIA DGX Spark (GB10 sm_121a, 128 GiB unified LPDDR5X each, 512 GiB total; kernel 6.17.0-1021-nvidia, driver 580.159.03) · BLACKFOLDX v1.9.2 (blackfold.cpp 9cbed21, C++20 / CUDA 13.0 sm_121a, blackfold-router + blackfold-worker --arch dsv41)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `974ee636f9ad`

Ranked Protocol 6 · varied decode · seed SHA-256 `627c1b6b19fc66c6f39b259a54d933a816621afc135bfcc4e04398593ee21a1b`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 7.10 | 946 |
| node-idempotency | True | True | 13.00 | 1901 |
| go-worker-pool | True | True | 87.40 | 9977 |
| go-transfer-ledger | True | True | 95.70 | 8796 |
| statement-redact | True | True | 76.60 | 11037 |
| stock-transfer | True | True | 5.00 | 529 |
| payment-recovery | True | True | 7.10 | 969 |
| ticket-routing | True | True | 1.90 | 163 |
| evidence-revisions | True | True | 2.70 | 315 |
| multilingual-evidence | True | True | 3.20 | 375 |
| long-context-retrieval | True | True | 2.00 | 190 |
| security-boundary | True | True | 6.90 | 800 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29395 | 3.65 | 0 | 25.45 |
| Long 32K doc | 31,430 | 0.55375 | 1.74 | 0 | 20.02 |
| Overall | 54,957 | 0.87063 | 2.39 | 0 | 45.47 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 95.60 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 11.91 |
| 32768 | 19,115 | 6/6 | 15.52 |
| 65536 | 38,155 | 6/6 | 33.34 |
| 131072 | 72,325 | 6/6 | 34.83 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 185.63 | 20.42 | 3494 | 4/5 |
| prose | 119.32 | 18.31 | 2259 | 5/5 |
| structured | 226.69 | 3.87 | 788 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 126.49 | 141.07 | 0.21 |
| 2 | 230.43 | 127.69 | 0.22 |
| 4 | 319.44 | 90.04 | 0.28 |
| 8 | 416.15 | 59.16 | 0.38 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 7.73 | 0.88, 0.86, 0.86, 0.87 | 0.88 | True |
| 1 | 8.49 | 0.88, 0.88, 0.86, 0.95 | 0.97 | True |
| 2 | 8.09 | 0.87, 0.86, 0.84, 0.87 | 0.87 | True |
| 3 | 7.59 | 0.85, 0.85, 0.88, 0.88 | 0.90 | True |

Median measured wall time **8.09 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.47 | 17,383.63 | 0.00 | 4,093,953.02 | zero cached tokens reported |
| 32768 | 1.62 | 20,209.10 | 0.00 | 15,212,627.67 | zero cached tokens reported |
| 65536 | 3.21 | 20,434.20 | 0.00 | 25,460,761.46 | zero cached tokens reported |
| 131072 | 6.82 | 19,209.76 | 0.00 | 45,275,302.24 | zero cached tokens reported |
| 262144 | 13.96 | 18,772.36 | 0.01 | 51,170,017.57 | zero cached tokens reported |
