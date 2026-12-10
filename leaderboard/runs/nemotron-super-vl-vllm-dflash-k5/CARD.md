# local-current · SparkModelBench

1x HP ZGX Nano (NVIDIA GB10, 121 GB usable unified memory) · vLLM nightly eugr/spark-vllm:nightly-20261016

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `gpu01-1209` · suite `7c0445db0e6d`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 39.20 | 1540 |
| node-idempotency | True | True | 55.00 | 2538 |
| go-worker-pool | False | False | 199.60 | 8478 |
| go-transfer-ledger | False | False | 323.30 | 12176 |
| statement-redact | False | False | 300.60 | 7498 |
| stock-transfer | True | True | 12.10 | 416 |
| payment-recovery | True | True | 17.00 | 704 |
| ticket-routing | True | True | 11.40 | 455 |
| evidence-revisions | True | True | 19.30 | 860 |
| multilingual-evidence | False | True | 218.50 | 7128 |
| long-context-retrieval | True | True | 18.50 | 418 |
| security-boundary | True | True | 27.20 | 591 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,996 | 1.49816 | 4.47 | 0 | 34.46 |
| Long 32K doc | 31,209 | 0.73492 | 2.09 | 0 | 10.83 |
| Overall | 55,205 | 1.06668 | 2.91 | 0 | 45.29 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 401.53 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,105 | 6/6 | 55.57 |
| 32768 | 38,145 | 6/6 | 70.97 |
| 65536 | 76,225 | 6/6 | 94.84 |
| 131072 | 144,565 | 6/6 | 180.15 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 49.24 | 148.10 | 7371 | 4/5 |
| prose | 40.28 | 93.63 | 3737 | 5/5 |
| structured | 56.22 | 20.84 | 1139 | 5/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 63.56 | 10.09, 14.13, 15.17, 41.11 | 2.56 | True |
| 1 | 69.20 | 9.96, 19.04, 19.30, 46.45 | 2.58 | True |
| 2 | 62.99 | 10.11, 14.14, 15.18, 40.04 | 2.56 | True |
| 3 | 46.56 | 10.04, 14.05, 18.09, 19.58 | 2.54 | True |

Median measured wall time **62.99 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.53 | 3,233.01 | 1.49 | 5,484.67 | unverified |
| 32768 | 11.09 | 2,954.55 | 1.38 | 23,742.52 | unverified |
| 65536 | 22.99 | 2,851.17 | 22.89 | 2,863.10 | unverified |
| 131072 | 51.84 | 2,528.49 | 51.82 | 2,529.39 | unverified |

Outside the declared context limit including output reserve: 262144.
