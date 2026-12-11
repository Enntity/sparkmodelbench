# nvidia/Qwen3.8-Flash-Next-FP4-Local · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each) · eugr/spark-vllm-docker @ 622cb10, recipe qwen3.8-flash-next-nvfp4-cluster with shipped defaults (vLLM B12X stack, GPU-resident PLE tables), ./run-recipe.sh qwen3.8-flash-next-nvfp4-cluster -d

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen38-flash-next-nvidia-fp4local-eugr-vllm-b12x` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 20.00 | 1466 |
| node-idempotency | True | True | 40.80 | 3175 |
| go-worker-pool | True | True | 151.90 | 8336 |
| go-transfer-ledger | False | True | 106.40 | 6214 |
| statement-redact | False | False | 141.90 | 8403 |
| stock-transfer | True | True | 7.10 | 468 |
| payment-recovery | True | True | 12.90 | 864 |
| ticket-routing | True | True | 5.40 | 332 |
| evidence-revisions | True | True | 4.30 | 297 |
| multilingual-evidence | True | True | 4.10 | 307 |
| long-context-retrieval | True | True | 9.10 | 223 |
| security-boundary | False | True | 9.20 | 537 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.41639 | 4.12 | 0 | 15.24 |
| Long 32K doc | 31,466 | 0.61390 | 1.85 | 0 | 12.77 |
| Overall | 55,671 | 0.96281 | 2.62 | 0 | 28.01 |

## Enntity · long-context 2-hop needles

Overall: **23/24** (95.83%) in 282.00 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 28.65 |
| 32768 | 38,171 | 6/6 | 40.78 |
| 65536 | 76,251 | 6/6 | 69.18 |
| 131072 | 144,591 | 5/6 | 143.39 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 94.07 | 21.05 | 1962 | 5/5 |
| prose | 55.65 | 23.18 | 1255 | 5/5 |
| structured | 107.29 | 5.80 | 599 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 65.93 | 70.66 | 0.22 |
| 2 | 105.90 | 59.78 | 0.32 |
| 4 | 165.16 | 45.80 | 0.57 |
| 8 | 243.07 | 33.98 | 0.74 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 36.93 | 8.18, 14.05, 18.60, 21.69 | 2.85 | True |
| 1 | 36.15 | 8.11, 13.99, 18.51, 21.54 | 2.86 | True |
| 2 | 36.28 | 8.13, 13.95, 18.47, 21.53 | 2.83 | True |
| 3 | 36.31 | 8.13, 13.99, 18.52, 21.59 | 2.84 | True |

Median measured wall time **36.28 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.73 | 3,006.51 | 0.04 | 185,928.28 | unverified |
| 32768 | 10.89 | 3,008.47 | 0.06 | 511,344.84 | unverified |
| 65536 | 22.09 | 2,966.95 | 0.09 | 768,886.02 | unverified |
| 131072 | 45.33 | 2,891.85 | 0.15 | 882,485.22 | unverified |

Outside the declared context limit including output reserve: 262144.
