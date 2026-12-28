# DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), sparkgov v0.1.4 balanced --no-cpu + spark-low-latency + spark-pm-qos (15 us) · TensorFold zig-dsv41 (ArcFlash v1.6.0, ashhart/TensorFold @ 1ce28b9630b8 + patches 0001..0283)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `5d728152df6b`

Ranked Protocol 5 · varied decode · seed SHA-256 `d0e1ff102be0a4a2f03c409e8966aa611af32640e56e70c80a239b7af118c923`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.10 | 916 |
| node-idempotency | True | True | 21.50 | 2171 |
| go-worker-pool | True | True | 166.90 | 12301 |
| go-transfer-ledger | True | True | 119.00 | 8919 |
| statement-redact | True | True | 227.90 | 18595 |
| stock-transfer | True | True | 4.80 | 427 |
| payment-recovery | True | True | 8.00 | 726 |
| ticket-routing | True | True | 2.80 | 183 |
| evidence-revisions | True | True | 2.80 | 262 |
| multilingual-evidence | True | True | 3.70 | 312 |
| long-context-retrieval | True | True | 4.10 | 127 |
| security-boundary | True | True | 8.70 | 629 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30574 | 3.69 | 0 | 29.15 |
| Long 32K doc | 31,430 | 0.56150 | 1.75 | 0 | 18.44 |
| Overall | 54,957 | 0.88011 | 2.41 | 0 | 47.59 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 77.97 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 9.55 |
| 32768 | 19,115 | 6/6 | 12.40 |
| 65536 | 38,155 | 6/6 | 21.44 |
| 131072 | 72,325 | 6/6 | 34.58 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 100.87 | 52.98 | 5344 | 5/5 |
| prose | 68.44 | 26.11 | 1724 | 5/5 |
| structured | 140.22 | 5.62 | 759 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 75.33 | 82.17 | 0.30 |
| 2 | 103.66 | 57.67 | 0.39 |
| 4 | 151.98 | 43.26 | 0.56 |
| 8 | 206.08 | 28.80 | 0.93 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 23.34 | 4.89, 4.38, 9.55, 5.45 | 1.44 | True |
| 1 | 23.11 | 4.85, 4.33, 9.42, 5.36 | 1.44 | True |
| 2 | 23.57 | 4.85, 4.33, 9.42, 5.36 | 1.44 | True |
| 3 | 23.04 | 4.84, 4.31, 9.40, 5.34 | 1.44 | True |

Median measured wall time **23.11 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.68 | 4,866.66 | 0.05 | 178,459.39 | zero cached tokens reported |
| 32768 | 5.12 | 6,394.11 | 0.05 | 654,548.36 | zero cached tokens reported |
| 65536 | 9.81 | 6,678.02 | 0.05 | 1,235,223.16 | zero cached tokens reported |
| 131072 | 19.25 | 6,809.55 | 0.05 | 2,410,829.90 | zero cached tokens reported |
| 262144 | 39.09 | 6,705.39 | 0.06 | 4,310,799.03 | zero cached tokens reported |
