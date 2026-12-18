# mistral-5-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.173.02, GPU clocks reset to stock dynamic boost for the run · ZackO2o v7 d856f6357995c196516828fd4e93e5b73d9a250a on totally-tim/chonkengine 0db391ee7661857fc198d014c6b108183593dac5

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-gb10-20261218` · suite `a569d6d688ce`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 14.80 | 1052 |
| node-idempotency | True | True | 25.30 | 1975 |
| go-worker-pool | True | True | 165.40 | 10165 |
| go-transfer-ledger | True | True | 122.00 | 7204 |
| statement-redact | False | True | 141.30 | 10038 |
| stock-transfer | True | True | 3.50 | 177 |
| payment-recovery | True | True | 10.00 | 674 |
| ticket-routing | True | True | 2.50 | 153 |
| evidence-revisions | True | True | 3.30 | 220 |
| multilingual-evidence | True | True | 2.90 | 191 |
| long-context-retrieval | True | True | 4.40 | 89 |
| security-boundary | True | True | 6.30 | 486 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

Unsupported: echo: HTTP 404: Not Found; prompt_logprobs: HTTP 404: Not Found; sglang_generate: HTTP 404: Not Found.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 79.89 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 8.69 |
| 32768 | 19,100 | 6/6 | 12.35 |
| 65536 | 38,140 | 6/6 | 21.43 |
| 131072 | 72,310 | 6/6 | 37.42 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 82.36 | 68.29 | 5599 | 5/5 |
| prose | 83.83 | 21.70 | 1845 | 5/5 |
| structured | 113.87 | 8.57 | 947 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 71.28 | 76.48 | 0.26 |
| 2 | 106.21 | 59.19 | 0.49 |
| 4 | 141.54 | 37.26 | 0.39 |
| 8 | 187.04 | 24.45 | 0.58 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 28.02 | 3.41, 6.52, 9.78, 12.93 | 0.98 | True |
| 1 | 28.06 | 3.43, 6.54, 9.80, 12.96 | 0.97 | True |
| 2 | 28.18 | 3.43, 6.52, 9.79, 12.97 | 0.97 | True |
| 3 | 27.92 | 3.41, 6.50, 9.78, 12.96 | 0.98 | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — HTTP Error 404: Not Found
