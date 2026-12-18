# nemochonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.173.02, house protocol with a 2,200 MHz GPU ceiling (300 to 2200 MHz) · tonyd2wild E32 340d87d68cd44bc9f7c4ee44d89de993028b1b9a, Mistral vLLM 16916ca8

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-house-2200-20261218` · suite `a569d6d688ce`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 23.10 | 1228 |
| node-idempotency | True | True | 41.60 | 2546 |
| go-worker-pool | False | False | 247.80 | 13094 |
| go-transfer-ledger | True | True | 162.50 | 7847 |
| statement-redact | False | False | 304.30 | 13324 |
| stock-transfer | True | True | 7.80 | 338 |
| payment-recovery | False | True | 13.20 | 584 |
| ticket-routing | True | True | 5.60 | 282 |
| evidence-revisions | True | True | 4.20 | 217 |
| multilingual-evidence | True | True | 5.10 | 238 |
| long-context-retrieval | True | True | 6.30 | 86 |
| security-boundary | True | True | 8.80 | 495 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.46649 | 4.33 | 0 | 16.90 |
| Long 32K doc | 29,673 | 0.65260 | 1.92 | 0 | 12.10 |
| Overall | 52,384 | 1.00546 | 2.73 | 0 | 29.00 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 123.01 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 13.66 |
| 32768 | 19,100 | 6/6 | 20.05 |
| 65536 | 38,140 | 6/6 | 31.95 |
| 131072 | 72,310 | 6/6 | 57.35 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 63.41 | 81.88 | 5150 | 5/5 |
| prose | 51.31 | 36.49 | 1786 | 5/5 |
| structured | 86.42 | 11.37 | 947 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 49.13 | 53.04 | 0.40 |
| 2 | 74.87 | 41.67 | 0.63 |
| 4 | 115.49 | 33.98 | 1.12 |
| 8 | 165.10 | 25.04 | 1.96 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 3.10 | —, —, —, — | — | False |
| 1 | 3.06 | —, —, —, — | — | False |
| 2 | 3.06 | —, —, —, — | — | False |
| 3 | 3.06 | —, —, —, — | — | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.59 | 3,164.64 | 0.45 | 18,347.06 | unverified |
| 32768 | 10.38 | 3,155.24 | 0.30 | 108,307.50 | unverified |
| 65536 | 21.55 | 3,041.75 | 0.40 | 163,313.72 | unverified |
| 131072 | 47.15 | 2,780.08 | 0.14 | 929,377.73 | unverified |
| 262144 | 111.57 | 2,349.52 | 0.26 | 1,023,720.08 | unverified |

**c4 harness error** — round 0 stream 0: HTTP Error 400: Bad Request; round 0 stream 1: HTTP Error 400: Bad Request; round 0 stream 2: HTTP Error 400: Bad Request; round 0 stream 3: HTTP Error 400: Bad Request; round 1 stream 0: HTTP Error 400: Bad Request; round 1 stream 1: HTTP Error 400: Bad Request; round 1 stream 2: HTTP Error 400: Bad Request; round 1 stream 3: HTTP Error 400: Bad Request; round 2 stream 0: HTTP Error 400: Bad Request; round 2 stream 1: HTTP Error 400: Bad Request; round 2 stream 2: HTTP Error 400: Bad Request; round 2 stream 3: HTTP Error 400: Bad Request; round 3 stream 0: HTTP Error 400: Bad Request; round 3 stream 1: HTTP Error 400: Bad Request; round 3 stream 2: HTTP Error 400: Bad Request; round 3 stream 3: HTTP Error 400: Bad Request
