# deepseek-v4.1-flash-1214 · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified LPDDR5X each, 256 GB total; 2200 MHz GPU clock cap) · knapcio/ds41-fast v0.20.0 (CUDA 13.5.79, 2200 MHz capped)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ced1dfe93974`

Ranked Protocol 5 · varied decode · seed SHA-256 `cf2f927b2c28df08e05f767446ad34f5ce29bfb862e7ec50a8e2f3e34152542f`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 19.90 | 1043 |
| node-idempotency | True | True | 36.80 | 2686 |
| go-worker-pool | True | True | 78.30 | 3731 |
| go-transfer-ledger | True | True | 74.10 | 3796 |
| statement-redact | False | False | 259.80 | 17323 |
| stock-transfer | True | True | 7.20 | 390 |
| payment-recovery | True | True | 13.70 | 850 |
| ticket-routing | True | True | 5.10 | 194 |
| evidence-revisions | True | True | 4.40 | 262 |
| multilingual-evidence | True | True | 5.20 | 308 |
| long-context-retrieval | True | True | 3.60 | 91 |
| security-boundary | True | True | 12.10 | 613 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29630 | 3.66 | 0 | 56.57 |
| Long 32K doc | 31,430 | 0.55583 | 1.74 | 0 | 10.82 |
| Overall | 54,957 | 0.87283 | 2.39 | 0 | 67.40 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 93.27 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 15.30 |
| 32768 | 19,115 | 6/6 | 18.32 |
| 65536 | 38,155 | 6/6 | 25.94 |
| 131072 | 72,325 | 6/6 | 33.71 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 78.91 | 69.83 | 4964 | 5/5 |
| prose | 53.81 | 45.36 | 2404 | 5/5 |
| structured | 109.30 | 7.67 | 773 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 50.84 | 60.63 | 0.83 |
| 2 | 79.30 | 44.91 | 0.66 |
| 4 | 112.49 | 31.91 | 0.85 |
| 8 | 154.67 | 21.44 | 0.98 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 28.25 | 2.46, 4.68, 11.79, 6.32 | 0.27 | True |
| 1 | 27.34 | 2.68, 4.85, 11.49, 6.28 | 0.24 | True |
| 2 | 28.12 | 2.71, 4.94, 11.61, 6.39 | 0.23 | True |
| 3 | 28.09 | 2.68, 4.91, 11.55, 6.35 | 0.27 | True |

Median measured wall time **28.09 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.52 | 5,380.89 | 0.01 | 1,745,950.55 | zero cached tokens reported |
| 32768 | 3.94 | 8,309.54 | 0.01 | 5,981,745.16 | zero cached tokens reported |
| 65536 | 7.45 | 8,794.90 | 0.01 | 9,743,681.24 | zero cached tokens reported |
| 131072 | 14.62 | 8,961.94 | 0.01 | 14,340,481.40 | zero cached tokens reported |
| 262144 | 29.54 | 8,873.24 | 0.02 | 15,757,634.05 | zero cached tokens reported |
