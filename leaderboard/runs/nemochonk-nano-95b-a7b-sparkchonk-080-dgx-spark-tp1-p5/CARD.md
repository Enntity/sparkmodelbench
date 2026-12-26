# sparkchonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.196.07, dynamic boost governed by sparkgov 0.1.3 (auto -> balanced, uncapped) · Enntity SparkChonk 0.8.0 (Spark), Atlas 25c512e415994fe68c5dfaae94a5889d1e5fd799

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `c8c6d8d79144`

Ranked Protocol 5 · varied decode · seed SHA-256 `90cdd4f272d1cf622446b5c61e8a7be2826188c6ec6c63e8093af2a7b46dee76`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 13.40 | 1291 |
| node-idempotency | True | True | 19.00 | 2118 |
| go-worker-pool | True | True | 190.80 | 8006 |
| go-transfer-ledger | True | True | 111.80 | 7531 |
| statement-redact | True | True | 130.00 | 10839 |
| stock-transfer | True | True | 2.90 | 270 |
| payment-recovery | True | True | 6.00 | 571 |
| ticket-routing | True | True | 3.20 | 255 |
| evidence-revisions | True | True | 2.80 | 266 |
| multilingual-evidence | True | True | 2.70 | 257 |
| long-context-retrieval | True | True | 2.20 | 81 |
| security-boundary | True | True | 3.60 | 316 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.46087 | 4.31 | 0 | 11.93 |
| Long 32K doc | 29,673 | 0.65678 | 1.93 | 0 | 3.78 |
| Overall | 52,384 | 1.00539 | 2.73 | 0 | 15.71 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 90.48 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 7.86 |
| 32768 | 19,100 | 6/6 | 13.62 |
| 65536 | 38,140 | 6/6 | 24.24 |
| 131072 | 72,310 | 6/6 | 44.76 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 105.11 | 46.12 | 5228 | 5/5 |
| prose | 89.14 | 23.70 | 2005 | 5/5 |
| structured | 237.01 | 4.35 | 998 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 86.79 | 92.53 | 0.19 |
| 2 | 143.62 | 78.07 | 0.23 |
| 4 | 217.84 | 58.87 | 0.26 |
| 8 | 324.25 | 43.56 | 0.28 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 15.30 | 1.50, 3.06, 4.06, 4.36 | 0.51 | True |
| 1 | 15.13 | 1.47, 3.04, 4.03, 4.34 | 0.51 | True |
| 2 | 15.23 | 1.46, 3.01, 4.00, 4.30 | 0.51 | True |
| 3 | 15.31 | 1.46, 3.02, 4.01, 4.31 | 0.51 | True |

Median measured wall time **15.23 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.76 | 10,826.58 | 0.02 | 441,998.49 | zero cached tokens reported |
| 32768 | 2.82 | 11,620.02 | 0.02 | 1,720,195.29 | zero cached tokens reported |
| 65536 | 5.87 | 11,157.45 | 0.02 | 3,020,231.35 | zero cached tokens reported |
| 131072 | 12.45 | 10,527.03 | 0.02 | 5,558,608.99 | zero cached tokens reported |
| 262144 | 28.20 | 9,296.23 | 0.03 | 9,346,596.78 | zero cached tokens reported |
