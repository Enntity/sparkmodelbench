# NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04.5 LTS, driver 580.178.04, Enntity/sparkgov 0.1.4 (balanced dynamic boost, 2205 MHz fail-safe floor) · andginja/spark.cu v10.7 (e218fb01ca5bb485f6c12b165455c400220c2015, preset v10-crown)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ced1dfe93974`

Ranked Protocol 5 · varied decode · seed SHA-256 `6db8f28b4038848381fc24cf0b5c70ad5ad862634ffcd86631a65f1375a5775b`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 14.80 | 1425 |
| node-idempotency | True | True | 29.20 | 2635 |
| go-worker-pool | True | True | 112.70 | 7798 |
| go-transfer-ledger | True | True | 135.20 | 9487 |
| statement-redact | True | True | 48.10 | 3560 |
| stock-transfer | True | True | 2.40 | 188 |
| payment-recovery | True | True | 5.50 | 452 |
| ticket-routing | True | True | 1.70 | 120 |
| evidence-revisions | True | True | 2.30 | 198 |
| multilingual-evidence | True | True | 2.30 | 204 |
| long-context-retrieval | True | True | 2.40 | 81 |
| security-boundary | True | True | 5.80 | 437 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.46037 | 4.31 | 0 | 11.56 |
| Long 32K doc | 29,673 | 0.65602 | 1.93 | 0 | 8.11 |
| Overall | 52,384 | 1.00475 | 2.73 | 0 | 19.67 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 64.09 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 6.72 |
| 32768 | 19,100 | 6/6 | 9.66 |
| 65536 | 38,140 | 6/6 | 13.50 |
| 131072 | 72,310 | 6/6 | 34.21 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 112.04 | 29.09 | 3115 | 5/5 |
| prose | 91.08 | 24.52 | 2258 | 5/5 |
| structured | 206.13 | 4.82 | 985 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 99.20 | 105.68 | 0.17 |
| 2 | 148.02 | 79.56 | 0.17 |
| 4 | 234.19 | 61.81 | 0.19 |
| 8 | 343.17 | 45.50 | 0.25 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 14.62 | 6.19, 5.19, 4.21, 3.21 | 0.04 | True |
| 1 | 14.74 | 6.17, 5.17, 4.20, 3.20 | 0.04 | True |
| 2 | 14.87 | 6.17, 5.17, 4.20, 3.20 | 0.04 | True |
| 3 | 14.76 | 6.17, 5.17, 4.20, 3.20 | 0.04 | True |

Median measured wall time **14.76 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.84 | 9,788.00 | 0.01 | 1,545,952.07 | zero cached tokens reported |
| 32768 | 3.13 | 10,474.11 | 0.01 | 4,334,391.53 | zero cached tokens reported |
| 65536 | 6.34 | 10,333.84 | 0.01 | 5,612,881.12 | zero cached tokens reported |
| 131072 | 13.22 | 9,911.95 | 0.01 | 8,537,780.09 | zero cached tokens reported |
| 262144 | 30.14 | 8,696.60 | 0.03 | 10,109,679.91 | zero cached tokens reported |
