# Inkling-2-Mini · SparkModelBench

1x NVIDIA DGX Spark GB10, 128 GB unified · Projected Far v3 (SGLang), loopback streaming relay, isolated quality judge

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `f15d5a4014d9`

Ranked Protocol 6 · varied decode · seed SHA-256 `0b555b1627e3ffceebed6744c351a54dbe0bc8ffb23a69ccb3bf9a0cd978351e`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 13.20 | 1227 |
| node-idempotency | True | True | 19.60 | 2038 |
| go-worker-pool | True | True | 277.40 | 3801 |
| go-transfer-ledger | True | True | 62.10 | 3940 |
| statement-redact | True | True | 30.40 | 1862 |
| stock-transfer | True | True | 3.30 | 228 |
| payment-recovery | True | True | 3.80 | 373 |
| ticket-routing | True | True | 2.60 | 168 |
| evidence-revisions | True | True | 4.10 | 395 |
| multilingual-evidence | True | True | 4.20 | 410 |
| long-context-retrieval | True | True | 4.90 | 216 |
| security-boundary | True | True | 5.50 | 419 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 29,490 | 1.09478 | 2.99 | 0 | 16.81 |
| Long 32K doc | 42,107 | 0.44168 | 1.56 | 0 | 10.20 |
| Overall | 71,597 | 0.71069 | 2.04 | 0 | 27.01 |

## Enntity · long-context 2-hop needles

Overall: **23/24** (95.83%) in 265.64 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 20.63 |
| 32768 | 19,104 | 6/6 | 31.81 |
| 65536 | 38,144 | 6/6 | 63.10 |
| 131072 | 72,314 | 5/6 | 150.10 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 107.50 | 38.01 | 4119 | 5/5 |
| prose | 65.59 | 19.50 | 1307 | 5/5 |
| structured | 190.04 | 6.19 | 1125 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 74.62 | 80.59 | 0.27 |
| 2 | 97.84 | 54.39 | 0.40 |
| 4 | 149.60 | 43.36 | 0.64 |
| 8 | 198.56 | 28.96 | 1.05 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 79.79 | 59.75, 61.75, 63.71, 63.88 | — | False |
| 1 | 23.81 | 4.72, 6.66, 8.62, 8.80 | 0.09 | False |
| 2 | 23.43 | 4.71, 6.64, 8.60, 8.78 | 0.09 | False |
| 3 | 23.66 | 4.72, 6.64, 8.60, 8.78 | 0.09 | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.54 | 5,326.34 | 0.11 | 77,488.44 | zero cached tokens reported |
| 32768 | 6.36 | 5,153.70 | 0.17 | 192,858.45 | zero cached tokens reported |
| 65536 | 14.38 | 4,558.00 | 14.39 | 4,555.30 | zero cached tokens reported |
| 131072 | 34.27 | 3,824.41 | 34.28 | 3,823.86 | zero cached tokens reported |
| 262144 | 90.45 | 2,898.22 | 90.51 | 2,896.28 | zero cached tokens reported |
