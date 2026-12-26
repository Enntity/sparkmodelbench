# DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), sparkgov v0.1.4 balanced --no-cpu + spark-low-latency + spark-pm-qos (15 us) · TensorFold zig-dsv41 (ArcFlash v1.3.0, ashhart/TensorFold @ 1ce28b9630b8 + patches 0001..0260)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `37fb27adbbcf`

Ranked Protocol 5 · varied decode · seed SHA-256 `1fe9c0f4b1eef6e79f4f30d4d9dc675d31777769c1151fb9b2881d3facea5a83`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.60 | 930 |
| node-idempotency | True | True | 24.20 | 2222 |
| go-worker-pool | True | True | 146.30 | 11489 |
| go-transfer-ledger | True | True | 97.10 | 6451 |
| statement-redact | False | False | 301.50 | 13915 |
| stock-transfer | True | True | 5.20 | 426 |
| payment-recovery | True | True | 8.40 | 733 |
| ticket-routing | True | True | 3.10 | 183 |
| evidence-revisions | True | True | 3.00 | 262 |
| multilingual-evidence | True | True | 3.90 | 312 |
| long-context-retrieval | True | True | 4.40 | 127 |
| security-boundary | True | True | 11.90 | 818 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30574 | 3.69 | 0 | 30.69 |
| Long 32K doc | 31,430 | 0.56249 | 1.75 | 0 | 18.79 |
| Overall | 54,957 | 0.88067 | 2.41 | 0 | 49.48 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 79.51 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 9.60 |
| 32768 | 19,115 | 6/6 | 13.81 |
| 65536 | 38,155 | 6/6 | 22.73 |
| 131072 | 72,325 | 6/6 | 33.37 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 97.09 | 55.27 | 5122 | 5/5 |
| prose | 62.81 | 24.37 | 1497 | 5/5 |
| structured | 132.00 | 6.07 | 763 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 64.30 | 70.07 | 0.32 |
| 2 | 101.20 | 54.90 | 0.41 |
| 4 | 140.93 | 40.21 | 0.69 |
| 8 | 191.89 | 27.35 | 1.17 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 24.69 | 5.54, 7.81, 8.62, 9.38 | 1.50 | True |
| 1 | 24.89 | 5.48, 7.69, 8.51, 9.29 | 1.50 | True |
| 2 | 24.92 | 5.47, 7.71, 8.52, 9.29 | 1.52 | True |
| 3 | 24.73 | 5.48, 7.71, 8.52, 9.30 | 1.51 | True |

Median measured wall time **24.89 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.67 | 4,893.34 | 0.21 | 39,235.97 | zero cached tokens reported |
| 32768 | 5.43 | 6,038.97 | 0.23 | 143,172.98 | zero cached tokens reported |
| 65536 | 10.50 | 6,238.86 | 0.24 | 270,400.96 | zero cached tokens reported |
| 131072 | 21.07 | 6,220.55 | 0.27 | 486,354.31 | zero cached tokens reported |
| 262144 | 43.28 | 6,056.18 | 0.30 | 864,947.62 | zero cached tokens reported |
