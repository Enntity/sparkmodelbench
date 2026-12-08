# qwen4-35b-a3b-gsq-rco-iq3-xxs-mtp · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · llama.cpp b13071, commit 309dc3403ad7ce504ef0dec3d3cae079d08e0616

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen4-35b-a3b-gsq-rco-iq3-xxs-mtp-tp1` · suite `d5e5c3031c04`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 14.20 | 858 |
| node-idempotency | True | True | 23.20 | 2342 |
| go-worker-pool | True | True | 71.60 | 3866 |
| go-transfer-ledger | False | True | 108.30 | 6145 |
| statement-redact | False | False | 77.60 | 8375 |
| stock-transfer | True | True | 3.80 | 321 |
| payment-recovery | True | True | 6.70 | 659 |
| ticket-routing | True | True | 3.60 | 314 |
| evidence-revisions | True | True | 2.90 | 270 |
| multilingual-evidence | True | True | 3.20 | 320 |
| long-context-retrieval | True | True | 12.00 | 179 |
| security-boundary | False | True | 11.10 | 844 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: server did not echo prompt token logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error":{"message":"File Not Found","type":"not_found_error","code":404}}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 333.77 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 22.87 |
| 32768 | 38,153 | 6/6 | 44.30 |
| 65536 | 76,233 | 6/6 | 88.33 |
| 131072 | 144,573 | 6/6 | 178.27 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 112.05 | 43.92 | 4669 | 5/5 |
| prose | 72.99 | 16.02 | 1151 | 5/5 |
| structured | 132.26 | 7.67 | 996 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 85.86 | 93.25 | 0.25 |
| 2 | 147.84 | 87.66 | 0.44 |
| 4 | 181.15 | 56.87 | 0.79 |
| 8 | 224.21 | 35.44 | 1.39 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 49.91 | 11.14, 20.55, 29.60, 36.49 | 1.21 | True |
| 1 | 49.05 | 31.61, 38.68, 13.44, 22.57 | 1.20 | True |
| 2 | 49.13 | 11.70, 21.06, 30.06, 36.87 | 1.20 | True |
| 3 | 49.01 | 11.76, 31.15, 38.00, 19.13 | 1.21 | True |

Median measured wall time **49.05 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — tokenizer returned an empty prefix or prefill unit
