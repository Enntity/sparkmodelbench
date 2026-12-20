# deepseek-v4.1-flash-1214 · SparkModelBench

4x NVIDIA GB10 (128 GB unified LPDDR5X each, 512 GB total): 2x NVIDIA DGX Spark + 1x ASUS GX10 + 1x Lenovo GB10 (30KL0002US, same GB10 SoC) · knapcio/ds41-fast v0.8.0 (git 88644c2): custom C++/CUDA engine (libds41_fast.so, CUDA 13.0.88 sm_121a, TileLang-free hand-written kernels, DSpark-style speculative decoding DS41_SPEC_K=5) + Rust OpenAI/Anthropic server (ds41-serve), built from source on rank 0; sparknet v0.8.0 compiled in (SPARKNET_DIR switchless ring); runtime SHA256 ds41-serve a4fc63d5f580089522991d2015046e91bff6aed18c4f01dd059155f1d6a36240, libds41_fast.so 10ef2447c4fcd0848ffef097e78d6c95e3f80eb64c9c2490ff862e00caf28bc8, identical on all 4 nodes

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `dsv41-1214-ds41fast-tp4-20261220` · suite `f0c5f848e64a`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.40 | 1025 |
| node-idempotency | True | True | 23.80 | 2559 |
| go-worker-pool | True | True | 89.30 | 5948 |
| go-transfer-ledger | True | True | 81.40 | 5294 |
| statement-redact | False | False | 178.90 | 17462 |
| stock-transfer | True | True | 5.50 | 380 |
| payment-recovery | False | True | 7.60 | 686 |
| ticket-routing | True | True | 3.10 | 194 |
| evidence-revisions | True | True | 3.00 | 258 |
| multilingual-evidence | True | True | 3.60 | 308 |
| long-context-retrieval | True | True | 2.00 | 99 |
| security-boundary | True | True | 7.30 | 581 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

Unsupported: chat-only portable mode; prompt logprobs require /v1/completions.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 85.66 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 10.72 |
| 32768 | 19,115 | 6/6 | 14.94 |
| 65536 | 38,155 | 6/6 | 22.90 |
| 131072 | 72,325 | 6/6 | 37.10 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 121.44 | 43.56 | 5104 | 5/5 |
| prose | 75.86 | 26.17 | 2087 | 5/5 |
| structured | 157.71 | 3.30 | 509 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 82.46 | 88.64 | 0.22 |
| 2 | 124.15 | 69.55 | 0.29 |
| 4 | 183.01 | 50.94 | 0.42 |
| 8 | 269.76 | 36.33 | 0.36 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 13.76 | 1.25, 1.44, 1.66, 1.91 | 0.05 | False |
| 1 | 13.27 | 1.19, 1.37, 1.60, 1.82 | — | False |
| 2 | 13.87 | 1.19, 1.37, 1.59, 1.82 | — | False |
| 3 | 14.21 | 1.19, 1.37, 1.59, 1.82 | — | False |

## RigMark · prefill

Skipped on this chat-only endpoint. Exact-depth prefill requires RigMark's token-ID completion path.
