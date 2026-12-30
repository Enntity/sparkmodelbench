# qwen4-35b-a3b · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified LPDDR5X) · tesserax 0.8.25 commit=5268c982493c65a84a8e3fbdb8e5c9229fb323b6 (sha256:c62f58cc546b20f47b1ee2f2916ae28b6dfc65a0f1de699321e6cd85f20860b2) platform=aarch64-linux features=cuda; public recipe kindling:qwen4-35b-a3b@d16a34443e296829ae28cb1fe11ff2205a755867 --variant v3-48g

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `6703789a2ea8`

Ranked Protocol 6 · varied decode · seed SHA-256 `955532fce47bfc632288210ab422297509c24a7731750aa9780fff38876839de`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 19.60 | 1432 |
| node-idempotency | True | True | 29.90 | 2859 |
| go-worker-pool | True | True | 52.70 | 2713 |
| go-transfer-ledger | True | True | 127.30 | 7453 |
| statement-redact | True | False | 303.30 | 25384 |
| stock-transfer | True | True | 6.70 | 474 |
| payment-recovery | True | True | 11.80 | 913 |
| ticket-routing | True | True | 4.60 | 278 |
| evidence-revisions | True | True | 4.40 | 326 |
| multilingual-evidence | True | True | 6.80 | 573 |
| long-context-retrieval | True | True | 5.40 | 90 |
| security-boundary | False | True | 11.90 | 701 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.31096 | 3.71 | 0 | 50.09 |
| Long 32K doc | 31,466 | 0.60307 | 1.83 | 0 | 57.54 |
| Overall | 55,671 | 0.91085 | 2.49 | 0 | 107.62 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 134.67 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 10.60 |
| 32768 | 38,153 | 6/6 | 19.11 |
| 65536 | 76,233 | 6/6 | 36.49 |
| 131072 | 144,573 | 6/6 | 68.47 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 116.78 | 19.52 | 2332 | 5/5 |
| prose | 64.22 | 24.88 | 1589 | 5/5 |
| structured | 181.05 | 6.18 | 1053 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 95.29 | 101.69 | 0.15 |
| 2 | 151.04 | 82.12 | 0.24 |
| 4 | 205.60 | 59.72 | 0.36 |
| 8 | 304.84 | 43.36 | 0.52 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 27.62 | 4.50, 18.35, 12.59, 6.54 | 0.52 | True |
| 1 | 27.14 | 4.42, 13.40, 17.00, 6.29 | 0.54 | True |
| 2 | 26.59 | 4.44, 13.47, 17.14, 6.43 | 0.54 | True |
| 3 | 27.70 | 4.50, 13.48, 17.09, 6.39 | 0.53 | True |

Median measured wall time **27.14 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.76 | 4,654.14 | 0.07 | 122,849.90 | zero cached tokens reported |
| 32768 | 6.82 | 4,803.15 | 0.07 | 449,788.61 | zero cached tokens reported |
| 65536 | 13.66 | 4,796.74 | 0.07 | 871,037.63 | zero cached tokens reported |
| 131072 | 27.82 | 4,711.40 | 0.08 | 1,636,967.65 | zero cached tokens reported |
| 262144 | 58.70 | 4,465.55 | 0.09 | 2,921,117.44 | zero cached tokens reported |
