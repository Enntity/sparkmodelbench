# Qwen4-35B-A3B-FP8 · SparkModelBench

1 x NVIDIA DGX Spark, NVIDIA GB10 Grace Blackwell, 128 GiB unified LPDDR5X · TensorFold Native 1.2.7 (CUDA), upstream 93a2e93ecebff8aa52b88e58c5dd222516e69c5f with the dflash2-1m patch set ea20e03d165d

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `193ae80f8892`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 8.60 | 976 |
| node-idempotency | True | True | 22.30 | 2898 |
| go-worker-pool | True | True | 41.40 | 1967 |
| go-transfer-ledger | True | True | 50.40 | 3305 |
| statement-redact | False | True | 38.10 | 3572 |
| stock-transfer | True | True | 4.50 | 443 |
| payment-recovery | True | True | 5.20 | 561 |
| ticket-routing | True | True | 2.40 | 202 |
| evidence-revisions | True | True | 2.70 | 285 |
| multilingual-evidence | True | True | 2.70 | 302 |
| long-context-retrieval | True | True | 4.70 | 97 |
| security-boundary | False | True | 10.40 | 965 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.33183 | 3.79 | 0 | 12.89 |
| Long 32K doc | 31,466 | 0.62440 | 1.87 | 0 | 11.45 |
| Overall | 55,671 | 0.93198 | 2.54 | 0 | 24.34 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 331.08 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 19.59 |
| 32768 | 38,153 | 6/6 | 30.49 |
| 65536 | 76,233 | 6/6 | 85.22 |
| 131072 | 144,573 | 6/6 | 195.78 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 172.60 | 17.85 | 3060 | 5/5 |
| prose | 91.62 | 13.27 | 1211 | 5/5 |
| structured | 281.10 | 2.90 | 797 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 126.14 | 133.79 | 0.12 |
| 2 | 187.08 | 104.74 | 0.21 |
| 4 | 193.30 | 103.61 | 1.35 |
| 8 | 178.25 | 97.37 | 3.95 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 28.61 | 4.17, 7.26, 15.49, 19.76 | 4.15 | True |
| 1 | 28.96 | 3.88, 6.98, 15.14, 19.28 | 4.16 | True |
| 2 | 28.47 | 3.89, 6.93, 14.81, 19.65 | 4.10 | True |
| 3 | 28.28 | 3.93, 7.02, 15.47, 18.84 | 4.15 | True |

Median measured wall time **28.47 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.85 | 4,417.64 | 0.04 | 186,631.43 | zero cached tokens reported |
| 32768 | 7.08 | 4,625.35 | 0.07 | 478,099.74 | zero cached tokens reported |
| 65536 | 14.18 | 4,622.19 | 0.10 | 671,131.59 | zero cached tokens reported |
| 131072 | 28.82 | 4,547.41 | 0.14 | 919,274.52 | zero cached tokens reported |
| 262144 | 60.52 | 4,331.58 | 0.25 | 1,048,559.22 | zero cached tokens reported |
