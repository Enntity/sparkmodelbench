# BeastLlama-dsv41-1214 · SparkModelBench

2x NVIDIA DGX Spark GB10, 128 GB unified LPDDR5x per system, stock GPU clocks, clock cap reset on both · BeastLlama TensorFold Zig v1.9.1 pure-exact (https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/releases/tag/v1.9.1). Native server b854150216813ded4e7bcb5afc2a70e4e2d1e721969d8093197348669450bf78, lane worker 5d5138d6819d6a479baeb64e32a59b1c10d1505fc76f3509cbcf7dde4a07519f, v15.env c8e0a8e0b674e3c701a940daab2fc483265513f49874d24ec24e00a7f34a77e5. CUDA 13.3, R32 compressed attention >= 2048 rows, compact X3LD decode tiles max_r=64, Engram scratch alias (+712 MiB/Spark), split-tier direct NVMe prompt cache (>=64K, 64 GiB/rank), L2 prefetch + bus pacing + ENGINE_CPU=19 + GRAPH_CAP=128.

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `b6460788a488`

Ranked Protocol 6 · varied decode · seed SHA-256 `9dc58157723e719d81e085797efd61d62d8fb6d5886fdc81c805814b460d1c31`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 29.00 | 1636 |
| node-idempotency | True | True | 59.50 | 3849 |
| go-worker-pool | True | True | 152.00 | 8155 |
| go-transfer-ledger | True | True | 182.20 | 11076 |
| statement-redact | True | False | 304.70 | 16533 |
| stock-transfer | True | True | 13.20 | 596 |
| payment-recovery | True | True | 13.50 | 726 |
| ticket-routing | True | True | 4.80 | 184 |
| evidence-revisions | True | True | 4.80 | 258 |
| multilingual-evidence | True | True | 6.10 | 337 |
| long-context-retrieval | True | True | 4.40 | 100 |
| security-boundary | True | True | 12.70 | 650 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30133 | 3.67 | 0 | 76.33 |
| Long 32K doc | 31,430 | 0.55978 | 1.75 | 0 | 72.29 |
| Overall | 54,957 | 0.87724 | 2.40 | 0 | 148.62 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 102.24 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 14.28 |
| 32768 | 19,115 | 6/6 | 16.11 |
| 65536 | 38,155 | 6/6 | 27.69 |
| 131072 | 72,325 | 6/6 | 44.16 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 72.52 | 71.96 | 5485 | 5/5 |
| prose | 51.29 | 47.04 | 2383 | 5/5 |
| structured | 109.26 | 7.25 | 771 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 54.28 | 58.90 | 0.39 |
| 2 | 73.33 | 42.00 | 0.69 |
| 4 | 98.33 | 29.47 | 1.31 |
| 8 | 121.14 | 19.50 | 2.79 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 31.72 | 3.06, 6.49, 10.24, 14.27 | 0.17 | True |
| 1 | 31.54 | 3.07, 6.50, 10.26, 14.27 | 0.17 | True |
| 2 | 31.03 | 3.07, 6.49, 10.26, 14.32 | 0.16 | True |
| 3 | 31.33 | 3.07, 6.50, 10.28, 14.31 | 0.17 | True |

Median measured wall time **31.33 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.85 | 4,415.67 | 0.00 | 3,497,865.07 | zero cached tokens reported |
| 32768 | 5.80 | 5,648.33 | 0.00 | 8,987,383.43 | zero cached tokens reported |
| 65536 | 11.43 | 5,731.84 | 0.01 | 12,433,314.36 | zero cached tokens reported |
| 131072 | 23.16 | 5,658.15 | 0.01 | 13,439,146.93 | zero cached tokens reported |
| 262144 | 48.91 | 5,359.44 | 0.02 | 13,904,630.56 | zero cached tokens reported |
