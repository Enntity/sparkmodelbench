# NemoChonk-Flash-422B-FITQ2-3.5bpw · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, 128 GB unified memory each) · ArcFlash-Mistral5-4M-2x-Spark v0.9.0 (engine 0f0e2fd008c2, commit ce29ec0225d215daf1beaf2ce2c7a87f57569445, AF_PROFILE=max, AF_KV_ATTIC=1, AF_OWNER_FFN=1, AF_QP_LOCAL_FFN=1)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `f15d5a4014d9`

Ranked Protocol 6 · varied decode · seed SHA-256 `0626cd1711cc4a3eb0bc2029d58ae9be1186788b71638e4d853c7d47886ab635`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 21.40 | 1129 |
| node-idempotency | True | True | 36.90 | 1985 |
| go-worker-pool | True | True | 202.20 | 8482 |
| go-transfer-ledger | True | True | 132.90 | 5627 |
| statement-redact | True | True | 134.00 | 6299 |
| stock-transfer | True | True | 3.40 | 168 |
| payment-recovery | True | True | 8.70 | 468 |
| ticket-routing | True | True | 2.40 | 104 |
| evidence-revisions | True | True | 3.10 | 153 |
| multilingual-evidence | True | True | 4.10 | 237 |
| long-context-retrieval | True | True | 4.80 | 66 |
| security-boundary | True | True | 4.40 | 251 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.34704 | 3.85 | 0 | 20.83 |
| Long 32K doc | 29,673 | 0.58858 | 1.80 | 0 | 11.53 |
| Overall | 52,384 | 0.91741 | 2.50 | 0 | 32.36 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 165.92 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 13.92 |
| 32768 | 19,100 | 6/6 | 24.59 |
| 65536 | 38,140 | 6/6 | 45.47 |
| 131072 | 72,310 | 6/6 | 81.94 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 54.89 | 111.31 | 6200 | 4/5 |
| prose | 49.90 | 34.61 | 1715 | 5/5 |
| structured | 57.12 | 15.13 | 858 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 55.73 | 58.88 | 0.26 |
| 2 | 77.60 | 41.09 | 0.33 |
| 4 | 112.35 | 31.21 | 0.58 |
| 8 | 148.73 | 20.20 | 0.76 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 49.95 | 4.06, 16.28, 27.96, 39.53 | 0.08 | True |
| 1 | 48.91 | 4.03, 16.29, 27.31, 39.19 | 0.08 | True |
| 2 | 50.95 | 4.02, 17.23, 28.61, 40.41 | 0.08 | True |
| 3 | 50.62 | 4.04, 16.48, 28.47, 40.06 | 0.08 | True |

Median measured wall time **50.62 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.16 | 3,787.51 | 0.01 | 1,413,388.54 | zero cached tokens reported |
| 32768 | 8.29 | 3,954.35 | 0.01 | 2,913,747.11 | zero cached tokens reported |
| 65536 | 16.75 | 3,911.40 | 0.02 | 3,446,360.96 | zero cached tokens reported |
| 131072 | 34.02 | 3,852.85 | 0.02 | 5,866,356.35 | zero cached tokens reported |
| 262144 | 69.71 | 3,760.62 | 0.04 | 7,378,310.68 | zero cached tokens reported |
