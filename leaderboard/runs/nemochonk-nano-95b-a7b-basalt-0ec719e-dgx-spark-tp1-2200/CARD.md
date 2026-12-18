# NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.173.02, house protocol with a 2,200 MHz GPU ceiling (300 to 2200 MHz) · aktor-lab Basalt 0ec719ed95e3ae605f564f1d409912846faea1fc, recipe 3553628598dca1d6a5965321fa08dfc469e4d40b

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-house-2200-20261218` · suite `a569d6d688ce`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | False | False | 0.60 | — |
| node-idempotency | False | False | 0.70 | — |
| go-worker-pool | False | False | 15.00 | — |
| go-transfer-ledger | False | False | 16.30 | — |
| statement-redact | False | False | 0.80 | — |
| stock-transfer | False | False | 0.00 | — |
| payment-recovery | False | False | 0.00 | — |
| ticket-routing | False | False | 0.00 | — |
| evidence-revisions | False | False | 0.00 | — |
| multilingual-evidence | False | False | 0.00 | — |
| long-context-retrieval | False | False | 0.00 | — |
| security-boundary | True | True | 7.70 | 357 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

Unsupported: chat-only portable mode; prompt logprobs require /v1/completions.

## Enntity · long-context 2-hop needles

Overall: **22/24** (91.67%) in 1,071.19 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,109 | 6/6 | 99.29 |
| 32768 | 38,149 | 6/6 | 136.62 |
| 65536 | 76,229 | 6/6 | 296.02 |
| 131072 | 144,569 | 4/6 | 539.26 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 56.69 | 116.71 | 6407 | 5/5 |
| prose | 52.84 | 35.30 | 1913 | 5/5 |
| structured | 70.42 | 13.77 | 956 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 52.98 | 57.47 | 0.39 |
| 2 | 74.56 | 40.91 | 0.46 |
| 4 | 111.80 | 31.92 | 0.95 |
| 8 | 98.56 | 17.48 | 3.18 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 52.15 | 9.16, 35.50, 34.50, 33.50 | 0.15 | True |
| 1 | 51.47 | 9.12, 35.26, 34.19, 33.26 | 0.11 | True |
| 2 | 51.57 | 9.10, 35.31, 34.31, 33.24 | 0.11 | True |
| 3 | 51.94 | 9.10, 35.26, 34.26, 33.19 | 0.16 | True |

Median measured wall time **51.57 s**.

## RigMark · prefill

Skipped on this chat-only endpoint. Exact-depth prefill requires RigMark's token-ID completion path.
