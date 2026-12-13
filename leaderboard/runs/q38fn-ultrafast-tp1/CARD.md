# RadixArk/Qwen3.8-Flash-Next-NVFP4 · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · prestonlogan/Qwen3.8-Flash-Next-Single-DGX-Spark-Ultrafast 7cd9de0, Hibana d474b74d plus recipe patches

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `q38fn-ultrafast-tp1` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 20.40 | 2868 |
| node-idempotency | True | True | 57.20 | 9254 |
| go-worker-pool | True | True | 58.40 | 4584 |
| go-transfer-ledger | True | True | 138.20 | 14626 |
| statement-redact | False | False | 89.50 | 14855 |
| stock-transfer | True | True | 4.00 | 438 |
| payment-recovery | True | True | 7.90 | 886 |
| ticket-routing | True | True | 3.80 | 409 |
| evidence-revisions | True | True | 3.90 | 385 |
| multilingual-evidence | True | True | 4.10 | 541 |
| long-context-retrieval | True | True | 8.10 | 219 |
| security-boundary | False | True | 5.00 | 471 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: server response omitted echo prompt logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: server response omitted sglang_generate prompt logprobs.

## Enntity · long-context 2-hop needles

Overall: **23/24** (95.83%) in 394.67 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 16.35 |
| 32768 | 38,171 | 6/6 | 55.16 |
| 65536 | 76,251 | 6/6 | 108.22 |
| 131072 | 144,591 | 5/6 | 214.94 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 205.46 | 9.02 | 1730 | 5/5 |
| prose | 117.13 | 12.85 | 1428 | 5/5 |
| structured | 236.03 | 5.32 | 1019 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 149.27 | 167.70 | 0.19 |
| 2 | 174.17 | 124.12 | 0.91 |
| 4 | 229.28 | 80.13 | 0.99 |
| 8 | 267.77 | 77.19 | 2.38 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 36.41 | 8.61, 23.85, 27.02, 14.36 | 4.17 | True |
| 1 | 30.97 | 6.65, 20.71, 22.09, 11.80 | 2.79 | True |
| 2 | 31.25 | 6.78, 20.81, 22.21, 11.91 | 2.79 | True |
| 3 | 31.05 | 6.65, 20.68, 22.07, 11.79 | 2.79 | True |

Median measured wall time **31.05 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.64 | 3,103.27 | 0.13 | 61,838.08 | zero cached tokens reported |
| 32768 | 10.46 | 3,133.61 | 0.14 | 236,882.82 | zero cached tokens reported |
| 65536 | 21.44 | 3,056.61 | 0.15 | 431,092.66 | zero cached tokens reported |
| 131072 | 44.58 | 2,940.14 | 0.17 | 778,660.96 | zero cached tokens reported |

Outside the declared context limit including output reserve: 262144.
