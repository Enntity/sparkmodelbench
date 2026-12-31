# inkling-2-mini · SparkModelBench

1x NVIDIA DGX Spark GB10 (128GB) · spark-plug v1.0.0 (2200 MHz house cap, strictly lossless, Looped-DFlash2 + Vision)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `6703789a2ea8`

Ranked Protocol 6 · varied decode · seed SHA-256 `44fb55ad115953dc4c06527a75b0e44dc55de2e50eac0af1e531cf365cf93ff4`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.00 | 1103 |
| node-idempotency | True | True | 17.50 | 1819 |
| go-worker-pool | True | True | 203.60 | 4117 |
| go-transfer-ledger | True | True | 56.20 | 3321 |
| statement-redact | True | True | 30.80 | 2134 |
| stock-transfer | True | True | 3.40 | 262 |
| payment-recovery | True | True | 3.80 | 410 |
| ticket-routing | True | True | 2.00 | 166 |
| evidence-revisions | True | True | 3.60 | 394 |
| multilingual-evidence | True | True | 3.80 | 410 |
| long-context-retrieval | True | True | 4.70 | 219 |
| security-boundary | True | True | 6.80 | 552 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 29,490 | 1.09600 | 2.99 | 0 | 14.33 |
| Long 32K doc | 42,107 | 0.44364 | 1.56 | 0 | 11.78 |
| Overall | 71,597 | 0.71234 | 2.04 | 0 | 26.11 |

## Enntity · long-context 2-hop needles

Overall: **23/24** (95.83%) in 152.60 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 15.39 |
| 32768 | 19,104 | 6/6 | 18.13 |
| 65536 | 38,144 | 6/6 | 28.25 |
| 131072 | 72,314 | 5/6 | 90.83 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 102.22 | 38.00 | 3981 | 5/5 |
| prose | 64.51 | 21.00 | 1389 | 5/5 |
| structured | 546.48 | 2.27 | 1110 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 73.94 | 78.16 | 0.21 |
| 2 | 114.76 | 63.07 | 0.36 |
| 4 | 178.07 | 50.88 | 0.41 |
| 8 | 271.07 | 37.73 | 0.47 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 22.23 | 9.29, 8.45, 7.62, 6.83 | 0.13 | True |
| 1 | 21.64 | 9.11, 8.24, 7.38, 6.55 | 0.12 | True |
| 2 | 21.56 | 9.07, 8.20, 7.34, 6.51 | 0.10 | True |
| 3 | 21.59 | 9.07, 8.20, 7.34, 6.51 | 0.10 | True |

Median measured wall time **21.59 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.12 | 7,330.64 | 0.08 | 104,038.61 | zero cached tokens reported |
| 32768 | 4.93 | 6,645.42 | 0.09 | 367,849.12 | zero cached tokens reported |
| 65536 | 11.40 | 5,749.27 | 0.13 | 512,729.04 | zero cached tokens reported |
| 131072 | 29.06 | 4,510.94 | 0.14 | 973,745.60 | zero cached tokens reported |
| 262144 | 83.69 | 3,132.20 | 0.19 | 1,359,202.76 | zero cached tokens reported |
