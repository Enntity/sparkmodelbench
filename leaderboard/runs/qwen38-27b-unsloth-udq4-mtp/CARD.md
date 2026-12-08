# qwen38-27b-unsloth-udq4-mtp · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · llama.cpp b13070, commit b40e0def70e260e59b1e065c9877db04197a2b08

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen38-27b-unsloth-udq4-mtp-tp1` · suite `c121bd975c70`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 59.80 | 2069 |
| node-idempotency | True | True | 128.40 | 4769 |
| go-worker-pool | False | False | 376.40 | 7802 |
| go-transfer-ledger | True | True | 237.10 | 7595 |
| statement-redact | False | False | 305.20 | 6596 |
| stock-transfer | True | True | 15.60 | 519 |
| payment-recovery | True | True | 22.40 | 758 |
| ticket-routing | True | True | 12.80 | 404 |
| evidence-revisions | True | True | 11.60 | 364 |
| multilingual-evidence | True | True | 16.40 | 593 |
| long-context-retrieval | True | True | 32.30 | 340 |
| security-boundary | False | True | 18.70 | 494 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: server did not echo prompt token logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error":{"message":"File Not Found","type":"not_found_error","code":404}}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 1,030.39 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 68.38 |
| 32768 | 38,171 | 6/6 | 128.32 |
| 65536 | 76,251 | 6/6 | 264.09 |
| 131072 | 144,591 | 6/6 | 569.60 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 39.13 | 80.75 | 3177 | 5/5 |
| prose | 24.56 | 58.05 | 1417 | 5/5 |
| structured | 41.42 | 25.84 | 1065 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 30.48 | 31.88 | 0.37 |
| 2 | 56.39 | 31.01 | 0.83 |
| 4 | 89.12 | 26.16 | 1.49 |
| 8 | 122.35 | 19.70 | 3.43 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 113.59 | 27.05, 49.40, 71.95, 88.55 | 2.74 | True |
| 1 | 113.04 | 75.02, 91.51, 28.58, 51.01 | 2.73 | True |
| 2 | 113.12 | 51.76, 74.40, 28.84, 89.86 | 2.74 | True |
| 3 | 113.70 | 51.69, 91.73, 28.77, 72.24 | 2.73 | True |

Median measured wall time **113.12 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — tokenizer returned an empty prefix or prefill unit
