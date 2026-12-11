# Qwen4-35B-A3B · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · Hibana fast mode (prestonlogan/hibana @ 4073e1f via prestonlogan/Qwen4-35B-Single-DGX-Spark @ 19cd9d2, v1.8.0, MODE=fast)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen4-35b-a3b-sparkqwen` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 6.70 | 1023 |
| node-idempotency | True | True | 11.20 | 2310 |
| go-worker-pool | False | True | 59.00 | 4723 |
| go-transfer-ledger | True | True | 53.10 | 4485 |
| statement-redact | False | True | 28.90 | 4104 |
| stock-transfer | True | True | 2.30 | 403 |
| payment-recovery | True | True | 3.70 | 594 |
| ticket-routing | True | True | 1.70 | 211 |
| evidence-revisions | True | True | 1.90 | 315 |
| multilingual-evidence | True | True | 2.40 | 319 |
| long-context-retrieval | True | True | 3.30 | 76 |
| security-boundary | False | True | 4.30 | 590 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: server response omitted echo prompt logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: server response omitted sglang_generate prompt logprobs.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 147.82 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 7.52 |
| 32768 | 38,153 | 6/6 | 28.67 |
| 65536 | 76,233 | 6/6 | 57.37 |
| 131072 | 144,573 | 6/6 | 54.26 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 294.68 | 15.76 | 3952 | 5/5 |
| prose | 139.91 | 8.76 | 1159 | 5/5 |
| structured | 601.05 | 1.86 | 943 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 177.78 | 232.77 | 0.34 |
| 2 | 264.01 | 164.94 | 0.11 |
| 4 | 331.95 | 94.99 | 0.16 |
| 8 | 300.65 | 86.73 | 1.54 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 19.56 | 3.52, 6.59, 10.18, 7.96 | 1.48 | True |
| 1 | 18.61 | 3.24, 6.15, 9.80, 7.64 | 1.51 | True |
| 2 | 19.87 | 3.32, 6.25, 10.73, 7.58 | 2.14 | True |
| 3 | 18.44 | 3.34, 6.25, 9.74, 7.59 | 1.35 | True |

Median measured wall time **18.61 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.24 | 6,584.85 | 0.07 | 120,013.48 | zero cached tokens reported |
| 32768 | 5.07 | 6,457.90 | 0.08 | 426,661.11 | zero cached tokens reported |
| 65536 | 10.44 | 6,277.03 | 0.08 | 838,324.27 | zero cached tokens reported |
| 131072 | 25.06 | 5,231.21 | 0.10 | 1,305,758.12 | zero cached tokens reported |

Outside the declared context limit including output reserve: 262144.
