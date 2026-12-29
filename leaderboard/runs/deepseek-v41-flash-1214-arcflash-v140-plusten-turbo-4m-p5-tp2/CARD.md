# DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), sparkgov v0.1.4 balanced --no-cpu + spark-low-latency + spark-pm-qos (15 us) · TensorFold zig-dsv41 (ArcFlash v1.4.0, ashhart/TensorFold @ 1ce28b9630b8 + patches 0001..0268)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `5d728152df6b`

Ranked Protocol 5 · varied decode · seed SHA-256 `8c143cf312fbec25c1449c9d703792842c52b138e99b15b6ce98b5ee7b2bb12d`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.20 | 916 |
| node-idempotency | True | True | 21.80 | 2150 |
| go-worker-pool | True | True | 155.20 | 12653 |
| go-transfer-ledger | True | True | 86.40 | 6154 |
| statement-redact | True | True | 294.10 | 26444 |
| stock-transfer | True | True | 5.00 | 427 |
| payment-recovery | True | True | 8.00 | 726 |
| ticket-routing | True | True | 2.90 | 183 |
| evidence-revisions | True | True | 2.90 | 262 |
| multilingual-evidence | True | True | 3.70 | 312 |
| long-context-retrieval | True | True | 4.20 | 127 |
| security-boundary | True | True | 8.90 | 629 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30574 | 3.69 | 0 | 29.56 |
| Long 32K doc | 31,430 | 0.56249 | 1.75 | 0 | 18.50 |
| Overall | 54,957 | 0.88067 | 2.41 | 0 | 48.06 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 76.80 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 9.28 |
| 32768 | 19,115 | 6/6 | 13.29 |
| 65536 | 38,155 | 6/6 | 21.62 |
| 131072 | 72,325 | 6/6 | 32.61 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 102.12 | 57.00 | 6338 | 5/5 |
| prose | 65.06 | 25.49 | 1703 | 5/5 |
| structured | 134.68 | 5.79 | 741 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 67.39 | 73.11 | 0.30 |
| 2 | 103.13 | 58.00 | 0.38 |
| 4 | 148.68 | 41.67 | 0.56 |
| 8 | 193.55 | 27.32 | 0.92 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 24.80 | 5.45, 7.67, 8.48, 9.24 | 1.48 | True |
| 1 | 24.66 | 5.35, 7.54, 8.33, 9.09 | 1.46 | True |
| 2 | 24.24 | 5.36, 7.55, 8.33, 9.07 | 1.49 | True |
| 3 | 24.54 | 5.34, 7.54, 8.33, 9.09 | 1.49 | True |

Median measured wall time **24.54 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.61 | 5,071.40 | 0.18 | 44,674.70 | zero cached tokens reported |
| 32768 | 5.33 | 6,153.94 | 0.19 | 169,503.10 | zero cached tokens reported |
| 65536 | 10.32 | 6,349.13 | 0.20 | 327,146.75 | zero cached tokens reported |
| 131072 | 20.66 | 6,344.72 | 0.21 | 617,754.21 | zero cached tokens reported |
| 262144 | 42.48 | 6,171.22 | 0.23 | 1,129,901.81 | zero cached tokens reported |
