# glm-5.3-flash · SparkModelBench

2x NVIDIA DGX Spark (GB10, 256 GB unified LPDDR5X) · tesserax 0.1.0 commit=0b06762992a81965ee6c19e91dd4e5aebeee1986 platform=aarch64-linux features=cuda

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `682a9f77f66b`

Ranked Protocol 5 · varied decode · seed SHA-256 `6c306d4a4db05000b83b40a5b4fe9155d78403ee316aeb6cee654dc7b080f4ab`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 9.50 | 521 |
| node-idempotency | True | True | 18.10 | 942 |
| go-worker-pool | True | True | 89.10 | 2159 |
| go-transfer-ledger | True | True | 97.10 | 2171 |
| statement-redact | False | True | 54.60 | 2156 |
| stock-transfer | True | True | 3.70 | 133 |
| payment-recovery | True | True | 5.70 | 272 |
| ticket-routing | True | True | 2.60 | 87 |
| evidence-revisions | True | True | 2.60 | 124 |
| multilingual-evidence | True | True | 2.70 | 136 |
| long-context-retrieval | True | True | 6.80 | 40 |
| security-boundary | True | True | 7.20 | 266 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,380 | 1.50872 | 4.52 | 0 | 66.56 |
| Long 32K doc | 28,868 | 0.69178 | 2.00 | 0 | 69.58 |
| Overall | 51,248 | 1.04853 | 2.85 | 0 | 136.13 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 148.07 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 13,281 | 6/6 | 13.40 |
| 32768 | 26,436 | 6/6 | 21.46 |
| 65536 | 52,880 | 6/6 | 39.55 |
| 131072 | 100,064 | 6/6 | 73.66 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 68.37 | 29.65 | 2040 | 5/5 |
| prose | 37.70 | 25.96 | 971 | 5/5 |
| structured | 135.59 | 5.78 | 745 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 56.52 | 61.40 | 0.38 |
| 2 | 71.90 | 41.77 | 0.72 |
| 4 | 108.65 | 31.94 | 1.19 |
| 8 | 151.33 | 22.22 | 0.98 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 49.09 | 7.56, 30.98, 22.54, 12.79 | 1.81 | True |
| 1 | 44.54 | 6.76, 19.32, 25.13, 10.05 | 1.78 | True |
| 2 | 42.55 | 6.77, 18.93, 23.98, 10.02 | 1.49 | True |
| 3 | 42.30 | 6.75, 18.48, 23.20, 9.99 | 1.48 | True |

Median measured wall time **42.55 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.79 | 2,934.57 | 0.12 | 65,665.76 | zero cached tokens reported |
| 32768 | 10.49 | 3,122.58 | 0.13 | 247,619.62 | zero cached tokens reported |
| 65536 | 20.84 | 3,145.32 | 0.13 | 495,778.74 | zero cached tokens reported |
| 131072 | 42.08 | 3,115.09 | 0.14 | 953,667.06 | zero cached tokens reported |
| 262144 | 86.29 | 3,037.94 | 0.16 | 1,646,715.92 | zero cached tokens reported |
