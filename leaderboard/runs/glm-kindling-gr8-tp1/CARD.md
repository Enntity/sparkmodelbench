# glm-5.3-flash · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · kindlingai/recipes c35fdbc, gr8 v1.2.0

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `glm-kindling-gr8-tp1` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | False | True | 19.00 | 534 |
| node-idempotency | False | True | 32.30 | 1011 |
| go-worker-pool | False | False | 317.20 | 4910 |
| go-transfer-ledger | False | True | 117.10 | 2696 |
| statement-redact | False | True | 70.00 | 1534 |
| stock-transfer | False | True | 7.40 | 147 |
| payment-recovery | False | True | 11.20 | 307 |
| ticket-routing | False | True | 5.00 | 105 |
| evidence-revisions | False | True | 4.40 | 96 |
| multilingual-evidence | False | True | 5.50 | 148 |
| long-context-retrieval | False | True | 16.70 | 41 |
| security-boundary | False | True | 11.00 | 281 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,380 | 1.55960 | 4.76 | 0 | 1,305.42 |
| Long 32K doc | — | — | — | — | error (HTTP 500: {"error":{"message":"engine error: prompt too long for prompt_logprobs (max 1024)","type":"InternalServerError","param":null,"code":500}}) |
| Overall | 22,380 | 1.55960 | 4.76 | 0 | 1,305.42 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 465.18 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 13,281 | 6/6 | 37.29 |
| 32768 | 26,436 | 6/6 | 68.88 |
| 65536 | 52,880 | 6/6 | 133.08 |
| 131072 | 100,064 | 6/6 | 225.93 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 44.62 | 44.90 | 1978 | 5/5 |
| prose | 23.41 | 40.78 | 945 | 5/5 |
| structured | 62.54 | 7.51 | 437 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 35.88 | 38.96 | 0.56 |
| 2 | 41.32 | 23.00 | 1.06 |
| 4 | 54.16 | 15.94 | 2.07 |
| 8 | 56.04 | 15.45 | 10.87 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 130.08 | 17.24, 63.95, 87.56, 111.04 | 2.33 | True |
| 1 | 119.83 | 18.73, 70.01, 99.31, 94.97 | 2.33 | True |
| 2 | 119.86 | 17.55, 69.03, 98.98, 95.00 | 2.34 | True |
| 3 | 130.28 | 17.54, 63.99, 87.29, 111.22 | 2.33 | True |

Median measured wall time **119.86 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 8.14 | 1,006.83 | 4.25 | 1,927.27 | zero cached tokens reported |
| 32768 | 32.21 | 1,017.30 | 4.36 | 7,513.50 | zero cached tokens reported |
| 65536 | 65.23 | 1,004.65 | 4.52 | 14,496.97 | zero cached tokens reported |
| 131072 | 135.65 | 966.23 | 4.86 | 26,977.03 | zero cached tokens reported |

Outside the declared context limit including output reserve: 262144.
