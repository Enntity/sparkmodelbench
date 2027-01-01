# NemoChonk-Flash-422B-FITQ2-3.5bpw · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, 128 GB unified memory each) · ArcFlash-Mistral5-4M-2x-Spark v1.2 (engine 1167122463d1, commit 57447dd8d5111a9208adbd8c688b0f5b48066eab, AF_PROFILE=max, AF_KV_ATTIC=1, AF_OWNER_FFN=1, AF_QP_LOCAL_FFN=1, AF_FQ3P5_MIN=160, AF_FQ3P5_MAX=160)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `bee2ebe57a43`

Ranked Protocol 6 · varied decode · seed SHA-256 `ab0575e6e3ca4983147398964339712d1452d64b2963bdba85f0a7c3a65c1c5a`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 22.60 | 1222 |
| node-idempotency | True | True | 36.20 | 2119 |
| go-worker-pool | True | True | 181.70 | 7847 |
| go-transfer-ledger | True | True | 128.70 | 5671 |
| statement-redact | True | True | 78.40 | 3743 |
| stock-transfer | True | True | 3.70 | 180 |
| payment-recovery | True | True | 7.70 | 414 |
| ticket-routing | True | True | 2.40 | 104 |
| evidence-revisions | True | True | 3.00 | 148 |
| multilingual-evidence | True | True | 3.60 | 216 |
| long-context-retrieval | True | True | 4.90 | 66 |
| security-boundary | True | True | 5.40 | 289 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.34643 | 3.84 | 0 | 20.77 |
| Long 32K doc | 29,673 | 0.58810 | 1.80 | 0 | 11.61 |
| Overall | 52,384 | 0.91688 | 2.50 | 0 | 32.38 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 106.53 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 14.13 |
| 32768 | 19,100 | 6/6 | 16.56 |
| 65536 | 38,140 | 6/6 | 28.48 |
| 131072 | 72,310 | 6/6 | 47.36 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 55.87 | 110.39 | 6154 | 5/5 |
| prose | 50.75 | 32.05 | 1625 | 5/5 |
| structured | 64.70 | 15.02 | 952 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 47.36 | 49.55 | 0.26 |
| 2 | 73.94 | 38.71 | 0.33 |
| 4 | 111.44 | 30.49 | 0.42 |
| 8 | 142.01 | 19.16 | 0.82 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 42.00 | 4.05, 12.80, 21.47, 29.97 | 0.16 | True |
| 1 | 41.59 | 4.03, 12.45, 21.04, 29.71 | 0.16 | True |
| 2 | 41.10 | 4.03, 12.50, 20.95, 29.51 | 0.16 | True |
| 3 | 41.27 | 4.03, 12.46, 20.97, 29.50 | 0.16 | True |

Median measured wall time **41.27 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.16 | 3,795.29 | 0.01 | 1,634,477.25 | zero cached tokens reported |
| 32768 | 8.27 | 3,964.70 | 0.01 | 4,121,242.61 | zero cached tokens reported |
| 65536 | 16.77 | 3,907.83 | 0.01 | 4,936,426.63 | zero cached tokens reported |
| 131072 | 34.02 | 3,853.25 | 0.02 | 6,592,827.32 | zero cached tokens reported |
| 262144 | 69.72 | 3,759.89 | 0.04 | 7,475,518.29 | zero cached tokens reported |
