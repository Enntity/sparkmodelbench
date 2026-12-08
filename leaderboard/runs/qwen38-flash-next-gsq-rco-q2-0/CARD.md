# qwen38-flash-next-gsq-rco-q2-0 · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · llama.cpp b13070, commit b40e0def70e260e59b1e065c9877db04197a2b08

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen38-flash-next-gsq-rco-q2-0-tp1` · suite `0a480396b214`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 38.40 | 1272 |
| node-idempotency | True | True | 117.40 | 4227 |
| go-worker-pool | True | True | 290.40 | 8830 |
| go-transfer-ledger | False | False | 316.50 | 7989 |
| statement-redact | False | False | 227.90 | 8414 |
| stock-transfer | True | True | 10.50 | 332 |
| payment-recovery | True | True | 20.90 | 733 |
| ticket-routing | True | True | 6.60 | 201 |
| evidence-revisions | True | True | 10.80 | 347 |
| multilingual-evidence | True | True | 16.80 | 610 |
| long-context-retrieval | True | True | 25.50 | 224 |
| security-boundary | True | True | 12.50 | 460 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: server did not echo prompt token logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error":{"message":"File Not Found","type":"not_found_error","code":404}}.

## Enntity · long-context 2-hop needles

Overall: **23/24** (95.83%) in 706.95 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 54.30 |
| 32768 | 38,171 | 6/6 | 91.77 |
| 65536 | 76,251 | 6/6 | 170.50 |
| 131072 | 144,591 | 5/6 | 390.38 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 38.06 | 191.05 | 7279 | 3/5 |
| prose | 38.15 | 214.98 | 8192 | 1/5 |
| structured | 38.16 | 16.50 | 621 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 37.51 | 39.28 | 0.33 |
| 2 | 62.39 | 34.04 | 0.68 |
| 4 | 93.24 | 26.47 | 1.26 |
| 8 | 136.46 | 19.71 | 2.21 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 90.09 | 21.66, 39.74, 56.73, 68.80 | 2.27 | True |
| 1 | 90.57 | 59.42, 71.41, 22.48, 40.43 | 2.26 | True |
| 2 | 90.51 | 22.42, 40.45, 57.33, 69.29 | 2.28 | True |
| 3 | 90.50 | 22.41, 40.43, 57.35, 69.36 | 2.27 | True |

Median measured wall time **90.51 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — tokenizer returned an empty prefix or prefill unit
