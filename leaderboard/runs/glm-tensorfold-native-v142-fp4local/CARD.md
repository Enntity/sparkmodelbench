# GLM-5.3-Flash-FP4-Local · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each) · ashhart/TensorFold native 1.4.2, signed linux-aarch64 release archive unmodified (tensorfold-native sha256 75830c192687), per docs/recipes/glm-5.3-flash-cuda.md with default settings

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `glm-tensorfold-native-v142-fp4local` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.30 | 527 |
| node-idempotency | True | True | 82.20 | 2908 |
| go-worker-pool | True | True | 86.10 | 1938 |
| go-transfer-ledger | True | True | 94.90 | 2643 |
| statement-redact | False | True | 68.50 | 2331 |
| stock-transfer | True | True | 5.80 | 140 |
| payment-recovery | True | True | 7.90 | 277 |
| ticket-routing | True | True | 3.60 | 100 |
| evidence-revisions | True | True | 3.60 | 96 |
| multilingual-evidence | True | True | 4.50 | 139 |
| long-context-retrieval | True | True | 11.70 | 41 |
| security-boundary | True | True | 8.60 | 304 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,380 | 1.51905 | 4.57 | 0 | 28.19 |
| Long 32K doc | 28,868 | 0.69448 | 2.00 | 0 | 20.87 |
| Overall | 51,248 | 1.05457 | 2.87 | 0 | 49.06 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 353.42 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 13,281 | 6/6 | 24.81 |
| 32768 | 26,436 | 6/6 | 43.79 |
| 65536 | 52,880 | 6/6 | 78.77 |
| 131072 | 100,064 | 6/6 | 206.05 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 51.56 | 41.03 | 2128 | 5/5 |
| prose | 35.29 | 27.76 | 973 | 5/5 |
| structured | 67.05 | 9.87 | 691 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 42.29 | 45.32 | 0.43 |
| 2 | 39.12 | 20.71 | 0.78 |
| 4 | 60.05 | 16.37 | 1.48 |
| 8 | 60.70 | 16.34 | 9.28 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 86.01 | 10.55, 42.90, 50.65, 25.36 | 4.04 | True |
| 1 | 81.06 | 10.85, 39.83, 47.63, 24.16 | 3.47 | True |
| 2 | 78.36 | 10.89, 37.08, 44.77, 22.52 | 2.41 | True |
| 3 | 77.56 | 10.85, 36.43, 44.12, 22.37 | 1.98 | True |

Median measured wall time **78.36 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 4.95 | 1,656.32 | 4.95 | 1,656.37 | zero cached tokens reported |
| 32768 | 19.75 | 1,659.19 | 19.81 | 1,653.75 | zero cached tokens reported |
| 65536 | 39.31 | 1,666.93 | 39.31 | 1,667.14 | zero cached tokens reported |
| 131072 | 79.12 | 1,656.62 | 79.12 | 1,656.70 | zero cached tokens reported |
| 262144 | 161.81 | 1,620.12 | 161.73 | 1,620.88 | zero cached tokens reported |
