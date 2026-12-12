# Cyber-Frost-35B-TP2 · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB LPDDR5x unified memory each, 256 GB total, stock active air cooling, 3.0 GHz Cortex-X925 cap) · TensorFold Native + BeastLlama Overdrive r7 (sm_121a NVFP4 + Dual-HCA tp_roce ibverbs + SHARD_HEAD=1 + W8A8 prefill shadow)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `6696aedff9e3`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 7.00 | 1136 |
| node-idempotency | True | True | 17.00 | 3089 |
| go-worker-pool | True | True | 44.30 | 3944 |
| go-transfer-ledger | True | True | 83.50 | 7115 |
| statement-redact | False | True | 49.50 | 7863 |
| stock-transfer | True | True | 2.10 | 318 |
| payment-recovery | True | True | 3.60 | 641 |
| ticket-routing | True | True | 1.50 | 211 |
| evidence-revisions | True | True | 1.80 | 323 |
| multilingual-evidence | True | True | 1.60 | 309 |
| long-context-retrieval | True | True | 4.30 | 109 |
| security-boundary | False | True | 6.60 | 880 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: HTTP 400: {"error": {"message": "logprobs are not supported by this model or backend", "type": "invalid_request_error"}}; prompt_logprobs: HTTP 400: {"error": {"message": "prompt_logprobs are not supported by this model or backend", "type": "invalid_request_error"}}; sglang_generate: HTTP 404: {"error": {"message": "unknown path /generate"}}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 269.61 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 16.62 |
| 32768 | 38,153 | 6/6 | 38.42 |
| 65536 | 76,233 | 6/6 | 64.83 |
| 131072 | 144,573 | 6/6 | 149.74 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 213.59 | 18.99 | 4220 | 5/5 |
| prose | 123.87 | 12.38 | 1497 | 5/5 |
| structured | 300.43 | 4.42 | 1312 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 151.48 | 165.01 | 0.14 |
| 2 | 215.64 | 138.97 | 0.22 |
| 4 | 324.06 | 93.97 | 0.32 |
| 8 | 458.88 | 82.49 | 0.74 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 20.91 | 16.75, 11.97, 14.70, 3.51 | 0.81 | True |
| 1 | 21.13 | 3.38, 13.14, 15.84, 5.20 | 0.80 | True |
| 2 | 21.11 | 3.40, 13.17, 15.87, 5.22 | 0.81 | True |
| 3 | 21.16 | 3.38, 13.15, 15.84, 5.20 | 0.80 | True |

Median measured wall time **21.13 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.44 | 5,704.14 | 1.48 | 5,535.91 | zero cached tokens reported |
| 32768 | 6.12 | 5,351.81 | 6.19 | 5,297.39 | zero cached tokens reported |
| 65536 | 12.71 | 5,154.86 | 12.61 | 5,198.67 | zero cached tokens reported |
| 131072 | 26.01 | 5,040.08 | 25.99 | 5,042.55 | zero cached tokens reported |
| 262144 | 55.24 | 4,745.88 | 55.11 | 4,756.39 | zero cached tokens reported |
