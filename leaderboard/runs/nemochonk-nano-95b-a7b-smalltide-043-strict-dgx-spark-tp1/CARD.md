# mistralai/NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04.4 LTS, driver 580.173.02, GPU clocks at stock dynamic boost · SmallTide v0.4.3 (smalltide-cli, SM121, commit cba9e4763a265dd4d5531b0c91e409993385ab48)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `37fb27adbbcf`

Ranked Protocol 5 · varied decode · seed SHA-256 `44436b62fb075cc5018f1551fa5ddcd03ecf2ea8b69d706999f1e0a80542b462`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 17.30 | 964 |
| node-idempotency | True | True | 34.00 | 2030 |
| go-worker-pool | True | True | 221.60 | 10248 |
| go-transfer-ledger | True | True | 161.90 | 7707 |
| statement-redact | True | True | 184.00 | 9463 |
| stock-transfer | True | True | 3.10 | 146 |
| payment-recovery | True | True | 9.40 | 526 |
| ticket-routing | True | True | 3.10 | 131 |
| evidence-revisions | True | True | 3.30 | 192 |
| multilingual-evidence | True | True | 3.70 | 218 |
| long-context-retrieval | True | True | 4.30 | 71 |
| security-boundary | True | True | 8.70 | 473 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45000 | 4.26 | 0 | 43.24 |
| Long 32K doc | 29,673 | 0.64569 | 1.91 | 0 | 42.73 |
| Overall | 52,384 | 0.99440 | 2.70 | 0 | 85.97 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 203.50 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 17.42 |
| 32768 | 19,100 | 6/6 | 30.09 |
| 65536 | 38,140 | 6/6 | 54.94 |
| 131072 | 72,310 | 6/6 | 101.05 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 56.52 | 91.59 | 5165 | 3/5 |
| prose | 51.98 | 48.19 | 2639 | 5/5 |
| structured | 108.33 | 9.49 | 1002 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 49.42 | 51.35 | 0.21 |
| 2 | 81.42 | 43.05 | 0.29 |
| 4 | 141.86 | 38.63 | 0.33 |
| 8 | 209.44 | 28.99 | 0.39 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 26.95 | 3.23, 6.94, 9.57, 11.15 | 1.29 | True |
| 1 | 28.12 | 6.12, 6.90, 10.62, 12.18 | 1.27 | True |
| 2 | 27.24 | 3.50, 7.24, 9.90, 11.49 | 1.29 | True |
| 3 | 27.55 | 3.57, 7.28, 9.90, 11.46 | 1.28 | True |

Median measured wall time **27.55 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.66 | 4,932.27 | 0.01 | 544,463.65 | zero cached tokens reported |
| 32768 | 6.81 | 4,810.44 | 0.01 | 3,647,373.11 | zero cached tokens reported |
| 65536 | 13.92 | 4,708.66 | 0.01 | 6,194,328.92 | zero cached tokens reported |
| 131072 | 29.68 | 4,416.77 | 0.01 | 10,075,486.20 | zero cached tokens reported |
| 262144 | 66.34 | 3,951.23 | 0.02 | 15,684,097.16 | zero cached tokens reported |
