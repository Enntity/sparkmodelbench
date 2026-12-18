# NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.173.02, house protocol with a 2,200 MHz GPU ceiling (300 to 2200 MHz) · ar33s08 897793c295fd5be342b2960bc0a77b60dd293632 Humming, Mistral vLLM 16916ca8 + PR 7

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-house-2200-20261218` · suite `a569d6d688ce`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 14.50 | 787 |
| node-idempotency | True | True | 37.70 | 2204 |
| go-worker-pool | True | True | 301.20 | 15405 |
| go-transfer-ledger | True | True | 149.00 | 7653 |
| statement-redact | False | True | 116.00 | 6412 |
| stock-transfer | True | True | 6.00 | 251 |
| payment-recovery | True | True | 11.60 | 562 |
| ticket-routing | True | True | 5.30 | 264 |
| evidence-revisions | True | True | 4.10 | 195 |
| multilingual-evidence | True | True | 4.90 | 241 |
| long-context-retrieval | True | True | 6.90 | 98 |
| security-boundary | True | True | 7.50 | 431 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45918 | 4.30 | 0 | 14.59 |
| Long 32K doc | 29,673 | 0.65174 | 1.92 | 0 | 13.96 |
| Overall | 52,384 | 1.00180 | 2.72 | 0 | 28.55 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 137.53 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 11.43 |
| 32768 | 19,100 | 6/6 | 21.11 |
| 65536 | 38,140 | 6/6 | 36.91 |
| 131072 | 72,310 | 6/6 | 68.08 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 64.56 | 74.53 | 4879 | 5/5 |
| prose | 57.77 | 37.96 | 2248 | 5/5 |
| structured | 80.30 | 12.16 | 946 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 51.52 | 55.70 | 0.38 |
| 2 | 82.27 | 46.75 | 0.59 |
| 4 | 125.69 | 36.48 | 1.05 |
| 8 | 178.18 | 27.80 | 1.87 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 3.07 | —, —, —, — | — | False |
| 1 | 3.07 | —, —, —, — | — | False |
| 2 | 3.07 | —, —, —, — | — | False |
| 3 | 3.07 | —, —, —, — | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.41 | 3,400.81 | 0.10 | 80,187.94 | unverified |
| 32768 | 13.12 | 2,498.06 | 0.22 | 148,735.87 | unverified |
| 65536 | 27.17 | 2,411.91 | 0.41 | 161,365.86 | unverified |
| 131072 | 58.74 | 2,231.29 | 0.35 | 368,897.88 | unverified |
| 262144 | 134.74 | 1,945.55 | 0.12 | 2,164,136.35 | unverified |

**c4 harness error** — round 0 stream 0: HTTP Error 400: Bad Request; round 0 stream 1: HTTP Error 400: Bad Request; round 0 stream 2: HTTP Error 400: Bad Request; round 0 stream 3: HTTP Error 400: Bad Request; round 1 stream 0: HTTP Error 400: Bad Request; round 1 stream 1: HTTP Error 400: Bad Request; round 1 stream 2: HTTP Error 400: Bad Request; round 1 stream 3: HTTP Error 400: Bad Request; round 2 stream 0: HTTP Error 400: Bad Request; round 2 stream 1: HTTP Error 400: Bad Request; round 2 stream 2: HTTP Error 400: Bad Request; round 2 stream 3: HTTP Error 400: Bad Request; round 3 stream 0: HTTP Error 400: Bad Request; round 3 stream 1: HTTP Error 400: Bad Request; round 3 stream 2: HTTP Error 400: Bad Request; round 3 stream 3: HTTP Error 400: Bad Request
