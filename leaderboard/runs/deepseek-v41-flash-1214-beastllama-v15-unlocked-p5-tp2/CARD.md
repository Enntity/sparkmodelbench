# BeastLlama-dsv41-1214 · SparkModelBench

2x NVIDIA DGX Spark GB10, 128 GB unified LPDDR5x per system, stock GPU clocks, clock cap reset on both · BeastLlama TensorFold Zig v1.5 Wave 2c. Native server d15d2d980845b8f9b61cf424cb85333045790aff6ac5188f36641b55327cda28, lane worker 3a4d8c7d7278b5e5c64929d64004c37fdf575740803e110856e32387216aeffa. CUDA 13.3, R32 compressed attention >= 2048 rows, compact X3LD decode tiles max_r=64.

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `37fb27adbbcf`

Ranked Protocol 5 · varied decode · seed SHA-256 `1757163c6f751f004858a0ae3aa58ecb2d580245f68f43bb0ba68bc61953e106`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 29.20 | 1636 |
| node-idempotency | True | True | 60.30 | 3849 |
| go-worker-pool | True | True | 202.70 | 10528 |
| go-transfer-ledger | True | True | 183.30 | 11037 |
| statement-redact | True | False | 304.50 | 16533 |
| stock-transfer | True | True | 13.10 | 596 |
| payment-recovery | True | True | 13.50 | 726 |
| ticket-routing | True | True | 4.80 | 184 |
| evidence-revisions | True | True | 4.70 | 258 |
| multilingual-evidence | True | True | 6.00 | 337 |
| long-context-retrieval | True | True | 4.30 | 100 |
| security-boundary | True | True | 12.80 | 650 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30133 | 3.67 | 0 | 76.22 |
| Long 32K doc | 31,430 | 0.55978 | 1.75 | 0 | 72.33 |
| Overall | 54,957 | 0.87724 | 2.40 | 0 | 148.56 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 102.23 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 13.79 |
| 32768 | 19,115 | 6/6 | 16.23 |
| 65536 | 38,155 | 6/6 | 27.78 |
| 131072 | 72,325 | 6/6 | 44.43 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 70.48 | 79.19 | 5416 | 5/5 |
| prose | 50.70 | 52.15 | 2729 | 5/5 |
| structured | 108.66 | 7.45 | 776 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 53.62 | 58.25 | 0.39 |
| 2 | 75.20 | 42.40 | 0.54 |
| 4 | 106.12 | 31.48 | 1.50 |
| 8 | 139.92 | 20.89 | 1.92 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 31.34 | 3.05, 6.49, 10.25, 14.36 | 0.17 | True |
| 1 | 31.39 | 3.07, 6.54, 10.30, 14.33 | 0.17 | True |
| 2 | 31.24 | 3.06, 6.51, 10.25, 14.28 | 0.17 | True |
| 3 | 31.35 | 3.05, 6.55, 10.37, 14.37 | 0.17 | True |

Median measured wall time **31.35 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.85 | 4,423.91 | 0.00 | 4,364,411.29 | zero cached tokens reported |
| 32768 | 5.76 | 5,691.57 | 0.00 | 10,539,723.38 | zero cached tokens reported |
| 65536 | 11.37 | 5,763.46 | 0.01 | 12,423,886.26 | zero cached tokens reported |
| 131072 | 23.03 | 5,691.31 | 0.01 | 13,367,873.53 | zero cached tokens reported |
| 262144 | 48.04 | 5,456.64 | 0.02 | 15,436,579.91 | zero cached tokens reported |
