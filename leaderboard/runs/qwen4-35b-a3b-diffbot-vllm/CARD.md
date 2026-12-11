# qwen4 · SparkModelBench

NVIDIA DGX Spark (GB10, 128 GB) · vLLM (pinned vllm/vllm-openai image) with the recipe's mounted kernels and hooks, recipe/dgx-spark/serve.sh of the release

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `f962fdbdaf00`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 8.70 | 805 |
| node-idempotency | True | True | 17.00 | 1809 |
| go-worker-pool | True | True | 65.20 | 3469 |
| go-transfer-ledger | True | True | 53.90 | 3066 |
| statement-redact | False | True | 19.40 | 1313 |
| stock-transfer | True | True | 3.60 | 321 |
| payment-recovery | True | True | 5.90 | 542 |
| ticket-routing | True | True | 3.10 | 255 |
| evidence-revisions | True | True | 2.50 | 246 |
| multilingual-evidence | True | True | 3.00 | 268 |
| long-context-retrieval | True | True | 3.30 | 51 |
| security-boundary | False | True | 13.00 | 957 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.32211 | 3.75 | 0 | 12.62 |
| Long 32K doc | 31,466 | 0.61037 | 1.84 | 0 | 9.87 |
| Overall | 55,671 | 0.91983 | 2.51 | 0 | 22.49 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 95.98 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 9.29 |
| 32768 | 38,153 | 6/6 | 14.51 |
| 65536 | 76,233 | 6/6 | 25.00 |
| 131072 | 144,573 | 6/6 | 47.18 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 107.18 | 51.56 | 5388 | 5/5 |
| prose | 68.92 | 24.93 | 1638 | 5/5 |
| structured | 134.71 | 7.49 | 996 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 89.81 | 93.69 | 0.13 |
| 2 | 125.97 | 69.40 | 0.21 |
| 4 | 192.57 | 52.08 | 0.20 |
| 8 | 237.49 | 34.65 | 0.36 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 21.93 | 3.56, 7.49, 8.45, 8.20 | 2.61 | True |
| 1 | 21.68 | 3.53, 7.22, 8.18, 7.93 | 2.39 | True |
| 2 | 21.58 | 3.53, 7.22, 8.18, 7.93 | 2.38 | True |
| 3 | 21.63 | 3.53, 7.22, 8.18, 7.93 | 2.39 | True |

Median measured wall time **21.63 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.27 | 6,422.65 | 0.32 | 25,834.53 | unverified |
| 32768 | 4.74 | 6,910.19 | 0.12 | 285,661.98 | unverified |
| 65536 | 9.52 | 6,887.57 | 0.13 | 490,943.14 | unverified |
| 131072 | 19.41 | 6,753.51 | 0.17 | 777,940.01 | unverified |
| 262144 | 41.07 | 6,383.17 | 0.27 | 963,605.29 | unverified |
