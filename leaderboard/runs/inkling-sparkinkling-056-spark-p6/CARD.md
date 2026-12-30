# inkling-2-mini-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified, Ubuntu 24.04.5, driver 580.196.07, dynamic sparkgov, uncapped) · SparkInkling 0.5.6 (spark) @ 68b95ec4ee70191e0a9d698447fafdc9dda85add, Enntity/atlas 393c70853863e2d3c96aa96d78edb1d87c6ec3bf

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ec42470de920`

Ranked Protocol 6 · varied decode · seed SHA-256 `f62b9ed75283ddf2f3530e8f5d747a1ee4bd3ec2faa3b93185bdf2e80851f50e`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.40 | 981 |
| node-idempotency | True | True | 26.60 | 2489 |
| go-worker-pool | False | False | 47.20 | 2656 |
| go-transfer-ledger | True | True | 65.70 | 3489 |
| statement-redact | True | True | 36.40 | 2240 |
| stock-transfer | True | True | 3.50 | 262 |
| payment-recovery | True | True | 5.00 | 408 |
| ticket-routing | True | True | 2.40 | 161 |
| evidence-revisions | True | True | 4.90 | 423 |
| multilingual-evidence | True | True | 4.50 | 415 |
| long-context-retrieval | True | True | 5.90 | 261 |
| security-boundary | True | True | 6.70 | 452 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 29,490 | 1.10346 | 3.01 | 0 | 32.82 |
| Long 32K doc | 42,107 | 0.44529 | 1.56 | 0 | 37.55 |
| Overall | 71,597 | 0.71638 | 2.05 | 0 | 70.37 |

## Enntity · long-context 2-hop needles

Overall: **23/24** (95.83%) in 202.93 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 16.54 |
| 32768 | 19,104 | 6/6 | 20.39 |
| 65536 | 38,144 | 6/6 | 31.87 |
| 131072 | 72,314 | 5/6 | 134.13 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 94.66 | 39.66 | 3735 | 5/5 |
| prose | 64.41 | 21.65 | 1382 | 5/5 |
| structured | 136.88 | 8.71 | 1142 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 69.09 | 73.40 | 0.21 |
| 2 | 97.20 | 55.77 | 0.36 |
| 4 | 122.32 | 34.66 | 0.77 |
| 8 | 195.57 | 27.21 | 0.79 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 24.41 | —, —, —, — | — | False |
| 1 | 24.24 | —, —, —, — | — | False |
| 2 | 23.92 | —, —, —, — | — | False |
| 3 | 24.02 | —, —, —, — | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.05 | 7,799.51 | 0.11 | 73,619.41 | zero cached tokens reported |
| 32768 | 4.96 | 6,607.34 | 0.12 | 274,933.93 | zero cached tokens reported |
| 65536 | 11.62 | 5,637.48 | 0.13 | 502,280.09 | zero cached tokens reported |
| 131072 | 30.13 | 4,349.82 | 0.17 | 796,296.52 | zero cached tokens reported |
| 262144 | 84.39 | 3,106.39 | 0.25 | 1,064,090.44 | zero cached tokens reported |
