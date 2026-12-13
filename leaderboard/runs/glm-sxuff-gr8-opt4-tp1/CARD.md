# glm-5.3-flash · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · sxuff/glm53-flash-single-spark 10b2624 gr8 opt4, patched gr8 e4950b4

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `glm-sxuff-gr8-opt4-tp1` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | False | True | 17.50 | 541 |
| node-idempotency | False | True | 27.00 | 971 |
| go-worker-pool | False | True | 68.70 | 1514 |
| go-transfer-ledger | False | True | 96.50 | 2014 |
| statement-redact | False | True | 151.10 | 3801 |
| stock-transfer | False | True | 6.40 | 145 |
| payment-recovery | False | True | 10.40 | 307 |
| ticket-routing | False | True | 4.40 | 92 |
| evidence-revisions | False | True | 4.60 | 96 |
| multilingual-evidence | False | True | 5.40 | 146 |
| long-context-retrieval | False | True | 14.60 | 41 |
| security-boundary | False | True | 8.90 | 242 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,380 | 1.55960 | 4.76 | 0 | 1,248.69 |
| Long 32K doc | — | — | — | — | error (HTTP 500: {"error":{"message":"engine error: prompt too long for prompt_logprobs (max 1024)","type":"InternalServerError","param":null,"code":500}}) |
| Overall | 22,380 | 1.55960 | 4.76 | 0 | 1,248.69 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 378.50 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 13,281 | 6/6 | 31.61 |
| 32768 | 26,436 | 6/6 | 56.18 |
| 65536 | 52,880 | 6/6 | 107.03 |
| 131072 | 100,064 | 6/6 | 183.68 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 48.06 | 47.95 | 2232 | 5/5 |
| prose | 25.44 | 39.12 | 992 | 5/5 |
| structured | 66.71 | 7.29 | 437 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 35.39 | 38.95 | 0.68 |
| 2 | 46.75 | 27.52 | 1.37 |
| 4 | 55.16 | 17.56 | 2.95 |
| 8 | 64.34 | 10.88 | 6.17 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 89.73 | 33.10, 54.04, 58.23, 61.80 | 1.91 | True |
| 1 | 90.26 | 32.71, 53.76, 58.54, 61.44 | 2.43 | True |
| 2 | 88.47 | 31.99, 52.13, 59.70, 59.43 | 2.04 | True |
| 3 | 88.79 | 32.86, 53.19, 58.35, 60.29 | 1.99 | True |

Median measured wall time **88.79 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 6.80 | 1,204.83 | 0.26 | 31,349.14 | zero cached tokens reported |
| 32768 | 25.84 | 1,268.07 | 0.29 | 111,271.46 | zero cached tokens reported |
| 65536 | 53.80 | 1,218.11 | 0.39 | 166,705.25 | zero cached tokens reported |
| 131072 | 109.96 | 1,192.00 | 0.38 | 343,334.33 | zero cached tokens reported |

Outside the declared context limit including output reserve: 262144.
