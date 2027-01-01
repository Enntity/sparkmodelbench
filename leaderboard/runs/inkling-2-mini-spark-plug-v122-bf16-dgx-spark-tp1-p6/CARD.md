# inkling-2-mini · SparkModelBench

1x NVIDIA DGX Spark GB10 (128GB) · spark-plug (2200 MHz house cap, pure BF16 dense / Official weights)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `bf59d1157a66`

Ranked Protocol 6 · varied decode · seed SHA-256 `57832dc0b39f3bfb1863776d576088780b875f5cc1536122013ab841dc526af5`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.90 | 1103 |
| node-idempotency | True | True | 22.30 | 2448 |
| go-worker-pool | True | True | 65.80 | 3944 |
| go-transfer-ledger | True | True | 59.80 | 3659 |
| statement-redact | True | True | 40.40 | 2897 |
| stock-transfer | True | True | 3.40 | 269 |
| payment-recovery | True | True | 3.70 | 389 |
| ticket-routing | True | True | 2.10 | 162 |
| evidence-revisions | True | True | 4.10 | 411 |
| multilingual-evidence | True | True | 3.70 | 411 |
| long-context-retrieval | True | True | 6.10 | 321 |
| security-boundary | True | True | 6.70 | 513 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 29,490 | 1.09460 | 2.99 | 0 | 14.68 |
| Long 32K doc | 42,107 | 0.44303 | 1.56 | 0 | 12.14 |
| Overall | 71,597 | 0.71141 | 2.04 | 0 | 26.82 |

## Enntity · long-context 2-hop needles

Overall: **21/24** (87.50%) in 246.88 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 14.60 |
| 32768 | 19,104 | 5/6 | 56.79 |
| 65536 | 38,144 | 5/6 | 69.29 |
| 131072 | 72,314 | 5/6 | 106.20 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 105.23 | 32.53 | 3421 | 5/5 |
| prose | 65.97 | 21.47 | 1376 | 5/5 |
| structured | 564.18 | 2.34 | 1155 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 81.09 | 86.78 | 0.21 |
| 2 | 119.87 | 65.40 | 0.28 |
| 4 | 166.36 | 47.38 | 0.51 |
| 8 | 260.17 | 35.99 | 0.62 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 24.29 | 2.68, 4.83, 7.14, 9.23 | 1.40 | True |
| 1 | 23.76 | 2.60, 4.61, 6.92, 9.04 | 1.38 | True |
| 2 | 24.25 | 2.65, 4.66, 6.93, 9.04 | 1.39 | True |
| 3 | 23.93 | 2.71, 4.78, 7.09, 9.27 | 1.38 | True |

Median measured wall time **23.93 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.25 | 6,561.89 | 0.13 | 64,922.61 | zero cached tokens reported |
| 32768 | 5.30 | 6,182.87 | 0.12 | 285,806.49 | zero cached tokens reported |
| 65536 | 12.09 | 5,419.92 | 0.16 | 413,753.05 | zero cached tokens reported |
| 131072 | 30.32 | 4,323.53 | 0.19 | 678,521.32 | zero cached tokens reported |
| 262144 | 105.01 | 2,496.37 | 0.25 | 1,031,794.89 | zero cached tokens reported |
