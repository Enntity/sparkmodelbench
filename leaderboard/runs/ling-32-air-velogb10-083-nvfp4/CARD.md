# ling-32-air-velogb10-083-nvfp4 · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · veloGB10 v0.8.3 at e7fde31fec9cff041121726724ac0c0f6fc453fd

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `ling-32-air-velogb10-083-nvfp4-tp1` · suite `6f7b820b0942`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 31.70 | 1413 |
| node-idempotency | True | True | 94.40 | 5751 |
| go-worker-pool | False | False | 317.90 | 14514 |
| go-transfer-ledger | True | False | 318.90 | 12642 |
| statement-redact | False | False | 172.20 | 9526 |
| stock-transfer | True | True | 7.40 | 363 |
| payment-recovery | True | True | 14.70 | 780 |
| ticket-routing | True | True | 7.50 | 421 |
| evidence-revisions | True | True | 6.70 | 365 |
| multilingual-evidence | True | True | 9.80 | 574 |
| long-context-retrieval | True | True | 17.70 | 163 |
| security-boundary | True | True | 15.00 | 978 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: server response omitted echo prompt logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: Not Found.

## Enntity · long-context 2-hop needles

Overall: **12/12** (100.00%) in 309.07 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 90.09 |
| 32768 | 38,153 | 6/6 | 218.98 |
| 65536 | — | skipped (context limit (65536) including output reserve) | — |
| 131072 | — | skipped (context limit (65536) including output reserve) | — |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 85.20 | 82.50 | 6921 | 4/5 |
| prose | 59.68 | 31.67 | 1852 | 5/5 |
| structured | 283.53 | 3.81 | 1024 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 110.81 | 121.38 | 0.21 |
| 2 | 69.05 | 36.30 | 0.34 |
| 4 | 100.66 | 27.02 | 0.60 |
| 8 | 102.47 | 26.66 | 5.34 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 75.32 | 12.85, 27.90, 42.58, 57.45 | 0.53 | True |
| 1 | 75.31 | 12.86, 27.91, 42.58, 57.44 | 0.53 | True |
| 2 | 75.15 | 12.83, 28.21, 42.85, 57.68 | 0.53 | True |
| 3 | 74.93 | 12.84, 27.96, 42.59, 57.41 | 0.53 | True |

Median measured wall time **75.15 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — HTTP Error 404: Not Found
