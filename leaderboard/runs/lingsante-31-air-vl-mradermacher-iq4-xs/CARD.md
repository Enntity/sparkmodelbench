# lingsante-31-air-vl-mradermacher-iq4-xs · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · llama.cpp b13083, commit 866dc60a3b378e4e40460cddd2fd59deb2e79205

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `lingsante-31-air-vl-mradermacher-iq4-xs-tp1` · suite `a6eb7e917bdd`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 51.50 | 2311 |
| node-idempotency | False | False | 163.60 | 8289 |
| go-worker-pool | False | False | 177.90 | 8280 |
| go-transfer-ledger | False | False | 315.10 | 14394 |
| statement-redact | False | False | 83.90 | 4078 |
| stock-transfer | True | True | 9.20 | 404 |
| payment-recovery | True | True | 12.90 | 596 |
| ticket-routing | True | True | 10.00 | 440 |
| evidence-revisions | True | True | 9.40 | 411 |
| multilingual-evidence | True | True | 9.40 | 430 |
| long-context-retrieval | True | True | 24.90 | 335 |
| security-boundary | True | True | 39.20 | 1963 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: server did not echo prompt token logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error":{"message":"File Not Found","type":"not_found_error","code":404}}.

## Enntity · long-context 2-hop needles

Overall: **1/18** (5.56%) in 990.34 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 1/6 | 216.34 |
| 32768 | 38,153 | 0/6 | 329.06 |
| 65536 | 76,233 | 0/6 | 444.94 |
| 131072 | — | skipped (context limit (131072) including output reserve) | — |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 51.73 | 158.64 | 8192 | 0/5 |
| prose | 51.90 | 157.26 | 8192 | 2/5 |
| structured | 52.01 | 16.55 | 849 | 3/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 48.03 | 51.95 | 0.31 |
| 2 | 75.86 | 41.82 | 0.65 |
| 4 | 107.13 | 29.85 | 1.00 |
| 8 | 105.19 | 28.98 | 5.64 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 99.83 | 62.41, 82.97, 24.16, 44.82 | 3.08 | True |
| 1 | 100.39 | 19.19, 38.58, 61.68, 81.44 | 3.09 | True |
| 2 | 100.32 | 19.22, 38.67, 61.82, 81.64 | 3.11 | True |
| 3 | 100.69 | 19.27, 38.72, 61.85, 81.67 | 3.10 | True |

Median measured wall time **100.39 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — tokenizer returned an empty prefix or prefill unit
