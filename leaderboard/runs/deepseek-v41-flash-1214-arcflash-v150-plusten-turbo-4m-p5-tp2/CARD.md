# DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), sparkgov v0.1.4 balanced --no-cpu + spark-low-latency + spark-pm-qos (15 us) · TensorFold zig-dsv41 (ArcFlash v1.5.0, ashhart/TensorFold @ 1ce28b9630b8 + patches 0001..0277)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `5d728152df6b`

Ranked Protocol 5 · varied decode · seed SHA-256 `c6a8477f5c54642c33515a69663d00c6399b4ab85d50b1c46ab12d953d590073`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.00 | 916 |
| node-idempotency | True | True | 21.10 | 2094 |
| go-worker-pool | True | True | 140.10 | 9270 |
| go-transfer-ledger | True | True | 102.30 | 7272 |
| statement-redact | True | True | 266.40 | 21765 |
| stock-transfer | True | True | 4.90 | 427 |
| payment-recovery | True | True | 8.00 | 733 |
| ticket-routing | True | True | 2.80 | 183 |
| evidence-revisions | True | True | 2.80 | 262 |
| multilingual-evidence | True | True | 3.70 | 312 |
| long-context-retrieval | True | True | 4.00 | 127 |
| security-boundary | True | True | 8.70 | 629 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30574 | 3.69 | 0 | 29.18 |
| Long 32K doc | 31,430 | 0.56249 | 1.75 | 0 | 18.16 |
| Overall | 54,957 | 0.88067 | 2.41 | 0 | 47.34 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 75.28 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 8.99 |
| 32768 | 19,115 | 6/6 | 12.86 |
| 65536 | 38,155 | 6/6 | 20.92 |
| 131072 | 72,325 | 6/6 | 32.51 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 102.18 | 48.42 | 4918 | 5/5 |
| prose | 67.99 | 26.01 | 1749 | 5/5 |
| structured | 140.79 | 6.03 | 811 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 69.00 | 74.64 | 0.29 |
| 2 | 101.43 | 57.91 | 0.38 |
| 4 | 154.65 | 42.98 | 0.56 |
| 8 | 203.57 | 28.83 | 0.91 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 23.68 | 5.28, 7.41, 8.14, 8.83 | 1.43 | True |
| 1 | 23.43 | 5.18, 7.27, 7.99, 8.68 | 1.43 | True |
| 2 | 23.89 | 5.18, 7.26, 7.97, 8.64 | 1.42 | True |
| 3 | 23.55 | 5.19, 7.27, 7.98, 8.68 | 1.42 | True |

Median measured wall time **23.55 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.55 | 5,286.43 | 0.09 | 88,366.32 | zero cached tokens reported |
| 32768 | 5.12 | 6,405.96 | 0.10 | 329,442.52 | zero cached tokens reported |
| 65536 | 9.90 | 6,620.36 | 0.10 | 640,043.75 | zero cached tokens reported |
| 131072 | 19.72 | 6,647.39 | 0.10 | 1,247,010.25 | zero cached tokens reported |
| 262144 | 40.23 | 6,516.33 | 0.12 | 2,282,271.62 | zero cached tokens reported |
