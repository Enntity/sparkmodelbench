# Qwen4-35B-A3B-NVFP4-Hybrid · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121a, 48 SMs, 119.7 GiB LPDDR5X UMA) · Flux Engine v1.3.3 (Native Rust/CUDA sm_121a)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `57a030ccaecc`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 7.10 | 936 |
| node-idempotency | True | True | 13.00 | 2029 |
| go-worker-pool | True | True | 47.90 | 3569 |
| go-transfer-ledger | True | True | 48.60 | 3568 |
| statement-redact | False | True | 45.70 | 5184 |
| stock-transfer | True | True | 2.70 | 323 |
| payment-recovery | True | True | 5.30 | 728 |
| ticket-routing | True | True | 2.50 | 286 |
| evidence-revisions | True | True | 2.50 | 331 |
| multilingual-evidence | True | True | 2.40 | 333 |
| long-context-retrieval | True | True | 5.10 | 242 |
| security-boundary | True | True | 7.20 | 838 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.32006 | 3.74 | 0 | 19.85 |
| Long 32K doc | 31,466 | 0.62054 | 1.86 | 0 | 18.54 |
| Overall | 55,671 | 0.92468 | 2.52 | 0 | 38.39 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 158.60 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 11.89 |
| 32768 | 38,153 | 6/6 | 21.75 |
| 65536 | 76,233 | 6/6 | 42.47 |
| 131072 | 144,573 | 6/6 | 82.49 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 194.55 | 17.02 | 3328 | 5/5 |
| prose | 111.21 | 9.31 | 1035 | 5/5 |
| structured | 440.83 | 2.35 | 772 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 168.79 | 180.50 | 0.10 |
| 2 | 226.02 | 127.53 | 0.14 |
| 4 | 316.03 | 86.59 | 0.22 |
| 8 | 472.37 | 68.77 | 0.35 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 15.16 | 1.62, 2.34, 5.31, 2.51 | 0.80 | True |
| 1 | 15.77 | 1.59, 2.31, 5.26, 2.46 | 0.80 | True |
| 2 | 15.40 | 1.59, 2.26, 5.13, 2.42 | 1.46 | True |
| 3 | 14.96 | 1.59, 2.26, 5.12, 2.41 | 1.46 | True |

Median measured wall time **15.40 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.70 | 11,690.61 | 0.02 | 348,254.90 | zero cached tokens reported |
| 32768 | 2.76 | 11,863.90 | 0.02 | 1,428,608.80 | zero cached tokens reported |
| 65536 | 5.64 | 11,619.47 | 0.03 | 2,478,949.96 | zero cached tokens reported |
| 131072 | 11.55 | 11,345.11 | 0.03 | 4,666,809.09 | zero cached tokens reported |
| 262144 | 25.36 | 10,337.52 | 0.04 | 7,215,038.67 | zero cached tokens reported |
