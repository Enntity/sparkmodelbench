# NemoChonk-Flash-422B-FITQ2-3.5bpw · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, 128 GB unified memory each) · MiaAI-Lab/NemoChonk-Engine v1.1 (unmodified stock 7d6567195a5863732a618ebd620e5fd9fd2cdb7e, engine sha256 5dd35a040f7f, ./start-flash-fitq-tp2.sh defaults)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `bee2ebe57a43`

Ranked Protocol 6 · varied decode · seed SHA-256 `7958b1f8f7164c810f27b62f6ef8d0950b412dc7be93f2945400318f1a2e90a2`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 16.70 | 805 |
| node-idempotency | True | True | 30.70 | 1666 |
| go-worker-pool | True | True | 184.70 | 6976 |
| go-transfer-ledger | True | True | 172.90 | 6890 |
| statement-redact | True | True | 75.20 | 3242 |
| stock-transfer | True | True | 4.40 | 201 |
| payment-recovery | True | True | 8.00 | 363 |
| ticket-routing | True | True | 3.70 | 153 |
| evidence-revisions | True | True | 3.60 | 169 |
| multilingual-evidence | True | True | 4.00 | 182 |
| long-context-retrieval | True | True | 6.40 | 77 |
| security-boundary | True | True | 6.50 | 324 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

Unsupported: echo: server response omitted echo prompt logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error": "not found"}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 130.60 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 13.08 |
| 32768 | 19,100 | 6/6 | 20.18 |
| 65536 | 38,140 | 6/6 | 35.83 |
| 131072 | 72,310 | 6/6 | 61.51 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 50.47 | 106.48 | 5481 | 5/5 |
| prose | 43.30 | 31.63 | 1341 | 5/5 |
| structured | 49.58 | 17.02 | 845 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 44.88 | 46.99 | 0.28 |
| 2 | 70.41 | 38.76 | 0.35 |
| 4 | 112.88 | 30.10 | 0.43 |
| 8 | 106.98 | 28.41 | 4.03 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 36.84 | 21.25, 20.34, 19.46, 18.57 | 0.14 | True |
| 1 | 36.37 | 21.29, 20.39, 19.61, 18.50 | 0.18 | True |
| 2 | 44.88 | 18.78, 20.26, 19.38, 33.33 | 0.15 | True |
| 3 | 45.21 | 18.79, 20.29, 19.40, 33.43 | 0.15 | True |

Median measured wall time **44.88 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — HTTP Error 404: Not Found
