# deepseek-v4.1-flash-1214 · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified LPDDR5X each, 256 GB total; 2200 MHz GPU clock cap) · knapcio/ds41-fast v0.19.0 (CUDA 13.5.79, native NVMe offload, 2200 MHz capped)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `19827fe1b246`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 17.20 | 1043 |
| node-idempotency | True | True | 39.00 | 2686 |
| go-worker-pool | True | True | 86.60 | 3526 |
| go-transfer-ledger | True | True | 77.70 | 3759 |
| statement-redact | False | False | 277.80 | 17323 |
| stock-transfer | True | True | 8.10 | 390 |
| payment-recovery | True | True | 14.80 | 850 |
| ticket-routing | True | True | 5.40 | 194 |
| evidence-revisions | True | True | 4.80 | 262 |
| multilingual-evidence | True | True | 5.70 | 308 |
| long-context-retrieval | True | True | 3.70 | 91 |
| security-boundary | True | True | 13.10 | 613 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29630 | 3.66 | 0 | 59.04 |
| Long 32K doc | 31,430 | 0.55583 | 1.74 | 0 | 10.89 |
| Overall | 54,957 | 0.87283 | 2.39 | 0 | 69.93 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 98.81 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 17.03 |
| 32768 | 19,115 | 6/6 | 19.56 |
| 65536 | 38,155 | 6/6 | 27.41 |
| 131072 | 72,325 | 6/6 | 34.81 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 77.00 | 73.49 | 5305 | 5/5 |
| prose | 49.17 | 38.29 | 1814 | 5/5 |
| structured | 107.87 | 6.88 | 686 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 50.35 | 57.98 | 0.69 |
| 2 | 74.91 | 42.69 | 0.74 |
| 4 | 107.88 | 30.39 | 0.87 |
| 8 | 147.43 | 20.54 | 1.01 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 30.02 | 2.49, 4.83, 12.22, 6.62 | 0.28 | True |
| 1 | 28.96 | 2.72, 5.01, 11.87, 6.54 | 0.23 | True |
| 2 | 29.17 | 2.74, 5.02, 11.85, 6.57 | 0.23 | True |
| 3 | 28.64 | 2.76, 5.07, 11.91, 6.63 | 0.24 | True |

Median measured wall time **28.96 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.52 | 5,383.60 | 0.01 | 1,727,905.50 | zero cached tokens reported |
| 32768 | 3.93 | 8,335.03 | 0.01 | 4,848,054.45 | zero cached tokens reported |
| 65536 | 7.45 | 8,803.09 | 0.01 | 7,595,734.82 | zero cached tokens reported |
| 131072 | 14.58 | 8,989.32 | 0.01 | 11,612,651.72 | zero cached tokens reported |
| 262144 | 29.36 | 8,928.84 | 0.02 | 14,914,883.93 | zero cached tokens reported |
