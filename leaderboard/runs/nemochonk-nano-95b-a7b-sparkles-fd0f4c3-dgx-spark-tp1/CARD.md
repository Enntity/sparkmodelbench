# nemochonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.173.02, GPU clocks reset to stock dynamic boost for the run · devteapot/Sparkles fd0f4c37c2dbf77639bf206e9647d7404f071dfe (M5)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-gb10-20261218` · suite `a569d6d688ce`

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

Unsupported: chat-only portable mode; prompt logprobs require /v1/completions.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 118.87 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 10.87 |
| 32768 | 19,100 | 6/6 | 20.38 |
| 65536 | 38,140 | 6/6 | 21.40 |
| 131072 | 72,310 | 6/6 | 66.22 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 63.00 | 82.51 | 5177 | 5/5 |
| prose | 58.87 | 31.88 | 1870 | 5/5 |
| structured | 93.22 | 10.27 | 943 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 54.89 | 56.91 | 0.18 |
| 2 | 88.38 | 46.66 | 0.20 |
| 4 | 142.76 | 39.74 | 0.41 |
| 8 | 179.42 | 23.73 | 0.71 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 20.30 | —, —, 8.22, — | — | False |
| 1 | 20.29 | —, —, 8.19, — | — | False |
| 2 | 20.33 | —, —, 8.18, — | — | False |
| 3 | 20.28 | —, —, 8.16, — | — | False |

## RigMark · prefill

Skipped on this chat-only endpoint. Exact-depth prefill requires RigMark's token-ID completion path.


**quality harness error** — Command '[PosixPath('/tmp/nano-tp1-ijdjryep/suite/upstream/rigmark-quality/rigmark'), 'quality', 'run', '--model', 'nemochonk-nano', '--endpoint', 'http://127.0.0.1:18893/v1', '--output', PosixPath('/tmp/nano-tp1-ijdjryep/scored/quality'), '--seconds', '300', '--max-output-tokens', '8192', '--task', 'python-expiry', '--task', 'node-idempotency', '--task', 'go-worker-pool', '--task', 'go-transfer-ledger', '--task', 'statement-redact', '--task', 'stock-transfer', '--task', 'payment-recovery', '--task', 'ticket-routing', '--task', 'evidence-revisions', '--task', 'multilingual-evidence', '--task', 'long-context-retrieval', '--task', 'security-boundary', '--reasoning-effort', 'low']' returned non-zero exit status 1.
