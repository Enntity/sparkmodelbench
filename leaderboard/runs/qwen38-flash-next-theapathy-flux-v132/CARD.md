# Qwen3.8-Flash-Next-NVFP4-QAD5500-Hybrid · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121a, 48 SMs, 119.7 GiB LPDDR5X UMA) · Flux Engine v1.3.2 (Native Rust/CUDA sm_121a)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `cdb60ac15e65`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 45.30 | 2590 |
| node-idempotency | True | True | 54.50 | 3325 |
| go-worker-pool | False | False | 383.50 | 12126 |
| go-transfer-ledger | True | True | 194.10 | 8943 |
| statement-redact | False | True | 197.80 | 9571 |
| stock-transfer | True | False | 99.40 | 8536 |
| payment-recovery | True | True | 16.40 | 1048 |
| ticket-routing | True | True | 8.50 | 486 |
| evidence-revisions | True | True | 12.40 | 758 |
| multilingual-evidence | True | True | 10.10 | 597 |
| long-context-retrieval | True | True | 7.90 | 227 |
| security-boundary | False | True | 10.30 | 583 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.48372 | 4.41 | 0 | 27.47 |
| Long 32K doc | 31,466 | 0.66476 | 1.94 | 0 | 20.00 |
| Overall | 55,671 | 1.02083 | 2.78 | 0 | 47.48 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 367.12 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 31.31 |
| 32768 | 38,171 | 6/6 | 52.65 |
| 65536 | 76,251 | 6/6 | 97.88 |
| 131072 | 144,591 | 6/6 | 185.28 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 79.02 | 20.04 | 1593 | 5/5 |
| prose | 56.36 | 20.22 | 1140 | 5/5 |
| structured | 92.88 | 6.65 | 599 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 80.05 | 85.43 | 0.21 |
| 2 | 108.00 | 57.28 | 0.26 |
| 4 | 176.91 | 47.58 | 0.35 |
| 8 | 279.09 | 37.78 | 0.53 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 35.24 | 3.76, 11.20, 14.22, 5.32 | 1.58 | True |
| 1 | 33.84 | 3.29, 10.75, 13.76, 4.86 | 1.58 | True |
| 2 | 33.90 | 3.30, 10.77, 13.79, 4.91 | 1.59 | True |
| 3 | 34.55 | 3.30, 10.73, 13.74, 4.84 | 1.58 | True |

Median measured wall time **33.90 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.45 | 5,656.52 | 0.10 | 78,815.46 | zero cached tokens reported |
| 32768 | 5.77 | 5,681.14 | 0.15 | 220,037.60 | zero cached tokens reported |
| 65536 | 11.89 | 5,509.63 | 0.06 | 1,174,375.06 | zero cached tokens reported |
| 131072 | 24.51 | 5,348.48 | 0.06 | 2,119,705.67 | zero cached tokens reported |
| 262144 | 52.10 | 5,031.82 | 0.07 | 3,700,351.48 | zero cached tokens reported |
