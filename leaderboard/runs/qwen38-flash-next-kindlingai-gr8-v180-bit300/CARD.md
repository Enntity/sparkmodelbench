# qwen3.8-flash-next · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each) · KindlingAI gr8 v1.8.0 published image, run with the kindlingai/recipes 2x exlr8-gr8 compose file and .env (pinned there to v1.2.0) with only the image moved to v1.8.0 and the release moved to v0.3, which carries the DFlash drafter

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen38-flash-next-kindlingai-gr8-v180-bit300` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.60 | 1588 |
| node-idempotency | True | True | 29.50 | 3077 |
| go-worker-pool | True | False | 318.20 | 18200 |
| go-transfer-ledger | True | True | 120.40 | 7551 |
| statement-redact | False | False | 111.00 | 8404 |
| stock-transfer | True | True | 4.50 | 420 |
| payment-recovery | False | True | 11.10 | 944 |
| ticket-routing | True | True | 3.60 | 347 |
| evidence-revisions | True | True | 3.50 | 346 |
| multilingual-evidence | True | True | 3.70 | 378 |
| long-context-retrieval | True | True | 8.50 | 287 |
| security-boundary | False | True | 6.00 | 497 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.38800 | 4.01 | 0 | 125.06 |
| Long 32K doc | — | — | — | — | error (HTTP 500: {"error":{"message":"engine error: prompt too long for prompt_logprobs (max 1024)","type":"InternalServerError","param":null,"code":500}}) |
| Overall | 24,205 | 1.38800 | 4.01 | 0 | 125.06 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 574.64 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 40.94 |
| 32768 | 38,171 | 6/6 | 77.56 |
| 65536 | 76,251 | 6/6 | 154.62 |
| 131072 | 144,591 | 6/6 | 301.52 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 148.33 | 13.39 | 1966 | 5/5 |
| prose | 75.46 | 16.40 | 1216 | 5/5 |
| structured | 183.66 | 3.44 | 607 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 103.28 | 109.08 | 0.15 |
| 2 | 142.50 | 82.10 | 0.33 |
| 4 | 182.81 | 55.28 | 0.70 |
| 8 | 244.79 | 43.55 | 1.60 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 33.25 | 10.78, 17.97, 20.44, 20.87 | 0.72 | True |
| 1 | 33.17 | 10.76, 17.89, 20.33, 20.74 | 0.72 | True |
| 2 | 33.27 | 10.74, 17.86, 20.29, 20.71 | 0.71 | True |
| 3 | 32.88 | 10.74, 17.86, 20.30, 20.70 | 0.71 | True |

Median measured wall time **33.17 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.62 | 3,130.42 | 2.62 | 3,126.63 | unverified |
| 32768 | 10.46 | 3,132.40 | 10.46 | 3,132.25 | unverified |
| 65536 | 21.26 | 3,083.12 | 21.23 | 3,086.16 | unverified |
| 131072 | 43.90 | 2,985.73 | 43.99 | 2,979.43 | unverified |

Outside the declared context limit including output reserve: 262144.
