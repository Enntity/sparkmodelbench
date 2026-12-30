# sparkchonk-nano · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified, Ubuntu 24.04.5, driver 580.196.07, dynamic sparkgov, uncapped) · SparkChonk 0.8.3 (spark) @ 5bdf7d013ce708a72ccc8ab86743e404894ae49d, Enntity/atlas faf00e363ea44d8bd4ac9a2f4fab28107029d432

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ec42470de920`

Ranked Protocol 6 · varied decode · seed SHA-256 `81c138c8cad5567576cc5f94ca124ba7b6f54148fb3cbb9b8b8a579b834060c5`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 13.60 | 1341 |
| node-idempotency | True | True | 18.90 | 2269 |
| go-worker-pool | True | True | 180.30 | 12836 |
| go-transfer-ledger | True | True | 69.70 | 4291 |
| statement-redact | True | True | 95.50 | 8150 |
| stock-transfer | True | True | 2.60 | 272 |
| payment-recovery | True | True | 7.10 | 632 |
| ticket-routing | True | True | 3.00 | 253 |
| evidence-revisions | True | True | 2.60 | 233 |
| multilingual-evidence | True | True | 2.40 | 222 |
| long-context-retrieval | True | True | 2.40 | 86 |
| security-boundary | True | True | 4.30 | 385 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.46117 | 4.31 | 0 | 12.04 |
| Long 32K doc | 29,673 | 0.65805 | 1.93 | 0 | 4.02 |
| Overall | 52,384 | 1.00624 | 2.74 | 0 | 16.06 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 95.06 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 8.39 |
| 32768 | 19,100 | 6/6 | 14.22 |
| 65536 | 38,140 | 6/6 | 25.41 |
| 131072 | 72,310 | 6/6 | 47.04 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 104.31 | 48.34 | 5077 | 5/5 |
| prose | 105.67 | 23.32 | 2468 | 5/5 |
| structured | 238.46 | 4.28 | 996 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 87.00 | 92.62 | 0.19 |
| 2 | 146.53 | 78.62 | 0.23 |
| 4 | 214.95 | 57.24 | 0.26 |
| 8 | 321.38 | 43.58 | 0.28 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 15.63 | 1.56, 3.21, 4.28, 4.62 | 0.53 | True |
| 1 | 15.60 | 1.53, 3.18, 4.24, 4.57 | 0.53 | True |
| 2 | 15.52 | 1.52, 3.17, 4.23, 4.56 | 0.52 | True |
| 3 | 15.51 | 1.52, 3.18, 4.24, 4.58 | 0.53 | True |

Median measured wall time **15.52 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.78 | 10,483.68 | 0.02 | 422,420.46 | zero cached tokens reported |
| 32768 | 3.02 | 10,848.31 | 0.02 | 1,564,851.96 | zero cached tokens reported |
| 65536 | 6.18 | 10,596.65 | 0.02 | 3,005,411.35 | zero cached tokens reported |
| 131072 | 13.04 | 10,051.36 | 0.02 | 5,487,857.98 | zero cached tokens reported |
| 262144 | 29.15 | 8,993.94 | 0.03 | 9,087,392.10 | zero cached tokens reported |
