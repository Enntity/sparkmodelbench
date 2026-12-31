# sparkomni · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified, Ubuntu 24.04.5, driver 580.196.07, sparkgov 0.1.3 balanced, dynamic clocks) · SparkOmni 0.4.1 @ 7769c0067a451536dba3de2a77406d648249a4e5, Glitter 20130f11b643034ba276782b011e0fb5aa7759ac

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `3cd14c5b8b89`

Ranked Protocol 6 · varied decode · seed SHA-256 `a94d9d75cbb6be5cc2e385f6ae11f13cdfe925a7d0491ff7efbe0484496fe5d2`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.60 | 2062 |
| node-idempotency | False | True | 9.50 | 2490 |
| go-worker-pool | False | False | 335.80 | 23337 |
| go-transfer-ledger | True | True | 74.80 | 7505 |
| statement-redact | False | True | 46.70 | 7084 |
| stock-transfer | True | True | 2.10 | 478 |
| payment-recovery | True | True | 4.50 | 853 |
| ticket-routing | True | True | 1.80 | 338 |
| evidence-revisions | True | True | 3.50 | 785 |
| multilingual-evidence | False | True | 3.20 | 707 |
| long-context-retrieval | True | True | 2.80 | 413 |
| security-boundary | True | True | 3.00 | 613 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.71008 | 5.53 | 0 | 8.28 |
| Long 32K doc | 31,466 | 0.85046 | 2.34 | 0 | 6.66 |
| Overall | 55,671 | 1.22421 | 3.40 | 0 | 14.93 |

## Enntity · long-context 2-hop needles

Overall: **18/24** (75.00%) in 157.29 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,101 | 6/6 | 10.02 |
| 32768 | 38,141 | 6/6 | 13.28 |
| 65536 | 76,221 | 5/6 | 23.02 |
| 131072 | 144,561 | 1/6 | 110.97 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 239.35 | 8.47 | 1984 | 5/5 |
| prose | 216.07 | 9.86 | 2072 | 5/5 |
| structured | 356.38 | 4.94 | 1737 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 184.23 | 199.03 | 0.07 |
| 2 | 172.10 | 90.00 | 0.12 |
| 4 | 241.57 | 63.79 | 0.21 |
| 8 | 322.18 | 43.63 | 0.41 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 12.58 | 1.10, 1.46, 1.80, 2.14 | 0.29 | True |
| 1 | 12.45 | 1.05, 1.38, 1.70, 2.05 | 0.30 | True |
| 2 | 12.62 | 1.05, 1.39, 1.70, 2.04 | 0.29 | True |
| 3 | 12.23 | 1.05, 1.38, 1.71, 2.05 | 0.29 | True |

Median measured wall time **12.45 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.45 | 18,054.19 | 0.01 | 677,865.12 | zero cached tokens reported |
| 32768 | 1.96 | 16,687.64 | 0.02 | 2,091,529.97 | zero cached tokens reported |
| 65536 | 5.14 | 12,740.21 | 0.02 | 3,565,614.80 | zero cached tokens reported |
| 131072 | 15.34 | 8,542.96 | 0.03 | 4,362,813.30 | zero cached tokens reported |

Outside the declared context limit including output reserve: 262144.
