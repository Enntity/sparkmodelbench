# qwen38-flash-next-basalt-071-iq1s · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · Basalt v0.7.1, commit 7f065b409ba365db6a44ad12d9b7e2fac203439d

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen38-flash-next-basalt-071-iq1s-tp1` · suite `33169932a953`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 50.00 | 1873 |
| node-idempotency | True | True | 44.60 | 3852 |
| go-worker-pool | True | True | 134.50 | 9054 |
| go-transfer-ledger | True | True | 113.00 | 7293 |
| statement-redact | False | True | 128.30 | 9090 |
| stock-transfer | True | True | 7.50 | 554 |
| payment-recovery | True | True | 11.40 | 863 |
| ticket-routing | True | True | 5.70 | 327 |
| evidence-revisions | True | True | 5.00 | 351 |
| multilingual-evidence | True | True | 6.90 | 530 |
| long-context-retrieval | True | True | 13.10 | 308 |
| security-boundary | True | True | 10.60 | 636 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: server response omitted echo prompt logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error": {"message": "not found"}}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 876.95 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 51.91 |
| 32768 | 38,171 | 6/6 | 137.43 |
| 65536 | 76,251 | 6/6 | 222.89 |
| 131072 | 144,591 | 6/6 | 464.72 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 111.72 | 19.97 | 2097 | 5/5 |
| prose | 68.75 | 18.78 | 1254 | 5/5 |
| structured | 108.34 | 6.03 | 597 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 81.81 | 99.14 | 0.56 |
| 2 | 88.29 | 54.07 | 1.08 |
| 4 | 100.74 | 32.10 | 2.09 |
| 8 | 110.11 | 17.99 | 4.24 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 45.18 | 7.45, 28.73, 27.73, 26.74 | 22.23 | True |
| 1 | 45.07 | 7.33, 28.44, 27.44, 26.44 | 22.08 | True |
| 2 | 44.43 | 7.33, 20.99, 27.34, 26.34 | 21.98 | True |
| 3 | 44.61 | 7.33, 28.36, 27.36, 26.36 | 22.00 | True |

Median measured wall time **44.61 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — HTTP Error 400: Bad Request
