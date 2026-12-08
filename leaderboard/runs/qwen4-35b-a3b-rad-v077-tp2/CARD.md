# qwen4-35b-a3b-nvfp4 · SparkModelBench

2x NVIDIA DGX Spark (GB10) · RAD v0.77.0 (2x Spark TP=2)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `c121bd975c70`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.00 | 1362 |
| node-idempotency | True | True | 47.40 | 6568 |
| go-worker-pool | True | True | 126.30 | 12725 |
| go-transfer-ledger | True | True | 123.10 | 12595 |
| statement-redact | False | False | 67.90 | 8382 |
| stock-transfer | True | True | 5.50 | 452 |
| payment-recovery | True | True | 7.50 | 700 |
| ticket-routing | True | True | 2.70 | 195 |
| evidence-revisions | True | True | 3.40 | 279 |
| multilingual-evidence | True | True | 3.50 | 330 |
| long-context-retrieval | True | True | 5.20 | 102 |
| security-boundary | False | True | 6.90 | 705 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.32411 | 3.76 | 0 | 30.22 |
| Long 32K doc | 31,466 | 0.61847 | 1.86 | 0 | 32.69 |
| Overall | 55,671 | 0.92527 | 2.52 | 0 | 62.90 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 412.30 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 29.27 |
| 32768 | 38,153 | 6/6 | 56.32 |
| 65536 | 76,233 | 6/6 | 111.08 |
| 131072 | 144,573 | 6/6 | 215.63 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 176.56 | 21.01 | 3626 | 5/5 |
| prose | 106.27 | 17.28 | 1822 | 5/5 |
| structured | 275.40 | 3.07 | 798 | 4/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 26.25 | 4.29, 7.67, 11.14, 14.57 | 1.01 | True |
| 1 | 26.29 | 4.28, 7.65, 11.11, 14.52 | 1.02 | True |
| 2 | 25.54 | 4.30, 7.67, 11.12, 14.56 | 1.02 | True |
| 3 | 26.01 | 4.29, 7.65, 11.10, 14.52 | 1.02 | True |

Median measured wall time **26.01 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.95 | 4,203.85 | 0.04 | 194,123.22 | zero cached tokens reported |
| 32768 | 7.68 | 4,266.39 | 0.04 | 736,343.00 | zero cached tokens reported |
| 65536 | 15.48 | 4,232.48 | 0.05 | 1,396,076.09 | zero cached tokens reported |
| 131072 | 31.63 | 4,144.35 | 0.05 | 2,710,955.76 | zero cached tokens reported |
| 262144 | 66.85 | 3,921.51 | 0.06 | 4,496,697.94 | zero cached tokens reported |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 116.57 | 148.67 | 0.45 |
| 2 | 182.72 | 97.65 | 0.20 |
| 4 | 263.89 | 74.82 | 0.24 |
| 8 | 404.18 | 59.52 | 0.39 |
