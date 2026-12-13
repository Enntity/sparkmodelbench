# GLM-5.3-Flash · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · MiaAI-Lab/GLM-5.3-Flash-1210-DGX-Spark ccfc2be, TensorFold 81de26f6 + 96 patches

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `glm-mia1210-tp1` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 13.30 | 531 |
| node-idempotency | True | True | 22.40 | 964 |
| go-worker-pool | True | True | 64.10 | 1540 |
| go-transfer-ledger | True | True | 98.70 | 2377 |
| statement-redact | False | True | 75.30 | 2506 |
| stock-transfer | True | True | 5.70 | 154 |
| payment-recovery | True | True | 7.50 | 281 |
| ticket-routing | True | True | 3.40 | 99 |
| evidence-revisions | True | True | 3.20 | 96 |
| multilingual-evidence | True | True | 4.10 | 139 |
| long-context-retrieval | True | True | 9.50 | 41 |
| security-boundary | True | True | 7.40 | 253 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,380 | 1.54027 | 4.67 | 0 | 27.17 |
| Long 32K doc | 28,868 | 0.70287 | 2.02 | 0 | 18.82 |
| Overall | 51,248 | 1.06856 | 2.91 | 0 | 45.99 |

## Enntity · long-context 2-hop needles

Overall: **23/24** (95.83%) in 247.33 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 13,281 | 6/6 | 21.08 |
| 32768 | 26,436 | 6/6 | 37.62 |
| 65536 | 52,880 | 6/6 | 67.29 |
| 131072 | 100,064 | 5/6 | 121.34 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 56.95 | 35.87 | 1971 | 5/5 |
| prose | 31.51 | 33.75 | 1025 | 5/5 |
| structured | 76.62 | 6.17 | 441 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 45.77 | 49.55 | 0.44 |
| 2 | 60.25 | 33.96 | 0.82 |
| 4 | 82.38 | 25.62 | 1.57 |
| 8 | 81.92 | 24.08 | 6.37 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 67.96 | 9.16, 40.53, 50.37, 24.08 | 1.44 | True |
| 1 | 68.23 | 9.11, 40.14, 50.11, 23.62 | 1.37 | True |
| 2 | 68.12 | 9.10, 40.22, 50.40, 23.62 | 1.36 | True |
| 3 | 69.53 | 9.12, 40.70, 50.73, 23.74 | 1.37 | True |

Median measured wall time **68.23 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 4.76 | 1,719.03 | 1.20 | 6,806.56 | zero cached tokens reported |
| 32768 | 17.76 | 1,845.28 | 1.18 | 27,763.51 | zero cached tokens reported |
| 65536 | 35.25 | 1,859.06 | 1.21 | 54,354.97 | zero cached tokens reported |
| 131072 | 71.65 | 1,829.23 | 1.26 | 104,134.08 | zero cached tokens reported |
| 262144 | 149.02 | 1,759.10 | 1.35 | 194,122.50 | zero cached tokens reported |
