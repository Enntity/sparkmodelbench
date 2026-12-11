# Qwen/Qwen3.8-Flash-Next · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each) · PlusTen-AI/Qwen3.8-Flash-Next-TP2 v1.6.9 @ d701d37 (C++/CUDA engine, ./start.sh; image qwen38-plus:a05bc74a built locally from its Dockerfile on nvcr.io/nvidia/pytorch:26.07-py3)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen38-flash-next-plusten-v169-fp4local` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 17.40 | 1787 |
| node-idempotency | True | True | 25.80 | 2741 |
| go-worker-pool | True | True | 80.90 | 5801 |
| go-transfer-ledger | True | True | 118.00 | 8732 |
| statement-redact | False | True | 101.50 | 8607 |
| stock-transfer | True | True | 4.90 | 524 |
| payment-recovery | True | True | 7.90 | 851 |
| ticket-routing | True | True | 4.50 | 426 |
| evidence-revisions | True | True | 3.20 | 356 |
| multilingual-evidence | True | True | 4.30 | 502 |
| long-context-retrieval | True | True | 6.30 | 283 |
| security-boundary | True | True | 5.80 | 453 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: HTTP 400: {"error":{"message":"logprobs are unavailable on this server (parameter=logprobs, value=1)","type":"BadRequestError","param":"logprobs","code":400}}; prompt_logprobs: HTTP 400: {"error":{"message":"prompt_logprobs are unavailable on this server (parameter=prompt_logprobs, value=0)","type":"BadRequestError","param":"prompt_logprobs","code":400}}; sglang_generate: HTTP 404: {"detail":"Not Found"}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 138.70 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 13.40 |
| 32768 | 38,171 | 6/6 | 21.33 |
| 65536 | 76,251 | 6/6 | 36.97 |
| 131072 | 144,591 | 6/6 | 67.00 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 128.11 | 14.36 | 1799 | 5/5 |
| prose | 71.95 | 18.22 | 1300 | 5/5 |
| structured | 140.09 | 4.43 | 599 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 91.14 | 97.12 | 0.18 |
| 2 | 140.41 | 78.34 | 0.36 |
| 4 | 204.56 | 59.94 | 0.55 |
| 8 | 271.07 | 40.84 | 1.10 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 25.94 | 5.29, 8.23, 11.14, 14.09 | 3.23 | True |
| 1 | 24.60 | 4.00, 6.83, 9.70, 12.59 | 3.15 | True |
| 2 | 23.65 | 3.76, 6.60, 9.46, 12.37 | 3.17 | True |
| 3 | 24.00 | 3.78, 6.61, 9.51, 12.42 | 3.17 | True |

Median measured wall time **24.00 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.77 | 4,622.73 | 0.03 | 242,769.08 | zero cached tokens reported |
| 32768 | 6.37 | 5,144.21 | 0.04 | 788,944.00 | zero cached tokens reported |
| 65536 | 12.66 | 5,176.60 | 0.05 | 1,411,166.86 | zero cached tokens reported |
| 131072 | 27.18 | 4,821.94 | 0.06 | 2,156,037.70 | zero cached tokens reported |

Outside the declared context limit including output reserve: 262144.
