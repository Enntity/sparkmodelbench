# NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · ArcFlash NCN v1.0.0 (bench, cf02066)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `cf9b26b9ea6e`

Ranked Protocol 6 · varied decode · seed SHA-256 `fc962f3768ee13b99f24450b55d2d2d701fd0c792b220bc9c7eb34a6a99a5c7c`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 8.20 | 858 |
| node-idempotency | True | True | 18.80 | 1879 |
| go-worker-pool | True | True | 184.00 | 12575 |
| go-transfer-ledger | True | True | 119.90 | 8749 |
| statement-redact | True | True | 54.20 | 4398 |
| stock-transfer | True | True | 2.30 | 185 |
| payment-recovery | True | True | 5.10 | 431 |
| ticket-routing | True | True | 1.60 | 127 |
| evidence-revisions | True | True | 2.20 | 193 |
| multilingual-evidence | True | True | 2.10 | 201 |
| long-context-retrieval | True | True | 2.00 | 75 |
| security-boundary | True | True | 5.90 | 630 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45566 | 4.29 | 0 | 11.93 |
| Long 32K doc | 29,673 | 0.65772 | 1.93 | 0 | 7.64 |
| Overall | 52,384 | 1.00367 | 2.73 | 0 | 19.57 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 56.63 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 5.18 |
| 32768 | 19,100 | 6/6 | 7.02 |
| 65536 | 38,140 | 6/6 | 12.12 |
| 131072 | 72,310 | 6/6 | 32.31 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 109.72 | 27.27 | 3021 | 5/5 |
| prose | 85.77 | 19.54 | 1850 | 5/5 |
| structured | 309.85 | 3.41 | 985 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 99.50 | 105.78 | 0.16 |
| 2 | 155.12 | 82.77 | 0.17 |
| 4 | 250.63 | 66.62 | 0.20 |
| 8 | 368.99 | 49.31 | 0.27 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 13.93 | 1.41, 1.85, 2.29, 2.75 | 1.45 | True |
| 1 | 13.74 | 1.41, 1.85, 2.29, 2.73 | 1.44 | True |
| 2 | 13.92 | 1.40, 1.84, 2.27, 2.71 | 1.44 | True |
| 3 | 13.89 | 1.41, 1.84, 2.28, 2.72 | 1.45 | True |

Median measured wall time **13.89 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.76 | 10,746.40 | 0.00 | 13,884,745.76 | zero cached tokens reported |
| 32768 | 2.80 | 11,706.41 | 0.00 | 33,991,701.24 | zero cached tokens reported |
| 65536 | 5.75 | 11,391.51 | 0.00 | 59,578,181.82 | zero cached tokens reported |
| 131072 | 12.03 | 10,895.32 | 0.00 | 79,921,951.22 | zero cached tokens reported |
| 262144 | 26.07 | 10,057.37 | 0.00 | 99,485,388.99 | zero cached tokens reported |
