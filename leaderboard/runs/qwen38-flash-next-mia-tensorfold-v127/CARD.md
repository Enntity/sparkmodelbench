# Qwen3.8-Flash-Next · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · MiaAI-Lab Flash-Next single-Spark TensorFold recipe 4238157bcddc62d38cdab876be2eea94c8cca8aa, upstream v1.2.7 @ 93a2e93ecebff8aa52b88e58c5dd222516e69c5f with recipe patches

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `mia-flashnext-tf127-tp1` · suite `ff4a2cf93328`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 31.80 | 1845 |
| node-idempotency | True | True | 68.00 | 4376 |
| go-worker-pool | True | True | 98.40 | 4335 |
| go-transfer-ledger | True | True | 164.70 | 8715 |
| statement-redact | False | True | 181.50 | 9927 |
| stock-transfer | True | True | 8.00 | 513 |
| payment-recovery | True | True | 13.50 | 905 |
| ticket-routing | True | True | 8.00 | 430 |
| evidence-revisions | True | True | 5.00 | 353 |
| multilingual-evidence | True | True | 7.40 | 508 |
| long-context-retrieval | True | True | 11.20 | 285 |
| security-boundary | True | True | 9.80 | 491 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: HTTP 400: {"error": {"message": "logprobs are not supported by this model or backend", "type": "invalid_request_error"}}; prompt_logprobs: HTTP 400: {"error": {"message": "prompt_logprobs are not supported by this model or backend", "type": "invalid_request_error"}}; sglang_generate: HTTP 404: {"error": {"message": "unknown path /generate"}}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 751.72 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 53.85 |
| 32768 | 38,171 | 6/6 | 101.10 |
| 65536 | 76,251 | 6/6 | 200.29 |
| 131072 | 144,591 | 6/6 | 396.48 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 88.25 | 23.24 | 1937 | 5/5 |
| prose | 44.35 | 28.78 | 1256 | 5/5 |
| structured | 106.28 | 5.83 | 599 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 58.10 | 61.36 | 0.20 |
| 2 | 89.97 | 48.95 | 0.30 |
| 4 | 127.18 | 36.38 | 0.50 |
| 8 | 137.95 | 34.38 | 0.91 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 46.34 | 7.46, 23.34, 28.96, 14.84 | 1.38 | True |
| 1 | 45.63 | 7.43, 23.24, 28.84, 14.73 | 1.36 | True |
| 2 | 44.93 | 7.43, 23.20, 28.78, 14.70 | 1.36 | True |
| 3 | 45.04 | 7.41, 23.18, 28.77, 14.67 | 1.37 | True |

Median measured wall time **45.04 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 3.27 | 2,509.36 | 3.29 | 2,489.32 | zero cached tokens reported |
| 32768 | 13.18 | 2,486.11 | 13.26 | 2,472.07 | zero cached tokens reported |
| 65536 | 27.09 | 2,419.57 | 27.09 | 2,419.10 | zero cached tokens reported |
| 131072 | 56.58 | 2,316.63 | 56.56 | 2,317.53 | zero cached tokens reported |

Outside the declared context limit including output reserve: 262144.
