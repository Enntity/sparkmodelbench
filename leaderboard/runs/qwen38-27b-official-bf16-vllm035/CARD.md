# qwen38-27b-official-bf16-vllm035 · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · vLLM v0.35.0 at 4cc0dd4cb95e7cbe783e2532778520cfda95b914

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen38-27b-official-bf16-vllm035-tp1` · suite `103cc00b723e`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | False | False | 304.30 | 1232 |
| node-idempotency | False | False | 301.20 | 152 |
| go-worker-pool | False | False | 315.70 | 274 |
| go-transfer-ledger | False | False | 316.40 | 255 |
| statement-redact | False | False | 304.80 | 204 |
| stock-transfer | True | True | 114.40 | 492 |
| payment-recovery | True | True | 170.70 | 739 |
| ticket-routing | True | True | 79.60 | 343 |
| evidence-revisions | True | True | 82.50 | 355 |
| multilingual-evidence | True | True | 108.30 | 468 |
| long-context-retrieval | True | True | 92.20 | 340 |
| security-boundary | True | True | 99.30 | 436 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.34067 | 3.82 | 0 | 27.12 |
| Long 32K doc | 31,466 | 0.61612 | 1.85 | 0 | 24.62 |
| Overall | 55,671 | 0.93115 | 2.54 | 0 | 51.74 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 1,213.53 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 172.26 |
| 32768 | 38,171 | 6/6 | 228.04 |
| 65536 | 76,251 | 6/6 | 317.59 |
| 131072 | 144,591 | 6/6 | 495.64 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 4.39 | 693.80 | 3043 | 5/5 |
| prose | 4.40 | 353.05 | 1552 | 5/5 |
| structured | 4.40 | 227.74 | 1001 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 4.39 | 4.40 | 0.29 |
| 2 | 8.67 | 4.36 | 0.44 |
| 4 | 17.07 | 4.30 | 0.74 |
| 8 | 32.92 | 4.17 | 1.11 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 150.27 | 15.42, 26.16, 36.03, 46.68 | 6.59 | True |
| 1 | 150.12 | 15.31, 26.07, 35.95, 46.59 | 6.60 | True |
| 2 | 150.18 | 15.33, 26.09, 35.97, 46.64 | 6.59 | True |
| 3 | 150.09 | 15.31, 26.03, 35.91, 46.57 | 6.57 | True |

Median measured wall time **150.12 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 5.35 | 1,530.39 | 0.56 | 14,747.08 | unverified |
| 32768 | 23.18 | 1,413.75 | 0.41 | 79,041.51 | unverified |
| 65536 | 51.67 | 1,268.46 | 0.75 | 87,195.78 | unverified |
| 131072 | 125.95 | 1,040.65 | 0.80 | 164,686.08 | unverified |

Outside the declared context limit including output reserve: 262144.
