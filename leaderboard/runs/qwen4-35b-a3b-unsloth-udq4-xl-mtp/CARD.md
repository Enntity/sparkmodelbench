# qwen4-35b-a3b-unsloth-udq4-xl-mtp · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · llama.cpp b13075, commit c0bdc415ba4e845d6d26dc952148a2be50bd4201

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen4-35b-a3b-unsloth-udq4-xl-mtp-tp1` · suite `69524659d75b`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.90 | 873 |
| node-idempotency | True | True | 24.40 | 2211 |
| go-worker-pool | False | True | 65.20 | 2875 |
| go-transfer-ledger | True | True | 65.40 | 3674 |
| statement-redact | False | False | 113.60 | 8375 |
| stock-transfer | True | True | 3.60 | 270 |
| payment-recovery | True | True | 8.30 | 687 |
| ticket-routing | True | True | 2.80 | 189 |
| evidence-revisions | True | True | 3.70 | 290 |
| multilingual-evidence | True | True | 3.60 | 314 |
| long-context-retrieval | True | True | 11.90 | 110 |
| security-boundary | False | True | 10.50 | 693 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: server did not echo prompt token logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error":{"message":"File Not Found","type":"not_found_error","code":404}}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 333.02 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 23.05 |
| 32768 | 38,153 | 6/6 | 43.98 |
| 65536 | 76,233 | 6/6 | 88.05 |
| 131072 | 144,573 | 6/6 | 177.94 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 99.21 | 31.26 | 3034 | 5/5 |
| prose | 63.07 | 24.02 | 1493 | 5/5 |
| structured | 114.48 | 7.26 | 797 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 84.78 | 92.86 | 0.26 |
| 2 | 132.08 | 76.92 | 0.51 |
| 4 | 176.92 | 54.34 | 0.85 |
| 8 | 236.56 | 37.12 | 1.56 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 49.97 | 11.12, 20.62, 29.76, 36.73 | 1.25 | True |
| 1 | 50.04 | 31.74, 38.93, 13.46, 22.61 | 1.19 | True |
| 2 | 50.42 | 21.78, 13.28, 29.78, 36.78 | 1.21 | True |
| 3 | 50.32 | 11.66, 21.05, 37.98, 29.10 | 1.24 | True |

Median measured wall time **50.32 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — tokenizer returned an empty prefix or prefill unit
