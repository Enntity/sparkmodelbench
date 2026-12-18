# sparkchonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.173.02, GPU clocks reset to stock dynamic boost for the run · Enntity SparkChonk 0.2.0-rc.1 (Spark), Atlas ac010411897916d62594626b4c176527347cdd52

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-gb10-20261218` · suite `a569d6d688ce`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 28.20 | 1781 |
| node-idempotency | True | True | 53.60 | 3553 |
| go-worker-pool | False | True | 173.00 | 9815 |
| go-transfer-ledger | True | True | 156.20 | 8121 |
| statement-redact | False | True | 114.20 | 6903 |
| stock-transfer | True | True | 4.20 | 225 |
| payment-recovery | True | True | 8.60 | 485 |
| ticket-routing | True | True | 4.20 | 247 |
| evidence-revisions | True | True | 4.20 | 253 |
| multilingual-evidence | True | True | 3.90 | 238 |
| long-context-retrieval | True | True | 4.20 | 82 |
| security-boundary | True | True | 5.70 | 378 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.50727 | 4.51 | 0 | 14.97 |
| Long 32K doc | 29,673 | 0.68513 | 1.98 | 0 | 7.22 |
| Overall | 52,384 | 1.04157 | 2.83 | 0 | 22.19 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 201.32 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 16.00 |
| 32768 | 19,100 | 6/6 | 28.31 |
| 65536 | 38,140 | 6/6 | 52.64 |
| 131072 | 72,310 | 6/6 | 104.37 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 70.41 | 56.45 | 3934 | 5/5 |
| prose | 64.32 | 20.41 | 1294 | 5/5 |
| structured | 81.26 | 11.95 | 938 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 64.11 | 68.10 | 0.25 |
| 2 | 94.83 | 51.94 | 0.41 |
| 4 | 123.11 | 35.99 | 1.25 |
| 8 | 127.69 | 35.87 | 4.55 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 42.61 | 3.18, 28.83, 28.30, 27.77 | 1.46 | True |
| 1 | 42.57 | 3.16, 28.80, 28.27, 27.74 | 1.45 | True |
| 2 | 42.59 | 3.14, 28.76, 28.23, 27.70 | 1.46 | True |
| 3 | 42.68 | 3.14, 28.76, 28.23, 27.70 | 1.45 | True |

Median measured wall time **42.59 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.70 | 4,812.91 | 0.03 | 324,345.73 | zero cached tokens reported |
| 32768 | 6.65 | 4,926.30 | 0.03 | 1,136,042.16 | zero cached tokens reported |
| 65536 | 14.36 | 4,565.00 | 0.04 | 1,727,632.20 | zero cached tokens reported |
| 131072 | 37.12 | 3,531.47 | 0.05 | 2,570,845.76 | zero cached tokens reported |
| 262144 | 125.01 | 2,097.03 | 0.08 | 3,398,200.72 | zero cached tokens reported |
