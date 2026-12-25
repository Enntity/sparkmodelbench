# deepseek-v4.1-flash-1214 · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified LPDDR5X; 2200 MHz GPU clock cap) · knapcio/ds41-fast v0.19.0 (CUDA 13.5.79, native NVMe offload, 2200 MHz capped)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `19827fe1b246`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 64.40 | 1069 |
| node-idempotency | True | True | 119.50 | 2421 |
| go-worker-pool | True | True | 298.00 | 5594 |
| go-transfer-ledger | True | True | 245.40 | 4762 |
| statement-redact | False | False | 301.30 | 1293 |
| stock-transfer | True | True | 28.70 | 391 |
| payment-recovery | True | True | 43.10 | 699 |
| ticket-routing | True | True | 24.00 | 194 |
| evidence-revisions | True | True | 19.40 | 262 |
| multilingual-evidence | True | True | 23.00 | 309 |
| long-context-retrieval | True | True | 12.60 | 95 |
| security-boundary | True | True | 39.00 | 649 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29573 | 3.65 | 0 | 306.83 |
| Long 32K doc | 31,430 | 0.55490 | 1.74 | 0 | 32.35 |
| Overall | 54,957 | 0.87205 | 2.39 | 0 | 339.17 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 279.92 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 57.03 |
| 32768 | 19,115 | 6/6 | 64.19 |
| 65536 | 38,155 | 6/6 | 68.36 |
| 131072 | 72,325 | 6/6 | 90.34 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 27.07 | 232.40 | 6158 | 5/5 |
| prose | 21.40 | 88.40 | 1740 | 5/5 |
| structured | 49.14 | 13.36 | 450 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 16.68 | 23.29 | 4.40 |
| 2 | 25.32 | 17.27 | 4.73 |
| 4 | 33.08 | 10.71 | 5.09 |
| 8 | 49.04 | 7.09 | 5.89 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 83.37 | 7.48, 27.14, 26.13, 25.14 | 2.74 | True |
| 1 | 82.95 | 7.90, 28.74, 27.74, 26.74 | 2.66 | True |
| 2 | 82.41 | 7.98, 28.94, 27.94, 26.94 | 2.68 | True |
| 3 | 83.52 | 7.98, 28.88, 27.87, 26.88 | 2.68 | True |

Median measured wall time **82.95 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 4.29 | 1,908.70 | 0.01 | 1,597,815.49 | zero cached tokens reported |
| 32768 | 7.22 | 4,535.17 | 0.01 | 5,194,673.43 | zero cached tokens reported |
| 65536 | 12.98 | 5,046.86 | 0.01 | 8,423,650.39 | zero cached tokens reported |
| 131072 | 25.22 | 5,197.81 | 0.01 | 11,685,120.80 | zero cached tokens reported |
| 262144 | 51.21 | 5,118.87 | 0.02 | 13,790,520.28 | zero cached tokens reported |
