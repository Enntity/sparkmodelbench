# nemochonk-nano-95b-a7b-preview · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121, 128 GB unified LPDDR5X) · Tortoise (v0.1.35+b5df0a9, native Rust + CUDA 13.0 sm_121)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `3d8371dc49fe`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 14.80 | 1167 |
| node-idempotency | True | True | 28.90 | 2263 |
| go-worker-pool | True | True | 186.50 | 10699 |
| go-transfer-ledger | True | True | 150.60 | 9557 |
| statement-redact | True | True | 124.70 | 8260 |
| stock-transfer | True | True | 2.30 | 166 |
| payment-recovery | True | True | 5.80 | 443 |
| ticket-routing | True | True | 1.80 | 113 |
| evidence-revisions | True | True | 2.10 | 158 |
| multilingual-evidence | True | True | 2.70 | 201 |
| long-context-retrieval | True | True | 4.30 | 83 |
| security-boundary | True | True | 7.60 | 566 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45372 | 4.28 | 0 | 19.55 |
| Long 32K doc | 29,673 | 0.64817 | 1.91 | 0 | 13.59 |
| Overall | 52,384 | 0.99741 | 2.71 | 0 | 33.14 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 197.05 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 16.17 |
| 32768 | 19,100 | 6/6 | 28.15 |
| 65536 | 38,140 | 6/6 | 52.97 |
| 131072 | 72,310 | 6/6 | 99.76 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 82.03 | 64.86 | 5266 | 5/5 |
| prose | 93.48 | 23.40 | 2202 | 5/5 |
| structured | 110.49 | 8.66 | 941 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 76.14 | 80.15 | 0.17 |
| 2 | 123.56 | 66.28 | 0.20 |
| 4 | 183.42 | 50.32 | 0.49 |
| 8 | 256.50 | 35.51 | 0.58 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 25.53 | 3.26, 6.50, 9.91, 13.15 | 1.68 | True |
| 1 | 25.45 | 3.22, 6.46, 9.88, 13.11 | 1.67 | True |
| 2 | 25.64 | 3.21, 6.45, 9.86, 13.08 | 1.68 | True |
| 3 | 25.42 | 3.21, 6.44, 9.83, 13.05 | 1.67 | True |

Median measured wall time **25.45 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.62 | 5,053.34 | 0.00 | 3,474,130.62 | zero cached tokens reported |
| 32768 | 6.67 | 4,916.27 | 0.00 | 9,863,937.39 | zero cached tokens reported |
| 65536 | 13.83 | 4,738.00 | 0.01 | 12,398,032.54 | zero cached tokens reported |
| 131072 | 29.36 | 4,463.58 | 0.01 | 21,947,756.20 | zero cached tokens reported |
| 262144 | 65.64 | 3,993.41 | 0.01 | 25,637,555.01 | zero cached tokens reported |
