# GLM-5.3-Flash · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB LPDDR5x unified memory each, 256 GB total, stock active air cooling, 3.0 GHz Cortex-X925 cap) · TensorFold 81de26f6 + MiaAI-Lab 1104 + BeastLlama M1e Overdrive (17 patches, CoalMax, L2PF, KV_SHARD=1, 16 GiB prompt cache)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `6696aedff9e3`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.80 | 553 |
| node-idempotency | True | True | 19.50 | 1064 |
| go-worker-pool | True | True | 145.90 | 2637 |
| go-transfer-ledger | False | True | 70.70 | 1866 |
| statement-redact | True | True | 89.20 | 4469 |
| stock-transfer | True | True | 4.70 | 137 |
| payment-recovery | True | True | 5.80 | 274 |
| ticket-routing | True | True | 2.90 | 96 |
| evidence-revisions | True | True | 2.70 | 96 |
| multilingual-evidence | True | True | 3.20 | 139 |
| long-context-retrieval | True | True | 12.20 | 41 |
| security-boundary | True | True | 5.70 | 278 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,380 | 1.55500 | 4.74 | 0 | 26.72 |
| Long 32K doc | 28,868 | 0.71039 | 2.03 | 0 | 22.22 |
| Overall | 51,248 | 1.07923 | 2.94 | 0 | 48.95 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 312.53 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 13,281 | 6/6 | 25.53 |
| 32768 | 26,436 | 6/6 | 46.82 |
| 65536 | 52,880 | 6/6 | 85.46 |
| 131072 | 100,064 | 6/6 | 154.72 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 89.03 | 27.33 | 2366 | 5/5 |
| prose | 49.77 | 21.98 | 1079 | 5/5 |
| structured | 118.67 | 6.00 | 691 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 70.21 | 78.03 | 0.38 |
| 2 | 98.07 | 57.30 | 0.74 |
| 4 | 122.13 | 37.73 | 1.45 |
| 8 | 145.05 | 24.26 | 2.96 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 76.19 | 11.92, 53.72, 67.52, 31.17 | 1.82 | True |
| 1 | 74.98 | 11.88, 53.22, 66.58, 30.64 | 1.84 | True |
| 2 | 74.48 | 11.81, 51.69, 65.65, 29.82 | 1.82 | True |
| 3 | 74.55 | 11.60, 52.71, 66.16, 30.24 | 1.79 | True |

Median measured wall time **74.55 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 5.76 | 1,422.91 | 5.76 | 1,422.12 | zero cached tokens reported |
| 32768 | 22.28 | 1,470.51 | 22.28 | 1,470.82 | zero cached tokens reported |
| 65536 | 44.35 | 1,477.57 | 44.43 | 1,475.09 | zero cached tokens reported |
| 131072 | 91.43 | 1,433.54 | 91.09 | 1,438.85 | zero cached tokens reported |
| 262144 | 186.04 | 1,409.07 | 186.20 | 1,407.83 | zero cached tokens reported |
