# Qwen4-35B-A3B-NVFP4-Hybrid · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · Flux Engine v1.3.0 (TheApathy/flux-engine @ f33b2f039)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `8b1bddad053f`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.50 | 874 |
| node-idempotency | True | True | 30.40 | 2344 |
| go-worker-pool | True | True | 45.60 | 1493 |
| go-transfer-ledger | True | True | 79.60 | 3606 |
| statement-redact | False | False | 32.80 | 518 |
| stock-transfer | True | True | 7.00 | 521 |
| payment-recovery | True | True | 10.60 | 818 |
| ticket-routing | True | True | 3.10 | 220 |
| evidence-revisions | True | True | 4.20 | 262 |
| multilingual-evidence | True | True | 4.70 | 340 |
| long-context-retrieval | True | True | 8.60 | 263 |
| security-boundary | True | True | 7.70 | 601 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.32165 | 3.75 | 0 | 19.40 |
| Long 32K doc | 31,466 | 0.61672 | 1.85 | 0 | 18.12 |
| Overall | 55,671 | 0.92322 | 2.52 | 0 | 37.52 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 264.19 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 18.74 |
| 32768 | 38,153 | 6/6 | 35.04 |
| 65536 | 76,233 | 6/6 | 70.17 |
| 131072 | 144,573 | 6/6 | 140.24 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 125.51 | 26.90 | 3317 | 5/5 |
| prose | 69.79 | 22.62 | 1603 | 5/5 |
| structured | 227.76 | 4.45 | 996 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 114.64 | 121.68 | 0.13 |
| 2 | 163.68 | 94.30 | 0.25 |
| 4 | 256.12 | 79.34 | 0.47 |
| 8 | 359.20 | 62.37 | 0.93 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 23.52 | 2.54, 4.21, 5.95, 7.72 | 1.26 | True |
| 1 | 21.47 | 2.54, 4.19, 5.91, 7.62 | 1.20 | True |
| 2 | 21.68 | 2.53, 4.21, 5.93, 7.65 | 1.20 | True |
| 3 | 21.79 | 2.53, 4.20, 5.90, 7.65 | 1.21 | True |

Median measured wall time **21.68 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.10 | 7,420.25 | 0.02 | 420,879.57 | zero cached tokens reported |
| 32768 | 4.57 | 7,174.20 | 0.02 | 1,460,640.10 | zero cached tokens reported |
| 65536 | 9.39 | 6,976.37 | 0.03 | 2,549,443.71 | zero cached tokens reported |
| 131072 | 19.31 | 6,786.61 | 0.03 | 4,257,243.08 | zero cached tokens reported |
| 262144 | 40.73 | 6,435.81 | 0.04 | 5,920,946.83 | zero cached tokens reported |
