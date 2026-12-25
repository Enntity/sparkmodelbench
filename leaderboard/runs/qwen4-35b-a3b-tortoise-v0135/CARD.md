# qwen4-35b-a3b-nvfp4 · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121, 128 GB unified LPDDR5X) · Tortoise (v0.1.35 @ 39d52f9, native Rust + CUDA 13.0 sm_121)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `3d8371dc49fe`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.00 | 1083 |
| node-idempotency | True | True | 29.00 | 3180 |
| go-worker-pool | True | True | 95.20 | 3048 |
| go-transfer-ledger | True | True | 110.90 | 9218 |
| statement-redact | False | False | 240.10 | 19691 |
| stock-transfer | True | True | 4.30 | 356 |
| payment-recovery | True | True | 6.70 | 632 |
| ticket-routing | True | True | 3.00 | 219 |
| evidence-revisions | True | True | 3.10 | 286 |
| multilingual-evidence | True | True | 3.20 | 302 |
| long-context-retrieval | True | True | 4.10 | 83 |
| security-boundary | False | True | 9.20 | 757 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.33073 | 3.78 | 0 | 22.60 |
| Long 32K doc | 31,466 | 0.62127 | 1.86 | 0 | 25.93 |
| Overall | 55,671 | 0.92973 | 2.53 | 0 | 48.53 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 299.12 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 22.04 |
| 32768 | 38,153 | 6/6 | 42.36 |
| 65536 | 76,233 | 6/6 | 82.23 |
| 131072 | 144,573 | 6/6 | 152.49 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 133.35 | 32.40 | 4042 | 5/5 |
| prose | 84.21 | 16.90 | 1435 | 5/5 |
| structured | 208.33 | 3.80 | 773 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 109.24 | 114.24 | 0.11 |
| 2 | 143.32 | 76.36 | 0.13 |
| 4 | 173.98 | 48.15 | 0.27 |
| 8 | 235.70 | 35.18 | 0.39 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 28.47 | 5.58, 5.46, 12.39, 7.47 | 0.49 | True |
| 1 | 27.86 | 5.59, 5.46, 12.39, 7.44 | 0.47 | True |
| 2 | 27.97 | 5.59, 5.45, 12.32, 7.43 | 0.47 | True |
| 3 | 27.88 | 5.58, 5.45, 12.36, 7.42 | 0.49 | True |

Median measured wall time **27.88 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.44 | 5,689.32 | 0.02 | 425,028.54 | zero cached tokens reported |
| 32768 | 5.58 | 5,872.51 | 0.03 | 1,306,174.51 | zero cached tokens reported |
| 65536 | 11.11 | 5,899.18 | 0.03 | 2,231,772.52 | zero cached tokens reported |
| 131072 | 22.23 | 5,896.74 | 0.04 | 3,306,475.62 | zero cached tokens reported |
| 262144 | 44.73 | 5,859.87 | 0.06 | 4,515,364.48 | zero cached tokens reported |
