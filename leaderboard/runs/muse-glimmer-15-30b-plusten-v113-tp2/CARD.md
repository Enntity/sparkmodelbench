# meta-models/Muse-Glimmer-1.5 · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each) · PlusTen-AI/Muse-Glimmer-1.5-TP1-2 v1.1.3 @ 92af8ec (C++/CUDA engine, ./start.sh TP2)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `muse-glimmer15-plusten-v113-spark` · suite `0e06745d48fa`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 7.60 | 1156 |
| node-idempotency | True | True | 11.60 | 1573 |
| go-worker-pool | True | True | 58.80 | 3273 |
| go-transfer-ledger | True | True | 51.00 | 2807 |
| statement-redact | True | True | 26.70 | 2130 |
| stock-transfer | True | True | 2.50 | 393 |
| payment-recovery | True | True | 4.70 | 660 |
| ticket-routing | True | True | 1.90 | 214 |
| evidence-revisions | True | True | 2.40 | 365 |
| multilingual-evidence | False | True | 2.40 | 395 |
| long-context-retrieval | True | True | 3.30 | 98 |
| security-boundary | True | True | 4.70 | 298 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,302 | 1.36648 | 3.92 | 0 | 11.85 |
| Long 32K doc | 28,907 | 0.61431 | 1.85 | 0 | 6.03 |
| Overall | 51,209 | 0.94189 | 2.56 | 0 | 17.87 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 74.44 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,717 | 6/6 | 8.34 |
| 32768 | 19,237 | 6/6 | 11.77 |
| 65536 | 38,277 | 6/6 | 18.99 |
| 131072 | 72,447 | 6/6 | 35.34 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 170.42 | 11.12 | 1857 | 5/5 |
| prose | 46.77 | 28.91 | 1344 | 5/5 |
| structured | 291.44 | 2.86 | 779 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 96.79 | 104.05 | 0.19 |
| 2 | 162.95 | 94.47 | 0.30 |
| 4 | 225.59 | 71.28 | 0.44 |
| 8 | 387.85 | 68.47 | 0.69 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 21.46 | 2.70, 4.66, 9.63, 5.64 | 0.73 | True |
| 1 | 22.59 | 2.70, 4.66, 9.59, 5.63 | 0.73 | True |
| 2 | 21.17 | 2.68, 4.63, 9.57, 5.60 | 0.73 | True |
| 3 | 20.93 | 2.68, 4.63, 9.55, 5.58 | 0.99 | True |

Median measured wall time **21.17 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.39 | 5,878.43 | 0.11 | 76,718.49 | zero cached tokens reported |
| 32768 | 5.70 | 5,747.57 | 0.13 | 254,978.10 | zero cached tokens reported |
| 65536 | 12.83 | 5,106.92 | 0.15 | 443,509.04 | zero cached tokens reported |
| 131072 | 31.87 | 4,113.13 | 0.19 | 696,861.59 | zero cached tokens reported |
| 262144 | 88.83 | 2,950.93 | 0.26 | 1,007,738.41 | zero cached tokens reported |
