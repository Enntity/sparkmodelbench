# Qwen3.8-27B-NVFP4 · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121a, 48 SMs, 119.7 GiB LPDDR5X UMA) · Flux Engine v1.3.3 (Native Rust/CUDA sm_121a)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `00c976bfd062`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 60.60 | 2479 |
| node-idempotency | True | True | 83.00 | 3727 |
| go-worker-pool | True | True | 203.20 | 6767 |
| go-transfer-ledger | True | True | 257.80 | 7400 |
| statement-redact | False | False | 304.10 | 8833 |
| stock-transfer | True | True | 12.50 | 473 |
| payment-recovery | True | True | 18.50 | 819 |
| ticket-routing | True | True | 10.60 | 417 |
| evidence-revisions | True | True | 8.90 | 397 |
| multilingual-evidence | True | True | 14.20 | 652 |
| long-context-retrieval | True | True | 17.70 | 285 |
| security-boundary | True | True | 17.50 | 549 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.37325 | 3.95 | 0 | 26.72 |
| Long 32K doc | 31,466 | 0.63891 | 1.89 | 0 | 32.61 |
| Overall | 55,671 | 0.95819 | 2.61 | 0 | 59.33 |

## Enntity · long-context 2-hop needles

Overall: **23/24** (95.83%) in 1,479.40 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 75.41 |
| 32768 | 38,171 | 6/6 | 152.74 |
| 65536 | 76,251 | 6/6 | 344.27 |
| 131072 | 144,591 | 5/6 | 906.98 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 77.53 | 37.18 | 2959 | 5/5 |
| prose | 27.90 | 57.22 | 1600 | 5/5 |
| structured | 134.97 | 7.69 | 1015 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 51.30 | 52.71 | 0.15 |
| 2 | 69.31 | 36.27 | 0.29 |
| 4 | 110.86 | 30.37 | 0.51 |
| 8 | 144.82 | 21.04 | 1.15 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 70.86 | 9.63, 18.92, 28.37, 38.45 | 1.77 | True |
| 1 | 68.93 | 9.48, 18.83, 28.30, 37.96 | 1.44 | True |
| 2 | 69.46 | 9.48, 18.79, 28.38, 38.08 | 1.44 | True |
| 3 | 69.00 | 9.47, 18.77, 28.32, 38.03 | 1.47 | True |

Median measured wall time **69.00 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 4.10 | 1,998.94 | 0.01 | 601,600.94 | zero cached tokens reported |
| 32768 | 18.34 | 1,787.19 | 0.02 | 1,594,782.69 | zero cached tokens reported |
| 65536 | 42.25 | 1,551.03 | 0.03 | 2,498,894.23 | zero cached tokens reported |
| 131072 | 107.45 | 1,219.88 | 0.04 | 2,898,540.47 | zero cached tokens reported |

Outside the declared context limit including output reserve: 262144.
