# NemoChonk-Flash-422B-FITQ2-3.5bpw · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, 128 GB unified memory each) · ArcFlash-Mistral5-4M-2x-Spark v1.3.0 (engine 97c5dcaefca1, commit 72f446aa23edb352bebd9fe2796050fddaa5230e, AF_PROFILE=max, AF_KV_ATTIC=1, AF_OWNER_FFN=1, AF_QP_LOCAL_FFN=1, AF_GDP_OWNER_WO=1, AF_LAZY_NCCL=1, AF_FQ3P5_MIN=160, AF_FQ3P5_MAX=160)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `1b4dde429f57`

Ranked Protocol 6 · varied decode · seed SHA-256 `f5b0e6ce33fdafa6b05d444e2b7fbfaf3dae93d918f6d24c718273b8965c1579`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 22.20 | 1215 |
| node-idempotency | True | True | 35.30 | 1933 |
| go-worker-pool | True | True | 192.70 | 8431 |
| go-transfer-ledger | True | True | 127.40 | 5432 |
| statement-redact | True | True | 66.50 | 3082 |
| stock-transfer | True | True | 3.90 | 196 |
| payment-recovery | True | True | 8.30 | 448 |
| ticket-routing | True | True | 2.30 | 104 |
| evidence-revisions | True | True | 3.00 | 148 |
| multilingual-evidence | True | True | 3.70 | 213 |
| long-context-retrieval | True | True | 5.10 | 83 |
| security-boundary | True | True | 4.50 | 258 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.34659 | 3.84 | 0 | 20.96 |
| Long 32K doc | 29,673 | 0.58879 | 1.80 | 0 | 11.62 |
| Overall | 52,384 | 0.91733 | 2.50 | 0 | 32.58 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 105.55 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 13.79 |
| 32768 | 19,100 | 6/6 | 16.34 |
| 65536 | 38,140 | 6/6 | 28.53 |
| 131072 | 72,310 | 6/6 | 46.89 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 55.30 | 95.46 | 5129 | 4/5 |
| prose | 49.70 | 34.66 | 1745 | 5/5 |
| structured | 65.19 | 15.06 | 981 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 48.70 | 51.05 | 0.26 |
| 2 | 73.36 | 39.92 | 0.32 |
| 4 | 110.50 | 30.52 | 0.42 |
| 8 | 165.14 | 22.89 | 0.82 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 41.38 | 4.00, 12.42, 21.07, 29.79 | 0.20 | True |
| 1 | 41.17 | 3.98, 12.17, 20.74, 29.58 | 0.21 | True |
| 2 | 41.43 | 3.98, 12.18, 20.68, 29.22 | 0.17 | True |
| 3 | 41.66 | 3.97, 12.21, 20.78, 29.68 | 0.18 | True |

Median measured wall time **41.43 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.13 | 3,837.45 | 0.01 | 1,083,024.85 | zero cached tokens reported |
| 32768 | 8.15 | 4,020.40 | 0.01 | 2,931,734.81 | zero cached tokens reported |
| 65536 | 16.54 | 3,961.29 | 0.02 | 3,652,455.00 | zero cached tokens reported |
| 131072 | 33.68 | 3,891.40 | 0.02 | 6,917,823.40 | zero cached tokens reported |
| 262144 | 69.13 | 3,792.13 | 0.05 | 4,898,056.80 | zero cached tokens reported |
