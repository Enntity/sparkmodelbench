# local-current · SparkModelBench

1x HP ZGX Nano (NVIDIA GB10, 121 GB usable unified memory) · vLLM nightly eugr/spark-vllm:nightly-20261016

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `gpu01-1209` · suite `7c0445db0e6d`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 24.80 | 2010 |
| node-idempotency | True | True | 76.70 | 6928 |
| go-worker-pool | False | False | 205.20 | 16431 |
| go-transfer-ledger | False | False | 111.80 | 8649 |
| statement-redact | False | False | 127.40 | 8899 |
| stock-transfer | True | True | 6.90 | 489 |
| payment-recovery | True | True | 10.80 | 839 |
| ticket-routing | True | True | 5.70 | 482 |
| evidence-revisions | True | True | 9.90 | 879 |
| multilingual-evidence | False | True | 9.70 | 908 |
| long-context-retrieval | True | True | 13.40 | 328 |
| security-boundary | True | True | 8.60 | 640 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,996 | 1.59952 | 4.95 | 0 | 19.92 |
| Long 32K doc | 31,209 | 0.77568 | 2.17 | 0 | 18.62 |
| Overall | 55,205 | 1.13378 | 3.11 | 0 | 38.54 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 437.94 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,105 | 6/6 | 35.33 |
| 32768 | 38,145 | 6/6 | 57.33 |
| 65536 | 76,225 | 6/6 | 117.67 |
| 131072 | 144,565 | 6/6 | 227.61 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 93.01 | 88.31 | 8192 | 1/5 |
| prose | 78.97 | 42.98 | 3679 | 5/5 |
| structured | 142.74 | 5.18 | 708 | 5/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 48.14 | 19.01, 26.53, 31.06, 35.38 | 2.17 | True |
| 1 | 47.78 | 18.95, 26.50, 31.00, 35.09 | 2.17 | True |
| 2 | 47.68 | 18.99, 26.52, 31.01, 35.10 | 2.18 | True |
| 3 | 47.57 | 18.95, 26.47, 31.00, 35.08 | 2.19 | True |

Median measured wall time **47.68 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 4.20 | 1,951.24 | 1.88 | 4,368.08 | unverified |
| 32768 | 17.65 | 1,856.61 | 0.64 | 51,457.61 | unverified |
| 65536 | 36.92 | 1,774.91 | 1.24 | 52,992.13 | unverified |
| 131072 | 81.28 | 1,612.63 | 2.84 | 46,090.13 | unverified |

Outside the declared context limit including output reserve: 262144.
