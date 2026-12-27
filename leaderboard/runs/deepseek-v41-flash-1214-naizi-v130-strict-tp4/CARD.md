# DeepSeek-V4.1-Flash-1214-0104 · SparkModelBench

4x NVIDIA DGX Spark GB10 (512 GiB UMA, 2200 MHz capped) · NaiZi v1.3.0 --strict

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `621bdbf48c51`

Ranked Protocol 5 · varied decode · seed SHA-256 `3cbd5cca6b096d8b2575b8b7bcb919bbd673e964f722a82d7814c38c7c9d27ef`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.90 | 1330 |
| node-idempotency | True | True | 21.60 | 2030 |
| go-worker-pool | True | True | 153.70 | 9789 |
| go-transfer-ledger | True | True | 112.60 | 7554 |
| statement-redact | True | True | 229.00 | 17965 |
| stock-transfer | True | True | 6.80 | 444 |
| payment-recovery | True | True | 10.90 | 739 |
| ticket-routing | True | True | 3.90 | 259 |
| evidence-revisions | True | True | 3.50 | 280 |
| multilingual-evidence | True | True | 4.30 | 341 |
| long-context-retrieval | True | True | 3.20 | 126 |
| security-boundary | True | True | 7.50 | 565 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29500 | 3.65 | 0 | 128.29 |
| Long 32K doc | 31,430 | 0.55390 | 1.74 | 0 | 159.67 |
| Overall | 54,957 | 0.87117 | 2.39 | 0 | 287.95 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 110.57 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 11.79 |
| 32768 | 19,115 | 6/6 | 17.16 |
| 65536 | 38,155 | 6/6 | 31.16 |
| 131072 | 72,325 | 6/6 | 50.46 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 98.64 | 55.65 | 5394 | 5/5 |
| prose | 73.61 | 32.28 | 2522 | 5/5 |
| structured | 135.76 | 5.89 | 784 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 100.46 | 109.12 | 0.21 |
| 2 | 154.50 | 85.24 | 0.29 |
| 4 | 213.17 | 60.07 | 0.39 |
| 8 | 299.19 | 43.06 | 0.60 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 17.45 | 1.58, 2.15, 2.77, 3.39 | 1.63 | True |
| 1 | 16.58 | 1.58, 2.15, 2.78, 3.41 | 1.66 | True |
| 2 | 16.90 | 1.57, 2.16, 2.77, 3.40 | 1.65 | True |
| 3 | 15.99 | 1.57, 2.14, 2.76, 3.40 | 1.65 | True |

Median measured wall time **16.58 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.84 | 9,700.22 | 0.00 | 5,940,536.62 | zero cached tokens reported |
| 32768 | 2.86 | 11,468.30 | 0.00 | 13,451,559.93 | zero cached tokens reported |
| 65536 | 5.57 | 11,758.16 | 0.00 | 19,168,177.83 | zero cached tokens reported |
| 131072 | 11.09 | 11,823.89 | 0.01 | 20,579,682.84 | zero cached tokens reported |
| 262144 | 22.28 | 11,764.46 | 0.01 | 24,380,952.38 | zero cached tokens reported |
