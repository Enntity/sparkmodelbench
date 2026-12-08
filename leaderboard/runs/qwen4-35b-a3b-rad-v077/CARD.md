# qwen4-35b-a3b-nvfp4 · SparkModelBench

NVIDIA DGX Spark (GB10) · RAD v0.77.0

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `c121bd975c70`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 13.60 | 1410 |
| node-idempotency | True | True | 48.70 | 6931 |
| go-worker-pool | True | True | 77.20 | 4971 |
| go-transfer-ledger | True | True | 105.50 | 10863 |
| statement-redact | False | False | 158.60 | 15560 |
| stock-transfer | True | True | 4.30 | 260 |
| payment-recovery | True | True | 7.90 | 660 |
| ticket-routing | True | True | 3.90 | 333 |
| evidence-revisions | True | True | 4.10 | 274 |
| multilingual-evidence | True | True | 4.00 | 330 |
| long-context-retrieval | True | True | 3.90 | 99 |
| security-boundary | True | True | 4.90 | 477 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.32879 | 3.78 | 0 | 28.56 |
| Long 32K doc | 31,466 | 0.61651 | 1.85 | 0 | 30.09 |
| Overall | 55,671 | 0.92620 | 2.52 | 0 | 58.65 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 286.38 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 19.28 |
| 32768 | 38,153 | 6/6 | 37.20 |
| 65536 | 76,233 | 6/6 | 75.54 |
| 131072 | 144,573 | 6/6 | 154.36 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 166.21 | 22.74 | 3634 | 5/5 |
| prose | 104.93 | 18.61 | 1979 | 5/5 |
| structured | 258.97 | 3.94 | 998 | 5/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 22.12 | 2.81, 4.77, 6.81, 9.05 | 0.88 | True |
| 1 | 21.60 | 2.94, 4.81, 6.81, 8.74 | 0.69 | True |
| 2 | 21.07 | 2.81, 4.66, 6.66, 8.59 | 0.69 | True |
| 3 | 21.44 | 2.83, 4.70, 6.70, 8.62 | 0.69 | True |

Median measured wall time **21.44 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.20 | 6,826.11 | 0.04 | 182,210.46 | zero cached tokens reported |
| 32768 | 4.89 | 6,695.89 | 0.04 | 749,754.03 | zero cached tokens reported |
| 65536 | 10.05 | 6,520.78 | 0.04 | 1,525,867.29 | zero cached tokens reported |
| 131072 | 21.12 | 6,205.33 | 0.04 | 3,153,270.62 | zero cached tokens reported |
| 262144 | 46.67 | 5,616.64 | 0.04 | 6,914,538.93 | zero cached tokens reported |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 132.22 | 150.03 | 0.18 |
| 2 | 169.88 | 92.71 | 0.16 |
| 4 | 238.17 | 67.24 | 0.25 |
| 8 | 344.17 | 49.05 | 0.33 |
