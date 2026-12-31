# NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04.5 LTS, driver 580.178.04, Enntity/sparkgov 0.1.4 (balanced dynamic boost, 2205 MHz fail-safe floor) · andginja/spark.cu v12.1.0 (ce4cc041aa8fcee23af9f8697702a3d0f4de0225, preset v12-crown)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `bee2ebe57a43`

Ranked Protocol 6 · varied decode · seed SHA-256 `529ebe374881bd9c08c85eba8a600d9d9dce9a10c6263b9da998c7535e3735d3`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.40 | 1024 |
| node-idempotency | True | True | 14.90 | 1544 |
| go-worker-pool | True | True | 119.20 | 7769 |
| go-transfer-ledger | True | True | 98.50 | 6973 |
| statement-redact | True | True | 61.80 | 4982 |
| stock-transfer | True | True | 2.30 | 196 |
| payment-recovery | True | True | 6.10 | 542 |
| ticket-routing | True | True | 1.90 | 142 |
| evidence-revisions | True | True | 2.00 | 188 |
| multilingual-evidence | True | True | 2.00 | 197 |
| long-context-retrieval | True | True | 2.20 | 73 |
| security-boundary | True | True | 4.60 | 400 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45953 | 4.30 | 0 | 11.30 |
| Long 32K doc | 29,673 | 0.65741 | 1.93 | 0 | 7.65 |
| Overall | 52,384 | 1.00517 | 2.73 | 0 | 18.95 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 57.39 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 5.22 |
| 32768 | 19,100 | 6/6 | 7.36 |
| 65536 | 38,140 | 6/6 | 12.63 |
| 131072 | 72,310 | 6/6 | 32.18 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 115.19 | 27.85 | 3191 | 5/5 |
| prose | 88.65 | 23.38 | 2225 | 5/5 |
| structured | 265.33 | 3.99 | 1001 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 106.20 | 113.11 | 0.15 |
| 2 | 154.95 | 82.69 | 0.16 |
| 4 | 244.40 | 64.71 | 0.19 |
| 8 | 362.74 | 47.66 | 0.25 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 14.23 | 6.01, 5.00, 4.03, 3.03 | 0.04 | True |
| 1 | 14.38 | 6.02, 5.02, 4.05, 3.05 | 0.04 | True |
| 2 | 14.31 | 6.00, 5.00, 4.03, 3.03 | 0.04 | True |
| 3 | 14.24 | 5.99, 4.99, 4.02, 3.02 | 0.04 | True |

Median measured wall time **14.31 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.78 | 10,454.33 | 0.01 | 1,562,762.30 | zero cached tokens reported |
| 32768 | 2.94 | 11,164.46 | 0.01 | 3,869,169.91 | zero cached tokens reported |
| 65536 | 5.95 | 11,008.85 | 0.01 | 5,428,760.77 | zero cached tokens reported |
| 131072 | 12.31 | 10,649.31 | 0.02 | 7,720,563.12 | zero cached tokens reported |
| 262144 | 28.46 | 9,209.22 | 0.03 | 9,317,693.89 | zero cached tokens reported |
