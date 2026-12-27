# mistralai/NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04.4 LTS, driver 580.173.02, GPU clocks at stock dynamic boost · SmallTide v0.4.3 (smalltide-cli, SM121, commit c76520f9e894247c263b0cca583c512d5ae61bf8)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `e05afdd53725`

Ranked Protocol 5 · varied decode · seed SHA-256 `84765d2f4166037f4cdc2fe75c1451509cd295fe4872c6a2d5dbf8e3bcb588f8`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 19.90 | 1139 |
| node-idempotency | True | True | 27.50 | 1745 |
| go-worker-pool | True | True | 225.60 | 10412 |
| go-transfer-ledger | True | True | 134.40 | 6695 |
| statement-redact | True | True | 150.00 | 8298 |
| stock-transfer | True | True | 3.00 | 146 |
| payment-recovery | True | True | 15.10 | 810 |
| ticket-routing | True | True | 2.80 | 138 |
| evidence-revisions | True | True | 3.10 | 192 |
| multilingual-evidence | True | True | 3.40 | 209 |
| long-context-retrieval | True | True | 4.60 | 85 |
| security-boundary | True | True | 10.50 | 576 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.44975 | 4.26 | 0 | 43.37 |
| Long 32K doc | 29,673 | 0.64589 | 1.91 | 0 | 42.91 |
| Overall | 52,384 | 0.99440 | 2.70 | 0 | 86.28 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 202.90 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 17.16 |
| 32768 | 19,100 | 6/6 | 29.59 |
| 65536 | 38,140 | 6/6 | 55.24 |
| 131072 | 72,310 | 6/6 | 100.91 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 60.16 | 75.01 | 4560 | 5/5 |
| prose | 66.80 | 40.47 | 2204 | 5/5 |
| structured | 112.06 | 9.13 | 991 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 51.22 | 53.39 | 0.21 |
| 2 | 86.52 | 45.61 | 0.29 |
| 4 | 140.67 | 38.07 | 0.33 |
| 8 | 216.19 | 29.19 | 0.39 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 26.73 | 3.24, 6.99, 9.62, 11.19 | 1.28 | True |
| 1 | 28.13 | 6.00, 6.77, 10.51, 12.08 | 1.28 | True |
| 2 | 27.11 | 3.52, 7.26, 9.91, 11.50 | 1.28 | True |
| 3 | 27.12 | 3.56, 7.28, 9.89, 11.45 | 1.28 | True |

Median measured wall time **27.12 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.69 | 4,837.88 | 0.01 | 642,106.91 | zero cached tokens reported |
| 32768 | 7.08 | 4,628.40 | 0.01 | 3,545,169.32 | zero cached tokens reported |
| 65536 | 14.04 | 4,668.41 | 0.01 | 6,873,924.90 | zero cached tokens reported |
| 131072 | 29.84 | 4,393.05 | 0.01 | 10,333,648.69 | zero cached tokens reported |
| 262144 | 66.41 | 3,947.18 | 0.02 | 14,274,885.65 | zero cached tokens reported |
