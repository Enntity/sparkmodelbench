# DeepSeek-V4.1-Flash-1214-0104 · SparkModelBench

4x NVIDIA DGX Spark GB10 (512 GiB UMA, 2200 MHz capped) · NaiZi v1.4.0 --strict

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `9a06fe67b06f`

Ranked Protocol 5 · varied decode · seed SHA-256 `c1906e70769eba9d57ed62cea5af06ba9f22eee1550cf1e2fa760dfb918ab5f2`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.80 | 1041 |
| node-idempotency | True | True | 21.50 | 1983 |
| go-worker-pool | True | True | 168.80 | 11573 |
| go-transfer-ledger | True | True | 87.40 | 7843 |
| statement-redact | True | False | 303.80 | 26340 |
| stock-transfer | True | True | 7.10 | 459 |
| payment-recovery | True | True | 10.90 | 710 |
| ticket-routing | True | True | 3.90 | 236 |
| evidence-revisions | True | True | 3.70 | 289 |
| multilingual-evidence | True | True | 4.00 | 315 |
| long-context-retrieval | True | True | 2.80 | 118 |
| security-boundary | True | True | 7.10 | 495 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29451 | 3.65 | 0 | 128.58 |
| Long 32K doc | 31,430 | 0.55354 | 1.74 | 0 | 159.49 |
| Overall | 54,957 | 0.87075 | 2.39 | 0 | 288.07 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 94.90 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 10.78 |
| 32768 | 19,115 | 6/6 | 15.32 |
| 65536 | 38,155 | 6/6 | 26.64 |
| 131072 | 72,325 | 6/6 | 42.16 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 99.17 | 57.00 | 5496 | 5/5 |
| prose | 69.17 | 30.77 | 2344 | 5/5 |
| structured | 127.51 | 6.03 | 773 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 96.37 | 104.70 | 0.22 |
| 2 | 152.56 | 86.12 | 0.30 |
| 4 | 209.19 | 60.74 | 0.40 |
| 8 | 290.34 | 41.48 | 0.60 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 16.13 | 1.29, 1.57, 1.89, 2.23 | 1.34 | True |
| 1 | 16.72 | 1.28, 1.56, 1.90, 2.22 | 1.37 | True |
| 2 | 15.77 | 1.28, 1.56, 1.90, 2.24 | 1.36 | True |
| 3 | 14.99 | 1.28, 1.56, 1.90, 2.23 | 1.36 | True |

Median measured wall time **15.77 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.69 | 11,808.82 | 0.00 | 3,853,245.53 | zero cached tokens reported |
| 32768 | 2.20 | 14,878.21 | 0.00 | 12,998,016.66 | zero cached tokens reported |
| 65536 | 4.28 | 15,300.53 | 0.00 | 23,805,303.30 | zero cached tokens reported |
| 131072 | 8.49 | 15,429.10 | 0.01 | 21,455,557.37 | zero cached tokens reported |
| 262144 | 17.10 | 15,329.68 | 0.01 | 21,084,533.10 | zero cached tokens reported |
