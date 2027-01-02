# meta-models/Muse-Glimmer-1.5 · SparkModelBench

1x HP ZGX Nano G1n AI Station (NVIDIA GB10, 128 GB unified memory), Ubuntu 24.04.5, kernel 6.17.0-1032-nvidia, driver 580.178.04, vm.compaction_proactiveness=0 · PlusTen-AI/Muse-Glimmer-1.5-TP1-2 v1.2.22 @ fe0b81984e2b3c187dc09b79b662ff441565f478 (C++/CUDA engine), ./start-tp1.sh (ops defaults)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `mg15-r2-tp1-p6` · suite `ce3c465b4b84`

Ranked Protocol 6 · varied decode · seed SHA-256 `9e8284b090ec68144dee8b1676e4e63e738aa25e08b426e58d514ff829ba410c`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.10 | 1075 |
| node-idempotency | True | True | 20.10 | 1607 |
| go-worker-pool | True | True | 60.20 | 2565 |
| go-transfer-ledger | True | True | 50.00 | 2368 |
| statement-redact | True | True | 47.50 | 2618 |
| stock-transfer | True | True | 5.30 | 429 |
| payment-recovery | True | True | 8.60 | 682 |
| ticket-routing | True | True | 3.00 | 227 |
| evidence-revisions | True | True | 4.30 | 395 |
| multilingual-evidence | False | True | 4.40 | 395 |
| long-context-retrieval | True | True | 7.90 | 101 |
| security-boundary | True | True | 7.00 | 274 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,302 | 1.32871 | 3.78 | 0 | 21.07 |
| Long 32K doc | 28,907 | 0.60172 | 1.83 | 0 | 14.87 |
| Overall | 51,209 | 0.91833 | 2.51 | 0 | 35.94 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 170.72 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,717 | 6/6 | 18.80 |
| 32768 | 19,237 | 6/6 | 26.22 |
| 65536 | 38,277 | 6/6 | 44.04 |
| 131072 | 72,447 | 6/6 | 81.66 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 90.52 | 20.89 | 1882 | 5/5 |
| prose | 30.51 | 52.43 | 1592 | 5/5 |
| structured | 210.05 | 4.63 | 920 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 53.08 | 56.73 | 0.33 |
| 2 | 78.43 | 49.29 | 0.54 |
| 4 | 149.31 | 45.81 | 1.10 |
| 8 | 221.99 | 37.13 | 1.74 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 47.47 | 6.81, 23.04, 27.92, 11.48 | 1.88 | True |
| 1 | 47.99 | 6.90, 23.12, 28.01, 11.58 | 1.88 | True |
| 2 | 46.43 | 6.75, 22.96, 27.86, 11.42 | 1.88 | True |
| 3 | 46.23 | 6.74, 22.95, 27.84, 11.40 | 1.88 | True |

Median measured wall time **46.43 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 3.40 | 2,408.68 | 0.02 | 396,783.88 | zero cached tokens reported |
| 32768 | 14.54 | 2,253.85 | 0.03 | 1,054,107.96 | zero cached tokens reported |
| 65536 | 31.78 | 2,062.10 | 0.04 | 1,623,263.07 | zero cached tokens reported |
| 131072 | 74.37 | 1,762.51 | 0.06 | 2,360,424.28 | zero cached tokens reported |
| 262144 | 192.00 | 1,365.31 | 0.08 | 3,120,056.18 | zero cached tokens reported |
