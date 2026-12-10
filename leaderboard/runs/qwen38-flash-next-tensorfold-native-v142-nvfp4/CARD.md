# Qwen3.8-Flash-Next-NVFP4 · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each) · ashhart/TensorFold native 1.4.2, signed linux-aarch64 release archive unmodified (tensorfold-native sha256 75830c192687), per docs/recipes/flash-next-cuda.md (two GB10s) with the native 262,144 window

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen38-flash-next-tensorfold-native-v142-nvfp4` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 26.00 | 1501 |
| node-idempotency | True | True | 89.40 | 5088 |
| go-worker-pool | True | True | 161.60 | 7944 |
| go-transfer-ledger | True | True | 209.90 | 8720 |
| statement-redact | False | True | 210.70 | 9846 |
| stock-transfer | True | True | 10.40 | 546 |
| payment-recovery | True | True | 15.00 | 850 |
| ticket-routing | True | True | 8.10 | 407 |
| evidence-revisions | True | True | 6.20 | 364 |
| multilingual-evidence | True | True | 8.10 | 487 |
| long-context-retrieval | True | True | 13.10 | 203 |
| security-boundary | False | True | 11.70 | 539 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: HTTP 400: {"error": {"message": "logprobs are not supported by this model or backend", "type": "invalid_request_error"}}; prompt_logprobs: HTTP 400: {"error": {"message": "prompt_logprobs are not supported by this model or backend", "type": "invalid_request_error"}}; sglang_generate: HTTP 404: {"error": {"message": "unknown path /generate"}}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 970.51 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 70.24 |
| 32768 | 38,171 | 6/6 | 131.59 |
| 65536 | 76,251 | 6/6 | 260.63 |
| 131072 | 144,591 | 6/6 | 508.05 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 84.01 | 24.90 | 2045 | 5/5 |
| prose | 39.82 | 32.90 | 1262 | 5/5 |
| structured | 105.04 | 5.93 | 599 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 50.88 | 53.21 | 0.24 |
| 2 | 84.61 | 45.20 | 0.36 |
| 4 | 113.69 | 31.87 | 0.60 |
| 8 | 162.50 | 23.29 | 1.07 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 55.91 | 9.76, 30.82, 38.43, 20.32 | 1.78 | True |
| 1 | 57.15 | 9.76, 30.83, 38.43, 20.34 | 1.75 | True |
| 2 | 56.13 | 9.75, 30.80, 38.40, 20.32 | 1.76 | True |
| 3 | 55.71 | 9.76, 30.78, 38.34, 20.32 | 1.75 | True |

Median measured wall time **56.13 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — HTTP Error 400: Bad Request
