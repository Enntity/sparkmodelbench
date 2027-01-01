# sparkomni · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified, Ubuntu 24.04.5, driver 580.196.07, sparkgov 0.1.3 balanced, dynamic clocks) · SparkOmni 0.4.3 @ cacf30202e0491443114d9ebb54fb2229f566940, Glitter 20130f11b643034ba276782b011e0fb5aa7759ac

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `4af4797b0627`

Ranked Protocol 6 · varied decode · seed SHA-256 `4e374a66a733ced4b7564a97beaa91f5360a81390c2fb8039d5021516a192996`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 6.10 | 1175 |
| node-idempotency | False | True | 19.30 | 5598 |
| go-worker-pool | True | True | 42.60 | 4146 |
| go-transfer-ledger | True | True | 50.60 | 3960 |
| statement-redact | False | True | 17.20 | 2594 |
| stock-transfer | True | True | 2.10 | 457 |
| payment-recovery | True | True | 3.60 | 683 |
| ticket-routing | True | True | 1.80 | 332 |
| evidence-revisions | True | True | 2.60 | 555 |
| multilingual-evidence | False | True | 3.20 | 718 |
| long-context-retrieval | True | True | 2.60 | 349 |
| security-boundary | False | True | 2.90 | 606 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.68805 | 5.41 | 0 | 9.18 |
| Long 32K doc | 31,466 | 0.82852 | 2.29 | 0 | 6.92 |
| Overall | 55,671 | 1.20223 | 3.33 | 0 | 16.10 |

## Enntity · long-context 2-hop needles

Overall: **20/24** (83.33%) in 144.39 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,101 | 6/6 | 12.13 |
| 32768 | 38,141 | 6/6 | 18.12 |
| 65536 | 76,221 | 5/6 | 37.90 |
| 131072 | 144,561 | 3/6 | 76.24 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 234.08 | 8.68 | 2079 | 5/5 |
| prose | 260.93 | 17.49 | 4364 | 5/5 |
| structured | 340.06 | 3.58 | 1114 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 187.60 | 197.84 | 0.07 |
| 2 | 171.47 | 90.16 | 0.13 |
| 4 | 238.03 | 62.83 | 0.23 |
| 8 | 314.02 | 42.80 | 0.43 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 13.22 | 1.31, 2.01, 3.91, 1.46 | 0.50 | True |
| 1 | 13.15 | 1.16, 1.60, 2.04, 2.49 | 0.33 | True |
| 2 | 13.00 | 1.18, 1.62, 2.05, 2.50 | 0.33 | True |
| 3 | 13.18 | 1.16, 1.60, 2.04, 2.50 | 0.33 | True |

Median measured wall time **13.15 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.48 | 16,980.56 | 0.01 | 687,305.98 | zero cached tokens reported |
| 32768 | 2.26 | 14,475.49 | 0.01 | 2,153,805.71 | zero cached tokens reported |
| 65536 | 5.85 | 11,206.10 | 0.02 | 3,430,485.76 | zero cached tokens reported |
| 131072 | 16.76 | 7,821.55 | 0.03 | 4,976,346.86 | zero cached tokens reported |

Outside the declared context limit including output reserve: 262144.
