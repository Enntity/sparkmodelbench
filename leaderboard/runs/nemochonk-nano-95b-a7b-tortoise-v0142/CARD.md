# nemochonk-nano-95b-a7b-preview · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121, 128 GB unified LPDDR5X) · Tortoise v0.1.42 (af92cd1f, native Rust + CUDA 13.0 sm_121, public release aarch64 binary sha256:a69aa69a68a8f82de393809345f324b44bb0c2edf6858a7813683556c35e7a1d)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `9966b6c3dd84`

Ranked Protocol 6 · varied decode · seed SHA-256 `a91b1bdf48a4e15916cb42975826303f1d9cb97dda745d19ff431576a7a04bf7`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.40 | 1009 |
| node-idempotency | True | True | 21.30 | 1937 |
| go-worker-pool | True | True | 210.90 | 14008 |
| go-transfer-ledger | True | True | 133.20 | 8936 |
| statement-redact | False | True | 72.10 | 5404 |
| stock-transfer | True | True | 2.10 | 170 |
| payment-recovery | True | True | 5.20 | 426 |
| ticket-routing | True | True | 1.70 | 117 |
| evidence-revisions | True | True | 2.10 | 190 |
| multilingual-evidence | True | True | 2.50 | 197 |
| long-context-retrieval | True | True | 3.40 | 99 |
| security-boundary | True | True | 7.00 | 623 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45338 | 4.28 | 0 | 19.30 |
| Long 32K doc | 29,673 | 0.65587 | 1.93 | 0 | 11.98 |
| Overall | 52,384 | 1.00163 | 2.72 | 0 | 31.28 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 154.42 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 12.52 |
| 32768 | 19,100 | 6/6 | 22.17 |
| 65536 | 38,140 | 6/6 | 41.51 |
| 131072 | 72,310 | 6/6 | 78.22 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 90.50 | 64.32 | 5806 | 5/5 |
| prose | 79.56 | 20.09 | 1586 | 5/5 |
| structured | 125.96 | 8.12 | 999 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 87.09 | 92.37 | 0.18 |
| 2 | 140.30 | 74.46 | 0.20 |
| 4 | 193.00 | 52.90 | 0.47 |
| 8 | 267.00 | 36.63 | 0.55 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 23.08 | 2.45, 5.62, 8.25, 10.60 | 0.67 | True |
| 1 | 23.00 | 2.42, 5.59, 8.22, 10.59 | 0.65 | True |
| 2 | 22.82 | 2.41, 5.56, 8.18, 10.53 | 0.64 | True |
| 3 | 22.74 | 2.41, 5.58, 8.19, 10.54 | 0.65 | True |

Median measured wall time **22.82 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.28 | 6,375.62 | 0.00 | 3,343,673.47 | zero cached tokens reported |
| 32768 | 5.18 | 6,330.39 | 0.00 | 11,562,455.89 | zero cached tokens reported |
| 65536 | 10.83 | 6,051.68 | 0.01 | 12,388,657.85 | zero cached tokens reported |
| 131072 | 23.36 | 5,611.62 | 0.01 | 23,514,890.56 | zero cached tokens reported |
| 262144 | 53.17 | 4,930.56 | 0.02 | 15,092,636.31 | zero cached tokens reported |
