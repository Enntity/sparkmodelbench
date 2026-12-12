# Inkling-2-Mini · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified each, dual-rail 2x200GbE ConnectX-7 RoCE v2) · SGLang + EP=2 Native SM120 NVFP4/MXFP8 MoE + RoCEnante + FP8 Hot-Vocab DFlash2 + Lossless SAM

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ad6bf487d5f7`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 9.40 | 1072 |
| node-idempotency | True | True | 16.10 | 2369 |
| go-worker-pool | True | True | 52.40 | 3128 |
| go-transfer-ledger | True | True | 50.40 | 3561 |
| statement-redact | False | True | 30.50 | 2669 |
| stock-transfer | True | True | 2.70 | 263 |
| payment-recovery | True | True | 3.80 | 381 |
| ticket-routing | True | True | 2.00 | 166 |
| evidence-revisions | True | True | 3.50 | 392 |
| multilingual-evidence | True | True | 3.70 | 428 |
| long-context-retrieval | True | True | 4.60 | 239 |
| security-boundary | True | True | 4.10 | 388 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 29,490 | 1.09475 | 2.99 | 0 | 9.89 |
| Long 32K doc | — | — | — | — | skipped (SGLang 32K prompt logprobs (~32 GiB unchunked logits) exceeds 8.9 GiB MemAvailable on unified-memory host) |
| Overall | 29,490 | 1.09475 | 2.99 | 0 | 9.89 |

## Enntity · long-context 2-hop needles

Overall: **17/24** (70.83%) in 156.37 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 11.69 |
| 32768 | 19,104 | 5/6 | 23.61 |
| 65536 | 38,144 | 3/6 | 52.65 |
| 131072 | 72,314 | 3/6 | 68.42 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 137.08 | 23.93 | 3257 | 5/5 |
| prose | 74.05 | 16.68 | 1238 | 5/5 |
| structured | 200.28 | 5.29 | 1025 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 91.27 | 97.16 | 0.18 |
| 2 | 140.13 | 74.42 | 0.21 |
| 4 | 201.88 | 59.85 | 0.27 |
| 8 | 336.53 | 47.51 | 0.42 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 17.48 | 10.18, 9.18, 8.18, 7.18 | — | False |
| 1 | 17.83 | 10.14, 9.14, 8.14, 7.14 | — | False |
| 2 | 17.77 | 10.13, 9.13, 8.13, 7.13 | — | False |
| 3 | 17.26 | 10.13, 9.13, 8.13, 7.13 | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.33 | 6,138.62 | 1.35 | 6,070.62 | zero cached tokens reported |
| 32768 | 5.54 | 5,911.02 | 1.52 | 21,611.47 | zero cached tokens reported |
| 65536 | 12.12 | 5,409.23 | 0.96 | 68,052.02 | zero cached tokens reported |
| 131072 | 28.65 | 4,575.37 | 2.65 | 49,434.51 | zero cached tokens reported |
| 262144 | 74.96 | 3,497.11 | 2.44 | 107,412.82 | zero cached tokens reported |
