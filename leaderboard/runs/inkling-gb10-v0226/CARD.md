# Inkling-2-Mini · SparkModelBench

NVIDIA DGX Spark (GB10, 128 GB unified) · inkling-gb10 v0.226.0 (Apache-2.0; native sm_121a m16n8k64 NVFP4 TC prefill MoE, PF_MAX=8192, KV12S gather, fused loop-ctrl RMSNorm, subwarp16 KV12S, batched short prefill w/ 4ms coalesce, active_chunk=5248)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `37fb27adbbcf`

Ranked Protocol 5 · varied decode · seed SHA-256 `05783e653e22fb40253c335e35b3f74be8ec6069455ac25df5e8d36a0132b831`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.80 | 1186 |
| node-idempotency | True | True | 27.00 | 2365 |
| go-worker-pool | True | True | 128.80 | 2931 |
| go-transfer-ledger | True | True | 69.50 | 3577 |
| statement-redact | True | True | 42.70 | 2586 |
| stock-transfer | True | True | 4.30 | 261 |
| payment-recovery | True | True | 5.20 | 369 |
| ticket-routing | True | True | 3.00 | 165 |
| evidence-revisions | True | True | 5.40 | 394 |
| multilingual-evidence | True | True | 5.80 | 427 |
| long-context-retrieval | True | True | 7.50 | 253 |
| security-boundary | True | True | 5.30 | 373 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 29,490 | 1.09579 | 2.99 | 0 | 15.85 |
| Long 32K doc | 42,107 | 0.44112 | 1.55 | 0 | 13.23 |
| Overall | 71,597 | 0.71077 | 2.04 | 0 | 29.07 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 161.97 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 15.72 |
| 32768 | 19,104 | 6/6 | 24.85 |
| 65536 | 38,144 | 6/6 | 42.66 |
| 131072 | 72,314 | 6/6 | 78.74 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 89.15 | 38.29 | 3446 | 5/5 |
| prose | 58.13 | 24.45 | 1406 | 5/5 |
| structured | 300.95 | 4.00 | 1089 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 66.12 | 71.04 | 0.28 |
| 2 | 89.80 | 48.95 | 0.34 |
| 4 | 123.02 | 33.77 | 0.44 |
| 8 | 161.25 | 20.90 | 0.51 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 36.85 | 4.16, 7.44, 10.75, 14.12 | 1.53 | True |
| 1 | 36.74 | 4.15, 7.42, 10.73, 14.11 | 1.53 | True |
| 2 | 36.96 | 4.16, 7.44, 10.74, 14.13 | 1.53 | True |
| 3 | 37.49 | 4.17, 7.44, 10.74, 14.13 | 1.53 | True |

Median measured wall time **36.96 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.20 | 3,724.02 | 0.03 | 287,529.40 | zero cached tokens reported |
| 32768 | 9.00 | 3,642.62 | 0.03 | 993,903.36 | zero cached tokens reported |
| 65536 | 20.24 | 3,238.45 | 0.04 | 1,643,659.71 | zero cached tokens reported |
| 131072 | 49.76 | 2,633.86 | 0.05 | 2,499,561.39 | zero cached tokens reported |

Outside the declared context limit including output reserve: 262144.
