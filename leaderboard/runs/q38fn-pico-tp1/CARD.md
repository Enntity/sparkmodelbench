# Qwen3.8-Flash-Next · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · Picom-code/pico-dgx-qwen38 ba67943, TensorFold exact profile

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `q38fn-pico-tp1` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 21.80 | 1585 |
| node-idempotency | True | True | 47.10 | 3434 |
| go-worker-pool | True | True | 164.00 | 4489 |
| go-transfer-ledger | True | True | 173.80 | 11582 |
| statement-redact | False | True | 143.80 | 7736 |
| stock-transfer | True | True | 7.90 | 527 |
| payment-recovery | True | True | 13.50 | 918 |
| ticket-routing | True | True | 7.50 | 437 |
| evidence-revisions | True | True | 6.70 | 442 |
| multilingual-evidence | True | True | 6.40 | 505 |
| long-context-retrieval | True | True | 10.90 | 268 |
| security-boundary | True | True | 9.60 | 495 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: HTTP 400: {"error": {"message": "logprobs are not supported by this model or backend", "type": "invalid_request_error"}}; prompt_logprobs: HTTP 400: {"error": {"message": "prompt_logprobs are not supported by this model or backend", "type": "invalid_request_error"}}; sglang_generate: HTTP 404: {"error": {"message": "unknown path /generate"}}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 733.45 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 53.84 |
| 32768 | 38,171 | 6/6 | 101.84 |
| 65536 | 76,251 | 6/6 | 198.22 |
| 131072 | 144,591 | 6/6 | 379.55 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 92.29 | 20.42 | 1819 | 5/5 |
| prose | 47.52 | 27.05 | 1266 | 5/5 |
| structured | 124.75 | 5.06 | 605 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 60.76 | 63.66 | 0.21 |
| 2 | 85.93 | 48.07 | 0.34 |
| 4 | 95.26 | 41.69 | 0.61 |
| 8 | 103.34 | 38.43 | 7.14 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 49.35 | 7.53, 14.30, 21.29, 38.57 | 2.00 | True |
| 1 | 49.09 | 7.48, 14.24, 21.23, 37.67 | 2.00 | True |
| 2 | 50.16 | 7.48, 14.21, 21.94, 39.34 | 2.49 | True |
| 3 | 50.04 | 7.49, 14.64, 22.14, 39.08 | 2.49 | True |

Median measured wall time **50.04 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 3.33 | 2,463.84 | 3.32 | 2,469.21 | zero cached tokens reported |
| 32768 | 13.40 | 2,445.75 | 13.40 | 2,445.30 | zero cached tokens reported |
| 65536 | 26.89 | 2,436.92 | 26.88 | 2,437.84 | zero cached tokens reported |
| 131072 | 54.30 | 2,413.79 | 54.25 | 2,415.95 | zero cached tokens reported |

Outside the declared context limit including output reserve: 262144.
