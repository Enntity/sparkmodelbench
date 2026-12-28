# DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), sparkgov v0.1.4 balanced --no-cpu + spark-low-latency + spark-pm-qos (15 us) · TensorFold zig-dsv41 (ArcFlash v1.5.0, ashhart/TensorFold @ 1ce28b9630b8 + patches 0001..0277)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `5d728152df6b`

Ranked Protocol 5 · varied decode · seed SHA-256 `a294d9410e8090efd49e787edd045c1c7e4afd7f21478a8c728786de991d12ed`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 9.90 | 916 |
| node-idempotency | True | True | 21.90 | 2225 |
| go-worker-pool | True | True | 138.50 | 9833 |
| go-transfer-ledger | True | True | 84.00 | 5997 |
| statement-redact | True | True | 246.30 | 20389 |
| stock-transfer | True | True | 5.00 | 427 |
| payment-recovery | True | True | 8.00 | 733 |
| ticket-routing | True | True | 2.80 | 183 |
| evidence-revisions | True | True | 2.80 | 262 |
| multilingual-evidence | True | True | 3.60 | 312 |
| long-context-retrieval | True | True | 4.20 | 127 |
| security-boundary | True | True | 8.70 | 629 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30574 | 3.69 | 0 | 29.18 |
| Long 32K doc | 31,430 | 0.56150 | 1.75 | 0 | 18.33 |
| Overall | 54,957 | 0.88011 | 2.41 | 0 | 47.51 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 75.41 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 9.58 |
| 32768 | 19,115 | 6/6 | 12.47 |
| 65536 | 38,155 | 6/6 | 21.04 |
| 131072 | 72,325 | 6/6 | 32.32 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 105.42 | 52.70 | 5623 | 4/5 |
| prose | 66.84 | 28.55 | 1912 | 5/5 |
| structured | 138.48 | 5.93 | 785 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 69.11 | 74.82 | 0.29 |
| 2 | 109.77 | 60.60 | 0.38 |
| 4 | 152.54 | 42.34 | 0.56 |
| 8 | 204.06 | 28.47 | 0.91 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 23.02 | 4.91, 4.41, 9.59, 5.49 | 1.45 | True |
| 1 | 23.07 | 4.87, 4.35, 9.49, 5.42 | 1.44 | True |
| 2 | 23.13 | 4.87, 4.36, 9.49, 5.41 | 1.45 | True |
| 3 | 22.86 | 4.86, 4.35, 9.49, 5.39 | 1.45 | True |

Median measured wall time **23.07 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.75 | 4,674.30 | 0.09 | 88,091.71 | zero cached tokens reported |
| 32768 | 5.15 | 6,362.24 | 0.10 | 336,918.30 | zero cached tokens reported |
| 65536 | 9.81 | 6,681.83 | 0.10 | 644,906.07 | zero cached tokens reported |
| 131072 | 19.40 | 6,755.55 | 0.10 | 1,259,205.89 | zero cached tokens reported |
| 262144 | 39.27 | 6,674.55 | 0.11 | 2,303,550.09 | zero cached tokens reported |
