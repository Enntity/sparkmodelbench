# Qwen4-35B-A3B · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB) · vLLM qwen4-arm64-cu132 (prestonlogan/Qwen4-35B-Single-DGX-Spark @ 19cd9d2, v1.8.0, standard mode)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen4-35b-a3b-sparkqwen` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 8.90 | 823 |
| node-idempotency | True | True | 15.50 | 1674 |
| go-worker-pool | True | True | 55.00 | 2455 |
| go-transfer-ledger | True | True | 72.50 | 3810 |
| statement-redact | False | True | 17.60 | 1220 |
| stock-transfer | True | True | 5.00 | 473 |
| payment-recovery | True | True | 5.00 | 441 |
| ticket-routing | True | True | 2.40 | 214 |
| evidence-revisions | True | True | 3.10 | 218 |
| multilingual-evidence | True | True | 3.50 | 253 |
| long-context-retrieval | True | True | 6.30 | 275 |
| security-boundary | False | True | 8.80 | 748 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.34616 | 3.84 | 0 | 10.16 |
| Long 32K doc | 31,466 | 0.62313 | 1.86 | 0 | 8.00 |
| Overall | 55,671 | 0.93749 | 2.55 | 0 | 18.15 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 158.40 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 9.37 |
| 32768 | 38,153 | 6/6 | 30.94 |
| 65536 | 76,233 | 6/6 | 59.59 |
| 131072 | 144,573 | 6/6 | 58.50 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 139.07 | 40.36 | 5542 | 5/5 |
| prose | 89.66 | 14.37 | 1214 | 5/5 |
| structured | 171.99 | 5.59 | 938 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 115.84 | 124.36 | 0.14 |
| 2 | 170.96 | 92.31 | 0.16 |
| 4 | 266.35 | 72.86 | 0.24 |
| 8 | 385.31 | 55.30 | 0.33 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 22.55 | 3.98, 6.48, 9.04, 11.24 | 0.40 | True |
| 1 | 22.38 | 3.89, 6.39, 8.92, 11.12 | 0.40 | True |
| 2 | 22.36 | 3.89, 6.37, 8.91, 11.09 | 0.40 | True |
| 3 | 21.16 | 3.90, 6.37, 8.93, 11.11 | 0.40 | True |

Median measured wall time **22.36 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.47 | 5,587.66 | 0.07 | 124,061.06 | unverified |
| 32768 | 5.73 | 5,718.50 | 0.07 | 456,099.33 | unverified |
| 65536 | 11.55 | 5,672.43 | 0.07 | 929,311.84 | unverified |
| 131072 | 23.58 | 5,558.42 | 0.07 | 1,768,781.29 | unverified |

Outside the declared context limit including output reserve: 262144.
