# qwen4-35b-a3b-nvfp4 · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121, 128 GB unified LPDDR5X) · Tortoise (qwen4-engine v0.1.11 @ fc03188, native Rust + CUDA 13.0 sm_121)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `24a0c83f14e7`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 14.20 | 1217 |
| node-idempotency | True | True | 27.80 | 2713 |
| go-worker-pool | False | False | 116.20 | 8424 |
| go-transfer-ledger | False | False | 113.40 | 8425 |
| statement-redact | False | True | 26.20 | 1970 |
| stock-transfer | True | True | 7.50 | 537 |
| payment-recovery | True | True | 9.40 | 794 |
| ticket-routing | True | True | 4.60 | 300 |
| evidence-revisions | True | True | 4.00 | 287 |
| multilingual-evidence | True | True | 4.20 | 332 |
| long-context-retrieval | True | True | 7.90 | 247 |
| security-boundary | False | True | 14.60 | 1038 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.32616 | 3.77 | 0 | 29.62 |
| Long 32K doc | 31,466 | 0.61532 | 1.85 | 0 | 35.38 |
| Overall | 55,671 | 0.92438 | 2.52 | 0 | 65.00 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 372.88 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 26.84 |
| 32768 | 38,153 | 6/6 | 50.06 |
| 65536 | 76,233 | 6/6 | 99.55 |
| 131072 | 144,573 | 6/6 | 196.43 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 106.70 | 67.41 | 7178 | 4/5 |
| prose | 74.49 | 25.65 | 1931 | 5/5 |
| structured | 177.27 | 4.70 | 797 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 90.05 | 93.57 | 0.12 |
| 2 | 100.48 | 53.34 | 0.20 |
| 4 | 128.11 | 34.12 | 0.41 |
| 8 | 175.00 | 24.58 | 0.60 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 35.30 | 5.35, 12.40, 16.30, 5.47 | 0.77 | True |
| 1 | 34.16 | 5.01, 12.09, 15.96, 5.18 | 0.81 | True |
| 2 | 35.48 | 5.07, 12.03, 15.84, 5.26 | 0.72 | True |
| 3 | 37.75 | 6.42, 15.99, 19.72, 8.37 | 1.19 | True |

Median measured wall time **35.48 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.63 | 5,013.12 | 0.02 | 350,010.68 | zero cached tokens reported |
| 32768 | 6.51 | 5,033.84 | 0.03 | 1,130,671.82 | zero cached tokens reported |
| 65536 | 13.30 | 4,926.65 | 0.03 | 1,912,231.56 | zero cached tokens reported |
| 131072 | 29.83 | 4,393.82 | 0.04 | 3,064,577.98 | zero cached tokens reported |
| 262144 | 61.62 | 4,254.44 | 0.06 | 4,126,627.31 | zero cached tokens reported |
