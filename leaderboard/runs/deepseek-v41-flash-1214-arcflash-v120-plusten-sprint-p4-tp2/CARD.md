# DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), stock unlocked GPU clocks, sparkgov v0.1.4 performance --no-cpu + host low-latency tuning (NVMe APST off, 15 us PM QoS) · TensorFold zig-dsv41 (wojo/ArcFlash-DSV41-1214-4M-2x-Spark v1.2.0 @ 403d8660a2f1, 0001..0220)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `7a75b800f0b0`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.40 | 926 |
| node-idempotency | True | True | 23.40 | 2227 |
| go-worker-pool | True | True | 122.70 | 9090 |
| go-transfer-ledger | True | True | 108.40 | 6812 |
| statement-redact | True | True | 254.50 | 21677 |
| stock-transfer | True | True | 5.10 | 426 |
| payment-recovery | True | True | 8.20 | 733 |
| ticket-routing | True | True | 3.00 | 181 |
| evidence-revisions | True | True | 3.00 | 262 |
| multilingual-evidence | True | True | 3.90 | 312 |
| long-context-retrieval | True | True | 4.70 | 132 |
| security-boundary | True | True | 6.80 | 432 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30574 | 3.69 | 0 | 32.69 |
| Long 32K doc | 31,430 | 0.56249 | 1.75 | 0 | 19.86 |
| Overall | 54,957 | 0.88067 | 2.41 | 0 | 52.55 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 85.56 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 9.99 |
| 32768 | 19,115 | 6/6 | 13.58 |
| 65536 | 38,155 | 6/6 | 24.00 |
| 131072 | 72,325 | 6/6 | 37.99 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 97.82 | 50.20 | 4818 | 5/5 |
| prose | 61.70 | 29.27 | 1784 | 5/5 |
| structured | 137.26 | 5.47 | 705 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 67.78 | 74.25 | 0.34 |
| 2 | 96.94 | 54.43 | 0.53 |
| 4 | 134.85 | 39.61 | 0.83 |
| 8 | 180.29 | 26.34 | 1.44 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 29.82 | 3.47, 13.55, 17.83, 6.98 | 0.40 | True |
| 1 | 29.23 | 3.10, 13.18, 17.39, 6.63 | 0.41 | True |
| 2 | 29.25 | 3.13, 13.08, 17.33, 6.56 | 0.40 | True |
| 3 | 29.56 | 3.11, 12.95, 17.19, 6.46 | 0.41 | True |

Median measured wall time **29.25 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.80 | 4,560.50 | 0.20 | 40,742.84 | zero cached tokens reported |
| 32768 | 5.95 | 5,504.11 | 0.22 | 148,078.52 | zero cached tokens reported |
| 65536 | 11.56 | 5,669.52 | 0.23 | 284,581.55 | zero cached tokens reported |
| 131072 | 23.25 | 5,636.86 | 0.26 | 510,097.10 | zero cached tokens reported |
| 262144 | 47.37 | 5,534.30 | 0.28 | 936,576.44 | zero cached tokens reported |
