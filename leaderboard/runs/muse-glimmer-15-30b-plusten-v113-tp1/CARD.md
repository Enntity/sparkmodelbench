# meta-models/Muse-Glimmer-1.5 · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · PlusTen-AI/Muse-Glimmer-1.5-TP1-2 v1.1.3 @ 92af8ec (C++/CUDA engine, ./start.sh TP2)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `muse-glimmer15-plusten-v113-spark-tp1` · suite `0e06745d48fa`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 13.40 | 1114 |
| node-idempotency | True | True | 18.70 | 1625 |
| go-worker-pool | True | True | 70.40 | 2621 |
| go-transfer-ledger | True | True | 67.40 | 2385 |
| statement-redact | True | True | 43.90 | 2041 |
| stock-transfer | True | True | 4.00 | 392 |
| payment-recovery | True | True | 7.80 | 658 |
| ticket-routing | True | True | 2.90 | 220 |
| evidence-revisions | True | True | 4.20 | 389 |
| multilingual-evidence | False | True | 4.90 | 434 |
| long-context-retrieval | True | True | 5.40 | 103 |
| security-boundary | True | True | 7.10 | 282 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,302 | 1.36630 | 3.92 | 0 | 15.36 |
| Long 32K doc | 28,907 | 0.61434 | 1.85 | 0 | 9.94 |
| Overall | 51,209 | 0.94183 | 2.56 | 0 | 25.30 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 121.32 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,717 | 6/6 | 13.51 |
| 32768 | 19,237 | 6/6 | 18.47 |
| 65536 | 38,277 | 6/6 | 30.93 |
| 131072 | 72,447 | 6/6 | 58.41 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 103.25 | 16.07 | 1633 | 5/5 |
| prose | 26.23 | 48.59 | 1320 | 5/5 |
| structured | 171.44 | 4.96 | 779 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 58.77 | 62.28 | 0.26 |
| 2 | 87.16 | 48.04 | 0.40 |
| 4 | 152.60 | 49.58 | 0.60 |
| 8 | 251.20 | 40.77 | 0.91 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 35.33 | 4.27, 13.64, 16.21, 5.89 | 1.20 | True |
| 1 | 35.72 | 4.30, 13.68, 16.23, 5.93 | 1.20 | True |
| 2 | 33.81 | 4.23, 13.60, 16.16, 5.86 | 1.20 | True |
| 3 | 34.56 | 4.25, 13.62, 16.20, 5.87 | 1.21 | True |

Median measured wall time **34.56 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.12 | 3,854.67 | 0.15 | 55,440.13 | zero cached tokens reported |
| 32768 | 9.36 | 3,502.77 | 0.17 | 197,623.79 | zero cached tokens reported |
| 65536 | 21.45 | 3,055.82 | 0.19 | 343,025.23 | zero cached tokens reported |
| 131072 | 53.97 | 2,428.85 | 0.23 | 566,582.23 | zero cached tokens reported |
| 262144 | 152.29 | 1,721.38 | 0.31 | 844,775.58 | zero cached tokens reported |
