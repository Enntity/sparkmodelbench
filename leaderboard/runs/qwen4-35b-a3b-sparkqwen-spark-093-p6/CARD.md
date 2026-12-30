# qwen4-35b-a3b-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified, Ubuntu 24.04.5, driver 580.196.07, dynamic sparkgov, uncapped) · SparkQwen 0.9.3 (spark) @ 24a2188d24412cd4ae2c7f553aa699330d9f8c07, Enntity/atlas 6d651cb5a32810c8d00947996a4dc6c7f6d61247

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ec42470de920`

Ranked Protocol 6 · varied decode · seed SHA-256 `538f5e11a47d9e027dc375357443c20aade22e3752487578fb8051d6fd1dabaf`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 18.80 | 1240 |
| node-idempotency | True | True | 23.30 | 3566 |
| go-worker-pool | True | True | 69.60 | 4412 |
| go-transfer-ledger | False | True | 65.10 | 4092 |
| statement-redact | False | False | 111.40 | 16575 |
| stock-transfer | True | True | 7.80 | 445 |
| payment-recovery | True | True | 11.00 | 817 |
| ticket-routing | True | True | 5.30 | 304 |
| evidence-revisions | True | True | 5.00 | 311 |
| multilingual-evidence | True | True | 4.00 | 295 |
| long-context-retrieval | True | True | 2.40 | 97 |
| security-boundary | True | True | 6.60 | 791 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.32380 | 3.76 | 0 | 31.60 |
| Long 32K doc | 31,466 | 0.61579 | 1.85 | 0 | 32.25 |
| Overall | 55,671 | 0.92362 | 2.52 | 0 | 63.85 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 147.22 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 8.73 |
| 32768 | 38,153 | 6/6 | 15.73 |
| 65536 | 76,233 | 6/6 | 30.97 |
| 131072 | 144,573 | 6/6 | 91.79 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 206.75 | 29.86 | 6151 | 4/5 |
| prose | 129.96 | 13.24 | 1690 | 5/5 |
| structured | 438.14 | 3.03 | 1200 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 151.18 | 161.90 | 0.12 |
| 2 | 205.65 | 127.23 | 0.15 |
| 4 | 330.21 | 95.47 | 0.22 |
| 8 | 432.69 | 67.13 | 0.37 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 14.05 | 1.67, 2.46, 3.34, 4.21 | 1.02 | True |
| 1 | 13.68 | 1.73, 2.53, 3.41, 4.31 | 1.03 | True |
| 2 | 14.38 | 1.73, 2.54, 3.42, 4.30 | 1.04 | True |
| 3 | 14.18 | 1.72, 2.54, 3.42, 4.30 | 1.00 | True |

Median measured wall time **14.18 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.78 | 10,468.73 | 0.03 | 332,683.56 | zero cached tokens reported |
| 32768 | 3.02 | 10,845.34 | 0.03 | 1,204,927.38 | zero cached tokens reported |
| 65536 | 6.23 | 10,522.94 | 0.03 | 2,046,784.72 | zero cached tokens reported |
| 131072 | 13.21 | 9,923.09 | 0.04 | 2,977,555.66 | zero cached tokens reported |
| 262144 | 30.17 | 8,687.62 | 0.06 | 4,383,532.32 | zero cached tokens reported |
