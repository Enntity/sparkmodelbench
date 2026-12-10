# GLM-5.3-Flash-EXL3 · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each) · MiaAI-Lab/GLM-5.3-Flash-EXL3-2x-DGX-Sparks-TensorFold @ 3906ac66 (TensorFold Python v0.6.0 + 123 patches, hash 789e8f3bdfa2), ./start.sh as shipped

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt-logprob fidelity, and 2-hop long-context needles.

Comparison `glm-mia-python-tf060` · suite `f1d03aa74b62`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.30 | 568 |
| node-idempotency | True | True | 21.30 | 1168 |
| go-worker-pool | True | True | 58.40 | 1352 |
| go-transfer-ledger | True | True | 51.60 | 1730 |
| statement-redact | False | True | 61.20 | 2779 |
| stock-transfer | True | True | 4.20 | 139 |
| payment-recovery | True | True | 5.80 | 273 |
| ticket-routing | True | True | 3.00 | 92 |
| evidence-revisions | True | True | 2.80 | 102 |
| multilingual-evidence | True | True | 3.30 | 139 |
| long-context-retrieval | True | True | 8.80 | 41 |
| security-boundary | True | True | 5.10 | 229 |

## Enntity · distribution fidelity (prompt-logprob NLL)

Unsupported: echo: HTTP 400: {"error": {"message": "logprobs must be a boolean or null", "type": "invalid_request_error"}}; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error": "not found"}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 289.98 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 13,281 | 6/6 | 24.98 |
| 32768 | 26,436 | 6/6 | 44.58 |
| 65536 | 52,880 | 6/6 | 112.35 |
| 131072 | 100,064 | 6/6 | 108.07 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 73.83 | 28.34 | 2048 | 5/5 |
| prose | 44.85 | 22.79 | 1017 | 5/5 |
| structured | 103.84 | 4.77 | 437 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 55.28 | 60.65 | 0.42 |
| 2 | 77.01 | 45.49 | 0.77 |
| 4 | 102.58 | 29.61 | 0.61 |
| 8 | 99.61 | 27.96 | 4.73 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 56.62 | 10.09, 21.88, 34.34, 41.15 | 0.40 | True |
| 1 | 56.04 | 9.26, 20.17, 32.37, 39.01 | 0.22 | True |
| 2 | 55.02 | 9.28, 20.16, 32.40, 38.94 | 0.21 | True |
| 3 | 54.76 | 9.30, 20.15, 32.37, 39.18 | 0.21 | True |

Median measured wall time **55.02 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 4.01 | 2,042.20 | 0.04 | 214,911.59 | zero cached tokens reported |
| 32768 | 15.68 | 2,089.45 | 0.05 | 639,001.56 | zero cached tokens reported |
| 65536 | 31.55 | 2,077.13 | 0.06 | 1,038,078.95 | zero cached tokens reported |
| 131072 | 64.73 | 2,024.88 | 0.09 | 1,418,819.89 | zero cached tokens reported |
| 262144 | 135.42 | 1,935.77 | 0.14 | 1,928,990.34 | zero cached tokens reported |
