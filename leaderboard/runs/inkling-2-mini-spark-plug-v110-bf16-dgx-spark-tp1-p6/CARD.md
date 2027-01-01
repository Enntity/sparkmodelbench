# inkling-2-mini · SparkModelBench

1x NVIDIA DGX Spark GB10 (128GB) · spark-plug (2200 MHz house cap, pure BF16 dense / Official weights)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `6703789a2ea8`

Ranked Protocol 6 · varied decode · seed SHA-256 `ed79f4f71d6c279cbb3eeb13754878c5a309dceb27fafa670f5dc6e21378732c`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.00 | 1103 |
| node-idempotency | True | True | 22.90 | 2448 |
| go-worker-pool | True | True | 66.30 | 3936 |
| go-transfer-ledger | True | True | 59.20 | 3643 |
| statement-redact | True | True | 41.10 | 2920 |
| stock-transfer | True | True | 3.30 | 244 |
| payment-recovery | True | True | 3.80 | 389 |
| ticket-routing | True | True | 2.20 | 162 |
| evidence-revisions | True | True | 4.20 | 411 |
| multilingual-evidence | True | True | 3.80 | 411 |
| long-context-retrieval | True | True | 6.20 | 321 |
| security-boundary | True | True | 7.00 | 513 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 29,490 | 1.09460 | 2.99 | 0 | 14.79 |
| Long 32K doc | 42,107 | 0.44303 | 1.56 | 0 | 12.05 |
| Overall | 71,597 | 0.71141 | 2.04 | 0 | 26.84 |

## Enntity · long-context 2-hop needles

Overall: **20/24** (83.33%) in 276.30 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 14.69 |
| 32768 | 19,104 | 5/6 | 57.60 |
| 65536 | 38,144 | 5/6 | 69.76 |
| 131072 | 72,314 | 4/6 | 134.25 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 102.11 | 30.29 | 3120 | 5/5 |
| prose | 64.00 | 21.25 | 1342 | 5/5 |
| structured | 558.51 | 2.33 | 1185 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 78.78 | 84.22 | 0.22 |
| 2 | 116.84 | 63.65 | 0.27 |
| 4 | 172.36 | 47.87 | 0.45 |
| 8 | 264.39 | 36.51 | 0.50 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 24.14 | 9.93, 9.06, 8.21, 7.40 | 0.11 | True |
| 1 | 23.30 | 9.74, 8.87, 8.01, 7.20 | 0.11 | True |
| 2 | 23.04 | 9.74, 8.87, 8.01, 7.19 | 0.10 | True |
| 3 | 23.38 | 9.70, 8.83, 7.97, 7.15 | 0.11 | True |

Median measured wall time **23.30 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.20 | 6,828.59 | 0.07 | 118,154.41 | zero cached tokens reported |
| 32768 | 5.21 | 6,291.10 | 0.08 | 416,922.20 | zero cached tokens reported |
| 65536 | 11.98 | 5,471.98 | 0.09 | 736,285.09 | zero cached tokens reported |
| 131072 | 30.20 | 4,339.46 | 0.11 | 1,160,586.53 | zero cached tokens reported |
| 262144 | 86.19 | 3,041.48 | 0.17 | 1,593,115.69 | zero cached tokens reported |
