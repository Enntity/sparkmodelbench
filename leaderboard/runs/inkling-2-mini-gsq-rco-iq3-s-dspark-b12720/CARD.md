# inkling-2-mini-gsq-rco-iq3-s · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · llama.cpp b12720, commit 33aeb17f85869279e3821f746bc645357139bc2c

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `inkling-iq3s-dspark-b12720-tp1` · suite `53e7b928de43`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 21.70 | 1116 |
| node-idempotency | True | True | 42.70 | 2446 |
| go-worker-pool | True | True | 78.50 | 2672 |
| go-transfer-ledger | False | True | 89.40 | 3599 |
| statement-redact | False | True | 84.80 | 3847 |
| stock-transfer | True | True | 5.10 | 239 |
| payment-recovery | True | True | 8.20 | 428 |
| ticket-routing | True | True | 4.20 | 167 |
| evidence-revisions | True | True | 7.50 | 394 |
| multilingual-evidence | True | True | 7.60 | 414 |
| long-context-retrieval | True | True | 74.80 | 272 |
| security-boundary | True | True | 10.80 | 480 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: server did not echo prompt token logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error":{"message":"File Not Found","type":"not_found_error","code":404}}.

## Enntity · long-context 2-hop needles

Overall: **23/24** (95.83%) in 2,087.28 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 96.42 |
| 32768 | 19,104 | 5/6 | 252.25 |
| 65536 | 38,144 | 6/6 | 516.40 |
| 131072 | 72,314 | 6/6 | 1,222.21 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 60.11 | 52.15 | 3227 | 5/5 |
| prose | 38.16 | 32.58 | 1223 | 5/5 |
| structured | 76.99 | 13.29 | 1001 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 45.92 | 51.82 | 0.31 |
| 2 | 70.94 | 39.24 | 0.70 |
| 4 | 97.62 | 28.75 | 1.15 |
| 8 | 124.81 | 19.16 | 2.40 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 507.40 | 110.88, 234.44, 382.96, 466.16 | — | False |
| 1 | 494.15 | 356.31, 455.43, 148.78, 256.53 | — | False |
| 2 | 510.61 | 229.85, 150.03, 469.58, 375.39 | — | False |
| 3 | 505.13 | 111.67, 234.67, 381.45, 463.75 | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — tokenizer returned an empty prefix or prefill unit
