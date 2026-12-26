# NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04.5 LTS, driver 580.178.04, Enntity/sparkgov 0.1.4 (balanced dynamic boost, 2205 MHz fail-safe floor) · andginja/spark.cu v10.5 (f18f69352037b3fbf349414b82adbe7dca0cea38, preset v10-crown)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `173e68fbd79a`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 8.70 | 825 |
| node-idempotency | True | True | 16.30 | 1572 |
| go-worker-pool | True | True | 139.30 | 8925 |
| go-transfer-ledger | True | True | 104.60 | 7230 |
| statement-redact | True | True | 64.70 | 5260 |
| stock-transfer | True | True | 2.50 | 222 |
| payment-recovery | True | True | 5.70 | 487 |
| ticket-routing | True | True | 1.70 | 131 |
| evidence-revisions | True | True | 2.20 | 198 |
| multilingual-evidence | True | True | 2.30 | 199 |
| long-context-retrieval | True | True | 2.50 | 81 |
| security-boundary | True | True | 3.80 | 380 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.46255 | 4.32 | 0 | 11.57 |
| Long 32K doc | 29,673 | 0.65654 | 1.93 | 0 | 8.45 |
| Overall | 52,384 | 1.00599 | 2.73 | 0 | 20.02 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 90.95 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 6.24 |
| 32768 | 19,100 | 6/6 | 9.17 |
| 65536 | 38,140 | 6/6 | 23.28 |
| 131072 | 72,310 | 6/6 | 52.26 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 124.25 | 26.83 | 3301 | 5/5 |
| prose | 115.17 | 17.94 | 2164 | 5/5 |
| structured | 433.28 | 2.44 | 942 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 129.38 | 143.34 | 0.20 |
| 2 | 141.89 | 74.32 | 0.16 |
| 4 | 237.18 | 64.09 | 0.19 |
| 8 | 342.31 | 45.10 | 0.26 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 15.25 | 3.37, 4.06, 4.75, 3.79 | 1.69 | True |
| 1 | 15.40 | 3.36, 4.05, 4.72, 3.76 | 1.69 | True |
| 2 | 15.40 | 3.35, 4.04, 4.73, 3.77 | 1.69 | True |
| 3 | 15.64 | 3.37, 4.05, 4.74, 3.78 | 1.69 | True |

Median measured wall time **15.40 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.90 | 9,081.15 | 0.01 | 1,474,176.71 | zero cached tokens reported |
| 32768 | 3.68 | 8,906.19 | 0.01 | 4,393,671.23 | zero cached tokens reported |
| 65536 | 7.76 | 8,447.36 | 0.01 | 5,771,046.14 | zero cached tokens reported |
| 131072 | 16.95 | 7,730.81 | 0.01 | 9,310,413.41 | zero cached tokens reported |
| 262144 | 37.91 | 6,914.75 | 0.03 | 9,940,239.65 | zero cached tokens reported |
