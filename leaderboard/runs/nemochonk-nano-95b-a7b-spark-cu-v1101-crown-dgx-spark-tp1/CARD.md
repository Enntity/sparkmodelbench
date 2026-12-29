# NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04.5 LTS, driver 580.178.04, Enntity/sparkgov 0.1.4 (balanced dynamic boost, 2205 MHz fail-safe floor) · andginja/spark.cu v11.0.1 (506d72ad78427a4163cdb1e8ccb991e1b9719f92, preset v11-crown, --no-global-sam)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `c40a620422b4`

Ranked Protocol 5 · varied decode · seed SHA-256 `eef77511b1aba6f8d31101944e012601613ceb95dc1d07ebb8312f08ff335fb4`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 8.20 | 838 |
| node-idempotency | True | True | 14.80 | 1618 |
| go-worker-pool | True | True | 113.60 | 7890 |
| go-transfer-ledger | True | True | 98.10 | 7366 |
| statement-redact | True | True | 73.80 | 6549 |
| stock-transfer | True | True | 2.40 | 213 |
| payment-recovery | True | True | 5.00 | 449 |
| ticket-routing | True | True | 1.60 | 131 |
| evidence-revisions | True | True | 2.00 | 193 |
| multilingual-evidence | True | True | 2.20 | 199 |
| long-context-retrieval | True | True | 2.40 | 77 |
| security-boundary | True | True | 3.40 | 310 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.46271 | 4.32 | 0 | 11.29 |
| Long 32K doc | 29,673 | 0.65730 | 1.93 | 0 | 7.72 |
| Overall | 52,384 | 1.00649 | 2.74 | 0 | 19.01 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 58.87 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 5.30 |
| 32768 | 19,100 | 6/6 | 7.57 |
| 65536 | 38,140 | 6/6 | 12.96 |
| 131072 | 72,310 | 6/6 | 33.04 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 121.82 | 26.78 | 3133 | 5/5 |
| prose | 94.47 | 22.00 | 2222 | 5/5 |
| structured | 232.34 | 4.54 | 1009 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 106.61 | 113.72 | 0.15 |
| 2 | 142.24 | 77.10 | 0.17 |
| 4 | 245.04 | 65.89 | 0.19 |
| 8 | 350.54 | 46.33 | 0.25 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 14.54 | 6.22, 5.22, 4.25, 3.25 | 0.04 | True |
| 1 | 14.35 | 6.21, 5.21, 4.24, 3.24 | 0.04 | True |
| 2 | 14.54 | 6.23, 5.23, 4.26, 3.26 | 0.04 | True |
| 3 | 14.22 | 6.24, 5.24, 4.26, 3.26 | 0.04 | True |

Median measured wall time **14.35 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.81 | 10,065.65 | 0.01 | 1,536,960.60 | zero cached tokens reported |
| 32768 | 2.94 | 11,133.60 | 0.01 | 4,280,041.80 | zero cached tokens reported |
| 65536 | 6.00 | 10,915.62 | 0.01 | 5,274,527.16 | zero cached tokens reported |
| 131072 | 12.58 | 10,419.84 | 0.01 | 8,646,480.64 | zero cached tokens reported |
| 262144 | 28.95 | 9,056.36 | 0.03 | 9,481,824.43 | zero cached tokens reported |
