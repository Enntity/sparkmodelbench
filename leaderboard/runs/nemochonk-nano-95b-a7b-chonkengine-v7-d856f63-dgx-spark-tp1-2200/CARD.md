# mistral-5-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.178.04, house protocol with a 2,200 MHz GPU ceiling (300 to 2200 MHz) · ZackO2o v7 d856f6357995c196516828fd4e93e5b73d9a250a on totally-tim/chonkengine 0db391ee7661857fc198d014c6b108183593dac5

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-house-2200-20261218` · suite `a569d6d688ce`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.30 | 1052 |
| node-idempotency | True | True | 25.70 | 2000 |
| go-worker-pool | True | True | 206.70 | 12506 |
| go-transfer-ledger | True | True | 119.90 | 7416 |
| statement-redact | False | True | 77.60 | 5219 |
| stock-transfer | True | True | 3.60 | 177 |
| payment-recovery | True | True | 10.20 | 674 |
| ticket-routing | True | True | 2.50 | 153 |
| evidence-revisions | True | True | 3.40 | 220 |
| multilingual-evidence | True | True | 3.00 | 191 |
| long-context-retrieval | True | True | 4.70 | 93 |
| security-boundary | True | True | 6.40 | 486 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

Unsupported: echo: HTTP 404: Not Found; prompt_logprobs: HTTP 404: Not Found; sglang_generate: HTTP 404: Not Found.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 82.73 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 8.91 |
| 32768 | 19,100 | 6/6 | 13.05 |
| 65536 | 38,140 | 6/6 | 22.24 |
| 131072 | 72,310 | 6/6 | 38.53 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 81.60 | 64.95 | 5300 | 5/5 |
| prose | 81.34 | 21.97 | 1899 | 5/5 |
| structured | 110.07 | 8.89 | 950 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 69.73 | 74.72 | 0.26 |
| 2 | 103.50 | 58.08 | 0.48 |
| 4 | 137.65 | 36.52 | 0.46 |
| 8 | 179.57 | 23.58 | 0.58 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 29.07 | 3.57, 6.81, 10.20, 13.50 | 1.03 | True |
| 1 | 29.03 | 3.56, 6.80, 10.18, 13.48 | 1.04 | True |
| 2 | 29.31 | 3.57, 6.80, 10.23, 13.61 | 1.04 | True |
| 3 | 29.32 | 3.56, 6.87, 10.32, 13.70 | 1.04 | True |

Median measured wall time **29.31 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — HTTP Error 404: Not Found
