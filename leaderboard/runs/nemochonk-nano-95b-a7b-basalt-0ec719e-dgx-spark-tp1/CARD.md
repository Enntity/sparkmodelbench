# NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.173.02, GPU clocks reset to stock dynamic boost for the run · aktor-lab Basalt 0ec719ed95e3ae605f564f1d409912846faea1fc, recipe 3553628598dca1d6a5965321fa08dfc469e4d40b

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-gb10-20261218` · suite `a569d6d688ce`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | False | False | 0.90 | — |
| node-idempotency | False | False | 0.90 | — |
| go-worker-pool | False | False | 16.00 | — |
| go-transfer-ledger | False | False | 16.60 | — |
| statement-redact | False | False | 1.10 | — |
| stock-transfer | False | False | 0.00 | — |
| payment-recovery | False | False | 0.00 | — |
| ticket-routing | False | False | 0.00 | — |
| evidence-revisions | False | False | 0.00 | — |
| multilingual-evidence | False | False | 0.00 | — |
| long-context-retrieval | False | False | 0.00 | — |
| security-boundary | True | True | 9.80 | 457 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

Unsupported: chat-only portable mode; prompt logprobs require /v1/completions.

## Enntity · long-context 2-hop needles

Overall: **22/24** (91.67%) in 1,061.39 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,109 | 6/6 | 60.44 |
| 32768 | 38,149 | 6/6 | 159.86 |
| 65536 | 76,229 | 5/6 | 281.18 |
| 131072 | 144,569 | 5/6 | 559.91 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 58.09 | 97.01 | 5621 | 5/5 |
| prose | 52.46 | 35.38 | 1942 | 5/5 |
| structured | 72.02 | 13.54 | 953 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 50.46 | 54.42 | 0.39 |
| 2 | 70.52 | 37.84 | 0.47 |
| 4 | 119.26 | 33.19 | 0.87 |
| 8 | 97.39 | 17.05 | 3.15 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 49.94 | 8.74, 33.67, 32.67, 31.67 | 0.14 | True |
| 1 | 49.39 | 8.59, 33.34, 32.34, 31.28 | 0.12 | True |
| 2 | 49.14 | 8.60, 33.37, 32.37, 31.30 | 0.14 | True |
| 3 | 49.92 | 8.63, 33.40, 32.40, 31.33 | 0.14 | True |

Median measured wall time **49.39 s**.

## RigMark · prefill

Skipped on this chat-only endpoint. Exact-depth prefill requires RigMark's token-ID completion path.
