# RadixArk/Qwen4-35B-A3B-NVFP4 · SparkModelBench

2x NVIDIA DGX Spark (GB10 sm_121a, 128 GB unified LPDDR5X per node) · SGLang qwen4 (cd1dc28) + SM121 CUDA/Triton kernels + lossless SGLang pack (ReplaySSM, GV1/GR1, PE1/EG1, SP1, GA1, MS1/SK1, SS1, SMP2) + RoCEnante (b12x.comm.roce) one-shot RoCE AllReduce

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `1682c85bc889`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.30 | 1629 |
| node-idempotency | True | True | 11.80 | 2210 |
| go-worker-pool | True | True | 51.90 | 3105 |
| go-transfer-ledger | False | True | 51.40 | 3484 |
| statement-redact | False | False | 58.20 | 8375 |
| stock-transfer | True | True | 3.30 | 418 |
| payment-recovery | True | True | 6.70 | 882 |
| ticket-routing | True | True | 1.80 | 207 |
| evidence-revisions | True | True | 2.50 | 269 |
| multilingual-evidence | True | True | 2.80 | 331 |
| long-context-retrieval | True | True | 3.30 | 88 |
| security-boundary | False | True | 5.20 | 617 |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.32748 | 3.77 | 0 | 7.55 |
| Long 32K doc | 31,466 | 0.61745 | 1.85 | 0 | 7.73 |
| Overall | 55,671 | 0.92616 | 2.52 | 0 | 15.29 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 93.55 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 6.56 |
| 32768 | 38,153 | 6/6 | 12.39 |
| 65536 | 76,233 | 6/6 | 25.03 |
| 131072 | 144,573 | 6/6 | 49.57 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 221.66 | 29.98 | 6626 | 5/5 |
| prose | 115.54 | 12.87 | 1477 | 5/5 |
| structured | 394.20 | 2.57 | 932 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 181.05 | 195.91 | 0.11 |
| 2 | 244.45 | 157.17 | 0.10 |
| 4 | 426.80 | 116.41 | 0.13 |
| 8 | 570.84 | 83.69 | 0.28 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 16.51 | 3.34, 4.58, 6.37, 6.97 | 6.63 | True |
| 1 | 16.47 | 3.37, 4.61, 6.50, 7.06 | 6.72 | True |
| 2 | 16.27 | 3.38, 4.62, 6.42, 6.98 | 6.64 | True |
| 3 | 16.25 | 3.35, 4.60, 6.50, 7.06 | 6.74 | True |

Median measured wall time **16.27 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.24 | 6,634.44 | 0.58 | 14,017.89 | zero cached tokens reported |
| 32768 | 5.11 | 6,415.15 | 0.63 | 52,343.04 | zero cached tokens reported |
| 65536 | 9.35 | 7,012.37 | 0.63 | 103,389.80 | zero cached tokens reported |
| 131072 | 19.83 | 6,609.52 | 0.71 | 185,403.86 | zero cached tokens reported |
| 262144 | 44.26 | 5,922.35 | 0.85 | 309,752.31 | zero cached tokens reported |
