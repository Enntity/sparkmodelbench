# inkling-2-mini-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified, Ubuntu 24.04.5, driver 580.196.07, dynamic sparkgov, uncapped) · SparkInkling 0.5.6 (strict) @ 68b95ec4ee70191e0a9d698447fafdc9dda85add, Enntity/atlas 393c70853863e2d3c96aa96d78edb1d87c6ec3bf

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ec42470de920`

Ranked Protocol 6 · varied decode · seed SHA-256 `f62b9ed75283ddf2f3530e8f5d747a1ee4bd3ec2faa3b93185bdf2e80851f50e`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 18.20 | 1143 |
| node-idempotency | True | True | 30.20 | 2219 |
| go-worker-pool | True | True | 80.60 | 3338 |
| go-transfer-ledger | True | True | 80.60 | 3794 |
| statement-redact | True | True | 56.20 | 2834 |
| stock-transfer | True | True | 4.40 | 261 |
| payment-recovery | True | True | 5.50 | 370 |
| ticket-routing | True | True | 3.20 | 163 |
| evidence-revisions | True | True | 5.50 | 397 |
| multilingual-evidence | True | True | 5.90 | 427 |
| long-context-retrieval | True | True | 7.30 | 270 |
| security-boundary | True | True | 8.60 | 444 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 29,490 | 1.09600 | 2.99 | 0 | 46.92 |
| Long 32K doc | 42,107 | 0.44205 | 1.56 | 0 | 56.49 |
| Overall | 71,597 | 0.71140 | 2.04 | 0 | 103.41 |

## Enntity · long-context 2-hop needles

Overall: **23/24** (95.83%) in 243.83 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 21.45 |
| 32768 | 19,104 | 6/6 | 26.23 |
| 65536 | 38,144 | 6/6 | 37.35 |
| 131072 | 72,314 | 5/6 | 158.80 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 69.29 | 49.30 | 3502 | 5/5 |
| prose | 44.41 | 32.09 | 1403 | 5/5 |
| structured | 103.47 | 11.29 | 1120 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 48.55 | 50.87 | 0.25 |
| 2 | 70.44 | 37.83 | 0.42 |
| 4 | 92.97 | 25.27 | 0.79 |
| 8 | 155.21 | 21.05 | 0.82 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 29.45 | —, —, —, — | — | False |
| 1 | 30.44 | —, —, —, — | — | False |
| 2 | 30.61 | —, —, —, 18.81 | 0.14 | False |
| 3 | 29.39 | —, —, —, — | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.24 | 6,625.21 | 0.12 | 70,572.02 | zero cached tokens reported |
| 32768 | 5.61 | 5,843.95 | 0.13 | 257,656.65 | zero cached tokens reported |
| 65536 | 13.00 | 5,040.86 | 0.14 | 478,169.51 | zero cached tokens reported |
| 131072 | 32.84 | 3,991.18 | 0.17 | 762,609.60 | zero cached tokens reported |
| 262144 | 90.28 | 2,903.72 | 0.26 | 1,022,398.51 | zero cached tokens reported |
