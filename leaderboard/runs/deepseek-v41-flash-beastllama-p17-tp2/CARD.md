# DeepSeek-V4.1-Flash-1017-BeastLlama-P17 · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB LPDDR5x unified memory each, 256 GB total, stock active air cooling, 3.0 GHz Cortex-X925 cap) · TensorFold + BeastLlama Phase 17 T5 (Coal4 + Zero-Sync IG-DREM L15 + Attn3b + HeadK3 + Dinkelbach adaptive MTP + L2 Markov + RDMA BF16 prefill)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `6696aedff9e3`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.20 | 989 |
| node-idempotency | True | True | 21.40 | 1619 |
| go-worker-pool | True | False | 146.60 | 12290 |
| go-transfer-ledger | True | True | 88.90 | 6002 |
| statement-redact | False | False | 49.80 | 9074 |
| stock-transfer | True | True | 5.50 | 414 |
| payment-recovery | True | True | 11.00 | 988 |
| ticket-routing | True | True | 3.00 | 190 |
| evidence-revisions | True | True | 4.70 | 327 |
| multilingual-evidence | True | True | 5.90 | 359 |
| long-context-retrieval | True | True | 7.60 | 160 |
| security-boundary | False | True | 7.50 | 666 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: HTTP 400: {"error": {"message": "logprobs must be a boolean or null", "type": "invalid_request_error"}}; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error": {"message": "unknown path /generate"}}.

## Enntity · long-context 2-hop needles

Overall: **23/24** (95.83%) in 167.82 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 15.78 |
| 32768 | 19,115 | 6/6 | 26.51 |
| 65536 | 38,155 | 6/6 | 47.62 |
| 131072 | 72,325 | 5/6 | 77.91 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 142.12 | 57.68 | 8192 | 1/5 |
| prose | 96.01 | 35.93 | 3420 | 5/5 |
| structured | 168.30 | 4.32 | 669 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 97.38 | 109.98 | 0.32 |
| 2 | 103.26 | 58.73 | 0.51 |
| 4 | 121.45 | 40.35 | 0.96 |
| 8 | 161.87 | 26.31 | 1.59 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 51.69 | 8.96, 14.78, 30.80, 38.52 | 2.91 | True |
| 1 | 51.47 | 5.94, 11.92, 27.24, 39.78 | 3.58 | True |
| 2 | 42.14 | 5.95, 14.14, 22.98, 29.86 | 3.58 | True |
| 3 | 51.80 | 10.54, 18.93, 27.38, 39.83 | 3.54 | True |

Median measured wall time **51.47 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 3.78 | 2,169.03 | 1.23 | 6,636.42 | zero cached tokens reported |
| 32768 | 16.22 | 2,020.65 | 1.81 | 18,056.50 | zero cached tokens reported |
| 65536 | 28.26 | 2,318.99 | 0.90 | 72,532.40 | zero cached tokens reported |
| 131072 | 55.67 | 2,354.22 | 0.92 | 143,052.82 | zero cached tokens reported |
| 262144 | 114.10 | 2,297.42 | 2.37 | 110,479.37 | zero cached tokens reported |
