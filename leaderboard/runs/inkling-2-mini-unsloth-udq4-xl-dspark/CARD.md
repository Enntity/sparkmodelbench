# inkling-2-mini-unsloth-udq4-xl-dspark · SparkModelBench

> **Server failure during concurrency.** llama.cpp aborted while removing a sequence during the four-request concurrency test. All 12 quality tasks and 24 retrieval queries then reached a closed endpoint. Their recorded zeros reflect the server outage. Fidelity was also unavailable. Exact-token prefill failed earlier at tokenization.

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · llama.cpp b13077, commit 9b2d8001a3c9a1451e5de7cc480833801b8f4b82

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `inkling-2-mini-unsloth-udq4-xl-dspark-tp1` · suite `3b4a8dfa5e66`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | False | False | 0.80 | — |
| node-idempotency | False | False | 0.80 | — |
| go-worker-pool | False | False | 15.80 | — |
| go-transfer-ledger | False | False | 16.30 | — |
| statement-redact | False | False | 1.10 | — |
| stock-transfer | False | False | 0.00 | — |
| payment-recovery | False | False | 0.00 | — |
| ticket-routing | False | False | 0.00 | — |
| evidence-revisions | False | False | 0.00 | — |
| multilingual-evidence | False | False | 0.00 | — |
| long-context-retrieval | False | False | 0.00 | — |
| security-boundary | False | False | 0.00 | — |

## Enntity · long-context 2-hop needles

Overall: **0/24** (0.00%) in 0.00 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | — | 0/6 | 0.00 |
| 32768 | — | 0/6 | 0.00 |
| 65536 | — | 0/6 | 0.00 |
| 131072 | — | 0/6 | 0.00 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 57.13 | 64.89 | 3694 | 5/5 |
| prose | 24.61 | 50.68 | 1274 | 5/5 |
| structured | 83.15 | 12.65 | 1023 | 5/5 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 124.13 | 25.55, 50.46, 79.00, 94.95 | — | False |
| 1 | 124.54 | 80.20, 99.90, 32.99, 59.74 | — | False |
| 2 | 126.83 | 26.71, 99.37, 50.83, 80.01 | — | False |
| 3 | 127.92 | 26.69, 51.84, 81.05, 97.36 | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — tokenizer returned an empty prefix or prefill unit
**concurrency harness error** — stream emitted no measurable output
**fidelity harness error** — <urlopen error [Errno 111] Connection refused>
