# DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), sparkgov v0.1.4 balanced --no-cpu + spark-low-latency + spark-pm-qos (15 us), vm.swappiness=1, vm.vfs_cache_pressure=200 · TensorFold zig-dsv41 (ArcFlash v1.8.0, ashhart/TensorFold @ 1ce28b9630b8 + 328 patches 0001..0329 excl. 0293)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `7478a6401f8d`

Ranked Protocol 6 · varied decode · seed SHA-256 `8e3b0c596f53dc195ac6091b36aa23f075bfe7061e48cbfb7d341d2fc1228b58`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 9.70 | 926 |
| node-idempotency | True | True | 21.40 | 2171 |
| go-worker-pool | True | True | 189.10 | 16166 |
| go-transfer-ledger | True | True | 118.70 | 8941 |
| statement-redact | True | True | 221.60 | 21028 |
| stock-transfer | True | True | 4.80 | 427 |
| payment-recovery | True | True | 7.20 | 726 |
| ticket-routing | True | True | 2.80 | 183 |
| evidence-revisions | True | True | 2.70 | 262 |
| multilingual-evidence | True | True | 3.30 | 312 |
| long-context-retrieval | True | True | 3.90 | 127 |
| security-boundary | True | True | 8.40 | 629 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30574 | 3.69 | 0 | 28.40 |
| Long 32K doc | 31,430 | 0.56150 | 1.75 | 0 | 18.32 |
| Overall | 54,957 | 0.88011 | 2.41 | 0 | 46.72 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 73.51 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 9.52 |
| 32768 | 19,115 | 6/6 | 12.09 |
| 65536 | 38,155 | 6/6 | 20.41 |
| 131072 | 72,325 | 6/6 | 31.49 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 107.02 | 49.01 | 4912 | 4/5 |
| prose | 71.50 | 24.30 | 1718 | 5/5 |
| structured | 136.07 | 6.02 | 780 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 79.38 | 86.83 | 0.29 |
| 2 | 114.24 | 63.07 | 0.38 |
| 4 | 159.24 | 45.31 | 0.55 |
| 8 | 213.92 | 30.19 | 0.91 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 22.18 | 4.71, 4.19, 8.83, 5.01 | 1.26 | True |
| 1 | 21.72 | 4.57, 4.03, 8.59, 4.79 | 1.24 | True |
| 2 | 21.16 | 4.59, 4.06, 8.64, 4.84 | 1.22 | True |
| 3 | 21.89 | 4.56, 4.03, 8.61, 4.80 | 1.24 | True |

Median measured wall time **21.72 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.41 | 5,796.60 | 0.04 | 180,349.16 | zero cached tokens reported |
| 32768 | 4.83 | 6,777.51 | 0.05 | 661,351.85 | zero cached tokens reported |
| 65536 | 9.47 | 6,919.58 | 0.05 | 1,298,359.62 | zero cached tokens reported |
| 131072 | 19.00 | 6,899.63 | 0.05 | 2,422,190.60 | zero cached tokens reported |
| 262144 | 38.72 | 6,769.73 | 0.06 | 4,431,177.00 | zero cached tokens reported |
