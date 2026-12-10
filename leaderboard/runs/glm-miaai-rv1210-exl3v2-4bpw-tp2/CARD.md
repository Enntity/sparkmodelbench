# GLM-5.3-Flash · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each) · MiaAI-Lab/GLM-5.3-Flash-1210-DGX-Spark @ 9d8e256 (RV 1210: TensorFold native Zig engine 81de26f6 + 93 engine patches, hash aeafabe3aab4), QUANT=4bpw ./start-tp2.sh with shipped defaults plus TF_GLM_PIECED_OVERLAP=0 (upstream issue #3 workaround; the default wedges on tool-call requests)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `glm-miaai-rv1210-exl3v2-4bpw-tp2` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.00 | 517 |
| node-idempotency | True | True | 19.00 | 1044 |
| go-worker-pool | True | True | 76.90 | 1722 |
| go-transfer-ledger | True | True | 55.50 | 1768 |
| statement-redact | False | True | 127.90 | 5654 |
| stock-transfer | False | False | 47.20 | — |
| payment-recovery | False | False | 300.10 | — |
| ticket-routing | False | False | 300.00 | — |
| evidence-revisions | False | False | 300.10 | — |
| multilingual-evidence | False | False | 300.10 | — |
| long-context-retrieval | False | False | 300.10 | — |
| security-boundary | False | False | 300.10 | — |

## Enntity · distribution fidelity (prompt-logprob NLL)

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,380 | 1.52265 | 4.58 | 0 | 22.60 |
| Long 32K doc | 28,868 | 0.69783 | 2.01 | 0 | 13.49 |
| Overall | 51,248 | 1.05803 | 2.88 | 0 | 36.09 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 245.97 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 13,281 | 6/6 | 30.40 |
| 32768 | 26,436 | 6/6 | 24.47 |
| 65536 | 52,880 | 6/6 | 113.99 |
| 131072 | 100,064 | 6/6 | 77.11 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 75.32 | 26.54 | 1983 | 5/5 |
| prose | 42.53 | 23.68 | 1011 | 5/5 |
| structured | 104.83 | 4.64 | 441 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 60.91 | 66.20 | 0.35 |
| 2 | 80.97 | 45.77 | 0.69 |
| 4 | 111.30 | 33.20 | 1.36 |
| 8 | 109.16 | 31.57 | 5.11 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 47.34 | 5.63, 25.14, 32.88, 14.57 | 0.96 | True |
| 1 | 46.65 | 5.64, 25.04, 32.82, 14.45 | 0.96 | True |
| 2 | 47.40 | 5.66, 25.21, 32.87, 14.59 | 0.98 | True |
| 3 | 47.62 | 5.65, 25.26, 33.00, 14.60 | 0.96 | True |

Median measured wall time **47.40 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.74 | 2,988.91 | 2.75 | 2,980.84 | zero cached tokens reported |
| 32768 | 10.74 | 3,050.45 | 10.74 | 3,049.61 | zero cached tokens reported |
| 65536 | 21.51 | 3,046.82 | 21.52 | 3,044.93 | zero cached tokens reported |
| 131072 | 43.81 | 2,991.67 | 43.77 | 2,994.79 | zero cached tokens reported |
| 262144 | 90.42 | 2,899.08 | 90.45 | 2,898.24 | zero cached tokens reported |
