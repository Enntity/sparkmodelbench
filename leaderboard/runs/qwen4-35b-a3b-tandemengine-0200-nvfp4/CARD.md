# qwen4-35b-a3b-tandemengine-0200-nvfp4 · SparkModelBench

1× NVIDIA DGX Spark (GB10, 128 GB unified memory) · TandemEngine v0.20.0 at fce433f5f15335a6806ef400d31bb45ca9d9d8ae

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `qwen4-35b-a3b-tandemengine-0200-nvfp4-tp1` · suite `c68b40be5de2`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 18.70 | 871 |
| node-idempotency | True | True | 35.60 | 2677 |
| go-worker-pool | True | True | 126.10 | 4877 |
| go-transfer-ledger | True | True | 89.90 | 5304 |
| statement-redact | False | True | 164.60 | 10508 |
| stock-transfer | True | True | 8.20 | 665 |
| payment-recovery | True | True | 8.90 | 623 |
| ticket-routing | True | True | 3.90 | 232 |
| evidence-revisions | True | True | 3.70 | 272 |
| multilingual-evidence | True | True | 4.60 | 360 |
| long-context-retrieval | True | True | 6.70 | 168 |
| security-boundary | True | True | 7.30 | 391 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: HTTP 400: {"error": {"message": "echo is not supported by this engine", "type": "invalid_request_error", "param": "echo"}}; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error": {"message": "no route /generate", "type": "not_found"}}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 268.22 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 12.57 |
| 32768 | 38,153 | 6/6 | 20.38 |
| 65536 | 76,233 | 6/6 | 38.23 |
| 131072 | 144,573 | 6/6 | 197.04 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 86.15 | 37.48 | 3200 | 5/5 |
| prose | 59.61 | 25.96 | 1558 | 5/5 |
| structured | 96.66 | 9.85 | 1012 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 127.24 | 135.61 | 0.12 |
| 2 | 107.71 | 61.15 | 0.23 |
| 4 | 147.95 | 43.22 | 0.51 |
| 8 | 191.22 | 35.58 | 0.87 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 29.64 | 11.94, 14.12, 12.23, 11.65 | 0.96 | False |
| 1 | 32.35 | 11.04, 13.17, 13.10, 11.65 | 0.95 | True |
| 2 | 30.75 | 13.20, 12.57, 12.50, 11.09 | 0.55 | True |
| 3 | 30.85 | 11.75, 12.93, 12.33, 11.79 | 0.95 | True |

Median measured wall time **30.85 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|

**prefill harness error** — HTTP Error 404: Not Found
