# qwen4-35b-a3b · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · Project Maya v1.2.8 at 78a565993b9828351edefd263947423f495a5534

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen4-35b-a3b-project-maya-128-udq4-mtp-tp1` · suite `1a80fcc4f7e8`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 23.40 | 1281 |
| node-idempotency | True | True | 36.30 | 2351 |
| go-worker-pool | True | True | 57.80 | 2028 |
| go-transfer-ledger | True | True | 113.40 | 5673 |
| statement-redact | False | False | 134.90 | 8375 |
| stock-transfer | True | True | 10.30 | 536 |
| payment-recovery | True | True | 14.90 | 729 |
| ticket-routing | True | True | 6.10 | 195 |
| evidence-revisions | True | True | 6.60 | 281 |
| multilingual-evidence | True | True | 6.60 | 313 |
| long-context-retrieval | True | True | 13.20 | 90 |
| security-boundary | False | True | 11.80 | 607 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: HTTP 404: {"error": {"message": "not found"}}; prompt_logprobs: HTTP 404: {"error": {"message": "not found"}}; sglang_generate: HTTP 404: {"error": {"message": "not found"}}.

## Enntity · long-context 2-hop needles

Overall: **18/18** (100.00%) in 180.46 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 29.15 |
| 32768 | 38,153 | 6/6 | 51.62 |
| 65536 | 76,233 | 6/6 | 99.69 |
| 131072 | — | skipped (context limit (131072) including output reserve) | — |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 75.90 | 37.19 | 2754 | 5/5 |
| prose | 51.67 | 27.38 | 1355 | 5/5 |
| structured | 85.49 | 10.50 | 798 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 58.72 | 73.67 | 0.91 |
| 2 | 58.23 | 72.48 | 3.03 |
| 4 | 59.17 | 74.66 | 7.42 |
| 8 | 58.65 | 73.93 | 16.12 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 70.99 | 11.14, 28.00, 44.59, 60.64 | 0.13 | True |
| 1 | 70.83 | 10.86, 27.93, 44.60, 60.93 | 0.13 | True |
| 2 | 70.95 | 10.87, 27.85, 44.67, 61.00 | 0.09 | True |
| 3 | 70.36 | 10.87, 27.33, 44.04, 60.44 | 0.12 | True |

Median measured wall time **70.83 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — HTTP Error 404: Not Found
