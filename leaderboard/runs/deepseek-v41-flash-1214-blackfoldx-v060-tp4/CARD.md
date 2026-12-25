# DeepSeek-V4.1-Flash-1214-BLACKFOLDX · SparkModelBench

4x NVIDIA DGX Spark (GB10 sm_121a, 128 GiB unified LPDDR5X each, 512 GiB total; kernel 6.17.0-1021-nvidia, driver 580.159.03) · BLACKFOLDX (blackfold.cpp v0.6.0-dsv41, C++20 / CUDA 13.0 sm_121a, blackfold-router + blackfold-worker --arch dsv41)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `blackfoldx-dsv41-tp4-v060-stock` · suite `29e8cdfa6115`

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29621 | 3.66 | 0 | 25.58 |
| Long 32K doc | 31,430 | 0.55576 | 1.74 | 0 | 20.30 |
| Overall | 54,957 | 0.87274 | 2.39 | 0 | 45.88 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 157.39 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 16.19 |
| 32768 | 19,115 | 6/6 | 25.20 |
| 65536 | 38,155 | 6/6 | 41.87 |
| 131072 | 72,325 | 6/6 | 74.13 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 96.91 | 55.51 | 5349 | 5/5 |
| prose | 64.54 | 28.65 | 1828 | 5/5 |
| structured | 129.47 | 5.53 | 683 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 71.55 | 78.47 | 0.33 |
| 2 | 98.67 | 53.06 | 0.48 |
| 4 | 121.84 | 34.54 | 0.77 |
| 8 | 137.03 | 19.55 | 1.41 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 24.71 | 2.40, 4.20, 6.12, 8.11 | 0.78 | True |
| 1 | 24.98 | 2.32, 4.13, 6.03, 8.00 | 0.78 | True |
| 2 | 24.72 | 2.35, 4.14, 6.03, 8.01 | 0.79 | True |
| 3 | 24.35 | 2.33, 4.11, 6.00, 7.97 | 0.77 | True |

Median measured wall time **24.72 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.30 | 6,278.46 | 0.00 | 4,237,972.06 | zero cached tokens reported |
| 32768 | 4.59 | 7,138.67 | 0.00 | 13,855,391.12 | zero cached tokens reported |
| 65536 | 9.16 | 7,154.14 | 0.00 | 22,505,494.50 | zero cached tokens reported |
| 131072 | 19.26 | 6,806.36 | 0.00 | 34,952,533.33 | zero cached tokens reported |
| 262144 | 40.64 | 6,450.83 | 0.01 | 45,369,331.95 | zero cached tokens reported |
