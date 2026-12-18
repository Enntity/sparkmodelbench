# nemochonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.173.02, house protocol with a 2,200 MHz GPU ceiling (300 to 2200 MHz) · devteapot/Sparkles fd0f4c37c2dbf77639bf206e9647d7404f071dfe (M5)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-house-2200-20261218` · suite `a569d6d688ce`

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

Unsupported: chat-only portable mode; prompt logprobs require /v1/completions.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 125.07 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 9.28 |
| 32768 | 19,100 | 6/6 | 24.34 |
| 65536 | 38,140 | 6/6 | 22.12 |
| 131072 | 72,310 | 6/6 | 69.33 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 62.70 | 90.63 | 5584 | 5/5 |
| prose | 58.95 | 39.19 | 2301 | 5/5 |
| structured | 91.36 | 10.51 | 943 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 57.20 | 59.40 | 0.18 |
| 2 | 80.46 | 43.29 | 0.20 |
| 4 | 139.69 | 38.39 | 0.36 |
| 8 | 151.69 | 23.43 | 2.61 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 21.09 | —, —, 8.76, — | — | False |
| 1 | 21.08 | —, —, 8.71, — | — | False |
| 2 | 23.75 | —, —, 8.59, — | — | False |
| 3 | 24.82 | —, —, 8.67, — | — | False |

## RigMark · prefill

Skipped on this chat-only endpoint. Exact-depth prefill requires RigMark's token-ID completion path.


**quality harness error** — Command '[PosixPath('/tmp/nano-tp1-26c6disd/suite/upstream/rigmark-quality/rigmark'), 'quality', 'run', '--model', 'nemochonk-nano', '--endpoint', 'http://127.0.0.1:18893/v1', '--output', PosixPath('/tmp/nano-tp1-26c6disd/scored/quality'), '--seconds', '300', '--max-output-tokens', '8192', '--task', 'python-expiry', '--task', 'node-idempotency', '--task', 'go-worker-pool', '--task', 'go-transfer-ledger', '--task', 'statement-redact', '--task', 'stock-transfer', '--task', 'payment-recovery', '--task', 'ticket-routing', '--task', 'evidence-revisions', '--task', 'multilingual-evidence', '--task', 'long-context-retrieval', '--task', 'security-boundary', '--reasoning-effort', 'low']' returned non-zero exit status 1.
