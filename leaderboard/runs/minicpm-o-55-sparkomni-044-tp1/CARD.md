# sparkomni · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified, Ubuntu 24.04.5, driver 580.196.07, sparkgov 0.1.3 balanced, dynamic clocks) · SparkOmni 0.4.4 @ eb0fdaf15d46205055e0f49e1d9c56016b050317, Glitter 20130f11b643034ba276782b011e0fb5aa7759ac

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `dd1ea53be220`

Ranked Protocol 6 · varied decode · seed SHA-256 `f06182211adc4abbcad750edac67276782638687990237298bad597599d880cf`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 6.50 | 1175 |
| node-idempotency | False | True | 19.40 | 5598 |
| go-worker-pool | True | True | 43.40 | 4146 |
| go-transfer-ledger | True | True | 77.20 | 9007 |
| statement-redact | False | True | 17.30 | 2579 |
| stock-transfer | True | True | 2.20 | 459 |
| payment-recovery | True | True | 4.20 | 829 |
| ticket-routing | True | True | 1.80 | 337 |
| evidence-revisions | True | True | 2.60 | 555 |
| multilingual-evidence | False | True | 3.20 | 718 |
| long-context-retrieval | True | True | 2.80 | 340 |
| security-boundary | False | True | 2.90 | 606 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.68678 | 5.40 | 0 | 9.14 |
| Long 32K doc | 31,466 | 0.82768 | 2.29 | 0 | 6.86 |
| Overall | 55,671 | 1.20121 | 3.32 | 0 | 16.00 |

## Enntity · long-context 2-hop needles

Overall: **18/24** (75.00%) in 143.45 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,101 | 6/6 | 12.91 |
| 32768 | 38,141 | 6/6 | 16.71 |
| 65536 | 76,221 | 4/6 | 29.25 |
| 131072 | 144,561 | 2/6 | 84.58 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 228.43 | 6.76 | 1588 | 5/5 |
| prose | 250.88 | 17.13 | 4187 | 5/5 |
| structured | 339.07 | 5.46 | 1749 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 188.58 | 199.11 | 0.08 |
| 2 | 170.45 | 89.87 | 0.13 |
| 4 | 238.87 | 62.83 | 0.23 |
| 8 | 316.16 | 43.05 | 0.43 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 13.60 | 1.35, 2.10, 4.12, 1.60 | 0.50 | True |
| 1 | 13.50 | 1.24, 1.75, 2.26, 2.80 | 0.34 | True |
| 2 | 13.29 | 1.23, 1.74, 2.25, 2.78 | 0.33 | True |
| 3 | 13.40 | 1.23, 1.74, 2.23, 2.76 | 0.33 | True |

Median measured wall time **13.40 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.48 | 16,963.54 | 0.01 | 684,892.57 | zero cached tokens reported |
| 32768 | 2.12 | 15,437.92 | 0.01 | 2,195,069.67 | zero cached tokens reported |
| 65536 | 4.61 | 14,221.38 | 0.02 | 3,376,925.85 | zero cached tokens reported |
| 131072 | 10.75 | 12,196.74 | 0.03 | 4,350,360.12 | zero cached tokens reported |

Outside the declared context limit including output reserve: 262144.
