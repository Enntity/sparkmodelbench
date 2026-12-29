# DeepSeek-V4.1-Flash-1214-UNCENSORED-JANGHT3.0 · SparkModelBench

2x NVIDIA DGX Spark (GB10) · RAD v0.102.0 (rad-dsv41, quality 6/6 unpruned)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `98a1cad0ece8`

Ranked Protocol 5 · varied decode · seed SHA-256 `afb2eb420ce01f55c15ab25702281077eccd2a8f184b1551442c4ca77c104182`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 19.80 | 1336 |
| node-idempotency | True | True | 14.50 | 1113 |
| go-worker-pool | True | True | 71.90 | 3714 |
| go-transfer-ledger | True | True | 71.20 | 3701 |
| statement-redact | True | True | 92.50 | 5622 |
| stock-transfer | True | True | 4.90 | 298 |
| payment-recovery | True | True | 8.50 | 617 |
| ticket-routing | True | True | 3.20 | 158 |
| evidence-revisions | True | True | 3.90 | 255 |
| multilingual-evidence | True | True | 4.20 | 310 |
| long-context-retrieval | True | True | 4.40 | 78 |
| security-boundary | True | True | 4.70 | 250 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.31688 | 3.73 | 0 | 35.45 |
| Long 32K doc | 31,430 | 0.56737 | 1.76 | 0 | 21.92 |
| Overall | 54,957 | 0.88823 | 2.43 | 0 | 57.37 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 103.81 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 11.19 |
| 32768 | 19,115 | 6/6 | 17.15 |
| 65536 | 38,155 | 6/6 | 26.05 |
| 131072 | 72,325 | 6/6 | 49.42 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 74.65 | 57.05 | 4183 | 5/5 |
| prose | 52.64 | 26.93 | 1448 | 5/5 |
| structured | 155.86 | 5.33 | 739 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 58.40 | 62.87 | 0.32 |
| 2 | 100.64 | 55.17 | 0.37 |
| 4 | 151.29 | 40.78 | 0.44 |
| 8 | 216.89 | 29.22 | 0.62 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 27.25 | 3.27, 5.19, 7.13, 9.10 | 1.80 | True |
| 1 | 26.16 | 2.99, 4.89, 6.86, 8.81 | 1.79 | True |
| 2 | 25.84 | 2.97, 4.87, 6.81, 8.78 | 1.80 | True |
| 3 | 25.73 | 2.96, 4.86, 6.80, 8.77 | 1.80 | True |

Median measured wall time **25.84 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.54 | 5,320.46 | 0.03 | 287,468.86 | zero cached tokens reported |
| 32768 | 4.80 | 6,831.15 | 0.03 | 1,117,255.96 | zero cached tokens reported |
| 65536 | 9.29 | 7,056.16 | 0.03 | 2,172,440.08 | zero cached tokens reported |
| 131072 | 18.70 | 7,010.70 | 0.04 | 3,704,377.81 | zero cached tokens reported |
| 262144 | 38.92 | 6,735.85 | 0.04 | 6,033,372.46 | zero cached tokens reported |
