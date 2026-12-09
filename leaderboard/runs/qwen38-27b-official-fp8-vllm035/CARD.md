# qwen38-27b-official-fp8-vllm035 · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · vLLM v0.35.0 at 4cc0dd4cb95e7cbe783e2532778520cfda95b914

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen38-27b-official-fp8-vllm035-tp1` · suite `a48ced6b16b0`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 178.50 | 1344 |
| node-idempotency | False | False | 301.20 | 152 |
| go-worker-pool | False | False | 315.60 | 279 |
| go-transfer-ledger | False | False | 317.20 | 2142 |
| statement-redact | False | False | 301.20 | 204 |
| stock-transfer | True | True | 64.20 | 492 |
| payment-recovery | True | True | 102.70 | 788 |
| ticket-routing | True | True | 45.50 | 350 |
| evidence-revisions | True | True | 43.20 | 331 |
| multilingual-evidence | True | True | 60.80 | 468 |
| long-context-retrieval | True | True | 55.60 | 354 |
| security-boundary | False | True | 106.70 | 835 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.34182 | 3.83 | 0 | 14.08 |
| Long 32K doc | 31,466 | 0.61755 | 1.85 | 0 | 18.55 |
| Overall | 55,671 | 0.93245 | 2.54 | 0 | 32.63 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 862.78 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 110.71 |
| 32768 | 38,171 | 6/6 | 139.56 |
| 65536 | 76,251 | 6/6 | 216.88 |
| 131072 | 144,591 | 6/6 | 395.63 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 7.84 | 396.88 | 3110 | 5/5 |
| prose | 7.85 | 186.47 | 1462 | 5/5 |
| structured | 7.85 | 134.04 | 1051 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 7.84 | 7.85 | 0.17 |
| 2 | 15.80 | 7.95 | 0.26 |
| 4 | 30.81 | 7.76 | 0.41 |
| 8 | 57.69 | 7.34 | 0.75 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 90.79 | 11.52, 18.40, 28.51, 32.31 | 4.06 | True |
| 1 | 90.70 | 11.45, 18.30, 28.40, 32.20 | 4.05 | True |
| 2 | 90.66 | 11.44, 18.28, 28.37, 32.17 | 4.04 | True |
| 3 | 90.61 | 11.44, 18.29, 28.37, 32.16 | 4.04 | True |

Median measured wall time **90.66 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 3.52 | 2,324.20 | 0.19 | 43,975.39 | unverified |
| 32768 | 17.52 | 1,870.04 | 0.52 | 63,642.88 | unverified |
| 65536 | 43.21 | 1,516.69 | 1.39 | 47,022.73 | unverified |
| 131072 | 119.20 | 1,099.56 | 2.16 | 60,582.11 | unverified |

Outside the declared context limit including output reserve: 262144.
