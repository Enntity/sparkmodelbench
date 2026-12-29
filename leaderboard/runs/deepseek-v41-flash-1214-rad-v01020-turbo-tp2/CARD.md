# DeepSeek-V4.1-Flash-1214-UNCENSORED-JANGHT3.0 · SparkModelBench

2x NVIDIA DGX Spark (GB10) · RAD v0.102.0 (rad-dsv41, turbo --expert-top-p 0.85 min_k=3)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `98a1cad0ece8`

Ranked Protocol 5 · varied decode · seed SHA-256 `16e069b32f239e929afa39c933ea176451d05e7aeea5b4fe90eb4d6494706417`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 14.70 | 1112 |
| node-idempotency | True | True | 15.90 | 1371 |
| go-worker-pool | True | True | 101.40 | 5890 |
| go-transfer-ledger | True | True | 73.90 | 3583 |
| statement-redact | True | True | 74.30 | 5100 |
| stock-transfer | True | True | 4.70 | 307 |
| payment-recovery | True | True | 7.90 | 596 |
| ticket-routing | True | True | 3.10 | 181 |
| evidence-revisions | True | True | 3.50 | 255 |
| multilingual-evidence | True | True | 4.00 | 302 |
| long-context-retrieval | True | True | 4.20 | 78 |
| security-boundary | True | True | 8.60 | 491 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.31599 | 3.73 | 0 | 35.17 |
| Long 32K doc | 31,430 | 0.56726 | 1.76 | 0 | 21.95 |
| Overall | 54,957 | 0.88779 | 2.43 | 0 | 57.12 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 106.09 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 11.34 |
| 32768 | 19,115 | 6/6 | 18.24 |
| 65536 | 38,155 | 6/6 | 27.99 |
| 131072 | 72,325 | 6/6 | 48.52 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 84.08 | 48.70 | 3791 | 5/5 |
| prose | 57.17 | 26.10 | 1477 | 5/5 |
| structured | 147.80 | 5.78 | 738 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 71.73 | 81.31 | 0.33 |
| 2 | 112.26 | 61.04 | 0.37 |
| 4 | 170.29 | 46.77 | 0.44 |
| 8 | 248.81 | 33.61 | 0.60 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 24.98 | 3.26, 5.15, 7.03, 8.97 | 1.78 | True |
| 1 | 24.54 | 2.95, 4.81, 6.73, 8.65 | 1.78 | True |
| 2 | 25.28 | 2.95, 4.81, 6.72, 8.63 | 1.76 | True |
| 3 | 25.01 | 2.95, 4.82, 6.70, 8.64 | 1.79 | True |

Median measured wall time **25.01 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.54 | 5,328.64 | 0.03 | 301,920.17 | zero cached tokens reported |
| 32768 | 4.74 | 6,914.33 | 0.03 | 1,138,133.44 | zero cached tokens reported |
| 65536 | 9.19 | 7,129.16 | 0.03 | 2,132,222.80 | zero cached tokens reported |
| 131072 | 18.53 | 7,072.47 | 0.04 | 3,753,063.80 | zero cached tokens reported |
| 262144 | 38.58 | 6,794.79 | 0.04 | 6,020,762.52 | zero cached tokens reported |
