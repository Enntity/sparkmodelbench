# Qwen4-35B-A3B-Spark · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · Picomoorhead patched SGLang, picom-codenv/qwen4-35b-dgx-spark-sglang @ b652e7a73e719f4dace7be1fe158ff8d4b163661

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `picom-qwen4-35b-bf16kv-tp1` · suite `7ffb7a5bcd10`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 18.70 | 1358 |
| node-idempotency | True | True | 27.00 | 4014 |
| go-worker-pool | False | False | 75.60 | 10127 |
| go-transfer-ledger | False | False | 73.80 | 8375 |
| statement-redact | False | False | 124.80 | 12444 |
| stock-transfer | True | True | 3.50 | 315 |
| payment-recovery | True | True | 5.50 | 546 |
| ticket-routing | True | True | 1.90 | 175 |
| evidence-revisions | True | True | 3.00 | 247 |
| multilingual-evidence | True | True | 3.10 | 291 |
| long-context-retrieval | True | True | 6.30 | 205 |
| security-boundary | True | True | 6.00 | 566 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.35730 | 3.89 | 0 | 11.11 |
| Long 32K doc | — | — | — | — | skipped (SGLang 32K prompt logprobs (~32 GiB unchunked logits) exceeds 7.7 GiB MemAvailable on unified-memory host) |
| Overall | 24,205 | 1.35730 | 3.89 | 0 | 11.11 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 217.55 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 12.10 |
| 32768 | 38,153 | 6/6 | 41.04 |
| 65536 | 76,233 | 6/6 | 81.90 |
| 131072 | 144,573 | 6/6 | 82.51 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 193.87 | 13.97 | 2628 | 5/5 |
| prose | 126.68 | 18.30 | 2285 | 5/5 |
| structured | 307.67 | 3.14 | 938 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 155.10 | 167.20 | 0.12 |
| 2 | 213.82 | 120.13 | 0.17 |
| 4 | 278.65 | 79.23 | 0.27 |
| 8 | 360.70 | 51.93 | 0.46 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 28.14 | 8.20, 11.32, 14.45, 15.48 | 10.33 | True |
| 1 | 28.59 | 8.18, 11.30, 14.41, 15.30 | 10.18 | True |
| 2 | 27.93 | 8.19, 11.30, 14.42, 15.30 | 10.17 | True |
| 3 | 27.87 | 8.18, 11.30, 14.40, 15.29 | 10.17 | True |

Median measured wall time **27.93 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.06 | 3,982.57 | 2.06 | 3,970.40 | unverified |
| 32768 | 8.28 | 3,955.48 | 8.27 | 3,964.24 | unverified |
| 65536 | 16.89 | 3,881.31 | 16.85 | 3,888.75 | unverified |
| 131072 | 34.83 | 3,762.79 | 34.84 | 3,762.53 | unverified |
| 262144 | 75.06 | 3,492.42 | 74.88 | 3,500.65 | unverified |
