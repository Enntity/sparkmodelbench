# glm-5.3-flash-exl3 · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · sxuff/glm53-flash-single-spark 10b2624, native patched ExLlamaV3 1a572759

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `glm-sxuff-native-tp1` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 32.20 | 834 |
| node-idempotency | True | True | 81.50 | 2385 |
| go-worker-pool | False | False | 299.70 | 8298 |
| go-transfer-ledger | False | True | 293.20 | 7728 |
| statement-redact | False | False | 301.00 | 1314 |
| stock-transfer | True | True | 24.40 | 450 |
| payment-recovery | True | True | 27.70 | 514 |
| ticket-routing | True | True | 16.60 | 258 |
| evidence-revisions | True | True | 10.20 | 170 |
| multilingual-evidence | True | True | 8.40 | 213 |
| long-context-retrieval | True | True | 24.10 | 144 |
| security-boundary | False | False | 14.10 | 369 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: chat-only portable mode; prompt logprobs require /v1/completions.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 546.05 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 13,274 | 6/6 | 49.70 |
| 32768 | 26,430 | 6/6 | 87.14 |
| 65536 | 52,872 | 6/6 | 143.45 |
| 131072 | 100,057 | 6/6 | 265.76 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 36.62 | 223.03 | 8192 | 2/5 |
| prose | 34.24 | 217.53 | 8192 | 2/5 |
| structured | 46.89 | 22.41 | 1022 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 30.39 | 32.46 | 0.57 |
| 2 | 38.36 | 23.15 | 1.78 |
| 4 | 58.92 | 18.59 | 2.22 |
| 8 | 56.75 | 16.71 | 9.20 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 128.24 | 88.22, 87.34, 88.75, 86.59 | — | False |
| 1 | 111.77 | 79.41, 78.53, 78.57, 78.71 | — | False |
| 2 | 112.94 | 79.41, 78.54, 79.82, 77.60 | 0.20 | False |
| 3 | 114.90 | 79.41, 78.41, 78.58, 78.78 | 0.21 | False |

## RigMark · prefill

Skipped on this chat-only endpoint. Exact-depth prefill requires RigMark's token-ID completion path.
