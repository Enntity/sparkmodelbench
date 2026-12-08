# qwen4-35b-a3b-ultra · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · Strata Control 0.1.76, strata-q4-lite 0.1.76 linux-aarch64 CUDA 13 (GB10)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `strata-qwen4-ultra-0176-tp1` · suite `fb601e74f718`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 16.60 | 1042 |
| node-idempotency | True | True | 42.50 | 3086 |
| go-worker-pool | False | True | 79.20 | 3309 |
| go-transfer-ledger | True | True | 72.00 | 2753 |
| statement-redact | False | True | 94.70 | 5832 |
| stock-transfer | True | True | 5.10 | 270 |
| payment-recovery | True | True | 13.60 | 855 |
| ticket-routing | True | True | 3.40 | 186 |
| evidence-revisions | True | True | 4.40 | 272 |
| multilingual-evidence | True | True | 5.30 | 319 |
| long-context-retrieval | True | True | 14.90 | 111 |
| security-boundary | False | True | 6.90 | 380 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: HTTP 404: {"error": {"message": "not found"}}; prompt_logprobs: HTTP 404: {"error": {"message": "not found"}}; sglang_generate: HTTP 404: {"error": {"message": "not found"}}.

## Enntity · long-context 2-hop needles

Overall: **18/18** (100.00%) in 555.82 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 80.49 |
| 32768 | 38,153 | 6/6 | 158.19 |
| 65536 | 76,233 | 6/6 | 317.14 |
| 131072 | — | skipped (context limit (131072) including output reserve) | — |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 79.64 | 54.78 | 4281 | 5/5 |
| prose | 59.17 | 28.23 | 1665 | 5/5 |
| structured | 91.80 | 10.83 | 997 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 72.83 | 76.53 | 0.18 |
| 2 | 74.38 | 78.66 | 1.87 |
| 4 | 72.48 | 78.29 | 5.44 |
| 8 | 74.15 | 78.57 | 12.33 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 74.32 | 12.10, 30.01, 47.39, 64.76 | 0.15 | True |
| 1 | 74.16 | 12.06, 29.78, 47.14, 64.08 | 0.14 | True |
| 2 | 74.12 | 12.06, 29.68, 46.87, 63.96 | 0.13 | True |
| 3 | 73.14 | 12.10, 29.47, 46.51, 63.64 | 0.13 | True |

Median measured wall time **74.12 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — HTTP Error 404: Not Found
