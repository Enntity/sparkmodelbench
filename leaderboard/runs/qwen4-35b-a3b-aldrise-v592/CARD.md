# Qwen/Qwen4-35B-A3B · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified LPDDR5x) · ALDRISE Engine V5.9.2 (Q4-DSpark-16 96K + Dual-SAM v2.1, Disagg NVFP4 Prefill, 0-TV)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `103cc00b723e`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.80 | 1059 |
| node-idempotency | True | True | 15.70 | 1915 |
| go-worker-pool | True | True | 55.70 | 2495 |
| go-transfer-ledger | True | True | 82.10 | 4095 |
| statement-redact | False | False | 96.20 | 8375 |
| stock-transfer | True | True | 3.50 | 305 |
| payment-recovery | True | True | 8.40 | 757 |
| ticket-routing | True | True | 2.60 | 275 |
| evidence-revisions | True | True | 3.20 | 304 |
| multilingual-evidence | True | True | 2.80 | 291 |
| long-context-retrieval | True | True | 3.20 | 51 |
| security-boundary | False | True | 10.40 | 1147 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.32692 | 3.77 | 0 | 10.96 |
| Long 32K doc | 31,466 | 0.61541 | 1.85 | 0 | 6.96 |
| Overall | 55,671 | 0.92476 | 2.52 | 0 | 17.92 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 182.30 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 13.63 |
| 32768 | 38,153 | 6/6 | 25.30 |
| 65536 | 76,233 | 6/6 | 49.46 |
| 131072 | 144,573 | 6/6 | 93.91 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 231.92 | 14.04 | 3147 | 5/5 |
| prose | 123.54 | 12.79 | 1543 | 5/5 |
| structured | 408.22 | 2.47 | 997 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 165.97 | 177.80 | 0.13 |
| 2 | 211.00 | 119.88 | 0.18 |
| 4 | 316.67 | 89.35 | 0.33 |
| 8 | 463.89 | 72.80 | 0.78 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 16.16 | 1.94, 3.39, 4.95, 6.57 | 0.56 | True |
| 1 | 16.94 | 2.05, 3.49, 5.06, 6.68 | 0.55 | True |
| 2 | 16.48 | 1.99, 3.44, 5.00, 6.61 | 0.55 | True |
| 3 | 15.87 | 1.96, 3.41, 4.96, 6.58 | 0.53 | True |

Median measured wall time **16.48 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.85 | 9,685.79 | 0.03 | 325,790.42 | zero cached tokens reported |
| 32768 | 3.28 | 9,992.21 | 0.03 | 1,197,310.73 | zero cached tokens reported |
| 65536 | 6.60 | 9,923.83 | 0.03 | 2,622,489.00 | zero cached tokens reported |
| 131072 | 13.43 | 9,761.88 | 0.05 | 2,628,853.37 | zero cached tokens reported |
| 262144 | 28.00 | 9,363.83 | 0.09 | 3,094,130.28 | zero cached tokens reported |
