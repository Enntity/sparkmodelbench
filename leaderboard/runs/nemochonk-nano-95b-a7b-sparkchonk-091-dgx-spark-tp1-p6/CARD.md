# sparkchonk-nano · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified, Ubuntu 24.04.5, driver 580.196.07, dynamic sparkgov 0.1.3, uncapped) · SparkChonk 0.9.1 (spark) @ de55fbe751480ce26830d9afc77329631a5ec45e, Enntity/atlas a73f5c6140c8a839c9ac2a04b4801818c8b08da6

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `c31bcc793656`

Ranked Protocol 6 · varied decode · seed SHA-256 `f890eb09db484b4ffca3162414acd7f79e05e4869ab66704e0d9418148757e66`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.50 | 983 |
| node-idempotency | True | True | 21.60 | 2199 |
| go-worker-pool | True | True | 192.20 | 13583 |
| go-transfer-ledger | True | True | 163.40 | 11067 |
| statement-redact | True | True | 159.60 | 13028 |
| stock-transfer | True | True | 2.40 | 211 |
| payment-recovery | True | True | 6.50 | 601 |
| ticket-routing | True | True | 3.10 | 251 |
| evidence-revisions | True | True | 3.00 | 271 |
| multilingual-evidence | True | True | 2.50 | 223 |
| long-context-retrieval | True | True | 2.30 | 100 |
| security-boundary | True | True | 4.00 | 359 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.46040 | 4.31 | 0 | 11.91 |
| Long 32K doc | 29,673 | 0.65692 | 1.93 | 0 | 3.79 |
| Overall | 52,384 | 1.00526 | 2.73 | 0 | 15.70 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 91.10 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 8.14 |
| 32768 | 19,100 | 6/6 | 13.46 |
| 65536 | 38,140 | 6/6 | 24.60 |
| 131072 | 72,310 | 6/6 | 44.90 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 103.42 | 43.75 | 4704 | 5/5 |
| prose | 94.74 | 27.15 | 2684 | 5/5 |
| structured | 233.67 | 4.62 | 1005 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 84.71 | 89.99 | 0.19 |
| 2 | 138.29 | 75.78 | 0.23 |
| 4 | 210.60 | 56.13 | 0.26 |
| 8 | 327.69 | 42.84 | 0.27 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 14.39 | 1.48, 2.05, 2.65, 3.16 | 1.50 | True |
| 1 | 14.44 | 1.46, 2.04, 2.63, 3.15 | 1.51 | True |
| 2 | 14.32 | 1.46, 2.02, 2.60, 3.13 | 1.52 | True |
| 3 | 14.45 | 1.46, 2.02, 2.58, 3.10 | 1.51 | True |

Median measured wall time **14.44 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.76 | 10,817.43 | 0.02 | 414,113.84 | zero cached tokens reported |
| 32768 | 2.85 | 11,478.53 | 0.02 | 1,532,934.13 | zero cached tokens reported |
| 65536 | 5.91 | 11,096.59 | 0.02 | 3,074,353.80 | zero cached tokens reported |
| 131072 | 12.58 | 10,415.87 | 0.03 | 5,254,650.42 | zero cached tokens reported |
| 262144 | 28.18 | 9,301.43 | 0.03 | 9,148,281.28 | zero cached tokens reported |
