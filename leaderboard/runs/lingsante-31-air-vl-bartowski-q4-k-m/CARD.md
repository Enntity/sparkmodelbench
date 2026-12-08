# lingsante-31-air-vl-bartowski-q4-k-m · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · llama.cpp b13071, commit 309dc3403ad7ce504ef0dec3d3cae079d08e0616

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `lingsante-31-air-vl-bartowski-q4-k-m-tp1` · suite `3bd83a5fd766`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 60.40 | 1941 |
| node-idempotency | True | True | 246.10 | 8949 |
| go-worker-pool | False | False | 315.70 | 10578 |
| go-transfer-ledger | False | False | 315.40 | 9823 |
| statement-redact | False | False | 301.40 | 2554 |
| stock-transfer | True | True | 12.80 | 413 |
| payment-recovery | True | True | 38.60 | 1308 |
| ticket-routing | True | True | 10.00 | 319 |
| evidence-revisions | True | True | 8.40 | 253 |
| multilingual-evidence | True | True | 13.00 | 444 |
| long-context-retrieval | True | True | 28.10 | 305 |
| security-boundary | True | True | 84.20 | 3088 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: server did not echo prompt token logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error":{"message":"File Not Found","type":"not_found_error","code":404}}.

## Enntity · long-context 2-hop needles

Overall: **0/18** (0.00%) in 1,307.24 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 0/6 | 376.55 |
| 32768 | 38,153 | 0/6 | 428.48 |
| 65536 | 76,233 | 0/6 | 502.21 |
| 131072 | — | skipped (context limit (131072) including output reserve) | — |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 37.01 | 221.15 | 8192 | 1/5 |
| prose | 36.92 | 222.21 | 8192 | 1/5 |
| structured | 37.24 | 29.97 | 1097 | 3/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 35.20 | 36.94 | 0.36 |
| 2 | 55.62 | 30.21 | 0.75 |
| 4 | 86.03 | 23.61 | 1.12 |
| 8 | 83.13 | 23.00 | 6.95 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 109.84 | 66.94, 88.62, 26.33, 48.40 | 3.23 | True |
| 1 | 110.01 | 20.75, 41.63, 66.18, 87.04 | 3.25 | True |
| 2 | 110.32 | 20.81, 41.71, 66.32, 87.22 | 3.26 | True |
| 3 | 110.60 | 20.83, 41.73, 66.36, 87.27 | 3.25 | True |

Median measured wall time **110.32 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — tokenizer returned an empty prefix or prefill unit
