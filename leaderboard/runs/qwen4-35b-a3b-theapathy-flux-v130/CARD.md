# Qwen4-35B-A3B-NVFP4-Hybrid · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · Flux Engine v1.3.0 (TheApathy/flux-engine @ 3c6f959db405c44fffa21c109ae7ca4c77207f81)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `8b1bddad053f`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 13.00 | 1005 |
| node-idempotency | True | True | 32.40 | 2902 |
| go-worker-pool | False | True | 32.00 | 1477 |
| go-transfer-ledger | False | True | 32.30 | 1230 |
| statement-redact | False | False | 25.70 | 546 |
| stock-transfer | True | True | 4.60 | 368 |
| payment-recovery | True | True | 7.30 | 661 |
| ticket-routing | True | True | 3.10 | 228 |
| evidence-revisions | True | True | 2.90 | 257 |
| multilingual-evidence | True | True | 3.70 | 329 |
| long-context-retrieval | True | True | 3.40 | 97 |
| security-boundary | False | True | 12.80 | 1070 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.32002 | 3.74 | 0 | 20.15 |
| Long 32K doc | 31,466 | 0.61914 | 1.86 | 0 | 19.87 |
| Overall | 55,671 | 0.92387 | 2.52 | 0 | 40.02 |

## Enntity · long-context 2-hop needles

Overall: **6/24** (25.00%) in 296.59 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 9.63 |
| 32768 | 38,153 | 0/6 | 85.50 |
| 65536 | 76,233 | 0/6 | 111.72 |
| 131072 | 144,573 | 0/6 | 89.74 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 113.85 | 28.67 | 3250 | 5/5 |
| prose | 83.80 | 13.20 | 1071 | 5/5 |
| structured | 110.65 | 7.29 | 797 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 118.78 | 124.23 | 0.10 |
| 2 | 141.37 | 73.64 | 0.16 |
| 4 | 206.58 | 57.04 | 0.24 |
| 8 | 321.99 | 43.71 | 0.38 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 26.20 | 2.24, 5.87, 10.40, 15.68 | 0.34 | True |
| 1 | 25.90 | 2.22, 5.85, 10.27, 15.99 | 0.33 | True |
| 2 | 25.76 | 2.21, 5.83, 10.24, 15.28 | 0.33 | True |
| 3 | 28.32 | 2.22, 5.85, 12.02, 18.61 | 0.34 | True |

Median measured wall time **25.90 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.93 | 8,776.92 | 0.93 | 8,772.57 | zero cached tokens reported |
| 32768 | 3.99 | 8,211.39 | 1.07 | 30,662.70 | zero cached tokens reported |
| 65536 | 8.16 | 8,031.89 | 1.10 | 59,492.78 | zero cached tokens reported |
| 131072 | 16.82 | 7,794.95 | 1.18 | 111,478.15 | zero cached tokens reported |
| 262144 | 35.60 | 7,364.23 | 2.02 | 130,020.78 | zero cached tokens reported |
