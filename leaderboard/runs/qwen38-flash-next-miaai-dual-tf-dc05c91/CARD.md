# Qwen3.8-Flash-Next · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each) · MiaAI-Lab/Qwen3.8-Flash-Dual-DGX-Sparks-TensorFold @ dc05c912 (TensorFold Zig engine db28187 plus the 12 patches in the repo), ./start.sh with shipped defaults

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen38-flash-next-miaai-dual-tf-dc05c91` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 27.00 | 1952 |
| node-idempotency | True | True | 54.20 | 4264 |
| go-worker-pool | True | True | 150.20 | 7918 |
| go-transfer-ledger | True | True | 144.70 | 9208 |
| statement-redact | False | True | 139.20 | 8615 |
| stock-transfer | True | True | 8.60 | 559 |
| payment-recovery | True | True | 11.50 | 809 |
| ticket-routing | True | True | 8.10 | 481 |
| evidence-revisions | True | True | 7.60 | 558 |
| multilingual-evidence | True | True | 7.30 | 537 |
| long-context-retrieval | True | True | 9.00 | 203 |
| security-boundary | True | True | 8.40 | 452 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: HTTP 400: {"error": {"message": "logprobs must be a boolean or null", "type": "invalid_request_error"}}; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error": {"message": "unknown path /generate"}}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 595.43 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 44.21 |
| 32768 | 38,171 | 6/6 | 82.27 |
| 65536 | 76,251 | 6/6 | 159.58 |
| 131072 | 144,591 | 6/6 | 309.37 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 96.54 | 20.58 | 2027 | 4/5 |
| prose | 52.01 | 24.19 | 1249 | 5/5 |
| structured | 145.67 | 4.28 | 598 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 65.59 | 68.25 | 0.19 |
| 2 | 98.33 | 52.52 | 0.30 |
| 4 | 158.16 | 46.16 | 0.48 |
| 8 | 248.62 | 35.59 | 0.72 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 34.50 | 5.74, 10.44, 15.10, 19.79 | 17.19 | True |
| 1 | 40.32 | 5.67, 10.35, 17.04, 24.41 | 23.15 | True |
| 2 | 46.35 | 5.72, 10.59, 20.07, 31.41 | 28.79 | True |
| 3 | 36.17 | 5.69, 11.41, 16.51, 21.31 | 18.78 | True |

Median measured wall time **40.32 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.46 | 3,333.79 | 2.47 | 3,315.57 | zero cached tokens reported |
| 32768 | 10.09 | 3,248.68 | 10.10 | 3,245.08 | zero cached tokens reported |
| 65536 | 20.96 | 3,126.02 | 20.96 | 3,126.92 | zero cached tokens reported |
| 131072 | 44.06 | 2,975.05 | 43.94 | 2,983.24 | zero cached tokens reported |
| 262144 | 95.25 | 2,752.05 | 95.64 | 2,741.09 | zero cached tokens reported |
