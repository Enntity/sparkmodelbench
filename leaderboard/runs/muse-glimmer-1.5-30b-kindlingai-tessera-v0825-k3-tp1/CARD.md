# muse-glimmer-1.5-30b · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified LPDDR5X) · tesserax 0.8.25 commit=5268c982493c65a84a8e3fbdb8e5c9229fb323b6 (sha256:c62f58cc546b20f47b1ee2f2916ae28b6dfc65a0f1de699321e6cd85f20860b2) platform=aarch64-linux features=cuda; public recipe kindling:muse-glimmer-1.5-30b@d16a34443e296829ae28cb1fe11ff2205a755867 --variant k3

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `6703789a2ea8`

Ranked Protocol 6 · varied decode · seed SHA-256 `f9d8a17366f896a317f782a050833c4f5074b436523e46e056bc06b71337947d`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.10 | 1003 |
| node-idempotency | True | True | 16.70 | 1520 |
| go-worker-pool | True | True | 54.20 | 2491 |
| go-transfer-ledger | True | True | 45.50 | 2154 |
| statement-redact | True | True | 48.10 | 2455 |
| stock-transfer | True | True | 4.30 | 403 |
| payment-recovery | True | True | 5.80 | 565 |
| ticket-routing | True | True | 3.60 | 248 |
| evidence-revisions | True | True | 3.30 | 356 |
| multilingual-evidence | False | True | 3.70 | 389 |
| long-context-retrieval | True | True | 9.70 | 109 |
| security-boundary | True | True | 6.40 | 275 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,302 | 1.37219 | 3.94 | 0 | 40.78 |
| Long 32K doc | 28,907 | 0.61486 | 1.85 | 0 | 46.71 |
| Overall | 51,209 | 0.94468 | 2.57 | 0 | 87.49 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 208.70 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,717 | 6/6 | 19.93 |
| 32768 | 19,237 | 6/6 | 31.19 |
| 65536 | 38,277 | 6/6 | 55.06 |
| 131072 | 72,447 | 6/6 | 102.52 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 102.85 | 17.16 | 1710 | 5/5 |
| prose | 33.12 | 44.61 | 1468 | 5/5 |
| structured | 223.06 | 4.50 | 933 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 59.92 | 64.63 | 0.33 |
| 2 | 89.12 | 56.00 | 0.62 |
| 4 | 138.64 | 45.18 | 1.00 |
| 8 | 210.80 | 34.46 | 1.66 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 52.67 | 10.73, 41.01, 29.91, 18.66 | — | False |
| 1 | 51.43 | 10.53, 30.78, 39.64, 18.94 | — | False |
| 2 | 51.22 | 10.53, 40.06, 29.19, 18.28 | — | False |
| 3 | 50.55 | 10.55, 30.11, 38.97, 18.28 | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 4.70 | 1,741.83 | 0.09 | 95,493.44 | zero cached tokens reported |
| 32768 | 19.42 | 1,687.50 | 0.10 | 339,617.56 | zero cached tokens reported |
| 65536 | 41.56 | 1,576.95 | 0.11 | 589,872.37 | zero cached tokens reported |
| 131072 | 94.25 | 1,390.62 | 0.14 | 945,426.22 | zero cached tokens reported |
| 262144 | 233.22 | 1,124.00 | 0.20 | 1,285,744.42 | zero cached tokens reported |
