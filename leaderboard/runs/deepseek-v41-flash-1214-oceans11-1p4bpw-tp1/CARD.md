# deepseek-v4.1-flash-1214 · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory; 2200 MHz GPU clock cap) · Ocean's 11 B.E., fork of jjang-ai/janght-cuda ds41j, edab3685902e968d884d39e75debb66b9fede474

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `1750741c278c`

Ranked Protocol 5 · varied decode · seed SHA-256 `f7c0a21ea4c2a64a23bd15651a4b34673d2949a685a9642d6553bbbd70ef8aa6`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.60 | 884 |
| node-idempotency | True | True | 25.20 | 1549 |
| go-worker-pool | True | True | 121.20 | 4550 |
| go-transfer-ledger | True | True | 90.80 | 3439 |
| statement-redact | False | False | 132.40 | 16752 |
| stock-transfer | True | True | 7.50 | 339 |
| payment-recovery | True | True | 17.40 | 841 |
| ticket-routing | True | True | 4.70 | 183 |
| evidence-revisions | True | True | 5.00 | 258 |
| multilingual-evidence | True | True | 6.40 | 355 |
| long-context-retrieval | True | True | 6.60 | 112 |
| security-boundary | True | True | 13.20 | 577 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.47614 | 4.38 | 0 | 78.48 |
| Long 32K doc | 31,430 | 0.66658 | 1.95 | 0 | 97.59 |
| Overall | 54,957 | 1.01315 | 2.75 | 0 | 176.07 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 286.81 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 29.44 |
| 32768 | 19,115 | 6/6 | 43.32 |
| 65536 | 38,155 | 6/6 | 78.86 |
| 131072 | 72,325 | 6/6 | 135.19 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 69.09 | 45.89 | 3689 | 5/5 |
| prose | 42.46 | 42.09 | 1886 | 5/5 |
| structured | 98.96 | 8.31 | 777 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 43.87 | 47.12 | 0.42 |
| 2 | 71.55 | 38.73 | 0.49 |
| 4 | 102.50 | 29.26 | 0.64 |
| 8 | 151.01 | 20.86 | 0.96 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 37.92 | 4.89, 9.02, 13.22, 17.51 | 1.53 | True |
| 1 | 38.46 | 4.89, 9.01, 13.21, 17.50 | 1.55 | True |
| 2 | 39.37 | 4.88, 9.00, 13.17, 17.46 | 1.54 | True |
| 3 | 38.61 | 4.89, 9.00, 13.20, 17.50 | 1.55 | True |

Median measured wall time **38.61 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.65 | 3,097.30 | 0.01 | 1,161,326.91 | zero cached tokens reported |
| 32768 | 9.29 | 3,527.36 | 0.01 | 3,781,213.94 | zero cached tokens reported |
| 65536 | 18.25 | 3,590.51 | 0.01 | 5,625,890.63 | zero cached tokens reported |
| 131072 | 36.67 | 3,574.28 | 0.02 | 8,452,440.83 | zero cached tokens reported |
| 262144 | 75.30 | 3,481.56 | 0.02 | 11,192,690.32 | zero cached tokens reported |
