# Qwen/Qwen3.8-Flash-Next · SparkModelBench

2x HP ZGX (NVIDIA GB10, 128 GB unified memory each) · PlusTen-AI/Qwen3.8-Flash-Next-TP2 v1.6.14 @ 68db579 (C++/CUDA engine, ./start.sh; image qwen38-plus:a05bc74a built locally from its Dockerfile on nvcr.io/nvidia/pytorch:26.07-py3)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen38-flash-next-plusten-v1614-zgx` · suite `3ecf4b941f73`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 17.00 | 1787 |
| node-idempotency | True | True | 25.40 | 2741 |
| go-worker-pool | True | True | 80.00 | 5783 |
| go-transfer-ledger | True | True | 115.90 | 8586 |
| statement-redact | False | True | 100.90 | 8607 |
| stock-transfer | True | True | 4.90 | 524 |
| payment-recovery | True | True | 7.80 | 851 |
| ticket-routing | True | True | 4.50 | 426 |
| evidence-revisions | True | True | 3.20 | 356 |
| multilingual-evidence | True | True | 4.30 | 502 |
| long-context-retrieval | True | True | 6.30 | 283 |
| security-boundary | True | True | 5.70 | 453 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.41502 | 4.12 | 0 | 13.09 |
| Long 32K doc | 31,466 | 0.61233 | 1.84 | 0 | 7.58 |
| Overall | 55,671 | 0.96133 | 2.62 | 0 | 20.67 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 138.96 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 13.38 |
| 32768 | 38,171 | 6/6 | 21.43 |
| 65536 | 76,251 | 6/6 | 37.04 |
| 131072 | 144,591 | 6/6 | 67.11 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 129.58 | 15.27 | 1990 | 5/5 |
| prose | 73.40 | 16.62 | 1205 | 5/5 |
| structured | 139.54 | 4.51 | 607 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 97.64 | 104.28 | 0.17 |
| 2 | 145.71 | 78.05 | 0.30 |
| 4 | 206.21 | 60.80 | 0.54 |
| 8 | 272.69 | 43.51 | 1.09 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 24.20 | 3.84, 6.72, 9.61, 12.53 | 3.18 | True |
| 1 | 23.71 | 3.92, 6.78, 9.69, 12.62 | 3.19 | True |
| 2 | 23.69 | 3.77, 6.64, 9.55, 12.47 | 3.19 | True |
| 3 | 23.86 | 3.79, 6.65, 9.54, 12.46 | 3.18 | True |

Median measured wall time **23.71 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.78 | 4,602.33 | 0.04 | 236,428.18 | zero cached tokens reported |
| 32768 | 6.41 | 5,115.14 | 0.04 | 787,540.86 | zero cached tokens reported |
| 65536 | 12.74 | 5,143.55 | 0.05 | 1,251,905.48 | zero cached tokens reported |
| 131072 | 25.54 | 5,133.09 | 0.07 | 2,002,995.20 | zero cached tokens reported |

Outside the declared context limit including output reserve: 262144.
