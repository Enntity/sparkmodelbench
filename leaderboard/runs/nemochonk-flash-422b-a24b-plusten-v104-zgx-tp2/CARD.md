# mistralai/NemoChonk-Flash-422B-A24B-Preview · SparkModelBench

2x HP ZGX (NVIDIA GB10, 128 GB unified memory each) · PlusTen-AI/Mistral-5-Flash-TP2 v1.0.4 @ 99f13ee (C++/CUDA engine, ./start.sh TP2)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `mistral5-flash-plusten-v104-zgx` · suite `0e06745d48fa`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 18.90 | 928 |
| node-idempotency | True | True | 28.20 | 1428 |
| go-worker-pool | True | True | 241.50 | 8729 |
| go-transfer-ledger | True | True | 137.80 | 5031 |
| statement-redact | True | True | 136.10 | 5276 |
| stock-transfer | True | True | 4.50 | 174 |
| payment-recovery | True | True | 10.80 | 443 |
| ticket-routing | True | True | 3.00 | 103 |
| evidence-revisions | True | True | 3.80 | 153 |
| multilingual-evidence | True | True | 4.30 | 177 |
| long-context-retrieval | True | True | 6.90 | 81 |
| security-boundary | True | True | 7.20 | 279 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

Unsupported: echo: HTTP 400: {"error":{"message":"logprobs are unavailable on this server (parameter=logprobs, value=1)","type":"BadRequestError","param":"logprobs","code":400}}; prompt_logprobs: HTTP 400: {"error":{"message":"prompt_logprobs are unavailable on this server (parameter=prompt_logprobs, value=0)","type":"BadRequestError","param":"prompt_logprobs","code":400}}; sglang_generate: HTTP 404: {"detail":"Not Found"}.

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 127.85 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 12.74 |
| 32768 | 19,100 | 6/6 | 19.71 |
| 65536 | 38,140 | 6/6 | 34.49 |
| 131072 | 72,310 | 6/6 | 60.91 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 50.21 | 92.16 | 4530 | 5/5 |
| prose | 37.06 | 31.55 | 1149 | 5/5 |
| structured | 67.20 | 14.48 | 940 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 36.13 | 37.99 | 0.37 |
| 2 | 60.51 | 31.64 | 0.60 |
| 4 | 82.60 | 23.44 | 1.13 |
| 8 | 118.60 | 17.45 | 1.98 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 40.54 | 5.86, 10.81, 15.84, 20.91 | 2.99 | True |
| 1 | 40.28 | 5.90, 10.87, 15.89, 20.96 | 2.99 | True |
| 2 | 40.37 | 5.83, 10.78, 15.79, 20.85 | 2.98 | True |
| 3 | 40.35 | 5.81, 10.76, 15.77, 20.82 | 2.97 | True |

Median measured wall time **40.35 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 3.04 | 2,696.10 | 0.22 | 36,629.97 | zero cached tokens reported |
| 32768 | 11.39 | 2,876.14 | 0.23 | 140,039.57 | zero cached tokens reported |
| 65536 | 22.73 | 2,883.37 | 0.24 | 269,067.65 | zero cached tokens reported |
| 131072 | 46.09 | 2,843.66 | 0.27 | 489,041.78 | zero cached tokens reported |
| 262144 | 95.34 | 2,749.53 | 0.29 | 909,224.60 | zero cached tokens reported |
