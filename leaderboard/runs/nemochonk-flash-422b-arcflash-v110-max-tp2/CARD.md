# NemoChonk-Flash-422B-FITQ2-3.5bpw · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, 128 GB unified memory each) · ArcFlash-Mistral5-4M-2x-Spark v1.1 (engine ea850116ab53, commit 783df658af72480e4121762c8fac72fc8b86079d, AF_PROFILE=max, AF_KV_ATTIC=1, AF_OWNER_FFN=1, AF_QP_LOCAL_FFN=1, AF_MOE_HYBRID_M16=1, AF_FQ3P5_MIN=160, AF_FQ3P5_MAX=160)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `8e71d0ed66f4`

Ranked Protocol 6 · varied decode · seed SHA-256 `d55c3400893b8798e262f0e8f357d320696ddfc692c6ac15bd6cd97500ac6393`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 22.60 | 1200 |
| node-idempotency | True | True | 27.80 | 1591 |
| go-worker-pool | True | True | 166.20 | 6713 |
| go-transfer-ledger | True | True | 127.60 | 5438 |
| statement-redact | True | True | 86.60 | 4055 |
| stock-transfer | True | True | 3.50 | 187 |
| payment-recovery | True | True | 7.60 | 414 |
| ticket-routing | True | True | 2.50 | 104 |
| evidence-revisions | True | True | 3.10 | 154 |
| multilingual-evidence | True | True | 3.60 | 211 |
| long-context-retrieval | True | True | 4.90 | 75 |
| security-boundary | True | True | 4.80 | 273 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.34670 | 3.84 | 0 | 20.78 |
| Long 32K doc | 29,673 | 0.58847 | 1.80 | 0 | 11.48 |
| Overall | 52,384 | 0.91720 | 2.50 | 0 | 32.26 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 165.18 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 13.90 |
| 32768 | 19,100 | 6/6 | 24.77 |
| 65536 | 38,140 | 6/6 | 45.35 |
| 131072 | 72,310 | 6/6 | 81.16 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 55.02 | 127.28 | 6892 | 5/5 |
| prose | 50.26 | 34.69 | 1750 | 5/5 |
| structured | 58.02 | 15.45 | 890 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 49.11 | 51.50 | 0.26 |
| 2 | 75.35 | 39.86 | 0.33 |
| 4 | 111.87 | 30.57 | 0.59 |
| 8 | 142.69 | 19.25 | 0.76 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 49.34 | 4.06, 16.30, 27.38, 39.07 | 0.08 | True |
| 1 | 49.79 | 4.03, 16.31, 27.91, 39.65 | 0.08 | True |
| 2 | 49.50 | 4.03, 15.84, 27.51, 39.18 | 0.08 | True |
| 3 | 49.37 | 4.02, 16.46, 27.92, 39.38 | 0.08 | True |

Median measured wall time **49.50 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.19 | 3,743.24 | 0.01 | 1,376,112.88 | zero cached tokens reported |
| 32768 | 8.39 | 3,904.79 | 0.01 | 2,880,703.30 | zero cached tokens reported |
| 65536 | 16.98 | 3,860.19 | 0.01 | 4,824,854.60 | zero cached tokens reported |
| 131072 | 34.09 | 3,844.73 | 0.03 | 4,355,130.25 | zero cached tokens reported |
| 262144 | 69.75 | 3,758.38 | 0.05 | 5,518,704.87 | zero cached tokens reported |
