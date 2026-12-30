# qwen4-35b-a3b · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified LPDDR5X) · tesserax 0.8.25 commit=5268c982493c65a84a8e3fbdb8e5c9229fb323b6 (sha256:c62f58cc546b20f47b1ee2f2916ae28b6dfc65a0f1de699321e6cd85f20860b2) platform=aarch64-linux features=cuda,rocm,intel; public recipe kindling:qwen4-35b-a3b@d16a34443e296829ae28cb1fe11ff2205a755867 --variant v3-24g (stop: --slots 16 --kv-dtype fp8)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `6703789a2ea8`

Ranked Protocol 6 · varied decode · seed SHA-256 `7dfc550c7c27db8843c27668e5dd17618c1c57d8a897a53a03b31f41fb2b9f4b`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 6.30 | 800 |
| node-idempotency | True | True | 11.00 | 1777 |
| go-worker-pool | False | False | 194.70 | 18873 |
| go-transfer-ledger | True | True | 47.50 | 2660 |
| statement-redact | True | True | 125.50 | 15614 |
| stock-transfer | True | True | 3.60 | 415 |
| payment-recovery | True | True | 6.90 | 930 |
| ticket-routing | True | True | 2.50 | 204 |
| evidence-revisions | True | True | 1.90 | 204 |
| multilingual-evidence | True | True | 2.70 | 298 |
| long-context-retrieval | True | True | 4.90 | 109 |
| security-boundary | True | True | 6.10 | 598 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.30584 | 3.69 | 0 | 46.34 |
| Long 32K doc | 31,466 | 0.60495 | 1.83 | 0 | 54.14 |
| Overall | 55,671 | 0.90969 | 2.48 | 0 | 100.48 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 128.89 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 9.69 |
| 32768 | 38,153 | 6/6 | 17.74 |
| 65536 | 76,233 | 6/6 | 35.12 |
| 131072 | 144,573 | 6/6 | 66.34 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 194.71 | 16.25 | 2728 | 5/5 |
| prose | 104.68 | 16.28 | 1693 | 5/5 |
| structured | 302.61 | 4.28 | 1262 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 148.71 | 158.74 | 0.11 |
| 2 | 224.85 | 130.37 | 0.17 |
| 4 | 282.02 | 84.34 | 0.30 |
| 8 | 404.47 | 64.68 | 0.43 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 23.06 | 4.41, 16.76, 11.61, 5.95 | 0.52 | True |
| 1 | 22.87 | 4.31, 12.44, 15.48, 5.80 | 0.49 | True |
| 2 | 22.82 | 4.30, 12.42, 15.48, 5.76 | 0.50 | True |
| 3 | 22.87 | 4.31, 12.38, 15.47, 5.80 | 0.51 | True |

Median measured wall time **22.87 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.69 | 4,840.43 | 0.05 | 162,307.81 | zero cached tokens reported |
| 32768 | 6.77 | 4,838.78 | 0.05 | 645,509.53 | zero cached tokens reported |
| 65536 | 13.68 | 4,791.83 | 0.06 | 1,178,132.92 | zero cached tokens reported |
| 131072 | 27.77 | 4,720.47 | 0.06 | 2,236,341.92 | zero cached tokens reported |
| 262144 | 58.71 | 4,465.09 | 0.07 | 3,721,310.54 | zero cached tokens reported |
