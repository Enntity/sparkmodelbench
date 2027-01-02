# deepseek-v4.1-flash-1214 · SparkModelBench

4 x NVIDIA DGX Spark (GB10, 128 GB each) · dsophen 1.0.4, commit 861c4e245f5adb3a89cf760fde5ee2946cfa5785, built with CUDA 13.5

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `beaf5837c19f`

Ranked Protocol 6 · varied decode · seed SHA-256 `aea474f3c17acef0f6ccd0be003981e9d04c4a851377ac94270f059445975141`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 8.30 | 1030 |
| node-idempotency | True | True | 19.40 | 2696 |
| go-worker-pool | True | True | 102.40 | 10230 |
| go-transfer-ledger | True | True | 65.80 | 6242 |
| statement-redact | True | True | 115.10 | 14060 |
| stock-transfer | True | True | 2.60 | 380 |
| payment-recovery | True | True | 5.10 | 725 |
| ticket-routing | True | True | 2.10 | 233 |
| evidence-revisions | True | True | 2.00 | 291 |
| multilingual-evidence | True | True | 2.00 | 308 |
| long-context-retrieval | True | True | 1.50 | 78 |
| security-boundary | True | True | 5.30 | 525 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29427 | 3.65 | 0 | 15.12 |
| Long 32K doc | 31,430 | 0.55456 | 1.74 | 0 | 16.15 |
| Overall | 54,957 | 0.87123 | 2.39 | 0 | 31.27 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 36.28 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 5.09 |
| 32768 | 19,115 | 6/6 | 6.88 |
| 65536 | 38,155 | 6/6 | 11.22 |
| 131072 | 72,325 | 6/6 | 13.09 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 144.91 | 34.52 | 4537 | 5/5 |
| prose | 92.85 | 23.41 | 2210 | 5/5 |
| structured | 275.27 | 2.98 | 777 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 97.08 | 102.27 | 0.14 |
| 2 | 150.05 | 79.28 | 0.17 |
| 4 | 207.52 | 55.25 | 0.20 |
| 8 | 282.87 | 38.14 | 0.24 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 13.96 | 0.99, 1.03, 1.05, 1.10 | 1.06 | True |
| 1 | 13.35 | 1.00, 1.04, 1.07, 1.12 | 1.06 | True |
| 2 | 13.29 | 1.00, 1.01, 1.05, 1.07 | 1.04 | True |
| 3 | 13.79 | 1.00, 1.01, 1.05, 1.08 | 1.04 | True |

Median measured wall time **13.35 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.59 | 13,914.72 | 0.02 | 361,056.02 | zero cached tokens reported |
| 32768 | 1.84 | 17,841.12 | 0.02 | 1,358,878.66 | zero cached tokens reported |
| 65536 | 3.54 | 18,502.24 | 0.03 | 2,652,312.92 | zero cached tokens reported |
| 131072 | 7.03 | 18,654.78 | 0.03 | 4,641,688.50 | zero cached tokens reported |
| 262144 | 14.22 | 18,432.20 | 0.04 | 7,574,664.82 | zero cached tokens reported |
