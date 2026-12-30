# inkling-2-mini · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified LPDDR5X) · tesserax 0.8.25 commit=5268c982493c65a84a8e3fbdb8e5c9229fb323b6 (sha256:c62f58cc546b20f47b1ee2f2916ae28b6dfc65a0f1de699321e6cd85f20860b2) platform=aarch64-linux features=cuda; public recipe kindling:inkling-2-mini@d16a34443e296829ae28cb1fe11ff2205a755867 --variant bit325

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `6703789a2ea8`

Ranked Protocol 6 · varied decode · seed SHA-256 `8630e76e583e6f9a26b87b1f37a8a5aa71623c32658d0a19af77e05d1b6bb3d6`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.50 | 1146 |
| node-idempotency | True | True | 26.00 | 2713 |
| go-worker-pool | True | True | 120.50 | 2788 |
| go-transfer-ledger | True | True | 54.50 | 3225 |
| statement-redact | True | True | 60.10 | 4753 |
| stock-transfer | True | True | 3.00 | 239 |
| payment-recovery | True | True | 3.70 | 369 |
| ticket-routing | True | True | 2.10 | 151 |
| evidence-revisions | True | True | 4.20 | 390 |
| multilingual-evidence | True | True | 3.80 | 406 |
| long-context-retrieval | True | True | 6.30 | 214 |
| security-boundary | True | True | 6.30 | 486 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 29,490 | 1.09981 | 3.00 | 0 | 50.02 |
| Long 32K doc | 42,107 | 0.44411 | 1.56 | 0 | 63.22 |
| Overall | 71,597 | 0.71419 | 2.04 | 0 | 113.24 |

## Enntity · long-context 2-hop needles

Overall: **21/24** (87.50%) in 156.03 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 14.52 |
| 32768 | 19,104 | 5/6 | 26.18 |
| 65536 | 38,144 | 6/6 | 31.79 |
| 131072 | 72,314 | 4/6 | 83.54 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 107.02 | 34.19 | 3642 | 5/5 |
| prose | 68.74 | 19.93 | 1366 | 5/5 |
| structured | 147.82 | 8.22 | 1197 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 81.81 | 86.52 | 0.18 |
| 2 | 126.41 | 67.23 | 0.24 |
| 4 | 180.81 | 51.25 | 0.29 |
| 8 | 262.48 | 35.61 | 0.43 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 31.57 | 4.66, 13.37, 7.53, 16.62 | 0.68 | True |
| 1 | 30.37 | 4.35, 8.02, 11.61, 15.11 | 0.67 | True |
| 2 | 28.94 | 4.36, 12.31, 7.00, 14.73 | 0.60 | True |
| 3 | 29.08 | 4.43, 7.98, 11.43, 14.81 | 0.60 | True |

Median measured wall time **29.08 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.04 | 4,024.22 | 0.08 | 102,200.71 | zero cached tokens reported |
| 32768 | 8.04 | 4,076.40 | 0.09 | 368,560.76 | zero cached tokens reported |
| 65536 | 16.93 | 3,871.52 | 0.10 | 666,917.68 | zero cached tokens reported |
| 131072 | 37.36 | 3,508.53 | 0.12 | 1,139,548.43 | zero cached tokens reported |
| 262144 | 89.82 | 2,918.53 | 0.15 | 1,712,844.50 | zero cached tokens reported |
