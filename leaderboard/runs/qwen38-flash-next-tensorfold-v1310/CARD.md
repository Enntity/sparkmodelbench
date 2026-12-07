# Qwen3.8-Flash-Next · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · ashhart/TensorFold v1.3.10, stock Linux aarch64 native CUDA release

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen38-flashnext-tensorfold1310-tp1` · suite `57ecb334a3f2`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 27.80 | 1546 |
| node-idempotency | True | True | 59.70 | 3331 |
| go-worker-pool | True | True | 104.40 | 4390 |
| go-transfer-ledger | True | True | 185.60 | 8478 |
| statement-redact | False | True | 170.90 | 7858 |
| stock-transfer | True | True | 10.30 | 533 |
| payment-recovery | True | True | 15.80 | 898 |
| ticket-routing | True | True | 8.50 | 421 |
| evidence-revisions | True | True | 7.50 | 406 |
| multilingual-evidence | True | True | 8.30 | 505 |
| long-context-retrieval | True | True | 12.30 | 176 |
| security-boundary | False | True | 11.60 | 504 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: HTTP 400: {"error": {"message": "logprobs are not supported by this model or backend", "type": "invalid_request_error"}}; prompt_logprobs: HTTP 400: {"error": {"message": "prompt_logprobs are not supported by this model or backend", "type": "invalid_request_error"}}; sglang_generate: HTTP 404: {"error": {"message": "unknown path /generate"}}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 880.82 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 62.59 |
| 32768 | 38,171 | 6/6 | 119.16 |
| 65536 | 76,251 | 6/6 | 235.37 |
| 131072 | 144,591 | 6/6 | 463.70 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 80.87 | 24.14 | 1920 | 5/5 |
| prose | 39.12 | 33.78 | 1317 | 5/5 |
| structured | 101.81 | 6.12 | 599 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 58.03 | 61.20 | 0.24 |
| 2 | 83.80 | 46.04 | 0.37 |
| 4 | 120.43 | 35.95 | 0.61 |
| 8 | 122.31 | 32.47 | 4.14 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 52.75 | 8.67, 27.57, 34.33, 17.90 | 1.61 | True |
| 1 | 51.07 | 8.67, 27.30, 34.03, 17.64 | 1.61 | True |
| 2 | 51.01 | 8.67, 27.31, 34.03, 17.65 | 1.60 | True |
| 3 | 51.12 | 8.67, 27.33, 34.06, 17.67 | 1.59 | True |

Median measured wall time **51.07 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — HTTP Error 400: Bad Request
