# mistralai/NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04.4 LTS, driver 580.173.02, GPU clocks at stock dynamic boost · SmallTide v0.4.3+ (smalltide-cli, SM121, commit cba9e4763a265dd4d5531b0c91e409993385ab48)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `37fb27adbbcf`

Ranked Protocol 5 · varied decode · seed SHA-256 `4458f3bf15b807979f1e1b4914f19083c554116d49ab35d0e2810d85fe359698`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 16.70 | 1167 |
| node-idempotency | True | True | 23.60 | 1752 |
| go-worker-pool | True | True | 253.80 | 15298 |
| go-transfer-ledger | True | True | 233.30 | 14105 |
| statement-redact | True | True | 158.50 | 10320 |
| stock-transfer | True | True | 2.60 | 146 |
| payment-recovery | True | True | 13.10 | 863 |
| ticket-routing | True | True | 2.40 | 138 |
| evidence-revisions | True | True | 2.50 | 182 |
| multilingual-evidence | True | True | 2.70 | 197 |
| long-context-retrieval | True | True | 3.40 | 71 |
| security-boundary | True | True | 6.90 | 457 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45361 | 4.28 | 0 | 34.40 |
| Long 32K doc | 29,673 | 0.65037 | 1.92 | 0 | 33.98 |
| Overall | 52,384 | 0.99862 | 2.71 | 0 | 68.37 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 161.50 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 13.32 |
| 32768 | 19,100 | 6/6 | 23.60 |
| 65536 | 38,140 | 6/6 | 43.77 |
| 131072 | 72,310 | 6/6 | 80.81 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 72.53 | 90.10 | 6546 | 3/5 |
| prose | 62.12 | 36.69 | 2268 | 5/5 |
| structured | 134.14 | 7.76 | 1002 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 66.73 | 69.76 | 0.18 |
| 2 | 101.29 | 54.60 | 0.24 |
| 4 | 157.76 | 43.27 | 0.25 |
| 8 | 243.79 | 32.34 | 0.33 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 21.88 | 2.56, 4.28, 5.99, 7.73 | 1.43 | True |
| 1 | 23.12 | 3.56, 5.26, 6.95, 8.67 | 1.42 | True |
| 2 | 22.50 | 2.74, 4.51, 6.25, 8.00 | 1.45 | True |
| 3 | 22.31 | 2.73, 4.49, 6.19, 7.92 | 1.43 | True |

Median measured wall time **22.50 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.35 | 6,053.34 | 0.01 | 606,859.77 | zero cached tokens reported |
| 32768 | 5.50 | 5,957.82 | 0.01 | 3,661,638.17 | zero cached tokens reported |
| 65536 | 11.28 | 5,807.66 | 0.01 | 6,115,144.16 | zero cached tokens reported |
| 131072 | 23.70 | 5,531.67 | 0.01 | 9,600,937.59 | zero cached tokens reported |
| 262144 | 53.13 | 4,934.22 | 0.02 | 14,006,411.63 | zero cached tokens reported |
