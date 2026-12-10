# Qwen3.8-Flash-Next-exlr8 · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each) · KindlingAI Tessera v0.6.10 (tesserax, commit cf224524), release binary; the kindlingai/recipes 2x exlr8-tessera recipe's settings written with the flags v0.6.10 documents (the published command names a binary and flags no release has)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen38-flash-next-kindlingai-tessera-v0610-bit300` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 19.40 | 1637 |
| node-idempotency | True | True | 47.00 | 3922 |
| go-worker-pool | True | True | 97.30 | 5388 |
| go-transfer-ledger | True | True | 138.80 | 8737 |
| statement-redact | False | True | 95.80 | 6324 |
| stock-transfer | True | True | 6.90 | 535 |
| payment-recovery | True | True | 13.60 | 1052 |
| ticket-routing | True | True | 4.80 | 331 |
| evidence-revisions | True | True | 5.20 | 465 |
| multilingual-evidence | True | True | 5.30 | 513 |
| long-context-retrieval | True | True | 8.60 | 286 |
| security-boundary | False | True | 8.80 | 542 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: HTTP 400: {"error":{"message":"`echo`: only its neutral value is supported","type":"BadRequestError","param":"echo","code":400}}; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error":{"message":"no such route","type":"NotFoundError","param":null,"code":404}}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 521.37 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 37.88 |
| 32768 | 38,171 | 6/6 | 72.61 |
| 65536 | 76,251 | 6/6 | 140.66 |
| 131072 | 144,591 | 6/6 | 270.22 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 118.26 | 17.63 | 1971 | 5/5 |
| prose | 53.70 | 23.03 | 1254 | 5/5 |
| structured | 153.69 | 4.08 | 605 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 73.83 | 76.68 | 0.14 |
| 2 | 120.62 | 64.24 | 0.23 |
| 4 | 180.88 | 49.21 | 0.39 |
| 8 | 252.42 | 35.15 | 0.63 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 34.92 | 5.53, 18.29, 24.18, 9.40 | 0.74 | True |
| 1 | 33.69 | 5.43, 24.58, 16.84, 9.02 | 0.72 | True |
| 2 | 34.51 | 5.44, 17.92, 23.62, 9.07 | 0.70 | True |
| 3 | 33.62 | 5.45, 24.57, 16.80, 9.06 | 0.70 | True |

Median measured wall time **33.69 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.34 | 3,494.67 | 2.34 | 3,499.54 | zero cached tokens reported |
| 32768 | 9.39 | 3,487.78 | 9.38 | 3,491.88 | zero cached tokens reported |
| 65536 | 19.02 | 3,445.82 | 18.99 | 3,451.62 | zero cached tokens reported |
| 131072 | 39.04 | 3,357.46 | 39.03 | 3,358.19 | zero cached tokens reported |

Outside the declared context limit including output reserve: 262144.
