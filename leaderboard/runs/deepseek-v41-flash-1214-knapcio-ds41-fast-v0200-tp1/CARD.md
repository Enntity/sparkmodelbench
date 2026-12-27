# deepseek-v4.1-flash-1214 · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified LPDDR5X; 2200 MHz GPU clock cap) · knapcio/ds41-fast v0.20.0 (CUDA 13.5.79, 2200 MHz capped)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ced1dfe93974`

Ranked Protocol 5 · varied decode · seed SHA-256 `3a9479131d6a41940746542ec391305fb7c1b8b33d8dc94905498b2ffbf79143`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 66.30 | 1069 |
| node-idempotency | True | True | 114.60 | 2421 |
| go-worker-pool | True | True | 288.80 | 5594 |
| go-transfer-ledger | True | True | 245.50 | 4833 |
| statement-redact | False | False | 301.30 | 1293 |
| stock-transfer | True | True | 26.90 | 391 |
| payment-recovery | True | True | 41.30 | 699 |
| ticket-routing | True | True | 23.10 | 194 |
| evidence-revisions | True | True | 19.00 | 262 |
| multilingual-evidence | True | True | 22.30 | 309 |
| long-context-retrieval | True | True | 12.30 | 95 |
| security-boundary | True | True | 36.60 | 649 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29573 | 3.65 | 0 | 305.30 |
| Long 32K doc | 31,430 | 0.55490 | 1.74 | 0 | 30.98 |
| Overall | 54,957 | 0.87205 | 2.39 | 0 | 336.29 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 261.24 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 49.58 |
| 32768 | 19,115 | 6/6 | 60.39 |
| 65536 | 38,155 | 6/6 | 65.49 |
| 131072 | 72,325 | 6/6 | 85.78 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 28.46 | 174.85 | 4571 | 5/5 |
| prose | 22.88 | 91.98 | 2036 | 5/5 |
| structured | 47.55 | 20.67 | 752 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 17.39 | 24.68 | 4.39 |
| 2 | 25.33 | 17.83 | 4.77 |
| 4 | 35.87 | 11.23 | 5.15 |
| 8 | 50.36 | 7.35 | 5.99 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 78.65 | 7.30, 27.01, 26.01, 25.01 | 2.72 | True |
| 1 | 77.98 | 7.98, 28.93, 27.93, 26.93 | 2.70 | True |
| 2 | 75.85 | 7.90, 28.82, 27.82, 26.82 | 2.71 | True |
| 3 | 77.29 | 7.89, 28.83, 27.83, 26.83 | 2.67 | True |

Median measured wall time **77.29 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 4.30 | 1,906.67 | 0.01 | 1,571,757.48 | zero cached tokens reported |
| 32768 | 7.23 | 4,532.74 | 0.01 | 4,961,841.31 | zero cached tokens reported |
| 65536 | 12.89 | 5,085.89 | 0.01 | 8,805,051.73 | zero cached tokens reported |
| 131072 | 25.04 | 5,234.17 | 0.01 | 12,535,577.66 | zero cached tokens reported |
| 262144 | 50.71 | 5,169.42 | 0.02 | 15,462,073.85 | zero cached tokens reported |
