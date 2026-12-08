# inkling-2-mini-tensorfold-141-dspark · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · TensorFold Native v1.4.1 at 2ff9f5c33d372bcbb832299352b75dc28153b6ff

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `inkling-2-mini-tensorfold-141-dspark-tp1` · suite `b4ec1c01fe14`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 33.50 | 1241 |
| node-idempotency | True | True | 60.00 | 2439 |
| go-worker-pool | False | True | 98.00 | 2886 |
| go-transfer-ledger | False | True | 102.60 | 3311 |
| statement-redact | False | True | 95.20 | 2844 |
| stock-transfer | True | True | 7.80 | 265 |
| payment-recovery | True | True | 9.80 | 368 |
| ticket-routing | True | True | 5.40 | 163 |
| evidence-revisions | True | True | 9.10 | 394 |
| multilingual-evidence | True | True | 10.10 | 410 |
| long-context-retrieval | True | True | 15.00 | 216 |
| security-boundary | True | True | 11.00 | 386 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: HTTP 400: {"error": {"message": "echo is not supported by this model or backend", "type": "invalid_request_error"}}; prompt_logprobs: HTTP 400: {"error": {"message": "prompt_logprobs are not supported by this model or backend", "type": "invalid_request_error"}}; sglang_generate: HTTP 404: {"error": {"message": "unknown path /generate"}}.

## Enntity · long-context 2-hop needles

Overall: **18/18** (100.00%) in 314.18 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 54.10 |
| 32768 | 19,104 | 6/6 | 91.13 |
| 65536 | 38,144 | 6/6 | 168.95 |
| 131072 | — | skipped (context limit (131072) including output reserve) | — |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 42.88 | 78.76 | 3452 | 5/5 |
| prose | 30.47 | 39.57 | 1189 | 5/5 |
| structured | 47.44 | 22.04 | 1022 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 34.97 | 36.38 | 0.31 |
| 2 | 33.70 | 35.11 | 4.03 |
| 4 | 34.70 | 35.77 | 11.24 |
| 8 | 34.78 | 35.92 | 25.88 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 89.30 | 9.59, 31.15, 51.81, 73.36 | 0.07 | False |
| 1 | 87.70 | 9.61, 30.45, 51.00, 71.79 | 0.06 | False |
| 2 | 88.39 | 9.62, 30.29, 51.41, 72.43 | 0.06 | False |
| 3 | 88.83 | 9.61, 30.85, 52.39, 73.52 | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — HTTP Error 400: Bad Request
