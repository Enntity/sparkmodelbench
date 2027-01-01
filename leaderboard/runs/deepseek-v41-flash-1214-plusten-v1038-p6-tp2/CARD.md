# deepseek-ai/DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), unlocked clocks, sparkgov v0.1.4 balanced --no-cpu + spark-low-latency + spark-pm-qos (15 us), vm.swappiness=1, vm.vfs_cache_pressure=200 · PlusTen-AI Deepseek-V4.1-1214-TP2 (unmodified Plus 1.0.38, commit fb7166970b1d09228621e84baee5ff8300639b57)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `974ee636f9ad`

Ranked Protocol 6 · varied decode · seed SHA-256 `c633b8cb7b467610266cf95dde22142d3641ce0f5e3374e9de0a2abb9a6b4059`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.30 | 987 |
| node-idempotency | True | True | 20.90 | 2039 |
| go-worker-pool | True | True | 72.20 | 4714 |
| go-transfer-ledger | True | True | 73.80 | 4744 |
| statement-redact | True | True | 173.70 | 14170 |
| stock-transfer | True | True | 5.60 | 456 |
| payment-recovery | True | True | 8.90 | 742 |
| ticket-routing | True | True | 2.80 | 194 |
| evidence-revisions | True | True | 3.20 | 269 |
| multilingual-evidence | True | True | 3.80 | 315 |
| long-context-retrieval | True | True | 8.20 | 127 |
| security-boundary | True | True | 11.10 | 710 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30651 | 3.69 | 0 | 38.53 |
| Long 32K doc | 31,430 | 0.56036 | 1.75 | 0 | 27.86 |
| Overall | 54,957 | 0.87978 | 2.41 | 0 | 66.40 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 231.88 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 23.06 |
| 32768 | 19,115 | 6/6 | 33.04 |
| 65536 | 38,155 | 6/6 | 57.22 |
| 131072 | 72,325 | 6/6 | 118.56 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 91.92 | 56.61 | 5329 | 5/5 |
| prose | 60.62 | 33.88 | 2037 | 5/5 |
| structured | 118.72 | 6.63 | 760 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 69.50 | 74.89 | 0.28 |
| 2 | 100.87 | 55.12 | 0.40 |
| 4 | 146.78 | 41.70 | 0.57 |
| 8 | 196.40 | 27.70 | 0.92 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 34.22 | 5.93, 14.47, 18.34, 7.69 | 1.52 | True |
| 1 | 29.63 | 4.05, 11.76, 15.20, 5.39 | 1.47 | True |
| 2 | 29.87 | 4.06, 11.79, 15.23, 5.39 | 1.48 | True |
| 3 | 29.55 | 4.05, 11.76, 15.18, 5.38 | 1.46 | True |

Median measured wall time **29.63 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.16 | 3,799.39 | 0.01 | 942,801.24 | zero cached tokens reported |
| 32768 | 7.58 | 4,323.51 | 0.02 | 2,059,455.72 | zero cached tokens reported |
| 65536 | 14.29 | 4,587.25 | 0.03 | 2,553,317.49 | zero cached tokens reported |
| 131072 | 27.47 | 4,770.74 | 0.04 | 3,539,807.71 | zero cached tokens reported |
| 262144 | 53.94 | 4,860.33 | 0.06 | 4,668,720.72 | zero cached tokens reported |
