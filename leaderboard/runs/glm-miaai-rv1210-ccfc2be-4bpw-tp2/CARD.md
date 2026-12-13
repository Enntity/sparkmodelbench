# GLM-5.3-Flash · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each) · MiaAI-Lab/GLM-5.3-Flash-1210-DGX-Spark @ ccfc2be (TensorFold native Zig 81de26f6 + 96 patches), QUANT=4bpw WORKER_WEIGHTS=rsync ./start-tp2.sh, default overlap, loopback, container labels added

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `glm-miaai-rv1210-ccfc2be-4bpw-tp2` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 9.80 | 517 |
| node-idempotency | True | True | 18.90 | 1044 |
| go-worker-pool | True | True | 59.90 | 1438 |
| go-transfer-ledger | True | True | 53.90 | 1727 |
| statement-redact | False | True | 84.60 | 3766 |
| stock-transfer | True | True | 4.40 | 139 |
| payment-recovery | True | True | 6.30 | 296 |
| ticket-routing | True | True | 2.80 | 98 |
| evidence-revisions | True | True | 2.70 | 102 |
| multilingual-evidence | True | True | 3.20 | 139 |
| long-context-retrieval | True | True | 6.40 | 41 |
| security-boundary | True | True | 5.60 | 261 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,380 | 1.52266 | 4.58 | 0 | 22.79 |
| Long 32K doc | 28,868 | 0.69788 | 2.01 | 0 | 13.38 |
| Overall | 51,248 | 1.05806 | 2.88 | 0 | 36.17 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 159.28 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 13,281 | 6/6 | 14.40 |
| 32768 | 26,436 | 6/6 | 24.37 |
| 65536 | 52,880 | 6/6 | 43.16 |
| 131072 | 100,064 | 6/6 | 77.35 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 74.08 | 28.38 | 2128 | 5/5 |
| prose | 42.18 | 23.21 | 1014 | 5/5 |
| structured | 106.23 | 6.79 | 691 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 60.54 | 66.02 | 0.36 |
| 2 | 81.85 | 47.37 | 0.71 |
| 4 | 108.40 | 33.74 | 1.38 |
| 8 | 107.58 | 31.30 | 4.98 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 47.61 | 5.93, 26.35, 32.63, 14.69 | 0.93 | True |
| 1 | 47.13 | 5.92, 26.43, 32.77, 14.67 | 0.93 | True |
| 2 | 46.81 | 5.91, 26.28, 32.49, 14.62 | 0.95 | True |
| 3 | 47.46 | 5.93, 26.33, 32.70, 14.69 | 0.95 | True |

Median measured wall time **47.13 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.76 | 2,963.45 | 2.76 | 2,964.22 | zero cached tokens reported |
| 32768 | 10.76 | 3,046.69 | 10.77 | 3,043.53 | zero cached tokens reported |
| 65536 | 21.59 | 3,034.85 | 21.59 | 3,035.30 | zero cached tokens reported |
| 131072 | 43.84 | 2,989.66 | 43.84 | 2,989.91 | zero cached tokens reported |
| 262144 | 90.58 | 2,893.93 | 90.58 | 2,894.04 | zero cached tokens reported |
