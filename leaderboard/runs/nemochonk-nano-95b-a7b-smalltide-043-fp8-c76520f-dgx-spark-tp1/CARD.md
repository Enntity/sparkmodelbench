# mistralai/NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04.4 LTS, driver 580.173.02, GPU clocks at stock dynamic boost · SmallTide v0.4.3+ (smalltide-cli, SM121, commit c76520f9e894247c263b0cca583c512d5ae61bf8)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `e05afdd53725`

Ranked Protocol 5 · varied decode · seed SHA-256 `10b322c1ca0f82c42a4a31a38c7937271539d3afddb9c062515148af7c61f937`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.80 | 1136 |
| node-idempotency | True | True | 19.90 | 1609 |
| go-worker-pool | True | True | 182.30 | 11204 |
| go-transfer-ledger | True | True | 121.30 | 6864 |
| statement-redact | True | True | 143.40 | 9636 |
| stock-transfer | True | True | 2.50 | 146 |
| payment-recovery | True | True | 11.60 | 763 |
| ticket-routing | True | True | 2.30 | 138 |
| evidence-revisions | True | True | 2.60 | 184 |
| multilingual-evidence | True | True | 2.60 | 197 |
| long-context-retrieval | True | True | 3.50 | 81 |
| security-boundary | True | True | 5.20 | 326 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45361 | 4.28 | 0 | 34.55 |
| Long 32K doc | 29,673 | 0.64953 | 1.91 | 0 | 34.50 |
| Overall | 52,384 | 0.99814 | 2.71 | 0 | 69.05 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 161.96 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 13.26 |
| 32768 | 19,100 | 6/6 | 24.12 |
| 65536 | 38,140 | 6/6 | 43.89 |
| 131072 | 72,310 | 6/6 | 80.69 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 73.15 | 84.46 | 6476 | 4/5 |
| prose | 78.11 | 38.81 | 3043 | 5/5 |
| structured | 139.94 | 7.26 | 969 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 67.84 | 70.99 | 0.18 |
| 2 | 103.00 | 54.58 | 0.26 |
| 4 | 166.82 | 44.56 | 0.25 |
| 8 | 250.41 | 33.34 | 0.35 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 21.74 | 2.56, 4.27, 5.98, 7.72 | 1.43 | True |
| 1 | 22.74 | 3.52, 5.22, 6.92, 8.64 | 1.42 | True |
| 2 | 21.71 | 2.73, 4.51, 6.25, 7.99 | 1.44 | True |
| 3 | 21.57 | 2.73, 4.48, 6.19, 7.92 | 1.43 | True |

Median measured wall time **21.71 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.35 | 6,050.80 | 0.01 | 996,957.53 | zero cached tokens reported |
| 32768 | 5.61 | 5,842.53 | 0.01 | 4,031,992.12 | zero cached tokens reported |
| 65536 | 11.31 | 5,795.07 | 0.01 | 6,653,401.01 | zero cached tokens reported |
| 131072 | 23.74 | 5,520.64 | 0.01 | 9,855,037.59 | zero cached tokens reported |
| 262144 | 53.18 | 4,929.08 | 0.02 | 15,838,559.60 | zero cached tokens reported |
