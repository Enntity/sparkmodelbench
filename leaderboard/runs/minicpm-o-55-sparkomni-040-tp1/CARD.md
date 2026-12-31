# sparkomni · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified, Ubuntu 24.04.5, driver 580.196.07, sparkgov 0.1.3 balanced, dynamic clocks) · SparkOmni 0.4.0 @ 83a103de9938cd17cd48d5620c26681a859d72a6, Glitter 20130f11b643034ba276782b011e0fb5aa7759ac

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `9bbc13d095d4`

Ranked Protocol 6 · varied decode · seed SHA-256 `d5bc8a556153ef0235b5411ff62be1347398db07e816d882a3ce3b472d2973a6`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.80 | 1302 |
| node-idempotency | False | True | 12.80 | 1193 |
| go-worker-pool | False | False | 316.10 | 106609 |
| go-transfer-ledger | True | True | 66.90 | 3124 |
| statement-redact | False | True | 19.20 | 1780 |
| stock-transfer | True | True | 1.40 | 222 |
| payment-recovery | True | True | 3.40 | 395 |
| ticket-routing | True | True | 1.20 | 112 |
| evidence-revisions | True | True | 2.10 | 253 |
| multilingual-evidence | True | True | 2.10 | 270 |
| long-context-retrieval | True | True | 1.60 | 44 |
| security-boundary | True | True | 1.20 | 131 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

Unsupported: chat-only portable mode; prompt logprobs require /v1/completions.

## Enntity · long-context 2-hop needles

Overall: **2/24** (8.33%) in 115.11 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,103 | 2/6 | 6.48 |
| 32768 | 38,143 | 0/6 | 34.43 |
| 65536 | 76,223 | 0/6 | 25.66 |
| 131072 | 144,563 | 0/6 | 48.54 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 131.01 | 8.36 | 1032 | 5/5 |
| prose | 121.33 | 8.30 | 1000 | 5/5 |
| structured | 53.29 | 11.33 | 599 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 98.84 | 100.86 | 0.06 |
| 2 | 173.74 | 90.56 | 0.10 |
| 4 | 258.57 | 67.18 | 0.17 |
| 8 | 346.16 | 46.20 | 0.31 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 10.96 | 0.98, 1.22, 1.44, 1.69 | 0.29 | False |
| 1 | 9.79 | 0.99, 1.22, 1.45, 1.68 | 0.29 | False |
| 2 | 10.73 | 0.98, 1.21, 1.42, 1.66 | 0.29 | False |
| 3 | 9.14 | 0.98, 1.22, 1.45, 1.68 | 0.30 | False |

## RigMark · prefill

Skipped on this chat-only endpoint. Exact-depth prefill requires RigMark's token-ID completion path.
