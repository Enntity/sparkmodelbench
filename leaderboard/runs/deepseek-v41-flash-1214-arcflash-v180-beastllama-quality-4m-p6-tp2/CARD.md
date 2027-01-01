# DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), unlocked clocks, sparkgov v0.1.4 balanced --no-cpu + spark-low-latency + spark-pm-qos (15 us), vm.swappiness=1, vm.vfs_cache_pressure=200 · TensorFold zig-dsv41 (ArcFlash v1.8.0 @ 60b6017, ashhart/TensorFold @ 1ce28b96 + 333 patches 0001..0334 excl. 0293)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `974ee636f9ad`

Ranked Protocol 6 · varied decode · seed SHA-256 `7a1e6ced505cf90b74635727c34e218181224eb199ebe653fb12b4185991b14e`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 13.40 | 1040 |
| node-idempotency | True | True | 39.00 | 3089 |
| go-worker-pool | True | True | 282.60 | 17703 |
| go-transfer-ledger | True | True | 120.50 | 7237 |
| statement-redact | True | True | 232.00 | 16841 |
| stock-transfer | True | True | 6.00 | 432 |
| payment-recovery | True | True | 8.30 | 655 |
| ticket-routing | True | True | 3.10 | 183 |
| evidence-revisions | True | True | 3.70 | 295 |
| multilingual-evidence | True | True | 3.90 | 309 |
| long-context-retrieval | True | True | 5.20 | 126 |
| security-boundary | True | True | 10.10 | 614 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29885 | 3.67 | 0 | 31.04 |
| Long 32K doc | 31,430 | 0.55840 | 1.75 | 0 | 20.36 |
| Overall | 54,957 | 0.87538 | 2.40 | 0 | 51.40 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 88.69 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 12.54 |
| 32768 | 19,115 | 6/6 | 16.55 |
| 65536 | 38,155 | 6/6 | 23.45 |
| 131072 | 72,325 | 6/6 | 36.15 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 84.93 | 62.50 | 5283 | 5/5 |
| prose | 56.43 | 43.47 | 2405 | 5/5 |
| structured | 113.67 | 7.00 | 761 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 62.10 | 66.86 | 0.30 |
| 2 | 90.94 | 49.70 | 0.41 |
| 4 | 134.59 | 36.53 | 0.59 |
| 8 | 194.43 | 27.58 | 0.93 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 28.22 | 6.32, 6.56, 12.49, 8.62 | 0.98 | True |
| 1 | 29.05 | 6.30, 6.53, 12.37, 8.49 | 0.97 | True |
| 2 | 28.12 | 6.03, 6.23, 12.05, 8.20 | 0.95 | True |
| 3 | 27.32 | 6.01, 6.22, 11.95, 8.90 | 0.95 | True |

Median measured wall time **28.12 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.77 | 4,625.69 | 0.06 | 144,901.39 | zero cached tokens reported |
| 32768 | 5.94 | 5,513.76 | 0.06 | 554,675.33 | zero cached tokens reported |
| 65536 | 11.58 | 5,659.30 | 0.06 | 1,047,302.48 | zero cached tokens reported |
| 131072 | 23.21 | 5,647.97 | 0.07 | 1,990,251.61 | zero cached tokens reported |
| 262144 | 46.93 | 5,586.07 | 0.07 | 3,587,426.27 | zero cached tokens reported |
