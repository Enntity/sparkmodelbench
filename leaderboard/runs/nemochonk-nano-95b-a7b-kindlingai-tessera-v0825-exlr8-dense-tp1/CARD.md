# mistral-5-nano · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified LPDDR5X) · tesserax 0.8.25 commit=5268c982493c65a84a8e3fbdb8e5c9229fb323b6 (sha256:c62f58cc546b20f47b1ee2f2916ae28b6dfc65a0f1de699321e6cd85f20860b2) platform=aarch64-linux features=cuda; public recipe kindling:mistral-5-nano@d16a34443e296829ae28cb1fe11ff2205a755867 --variant exlr8-dense

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `8a2fcce50cc2`

Ranked Protocol 6 · varied decode · seed SHA-256 `8372d3838f53fe86d03c7d3637b5c42f353da000e462a507694973d38273b77c`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 13.70 | 1072 |
| node-idempotency | True | True | 23.40 | 1991 |
| go-worker-pool | True | True | 267.00 | 19537 |
| go-transfer-ledger | True | True | 109.80 | 7722 |
| statement-redact | True | True | 180.40 | 14732 |
| stock-transfer | True | True | 2.00 | 148 |
| payment-recovery | True | True | 4.00 | 350 |
| ticket-routing | True | True | 1.80 | 137 |
| evidence-revisions | True | True | 2.10 | 190 |
| multilingual-evidence | True | True | 2.70 | 214 |
| long-context-retrieval | True | True | 5.30 | 88 |
| security-boundary | True | True | 6.60 | 505 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,665 | 1.45155 | 4.27 | 0 | 52.23 |
| Long 32K doc | 29,672 | 0.65289 | 1.92 | 0 | 61.30 |
| Overall | 52,337 | 0.99876 | 2.71 | 0 | 113.52 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 89.76 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 8.51 |
| 32768 | 19,100 | 6/6 | 13.97 |
| 65536 | 38,140 | 6/6 | 24.08 |
| 131072 | 72,310 | 6/6 | 43.20 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 86.36 | 70.70 | 6207 | 4/5 |
| prose | 88.58 | 31.56 | 2820 | 5/5 |
| structured | 125.70 | 7.97 | 1008 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 71.23 | 75.06 | 0.20 |
| 2 | 104.20 | 57.12 | 0.34 |
| 4 | 163.49 | 46.67 | 0.62 |
| 8 | 215.04 | 32.77 | 1.28 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 27.76 | 4.33, 9.15, 14.54, 19.80 | 0.18 | False |
| 1 | 28.53 | 4.25, 8.97, 13.99, 19.13 | 0.19 | True |
| 2 | 26.98 | 4.31, 9.07, 14.16, 19.19 | 0.18 | False |
| 3 | 28.70 | 4.25, 9.02, 14.08, 19.19 | 0.19 | True |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.04 | 4,019.22 | 0.07 | 111,389.10 | zero cached tokens reported |
| 32768 | 7.83 | 4,184.32 | 0.07 | 448,446.70 | zero cached tokens reported |
| 65536 | 15.68 | 4,180.93 | 0.08 | 862,974.38 | zero cached tokens reported |
| 131072 | 31.89 | 4,110.21 | 0.08 | 1,557,025.93 | zero cached tokens reported |
| 262144 | 70.35 | 3,726.32 | 0.09 | 2,779,569.72 | zero cached tokens reported |
