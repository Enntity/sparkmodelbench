# minicpm5-15b-a2-5b-openbmb-q4km-dspark · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · llama.cpp b13075, commit c0bdc415ba4e845d6d26dc952148a2be50bd4201

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `minicpm5-15b-a2-5b-openbmb-q4km-dspark-tp1` · suite `db2560df725e`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 9.70 | 978 |
| node-idempotency | False | True | 30.10 | 4215 |
| go-worker-pool | False | False | 75.70 | 8344 |
| go-transfer-ledger | False | False | 65.90 | 8348 |
| statement-redact | False | True | 126.40 | 13898 |
| stock-transfer | True | True | 3.10 | 339 |
| payment-recovery | True | True | 7.80 | 853 |
| ticket-routing | True | True | 2.60 | 257 |
| evidence-revisions | True | True | 2.80 | 288 |
| multilingual-evidence | False | True | 4.00 | 531 |
| long-context-retrieval | True | True | 6.60 | 245 |
| security-boundary | True | True | 7.80 | 758 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: server did not echo prompt token logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error":{"message":"File Not Found","type":"not_found_error","code":404}}.

## Enntity · long-context 2-hop needles

Overall: **16/24** (66.67%) in 444.07 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,576 | 5/6 | 21.32 |
| 32768 | 19,096 | 3/6 | 89.03 |
| 65536 | 38,136 | 4/6 | 130.15 |
| 131072 | 72,306 | 4/6 | 203.57 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 164.71 | 32.68 | 5588 | 5/5 |
| prose | 119.56 | 21.08 | 2280 | 5/5 |
| structured | 245.98 | 4.12 | 999 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 127.09 | 137.25 | 0.09 |
| 2 | 181.66 | 98.20 | 0.10 |
| 4 | 268.98 | 76.56 | 0.17 |
| 8 | 347.90 | 52.66 | 0.35 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 36.76 | 5.30, 10.19, 14.86, 20.45 | 0.95 | True |
| 1 | 35.86 | 16.82, 22.35, 5.46, 10.43 | 0.95 | True |
| 2 | 36.37 | 11.41, 5.85, 15.06, 20.58 | 0.95 | True |
| 3 | 36.47 | 5.68, 22.75, 15.21, 8.56 | 0.95 | True |

Median measured wall time **36.37 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — tokenizer returned an empty prefix or prefill unit
