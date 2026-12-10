# local-current · SparkModelBench

1x HP ZGX Nano (NVIDIA GB10, 121 GB usable unified memory) · vLLM nightly eugr/spark-vllm:nightly-20261016

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `gpu01-1209` · suite `60c367c4a12b`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 39.70 | 1648 |
| node-idempotency | True | True | 78.30 | 3750 |
| go-worker-pool | False | False | 224.20 | 8467 |
| go-transfer-ledger | False | False | 316.10 | 12963 |
| statement-redact | False | False | 300.60 | 4653 |
| stock-transfer | True | True | 12.40 | 474 |
| payment-recovery | True | True | 14.90 | 668 |
| ticket-routing | True | True | 8.80 | 342 |
| evidence-revisions | True | True | 17.90 | 776 |
| multilingual-evidence | False | True | 18.50 | 823 |
| long-context-retrieval | True | True | 13.80 | 394 |
| security-boundary | True | True | 38.60 | 1066 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,996 | 1.50081 | 4.49 | 0 | 43.59 |
| Long 32K doc | 31,209 | 0.73503 | 2.09 | 0 | 11.13 |
| Overall | 55,205 | 1.06789 | 2.91 | 0 | 54.73 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 478.77 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,105 | 6/6 | 45.98 |
| 32768 | 38,145 | 6/6 | 109.88 |
| 65536 | 76,225 | 6/6 | 110.92 |
| 131072 | 144,565 | 6/6 | 211.99 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 50.13 | 138.90 | 7198 | 3/5 |
| prose | 38.23 | 135.59 | 3790 | 5/5 |
| structured | 56.50 | 20.18 | 1116 | 5/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 64.82 | 10.01, 10.51, 15.50, 39.39 | 2.55 | True |
| 1 | 52.81 | 10.00, 10.50, 15.50, 24.23 | 2.55 | True |
| 2 | 46.24 | 9.96, 13.92, 14.88, 19.86 | 2.54 | True |
| 3 | 46.82 | 9.99, 13.96, 14.92, 19.90 | 2.55 | True |

Median measured wall time **46.82 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.85 | 2,870.21 | 3.10 | 2,646.94 | unverified |
| 32768 | 10.81 | 3,029.99 | 10.86 | 3,018.21 | unverified |
| 65536 | 22.59 | 2,901.37 | 22.63 | 2,895.89 | unverified |
| 131072 | 51.43 | 2,548.50 | 51.44 | 2,548.18 | unverified |

Outside the declared context limit including output reserve: 262144.
