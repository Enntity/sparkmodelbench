# sparkchonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.178.04, house protocol with a 2,200 MHz GPU ceiling (300 to 2200 MHz) · Enntity SparkChonk 0.2.0-rc.1 (Spark), Atlas ac010411897916d62594626b4c176527347cdd52

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-house-2200-20261218` · suite `a569d6d688ce`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 29.00 | 1781 |
| node-idempotency | True | True | 55.10 | 3553 |
| go-worker-pool | True | True | 204.30 | 10953 |
| go-transfer-ledger | True | True | 114.60 | 5843 |
| statement-redact | False | True | 117.00 | 6903 |
| stock-transfer | True | True | 4.30 | 225 |
| payment-recovery | True | True | 8.90 | 485 |
| ticket-routing | True | True | 4.40 | 247 |
| evidence-revisions | True | True | 4.30 | 253 |
| multilingual-evidence | True | True | 4.10 | 238 |
| long-context-retrieval | True | True | 4.30 | 82 |
| security-boundary | True | True | 5.90 | 378 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.50727 | 4.51 | 0 | 15.46 |
| Long 32K doc | 29,673 | 0.68513 | 1.98 | 0 | 7.43 |
| Overall | 52,384 | 1.04157 | 2.83 | 0 | 22.89 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 207.42 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 16.26 |
| 32768 | 19,100 | 6/6 | 28.99 |
| 65536 | 38,140 | 6/6 | 54.39 |
| 131072 | 72,310 | 6/6 | 107.78 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 67.56 | 66.68 | 4535 | 5/5 |
| prose | 62.90 | 23.15 | 1421 | 5/5 |
| structured | 78.90 | 12.29 | 937 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 61.51 | 65.32 | 0.26 |
| 2 | 90.55 | 49.69 | 0.50 |
| 4 | 122.97 | 35.12 | 1.05 |
| 8 | 120.70 | 33.38 | 4.73 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 44.18 | 3.29, 29.96, 29.43, 28.89 | 1.44 | True |
| 1 | 44.36 | 3.25, 29.91, 29.37, 28.83 | 1.43 | True |
| 2 | 44.07 | 3.25, 29.93, 29.40, 28.86 | 1.43 | True |
| 3 | 44.26 | 3.25, 29.89, 29.36, 28.82 | 1.43 | True |

Median measured wall time **44.26 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.75 | 4,666.84 | 0.03 | 332,967.52 | zero cached tokens reported |
| 32768 | 6.88 | 4,765.10 | 0.03 | 1,161,080.01 | zero cached tokens reported |
| 65536 | 14.86 | 4,408.97 | 0.04 | 1,636,926.77 | zero cached tokens reported |
| 131072 | 37.95 | 3,454.03 | 0.05 | 2,570,845.76 | zero cached tokens reported |
| 262144 | 123.27 | 2,126.61 | 0.07 | 3,561,206.88 | zero cached tokens reported |
