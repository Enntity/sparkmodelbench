# DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), sparkgov v0.1.4 balanced --no-cpu + spark-low-latency + spark-pm-qos (15 us) · TensorFold zig-dsv41 (ArcFlash v1.3.0, ashhart/TensorFold @ 1ce28b9630b8 + patches 0001..0260)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `37fb27adbbcf`

Ranked Protocol 5 · varied decode · seed SHA-256 `e1446b82952eb9673f98ac7f66fc88a51caf02e5764f618fab93bbd0380c2120`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.20 | 930 |
| node-idempotency | True | True | 22.90 | 2074 |
| go-worker-pool | True | True | 168.00 | 12070 |
| go-transfer-ledger | True | True | 104.60 | 7301 |
| statement-redact | False | False | 212.90 | 16757 |
| stock-transfer | True | True | 5.10 | 426 |
| payment-recovery | True | True | 8.30 | 733 |
| ticket-routing | True | True | 3.10 | 183 |
| evidence-revisions | True | True | 3.10 | 262 |
| multilingual-evidence | True | True | 4.00 | 312 |
| long-context-retrieval | True | True | 4.70 | 127 |
| security-boundary | True | True | 11.90 | 818 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30574 | 3.69 | 0 | 30.60 |
| Long 32K doc | 31,430 | 0.56150 | 1.75 | 0 | 18.93 |
| Overall | 54,957 | 0.88011 | 2.41 | 0 | 49.53 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 77.57 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 10.02 |
| 32768 | 19,115 | 6/6 | 13.19 |
| 65536 | 38,155 | 6/6 | 21.68 |
| 131072 | 72,325 | 6/6 | 32.68 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 98.06 | 56.15 | 5644 | 5/5 |
| prose | 62.91 | 28.20 | 1799 | 5/5 |
| structured | 132.14 | 6.02 | 770 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 65.81 | 71.55 | 0.31 |
| 2 | 101.24 | 55.33 | 0.40 |
| 4 | 147.32 | 40.44 | 0.58 |
| 8 | 187.44 | 27.02 | 1.16 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 24.29 | 5.19, 4.70, 10.21, 5.94 | 1.52 | True |
| 1 | 24.98 | 5.36, 4.87, 10.31, 6.08 | 1.52 | True |
| 2 | 24.80 | 5.15, 4.66, 10.11, 5.87 | 1.51 | True |
| 3 | 24.06 | 5.13, 4.62, 10.07, 5.84 | 1.51 | True |

Median measured wall time **24.80 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.79 | 4,579.47 | 0.21 | 39,460.88 | zero cached tokens reported |
| 32768 | 5.47 | 5,990.70 | 0.23 | 139,832.21 | zero cached tokens reported |
| 65536 | 10.42 | 6,289.98 | 0.23 | 280,353.52 | zero cached tokens reported |
| 131072 | 20.70 | 6,332.86 | 0.26 | 507,592.28 | zero cached tokens reported |
| 262144 | 42.30 | 6,196.68 | 0.30 | 876,047.25 | zero cached tokens reported |
