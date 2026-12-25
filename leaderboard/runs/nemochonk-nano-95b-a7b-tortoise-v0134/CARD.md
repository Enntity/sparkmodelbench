# nemochonk-nano-95b-a7b-preview · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121, 128 GB unified LPDDR5X) · Tortoise (v0.1.34, native Rust + CUDA 13.0 sm_121)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `aba829bd1c77`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.10 | 1202 |
| node-idempotency | True | True | 25.90 | 2019 |
| go-worker-pool | True | True | 238.10 | 13709 |
| go-transfer-ledger | True | True | 133.90 | 8124 |
| statement-redact | False | True | 120.80 | 8192 |
| stock-transfer | True | True | 2.30 | 166 |
| payment-recovery | False | True | 5.70 | 443 |
| ticket-routing | True | True | 1.80 | 113 |
| evidence-revisions | True | True | 2.10 | 158 |
| multilingual-evidence | True | True | 2.70 | 196 |
| long-context-retrieval | True | True | 4.30 | 83 |
| security-boundary | True | True | 7.50 | 566 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45372 | 4.28 | 0 | 19.63 |
| Long 32K doc | 29,673 | 0.64693 | 1.91 | 0 | 13.64 |
| Overall | 52,384 | 0.99671 | 2.71 | 0 | 33.28 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 199.42 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 16.30 |
| 32768 | 19,100 | 6/6 | 28.27 |
| 65536 | 38,140 | 6/6 | 53.84 |
| 131072 | 72,310 | 6/6 | 101.01 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 82.89 | 59.02 | 4910 | 5/5 |
| prose | 94.72 | 23.09 | 2202 | 5/5 |
| structured | 112.28 | 8.50 | 941 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 76.78 | 80.81 | 0.17 |
| 2 | 117.82 | 68.82 | 0.34 |
| 4 | 183.74 | 51.23 | 0.49 |
| 8 | 261.17 | 36.31 | 0.57 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 25.58 | 3.29, 6.57, 9.99, 13.22 | 1.71 | True |
| 1 | 25.69 | 3.26, 6.52, 9.93, 13.14 | 1.69 | True |
| 2 | 25.67 | 3.26, 6.52, 9.92, 13.15 | 1.70 | True |
| 3 | 25.52 | 3.27, 6.53, 9.94, 13.16 | 1.69 | True |

Median measured wall time **25.67 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.65 | 4,965.75 | 0.00 | 3,185,069.98 | zero cached tokens reported |
| 32768 | 6.75 | 4,854.10 | 0.00 | 9,666,076.70 | zero cached tokens reported |
| 65536 | 14.02 | 4,676.07 | 0.01 | 12,554,789.27 | zero cached tokens reported |
| 131072 | 29.73 | 4,409.49 | 0.01 | 14,622,043.73 | zero cached tokens reported |
| 262144 | 66.49 | 3,942.56 | 0.01 | 20,750,732.21 | zero cached tokens reported |
