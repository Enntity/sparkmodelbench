# ternary-bonsai-25-27b-prism-q20-mtp · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · llama.cpp b13075, commit c0bdc415ba4e845d6d26dc952148a2be50bd4201

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `ternary-bonsai-25-27b-prism-q20-mtp-tp1` · suite `b2da59f5546a`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 38.60 | 2332 |
| node-idempotency | True | True | 88.60 | 5590 |
| go-worker-pool | False | False | 166.50 | 8406 |
| go-transfer-ledger | True | True | 200.40 | 10712 |
| statement-redact | False | False | 122.30 | 8408 |
| stock-transfer | True | True | 9.80 | 511 |
| payment-recovery | True | True | 29.30 | 1699 |
| ticket-routing | True | True | 7.50 | 374 |
| evidence-revisions | True | True | 9.90 | 590 |
| multilingual-evidence | False | True | 10.90 | 687 |
| long-context-retrieval | True | True | 27.90 | 305 |
| security-boundary | True | True | 13.20 | 587 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: server did not echo prompt token logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error":{"message":"File Not Found","type":"not_found_error","code":404}}.

## Enntity · long-context 2-hop needles

Overall: **22/24** (91.67%) in 1,019.31 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 60.84 |
| 32768 | 38,171 | 6/6 | 116.10 |
| 65536 | 76,251 | 5/6 | 248.55 |
| 131072 | 144,591 | 5/6 | 593.82 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 58.60 | 140.18 | 8192 | 0/5 |
| prose | 63.17 | 130.06 | 8192 | 0/5 |
| structured | 73.07 | 18.05 | 1295 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 53.68 | 57.10 | 0.30 |
| 2 | 78.98 | 44.49 | 0.69 |
| 4 | 114.17 | 33.72 | 1.33 |
| 8 | 159.37 | 26.55 | 2.87 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 108.01 | 26.74, 48.55, 70.56, 86.68 | 2.68 | True |
| 1 | 108.31 | 73.65, 89.74, 28.29, 50.13 | 2.68 | True |
| 2 | 108.96 | 50.73, 72.70, 28.38, 87.76 | 2.69 | True |
| 3 | 107.96 | 28.04, 49.86, 88.90, 70.84 | 2.68 | True |

Median measured wall time **108.31 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — tokenizer returned an empty prefix or prefill unit
