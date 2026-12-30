# sparkchonk-nano · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified, Ubuntu 24.04.5, driver 580.196.07, dynamic sparkgov, uncapped) · SparkChonk 0.8.3 (strict) @ 5bdf7d013ce708a72ccc8ab86743e404894ae49d, Enntity/atlas faf00e363ea44d8bd4ac9a2f4fab28107029d432

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ec42470de920`

Ranked Protocol 6 · varied decode · seed SHA-256 `81c138c8cad5567576cc5f94ca124ba7b6f54148fb3cbb9b8b8a579b834060c5`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.90 | 723 |
| node-idempotency | True | True | 32.10 | 2020 |
| go-worker-pool | False | False | 323.50 | 10227 |
| go-transfer-ledger | True | True | 149.40 | 5612 |
| statement-redact | True | True | 121.10 | 5260 |
| stock-transfer | True | True | 3.80 | 190 |
| payment-recovery | True | True | 9.30 | 509 |
| ticket-routing | True | True | 5.00 | 251 |
| evidence-revisions | True | True | 3.90 | 212 |
| multilingual-evidence | True | True | 4.70 | 248 |
| long-context-retrieval | True | True | 5.10 | 84 |
| security-boundary | True | True | 12.00 | 610 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.44846 | 4.26 | 0 | 14.62 |
| Long 32K doc | 29,673 | 0.64609 | 1.91 | 0 | 8.14 |
| Overall | 52,384 | 0.99396 | 2.70 | 0 | 22.76 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 226.01 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 18.46 |
| 32768 | 19,100 | 6/6 | 33.44 |
| 65536 | 38,140 | 6/6 | 61.17 |
| 131072 | 72,310 | 6/6 | 112.94 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 56.94 | 90.93 | 5171 | 5/5 |
| prose | 47.85 | 49.26 | 2331 | 5/5 |
| structured | 132.81 | 7.81 | 1005 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 43.49 | 45.33 | 0.25 |
| 2 | 76.45 | 41.52 | 0.31 |
| 4 | 129.29 | 34.08 | 0.36 |
| 8 | 208.92 | 27.96 | 0.51 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 32.59 | 3.75, 9.42, 13.07, 15.25 | 0.96 | True |
| 1 | 32.69 | 3.72, 9.39, 13.08, 15.25 | 0.97 | True |
| 2 | 32.78 | 3.72, 9.39, 13.06, 15.21 | 0.97 | True |
| 3 | 32.58 | 3.68, 9.28, 12.87, 15.00 | 0.95 | True |

Median measured wall time **32.69 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.97 | 4,154.85 | 0.04 | 206,243.71 | zero cached tokens reported |
| 32768 | 7.56 | 4,335.66 | 0.04 | 787,976.43 | zero cached tokens reported |
| 65536 | 15.57 | 4,210.21 | 0.04 | 1,494,311.06 | zero cached tokens reported |
| 131072 | 33.68 | 3,891.74 | 0.05 | 2,744,963.35 | zero cached tokens reported |
| 262144 | 80.46 | 3,258.22 | 0.05 | 5,320,128.26 | zero cached tokens reported |
