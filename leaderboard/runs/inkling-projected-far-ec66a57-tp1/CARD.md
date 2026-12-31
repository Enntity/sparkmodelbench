# Inkling-2-Mini · SparkModelBench

1x NVIDIA DGX Spark GB10, 128 GB unified · Projected Far v4 (SGLang), loopback streaming relay, isolated quality judge

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `9848a42263d5`

Ranked Protocol 6 · varied decode · seed SHA-256 `4e42c5ed03fec0803ff659bbba27e74f121d898a3717e7e0cadab0219f88b65e`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.30 | 1227 |
| node-idempotency | True | True | 18.00 | 2038 |
| go-worker-pool | True | True | 276.00 | 3839 |
| go-transfer-ledger | True | True | 60.40 | 3944 |
| statement-redact | True | True | 30.50 | 1919 |
| stock-transfer | True | True | 3.10 | 228 |
| payment-recovery | True | True | 3.70 | 373 |
| ticket-routing | True | True | 2.60 | 168 |
| evidence-revisions | True | True | 4.00 | 395 |
| multilingual-evidence | True | True | 4.00 | 410 |
| long-context-retrieval | True | True | 4.80 | 216 |
| security-boundary | True | True | 5.30 | 419 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 29,490 | 1.09478 | 2.99 | 0 | 16.48 |
| Long 32K doc | 42,107 | 0.44168 | 1.56 | 0 | 10.15 |
| Overall | 71,597 | 0.71069 | 2.04 | 0 | 26.63 |

## Enntity · long-context 2-hop needles

Overall: **23/24** (95.83%) in 257.10 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 20.12 |
| 32768 | 19,104 | 6/6 | 31.31 |
| 65536 | 38,144 | 6/6 | 60.96 |
| 131072 | 72,314 | 5/6 | 144.71 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 110.67 | 22.17 | 2466 | 5/5 |
| prose | 69.27 | 19.66 | 1356 | 5/5 |
| structured | 207.39 | 5.91 | 1214 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 77.71 | 84.22 | 0.27 |
| 2 | 105.49 | 58.72 | 0.40 |
| 4 | 156.36 | 44.61 | 0.63 |
| 8 | 214.48 | 31.71 | 1.02 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 78.95 | 61.06, 62.98, 64.92, 65.09 | — | False |
| 1 | 22.81 | 4.68, 6.61, 8.55, 8.72 | 0.09 | False |
| 2 | 22.56 | 4.68, 6.59, 8.53, 8.70 | — | False |
| 3 | 22.75 | 4.68, 6.61, 8.55, 8.72 | 0.09 | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.53 | 5,363.26 | 0.10 | 78,317.40 | zero cached tokens reported |
| 32768 | 6.34 | 5,165.67 | 0.17 | 193,015.21 | zero cached tokens reported |
| 65536 | 14.32 | 4,577.28 | 14.33 | 4,574.06 | zero cached tokens reported |
| 131072 | 34.10 | 3,843.56 | 34.10 | 3,843.67 | zero cached tokens reported |
| 262144 | 90.18 | 2,906.97 | 90.19 | 2,906.71 | zero cached tokens reported |
