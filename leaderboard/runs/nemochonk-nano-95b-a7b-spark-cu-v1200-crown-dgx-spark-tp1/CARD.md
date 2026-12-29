# NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04.5 LTS, driver 580.178.04, Enntity/sparkgov 0.1.4 (balanced dynamic boost, 2205 MHz fail-safe floor) · andginja/spark.cu v12.0.0 (ec12ecead8182401eb5ea7a41566a8206ce788d8, preset v12-crown)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `3792e64c02d7`

Ranked Protocol 5 · varied decode · seed SHA-256 `af2260cfe1939cc321634facf5d30453fa9b5a18dc96531c1c09d7e09d33af72`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.60 | 1075 |
| node-idempotency | True | True | 15.90 | 1749 |
| go-worker-pool | True | True | 131.30 | 8955 |
| go-transfer-ledger | True | True | 106.30 | 7372 |
| statement-redact | True | True | 143.00 | 11583 |
| stock-transfer | True | True | 2.30 | 214 |
| payment-recovery | True | True | 5.90 | 523 |
| ticket-routing | True | True | 1.50 | 120 |
| evidence-revisions | True | True | 1.90 | 188 |
| multilingual-evidence | True | True | 2.00 | 177 |
| long-context-retrieval | True | True | 2.30 | 73 |
| security-boundary | True | True | 5.30 | 470 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.46051 | 4.31 | 0 | 11.55 |
| Long 32K doc | 29,673 | 0.65585 | 1.93 | 0 | 7.82 |
| Overall | 52,384 | 1.00471 | 2.73 | 0 | 19.37 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 57.90 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 5.17 |
| 32768 | 19,100 | 6/6 | 7.42 |
| 65536 | 38,140 | 6/6 | 12.75 |
| 131072 | 72,310 | 6/6 | 32.56 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 117.72 | 25.68 | 2906 | 5/5 |
| prose | 92.58 | 24.50 | 2240 | 5/5 |
| structured | 264.56 | 4.00 | 1000 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 101.72 | 108.12 | 0.16 |
| 2 | 149.85 | 80.02 | 0.17 |
| 4 | 243.07 | 64.98 | 0.19 |
| 8 | 353.84 | 46.95 | 0.25 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 14.44 | 6.04, 5.04, 4.07, 3.07 | 0.04 | True |
| 1 | 14.35 | 6.06, 5.06, 4.09, 3.09 | 0.04 | True |
| 2 | 14.41 | 6.05, 5.05, 4.08, 3.08 | 0.04 | True |
| 3 | 14.53 | 6.06, 5.06, 4.09, 3.09 | 0.04 | True |

Median measured wall time **14.41 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.80 | 10,250.06 | 0.01 | 1,447,349.82 | zero cached tokens reported |
| 32768 | 2.96 | 11,066.55 | 0.01 | 3,935,150.71 | zero cached tokens reported |
| 65536 | 6.02 | 10,884.90 | 0.01 | 4,886,734.77 | zero cached tokens reported |
| 131072 | 12.56 | 10,435.14 | 0.02 | 7,698,795.89 | zero cached tokens reported |
| 262144 | 28.81 | 9,099.04 | 0.03 | 8,298,584.95 | zero cached tokens reported |
