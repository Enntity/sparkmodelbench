# meta-models/Muse-Glimmer-1.5 · SparkModelBench

2x HP ZGX Nano G1n AI Station (NVIDIA GB10, 128 GB unified memory each), Ubuntu 24.04.5, kernel 6.17.0-1032-nvidia, driver 580.178.04, vm.compaction_proactiveness=0 · PlusTen-AI/Muse-Glimmer-1.5-TP1-2 v1.2.22 @ fe0b81984e2b3c187dc09b79b662ff441565f478 (C++/CUDA engine), ./start.sh (ops defaults)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `mg15-r2b-tp2-p6` · suite `ce3c465b4b84`

Ranked Protocol 6 · varied decode · seed SHA-256 `6128b012c48ace87c5abce6dda2b9aceb76de72774f851e152bcc13f9a59d96a`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 8.20 | 1108 |
| node-idempotency | True | True | 11.90 | 1610 |
| go-worker-pool | True | True | 53.90 | 2555 |
| go-transfer-ledger | True | True | 47.50 | 2601 |
| statement-redact | True | True | 32.20 | 2599 |
| stock-transfer | True | True | 2.90 | 403 |
| payment-recovery | True | True | 5.10 | 684 |
| ticket-routing | True | True | 1.80 | 223 |
| evidence-revisions | True | True | 2.40 | 368 |
| multilingual-evidence | False | True | 4.60 | 570 |
| long-context-retrieval | True | True | 4.40 | 97 |
| security-boundary | True | True | 4.20 | 285 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,302 | 1.32944 | 3.78 | 0 | 14.23 |
| Long 32K doc | 28,907 | 0.60176 | 1.83 | 0 | 8.31 |
| Overall | 51,209 | 0.91867 | 2.51 | 0 | 22.54 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 96.26 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,717 | 6/6 | 11.02 |
| 32768 | 19,237 | 6/6 | 15.14 |
| 65536 | 38,277 | 6/6 | 24.87 |
| 131072 | 72,447 | 6/6 | 45.23 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 152.10 | 11.62 | 1787 | 5/5 |
| prose | 53.41 | 30.45 | 1551 | 5/5 |
| structured | 361.68 | 2.80 | 920 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 93.24 | 100.86 | 0.22 |
| 2 | 141.61 | 87.63 | 0.32 |
| 4 | 217.37 | 74.10 | 0.46 |
| 8 | 346.11 | 57.41 | 0.73 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 27.03 | 3.73, 11.50, 14.91, 5.10 | 1.03 | True |
| 1 | 26.86 | 3.74, 11.50, 14.89, 5.10 | 1.03 | True |
| 2 | 27.56 | 3.76, 11.50, 14.91, 5.13 | 1.02 | True |
| 3 | 27.38 | 3.80, 11.56, 14.98, 5.17 | 1.03 | True |

Median measured wall time **27.38 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.92 | 4,277.56 | 0.01 | 546,024.13 | zero cached tokens reported |
| 32768 | 7.92 | 4,139.27 | 0.02 | 1,401,719.64 | zero cached tokens reported |
| 65536 | 17.26 | 3,796.21 | 0.03 | 2,035,216.30 | zero cached tokens reported |
| 131072 | 40.56 | 3,231.88 | 0.05 | 2,741,633.20 | zero cached tokens reported |
| 262144 | 105.17 | 2,492.63 | 0.07 | 3,536,560.36 | zero cached tokens reported |
