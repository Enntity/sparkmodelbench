# glm-5.3-flash-exlr8 · SparkModelBench

2× NVIDIA DGX Spark GB10, 128 GB unified each · Kindling Tessera v0.7.3 f06c54f9af836a3db6ce72f171008b6a52236af3, recipe 69d85ff703a1f51ec06e4b65b78e92348a588692 default

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ea9b26760e03`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 13.90 | 553 |
| node-idempotency | True | True | 21.20 | 1088 |
| go-worker-pool | True | True | 85.90 | 2342 |
| go-transfer-ledger | True | True | 59.40 | 1899 |
| statement-redact | False | True | 39.80 | 1458 |
| stock-transfer | True | True | 4.90 | 134 |
| payment-recovery | True | True | 7.20 | 275 |
| ticket-routing | True | True | 3.40 | 96 |
| evidence-revisions | True | True | 2.80 | 93 |
| multilingual-evidence | True | True | 3.80 | 136 |
| long-context-retrieval | True | True | 7.60 | 40 |
| security-boundary | True | True | 8.40 | 270 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

Unsupported: echo: HTTP 400: {"error":{"message":"`echo`: only its neutral value is supported","type":"BadRequestError","param":"echo","code":400}}; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error":{"message":"no such route","type":"NotFoundError","param":null,"code":404}}.

## Enntity · long-context 2-hop needles

Overall: **23/24** (95.83%) in 191.56 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 13,281 | 6/6 | 17.21 |
| 32768 | 26,436 | 6/6 | 28.27 |
| 65536 | 52,880 | 5/6 | 52.32 |
| 131072 | 100,064 | 6/6 | 93.76 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 60.96 | 35.78 | 2064 | 5/5 |
| prose | 32.75 | 31.20 | 1016 | 5/5 |
| structured | 86.79 | 5.57 | 436 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 45.56 | 50.21 | 0.54 |
| 2 | 62.01 | 35.60 | 1.05 |
| 4 | 89.17 | 25.80 | 1.42 |
| 8 | 136.38 | 19.82 | 1.40 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 56.81 | 11.11, 27.69, 32.44, 16.98 | 3.86 | True |
| 1 | 52.14 | 10.33, 24.71, 28.10, 15.02 | 3.54 | True |
| 2 | 50.67 | 10.16, 28.91, 23.25, 14.47 | 3.81 | True |
| 3 | 50.92 | 10.21, 24.07, 27.78, 14.78 | 3.77 | True |

Median measured wall time **50.92 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 3.43 | 2,386.18 | 0.16 | 50,815.39 | zero cached tokens reported |
| 32768 | 13.39 | 2,447.39 | 0.16 | 199,629.59 | zero cached tokens reported |
| 65536 | 27.14 | 2,415.23 | 0.17 | 381,260.43 | zero cached tokens reported |
| 131072 | 56.32 | 2,327.16 | 0.18 | 735,582.64 | zero cached tokens reported |
| 262144 | 121.48 | 2,157.99 | 0.20 | 1,332,201.75 | zero cached tokens reported |
