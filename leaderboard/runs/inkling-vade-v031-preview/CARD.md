# inkling-2-mini · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified) · Vade v0.3.1 (unreleased)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `inkling-2-mini-vade-v031-preview` · suite `a90736ba4bec`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.70 | 1137 |
| node-idempotency | True | True | 22.80 | 2184 |
| go-worker-pool | False | True | 36.30 | 1722 |
| go-transfer-ledger | False | True | 64.00 | 4086 |
| statement-redact | False | True | 37.20 | 2635 |
| stock-transfer | True | True | 3.10 | 243 |
| payment-recovery | True | True | 4.40 | 412 |
| ticket-routing | True | True | 2.50 | 163 |
| evidence-revisions | True | True | 3.80 | 394 |
| multilingual-evidence | True | True | 4.10 | 410 |
| long-context-retrieval | True | True | 5.80 | 215 |
| security-boundary | True | True | 7.30 | 475 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 29,490 | 1.09181 | 2.98 | 0 | 25.66 |
| Long 32K doc | 42,107 | 0.43951 | 1.55 | 0 | 28.27 |
| Overall | 71,597 | 0.70819 | 2.03 | 0 | 53.93 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 135.68 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 15.58 |
| 32768 | 19,104 | 6/6 | 22.23 |
| 65536 | 38,144 | 6/6 | 35.97 |
| 131072 | 72,314 | 6/6 | 61.90 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 95.10 | 36.20 | 3318 | 5/5 |
| prose | 54.43 | 20.80 | 1114 | 5/5 |
| structured | 151.72 | 6.98 | 1024 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 65.50 | 69.21 | 0.22 |
| 2 | 96.28 | 53.94 | 0.27 |
| 4 | 154.02 | 41.25 | 0.34 |
| 8 | 207.27 | 29.14 | 0.51 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 29.68 | 4.19, 13.76, 12.76, 11.76 | 0.12 | False |
| 1 | 30.06 | 4.16, 13.65, 12.65, 11.65 | 0.10 | False |
| 2 | 28.30 | 4.02, 13.42, 12.42, 11.42 | 0.12 | False |
| 3 | 29.22 | 4.02, 13.49, 12.49, 11.49 | 0.11 | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.68 | 4,870.89 | 0.02 | 514,249.84 | zero cached tokens reported |
| 32768 | 7.28 | 4,498.36 | 0.05 | 702,256.70 | zero cached tokens reported |
| 65536 | 15.99 | 4,098.63 | 0.09 | 731,649.05 | zero cached tokens reported |
| 131072 | 37.67 | 3,479.08 | 0.17 | 759,397.45 | zero cached tokens reported |
| 262144 | 98.80 | 2,653.19 | 0.34 | 761,842.76 | zero cached tokens reported |
