# qwen4-35b-a3b · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified, Ubuntu 24.04.4, driver 580.173.02, uncapped stock GB10 clocks) · SmallTide 0.4.5 (smalltide-cli, SM121, commit ae817db945780f9c03070b116c26eec7f48f8853, binary sha256:cdc840850b87d95fa0cbdb7377fb97ebc3d7c9119b76527dd8b1795eb71fc36b)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `49c49b01f64c`

Ranked Protocol 6 · varied decode · seed SHA-256 `69b3b306b12d98c3b57f63077458f37a988c6e1336ec10cd1a9b542a56903034`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.40 | 1266 |
| node-idempotency | True | True | 25.00 | 3721 |
| go-worker-pool | True | True | 61.50 | 5038 |
| go-transfer-ledger | True | True | 58.10 | 3688 |
| statement-redact | True | True | 91.70 | 10465 |
| stock-transfer | True | True | 4.80 | 535 |
| payment-recovery | True | True | 6.10 | 671 |
| ticket-routing | True | True | 3.00 | 229 |
| evidence-revisions | True | True | 2.90 | 285 |
| multilingual-evidence | True | True | 3.10 | 364 |
| long-context-retrieval | True | True | 3.90 | 209 |
| security-boundary | False | True | 3.20 | 285 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.32740 | 3.77 | 0 | 27.12 |
| Long 32K doc | 31,466 | 0.61451 | 1.85 | 0 | 27.45 |
| Overall | 55,671 | 0.92447 | 2.52 | 0 | 54.56 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 184.06 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 13.01 |
| 32768 | 38,153 | 6/6 | 25.08 |
| 65536 | 76,233 | 6/6 | 49.64 |
| 131072 | 144,573 | 6/6 | 96.33 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 162.26 | 35.74 | 5835 | 5/5 |
| prose | 102.29 | 16.67 | 1708 | 5/5 |
| structured | 271.41 | 4.16 | 1156 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 129.04 | 136.51 | 0.13 |
| 2 | 200.94 | 106.84 | 0.12 |
| 4 | 299.90 | 84.69 | 0.18 |
| 8 | 406.66 | 55.28 | 0.22 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 15.41 | 1.92, 2.92, 5.98, 2.95 | 0.90 | True |
| 1 | 15.23 | 1.90, 2.90, 5.95, 2.93 | 0.89 | True |
| 2 | 14.78 | 1.89, 2.86, 5.87, 2.88 | 0.89 | True |
| 3 | 15.28 | 1.89, 2.86, 5.86, 2.86 | 0.89 | True |

Median measured wall time **15.23 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.88 | 9,344.46 | 0.00 | 1,836,359.56 | zero cached tokens reported |
| 32768 | 3.40 | 9,650.63 | 0.01 | 5,576,582.71 | zero cached tokens reported |
| 65536 | 6.86 | 9,560.43 | 0.01 | 9,087,077.09 | zero cached tokens reported |
| 131072 | 14.04 | 9,333.78 | 0.01 | 14,892,853.09 | zero cached tokens reported |
| 262144 | 29.72 | 8,819.87 | 0.01 | 18,610,251.31 | zero cached tokens reported |
