# nvidia/GLM-5.3-Flash-FP4-Local · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each) · vLLM B12X (eugr/spark-vllm-docker @ 622cb1066780, recipe glm-5.3-flash as shipped; the NVIDIA model card recipe)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `glm-nvidia-fp4local-eugr-vllm-b12x` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 16.00 | 553 |
| node-idempotency | True | True | 26.60 | 1055 |
| go-worker-pool | True | True | 71.40 | 1583 |
| go-transfer-ledger | True | True | 95.50 | 2242 |
| statement-redact | False | True | 55.30 | 1696 |
| stock-transfer | True | True | 5.50 | 140 |
| payment-recovery | True | True | 9.70 | 304 |
| ticket-routing | True | True | 4.10 | 97 |
| evidence-revisions | True | True | 3.50 | 96 |
| multilingual-evidence | True | True | 4.10 | 139 |
| long-context-retrieval | True | True | 8.10 | 41 |
| security-boundary | True | True | 12.60 | 304 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,380 | 1.52458 | 4.59 | 0 | 29.53 |
| Long 32K doc | 28,868 | 0.69505 | 2.00 | 0 | 14.90 |
| Overall | 51,248 | 1.05730 | 2.88 | 0 | 44.43 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 245.57 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 13,281 | 6/6 | 26.96 |
| 32768 | 26,436 | 6/6 | 40.50 |
| 65536 | 52,880 | 6/6 | 67.91 |
| 131072 | 100,064 | 6/6 | 110.20 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 46.84 | 42.75 | 2027 | 5/5 |
| prose | 23.93 | 43.55 | 1038 | 5/5 |
| structured | 59.41 | 12.00 | 691 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 37.20 | 39.71 | 0.48 |
| 2 | 51.38 | 28.52 | 0.76 |
| 4 | 72.01 | 19.68 | 1.21 |
| 8 | 71.33 | 19.51 | 7.40 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 58.47 | 9.79, 16.96, 24.04, 29.13 | 4.19 | True |
| 1 | 57.77 | 9.41, 16.31, 23.25, 28.20 | 3.97 | True |
| 2 | 58.03 | 9.32, 16.15, 23.08, 27.97 | 3.97 | True |
| 3 | 58.34 | 9.33, 16.16, 23.10, 28.06 | 3.98 | True |

Median measured wall time **58.03 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 3.64 | 2,247.93 | 0.04 | 213,288.90 | unverified |
| 32768 | 14.15 | 2,315.79 | 0.06 | 520,970.46 | unverified |
| 65536 | 28.30 | 2,315.59 | 0.09 | 732,704.26 | unverified |
| 131072 | 57.60 | 2,275.69 | 0.13 | 998,826.45 | unverified |
| 262144 | 119.52 | 2,193.36 | 0.22 | 1,175,491.46 | unverified |
