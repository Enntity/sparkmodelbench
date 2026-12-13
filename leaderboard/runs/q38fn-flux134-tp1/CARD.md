# Qwen3.8-Flash-Next · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · TheApathy/flux-engine v1.3.4 (8bbc18b), release v133 recipe

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `q38fn-flux134-tp1` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 44.40 | 2562 |
| node-idempotency | True | True | 53.60 | 3145 |
| go-worker-pool | True | True | 171.60 | 7313 |
| go-transfer-ledger | True | True | 142.50 | 6792 |
| statement-redact | False | True | 249.90 | 12411 |
| stock-transfer | True | True | 8.50 | 480 |
| payment-recovery | True | True | 14.90 | 911 |
| ticket-routing | True | True | 8.10 | 458 |
| evidence-revisions | True | True | 10.60 | 631 |
| multilingual-evidence | True | True | 10.10 | 572 |
| long-context-retrieval | True | True | 10.00 | 437 |
| security-boundary | False | True | 11.30 | 682 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.50396 | 4.50 | 0 | 26.50 |
| Long 32K doc | 31,466 | 0.69528 | 2.00 | 0 | 18.98 |
| Overall | 55,671 | 1.04688 | 2.85 | 0 | 45.48 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 323.66 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 27.33 |
| 32768 | 38,171 | 6/6 | 45.93 |
| 65536 | 76,251 | 6/6 | 84.27 |
| 131072 | 144,591 | 6/6 | 166.13 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 83.41 | 22.85 | 1830 | 5/5 |
| prose | 55.52 | 20.22 | 1112 | 5/5 |
| structured | 92.34 | 6.71 | 599 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 75.60 | 80.22 | 0.21 |
| 2 | 103.44 | 55.82 | 0.27 |
| 4 | 167.25 | 45.24 | 0.36 |
| 8 | 243.92 | 33.17 | 0.55 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 33.36 | 2.91, 4.99, 7.17, 9.43 | 1.40 | True |
| 1 | 32.87 | 2.75, 4.82, 6.97, 9.25 | 1.40 | True |
| 2 | 33.29 | 2.74, 4.80, 6.98, 9.24 | 1.40 | True |
| 3 | 32.73 | 2.74, 4.80, 6.97, 9.25 | 1.40 | True |

Median measured wall time **32.87 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.18 | 6,923.43 | 0.04 | 235,064.56 | zero cached tokens reported |
| 32768 | 4.75 | 6,895.86 | 0.04 | 750,543.99 | zero cached tokens reported |
| 65536 | 9.87 | 6,640.31 | 0.05 | 1,287,670.70 | zero cached tokens reported |
| 131072 | 20.68 | 6,337.71 | 0.06 | 2,314,614.68 | zero cached tokens reported |
| 262144 | 45.27 | 5,790.72 | 0.07 | 3,689,259.18 | zero cached tokens reported |
