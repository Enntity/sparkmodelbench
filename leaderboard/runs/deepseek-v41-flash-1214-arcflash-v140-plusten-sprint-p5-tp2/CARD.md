# DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), sparkgov v0.1.4 balanced --no-cpu + spark-low-latency + spark-pm-qos (15 us) · TensorFold zig-dsv41 (ArcFlash v1.4.0, ashhart/TensorFold @ 1ce28b9630b8 + patches 0001..0268)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `5d728152df6b`

Ranked Protocol 5 · varied decode · seed SHA-256 `a6756c41ec742cd723bc3ad47cc73392326b7805f4b72a017565c7a6eab5454d`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.60 | 926 |
| node-idempotency | True | True | 22.00 | 2153 |
| go-worker-pool | True | True | 151.10 | 11518 |
| go-transfer-ledger | True | True | 131.00 | 8821 |
| statement-redact | False | False | 249.90 | 21515 |
| stock-transfer | True | True | 4.90 | 426 |
| payment-recovery | True | True | 8.10 | 733 |
| ticket-routing | True | True | 2.80 | 183 |
| evidence-revisions | True | True | 2.90 | 262 |
| multilingual-evidence | True | True | 3.80 | 312 |
| long-context-retrieval | True | True | 4.30 | 127 |
| security-boundary | True | True | 11.30 | 817 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30574 | 3.69 | 0 | 29.49 |
| Long 32K doc | 31,430 | 0.56150 | 1.75 | 0 | 18.60 |
| Overall | 54,957 | 0.88011 | 2.41 | 0 | 48.09 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 75.87 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 9.86 |
| 32768 | 19,115 | 6/6 | 12.84 |
| 65536 | 38,155 | 6/6 | 21.23 |
| 131072 | 72,325 | 6/6 | 31.94 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 103.32 | 47.92 | 4611 | 5/5 |
| prose | 66.14 | 27.84 | 1732 | 5/5 |
| structured | 134.85 | 5.88 | 763 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 66.99 | 72.46 | 0.30 |
| 2 | 103.06 | 56.57 | 0.38 |
| 4 | 150.19 | 42.41 | 0.56 |
| 8 | 197.16 | 27.53 | 0.92 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 24.28 | 5.07, 4.58, 9.98, 5.77 | 1.50 | True |
| 1 | 23.81 | 5.05, 4.55, 9.93, 5.73 | 1.49 | True |
| 2 | 24.09 | 5.05, 4.54, 9.90, 5.70 | 1.50 | True |
| 3 | 23.67 | 5.05, 4.54, 9.88, 5.70 | 1.49 | True |

Median measured wall time **23.81 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.75 | 4,693.39 | 0.18 | 44,788.03 | zero cached tokens reported |
| 32768 | 5.41 | 6,059.44 | 0.19 | 170,485.53 | zero cached tokens reported |
| 65536 | 10.24 | 6,399.83 | 0.20 | 335,865.03 | zero cached tokens reported |
| 131072 | 20.34 | 6,445.78 | 0.20 | 638,998.44 | zero cached tokens reported |
| 262144 | 41.61 | 6,300.20 | 0.23 | 1,140,078.72 | zero cached tokens reported |
