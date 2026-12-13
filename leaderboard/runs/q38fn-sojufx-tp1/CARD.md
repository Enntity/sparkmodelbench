# Qwen3.8-Flash-Next · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · sojufx/sojufx-Qwen3.8-Flash-Next 1443abe, patched TensorFold v1.3.7, ABLIT=0

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `q38fn-sojufx-tp1` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 28.50 | 1845 |
| node-idempotency | True | True | 69.70 | 4376 |
| go-worker-pool | True | True | 103.70 | 4416 |
| go-transfer-ledger | True | True | 168.40 | 8715 |
| statement-redact | False | True | 186.50 | 9927 |
| stock-transfer | True | True | 8.00 | 513 |
| payment-recovery | True | True | 13.70 | 905 |
| ticket-routing | True | True | 8.00 | 430 |
| evidence-revisions | True | True | 5.10 | 353 |
| multilingual-evidence | True | True | 7.40 | 508 |
| long-context-retrieval | True | True | 11.80 | 285 |
| security-boundary | True | True | 10.10 | 491 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: HTTP 400: {"error": {"message": "logprobs are not supported by this model or backend", "type": "invalid_request_error"}}; prompt_logprobs: HTTP 400: {"error": {"message": "prompt_logprobs are not supported by this model or backend", "type": "invalid_request_error"}}; sglang_generate: HTTP 404: {"error": {"message": "unknown path /generate"}}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 699.64 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 55.59 |
| 32768 | 38,171 | 6/6 | 105.18 |
| 65536 | 76,251 | 6/6 | 181.72 |
| 131072 | 144,591 | 6/6 | 357.15 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 85.94 | 21.74 | 1819 | 5/5 |
| prose | 41.81 | 31.38 | 1380 | 5/5 |
| structured | 107.00 | 5.80 | 599 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 61.62 | 64.49 | 0.21 |
| 2 | 88.97 | 53.08 | 0.31 |
| 4 | 129.78 | 37.02 | 0.53 |
| 8 | 128.43 | 34.88 | 4.19 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 45.84 | 7.75, 24.34, 30.22, 15.54 | 1.43 | True |
| 1 | 46.84 | 7.70, 24.16, 30.02, 15.36 | 1.41 | True |
| 2 | 45.85 | 7.69, 24.12, 29.98, 15.34 | 1.44 | True |
| 3 | 46.68 | 7.69, 24.09, 29.96, 15.33 | 1.42 | True |

Median measured wall time **46.68 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 3.39 | 2,417.31 | 3.40 | 2,407.80 | zero cached tokens reported |
| 32768 | 13.65 | 2,400.63 | 13.70 | 2,392.58 | zero cached tokens reported |
| 65536 | 27.99 | 2,341.48 | 28.05 | 2,336.11 | zero cached tokens reported |
| 131072 | 58.49 | 2,241.03 | 58.62 | 2,235.86 | zero cached tokens reported |

Outside the declared context limit including output reserve: 262144.
