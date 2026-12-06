# /home/coolcrisys/models/qwen4-35b-a3b/Qwen4-35B-A3B-UD-Q6_K_XL-00001-of-00002.gguf · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · llama.cpp b12977 (1.1.1-dev)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `f43390ae629d`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 14.50 | 814 |
| node-idempotency | True | True | 35.40 | 2315 |
| go-worker-pool | False | True | 75.90 | 3175 |
| go-transfer-ledger | True | True | 130.50 | 5242 |
| statement-redact | False | True | 117.10 | 6812 |
| stock-transfer | True | True | 6.20 | 361 |
| payment-recovery | True | True | 12.50 | 741 |
| ticket-routing | True | True | 3.60 | 174 |
| evidence-revisions | True | True | 5.30 | 294 |
| multilingual-evidence | True | True | 5.60 | 317 |
| long-context-retrieval | True | True | 13.40 | 91 |
| security-boundary | False | True | 14.90 | 803 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: server did not echo prompt token logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error":{"message":"File Not Found","type":"not_found_error","code":404}}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 379.85 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 27.31 |
| 32768 | 38,153 | 6/6 | 50.70 |
| 65536 | 76,233 | 6/6 | 99.99 |
| 131072 | 144,573 | 6/6 | 201.85 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 67.83 | 82.82 | 5494 | 5/5 |
| prose | 51.91 | 26.05 | 1343 | 5/5 |
| structured | 77.98 | 12.88 | 996 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 59.77 | 63.55 | 0.30 |
| 2 | 92.37 | 51.57 | 0.54 |
| 4 | 125.04 | 36.64 | 0.92 |
| 8 | 126.20 | 35.37 | 4.39 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 60.34 | 44.17, 37.15, 14.62, 24.92 | 1.37 | True |
| 1 | 60.50 | 12.61, 34.43, 22.06, 41.41 | 1.42 | True |
| 2 | 60.29 | 12.60, 34.44, 22.06, 41.41 | 1.43 | True |
| 3 | 59.90 | 24.04, 34.36, 15.04, 41.43 | 1.37 | True |

Median measured wall time **60.29 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — tokenizer returned an empty prefix or prefill unit
