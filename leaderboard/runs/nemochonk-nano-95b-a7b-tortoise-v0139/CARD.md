# nemochonk-nano-95b-a7b-preview · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121, 128 GB unified LPDDR5X) · Tortoise v0.1.39 (46fbeb2c, native Rust + CUDA 13.0 sm_121)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `7152b1c6187b`

Ranked Protocol 5 · varied decode · seed SHA-256 `39fc1550dbfc9d0083f29f7f36be903216fdbe640cfe354b38b3e42953a04006`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.30 | 1009 |
| node-idempotency | True | True | 23.80 | 2063 |
| go-worker-pool | True | True | 160.00 | 10258 |
| go-transfer-ledger | True | True | 143.60 | 10089 |
| statement-redact | True | True | 114.20 | 8781 |
| stock-transfer | True | True | 2.10 | 170 |
| payment-recovery | True | True | 5.90 | 520 |
| ticket-routing | True | True | 1.70 | 117 |
| evidence-revisions | True | True | 2.10 | 190 |
| multilingual-evidence | True | True | 2.50 | 200 |
| long-context-retrieval | True | True | 3.30 | 84 |
| security-boundary | True | True | 7.00 | 623 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45338 | 4.28 | 0 | 19.47 |
| Long 32K doc | 29,673 | 0.65559 | 1.93 | 0 | 11.89 |
| Overall | 52,384 | 1.00147 | 2.72 | 0 | 31.37 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 153.33 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 12.31 |
| 32768 | 19,100 | 6/6 | 21.84 |
| 65536 | 38,140 | 6/6 | 41.16 |
| 131072 | 72,310 | 6/6 | 78.02 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 90.37 | 74.86 | 6944 | 4/5 |
| prose | 78.83 | 22.94 | 1795 | 5/5 |
| structured | 126.41 | 7.93 | 984 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 87.31 | 92.81 | 0.18 |
| 2 | 139.88 | 74.14 | 0.20 |
| 4 | 193.33 | 53.49 | 0.48 |
| 8 | 269.94 | 36.57 | 0.56 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 23.01 | 2.43, 5.56, 8.16, 10.54 | 0.65 | True |
| 1 | 23.04 | 2.39, 5.55, 8.13, 10.49 | 0.64 | True |
| 2 | 22.56 | 2.39, 5.50, 8.08, 10.41 | 0.65 | True |
| 3 | 22.46 | 2.39, 5.54, 8.13, 10.47 | 0.65 | True |

Median measured wall time **22.56 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.28 | 6,379.68 | 0.00 | 3,040,831.48 | zero cached tokens reported |
| 32768 | 5.13 | 6,385.83 | 0.00 | 8,573,521.72 | zero cached tokens reported |
| 65536 | 10.75 | 6,096.52 | 0.01 | 10,656,260.16 | zero cached tokens reported |
| 131072 | 23.28 | 5,631.16 | 0.01 | 20,093,821.86 | zero cached tokens reported |
| 262144 | 53.11 | 4,935.47 | 0.01 | 27,492,815.94 | zero cached tokens reported |
