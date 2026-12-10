# GLM-5.3-Flash-EXL3 · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each) · Alexbob0/glm53-flash-tensorfold-zig-2x-dgx-spark @ 1b85e74 (TensorFold Zig 1.3.8 @ 0ca16774 + 8 patches, sm_121), ./start.sh as shipped

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `glm-alexbob0-tfzig138` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.30 | 516 |
| node-idempotency | False | True | 17.20 | 897 |
| go-worker-pool | True | True | 143.90 | 4057 |
| go-transfer-ledger | True | True | 83.70 | 2219 |
| statement-redact | False | True | 142.20 | 7406 |
| stock-transfer | True | True | 3.80 | 139 |
| payment-recovery | True | True | 6.50 | 279 |
| ticket-routing | True | True | 2.80 | 90 |
| evidence-revisions | True | True | 2.60 | 96 |
| multilingual-evidence | True | True | 3.30 | 139 |
| long-context-retrieval | True | True | 10.30 | 41 |
| security-boundary | True | True | 6.90 | 277 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,380 | 1.52527 | 4.60 | 0 | 27.10 |
| Long 32K doc | 28,868 | 0.69581 | 2.01 | 0 | 19.21 |
| Overall | 51,248 | 1.05804 | 2.88 | 0 | 46.30 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 705.36 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 13,281 | 6/6 | 38.50 |
| 32768 | 26,436 | 6/6 | 99.42 |
| 65536 | 52,880 | 6/6 | 195.64 |
| 131072 | 100,064 | 6/6 | 371.80 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 64.61 | 34.00 | 2199 | 5/5 |
| prose | 37.95 | 26.98 | 981 | 5/5 |
| structured | 86.39 | 5.42 | 441 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 50.35 | 54.32 | 0.38 |
| 2 | 68.08 | 37.76 | 0.73 |
| 4 | 91.12 | 27.25 | 1.40 |
| 8 | 87.52 | 23.74 | 6.33 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 61.53 | 9.74, 31.99, 38.92, 22.19 | 1.32 | True |
| 1 | 61.32 | 9.73, 31.97, 38.99, 22.10 | 1.33 | True |
| 2 | 61.47 | 9.71, 31.92, 38.98, 22.09 | 1.33 | True |
| 3 | 61.50 | 9.71, 31.94, 38.98, 22.07 | 1.33 | True |

Median measured wall time **61.47 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 4.72 | 1,735.67 | 1.20 | 6,806.75 | zero cached tokens reported |
| 32768 | 18.36 | 1,785.11 | 1.21 | 27,036.53 | zero cached tokens reported |
| 65536 | 36.66 | 1,787.88 | 1.25 | 52,658.77 | zero cached tokens reported |
| 131072 | 74.16 | 1,767.41 | 1.28 | 102,525.59 | zero cached tokens reported |
| 262144 | 151.31 | 1,732.51 | 1.38 | 190,022.21 | zero cached tokens reported |
