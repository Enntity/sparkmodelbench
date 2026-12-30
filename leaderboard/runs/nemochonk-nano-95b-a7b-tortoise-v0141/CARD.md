# nemochonk-nano-95b-a7b-preview · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121, 128 GB unified LPDDR5X) · Tortoise v0.1.41 (ae90a23b, native Rust + CUDA 13.0 sm_121, public release aarch64 binary sha256:eb82907133a92a20fedac409a89c8e3b1637d752fa076a14db14d4572e965370)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `8a2fcce50cc2`

Ranked Protocol 6 · varied decode · seed SHA-256 `bfe4fd5547295c9c954f6f345ff5417eb0fa16ce6652a4504a26554eed2d6239`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.50 | 1031 |
| node-idempotency | True | True | 20.00 | 1793 |
| go-worker-pool | True | True | 121.10 | 7739 |
| go-transfer-ledger | True | True | 129.10 | 8447 |
| statement-redact | True | True | 131.40 | 10077 |
| stock-transfer | True | True | 2.10 | 170 |
| payment-recovery | True | True | 5.20 | 426 |
| ticket-routing | True | True | 1.70 | 117 |
| evidence-revisions | True | True | 2.10 | 190 |
| multilingual-evidence | True | True | 2.50 | 194 |
| long-context-retrieval | True | True | 3.40 | 87 |
| security-boundary | True | True | 7.00 | 623 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45338 | 4.28 | 0 | 19.36 |
| Long 32K doc | 29,673 | 0.65570 | 1.93 | 0 | 12.00 |
| Overall | 52,384 | 1.00153 | 2.72 | 0 | 31.36 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 153.70 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 12.39 |
| 32768 | 19,100 | 6/6 | 21.88 |
| 65536 | 38,140 | 6/6 | 41.33 |
| 131072 | 72,310 | 6/6 | 78.10 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 90.44 | 52.12 | 4649 | 4/5 |
| prose | 79.30 | 20.36 | 1595 | 5/5 |
| structured | 129.67 | 7.85 | 1008 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 87.43 | 92.74 | 0.17 |
| 2 | 140.38 | 74.92 | 0.20 |
| 4 | 188.83 | 53.33 | 0.47 |
| 8 | 268.43 | 36.86 | 0.56 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 22.85 | 2.46, 5.60, 8.21, 10.56 | 0.66 | True |
| 1 | 22.76 | 2.40, 5.57, 8.17, 10.52 | 0.66 | True |
| 2 | 22.82 | 2.41, 5.56, 8.16, 10.48 | 0.65 | True |
| 3 | 22.80 | 2.40, 5.58, 8.18, 10.53 | 0.65 | True |

Median measured wall time **22.80 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.29 | 6,334.84 | 0.00 | 4,821,659.80 | zero cached tokens reported |
| 32768 | 5.17 | 6,342.96 | 0.00 | 10,288,226.06 | zero cached tokens reported |
| 65536 | 10.84 | 6,047.01 | 0.01 | 11,765,888.69 | zero cached tokens reported |
| 131072 | 23.30 | 5,624.73 | 0.01 | 22,791,166.75 | zero cached tokens reported |
| 262144 | 53.07 | 4,939.36 | 0.01 | 27,363,674.32 | zero cached tokens reported |
