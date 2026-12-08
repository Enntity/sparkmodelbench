# qwen38-flash-next-unsloth-udq2-xl-mtp · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · Unsloth llama.cpp b13069-mix-eb52623, reported build b53dfe984

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen38-flash-next-unsloth-udq2-xl-mtp-tp1` · suite `2ec9f187dd5a`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 38.40 | 1673 |
| node-idempotency | True | True | 63.80 | 3283 |
| go-worker-pool | True | True | 153.20 | 6178 |
| go-transfer-ledger | True | True | 152.30 | 6570 |
| statement-redact | False | True | 200.90 | 9261 |
| stock-transfer | True | True | 13.10 | 629 |
| payment-recovery | True | True | 18.30 | 803 |
| ticket-routing | True | True | 8.40 | 370 |
| evidence-revisions | True | True | 9.20 | 432 |
| multilingual-evidence | True | True | 10.10 | 522 |
| long-context-retrieval | True | True | 22.80 | 246 |
| security-boundary | False | True | 11.60 | 501 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: server did not echo prompt token logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error":{"message":"File Not Found","type":"not_found_error","code":404}}.

## Enntity · long-context 2-hop needles

Overall: **18/18** (100.00%) in 321.62 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 54.06 |
| 32768 | 38,171 | 6/6 | 93.73 |
| 65536 | 76,251 | 6/6 | 173.83 |
| 131072 | — | skipped (context limit (131072) including output reserve) | — |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 59.33 | 34.36 | 1990 | 5/5 |
| prose | 43.26 | 30.66 | 1290 | 5/5 |
| structured | 61.72 | 9.99 | 597 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 50.84 | 54.83 | 0.42 |
| 2 | 74.59 | 43.29 | 0.86 |
| 4 | 101.60 | 30.30 | 1.51 |
| 8 | 139.49 | 21.73 | 2.75 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 90.32 | 19.34, 37.65, 56.89, 69.63 | 2.30 | True |
| 1 | 90.34 | 59.22, 71.82, 19.86, 37.94 | 2.30 | True |
| 2 | 90.79 | 19.93, 38.12, 57.24, 69.80 | 2.28 | True |
| 3 | 90.32 | 20.00, 72.07, 57.46, 36.27 | 2.30 | True |

Median measured wall time **90.34 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — tokenizer returned an empty prefix or prefill unit
