# DeepSeek-V4.1-Flash-1214 · SparkModelBench

1x NVIDIA DGX Spark class (MSI EdgeXpert, GB10, 128 GB) · runtimenoteslabs/DeepSeek-V4.1-Flash-1214-1x-DGX-Spark @ 49ea336e71704a4fa0613729bb51dbb8a8df9fc3 (fork of fly9i/spark-engine 4f420296)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `98a1cad0ece8`

Ranked Protocol 5 · varied decode · seed SHA-256 `155c912dd38e508bc9e0dc6bf9f02f528c7560e2b4e1c5b2e74909a2bf6ee257`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 26.00 | 973 |
| node-idempotency | True | True | 43.70 | 1941 |
| go-worker-pool | False | False | 319.90 | 279 |
| go-transfer-ledger | True | True | 293.60 | 10020 |
| statement-redact | False | False | 301.10 | 980 |
| stock-transfer | True | True | 11.90 | 418 |
| payment-recovery | True | True | 25.10 | 877 |
| ticket-routing | True | True | 9.60 | 258 |
| evidence-revisions | True | True | 9.20 | 316 |
| multilingual-evidence | True | True | 8.80 | 312 |
| long-context-retrieval | True | True | 12.90 | 123 |
| security-boundary | True | True | 24.80 | 667 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.35311 | 3.87 | 0 | 108.85 |
| Long 32K doc | 31,430 | 0.58362 | 1.79 | 0 | 69.83 |
| Overall | 54,957 | 0.91304 | 2.49 | 0 | 178.68 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 246.83 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 28.11 |
| 32768 | 19,115 | 6/6 | 43.92 |
| 65536 | 38,155 | 6/6 | 67.59 |
| 131072 | 72,325 | 6/6 | 107.21 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 39.51 | 187.97 | 7217 | 5/5 |
| prose | 27.97 | 92.59 | 2384 | 5/5 |
| structured | 56.02 | 16.78 | 828 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 27.03 | 31.75 | 1.64 |
| 2 | 38.44 | 23.16 | 1.96 |
| 4 | 54.55 | 16.43 | 2.68 |
| 8 | 54.97 | 15.87 | 10.84 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 75.28 | 43.37, 43.48, 41.97, 41.98 | 0.64 | True |
| 1 | 67.41 | 36.46, 36.56, 35.04, 35.07 | 0.59 | True |
| 2 | 67.11 | 36.97, 37.07, 35.54, 35.57 | 0.58 | True |
| 3 | 67.27 | 36.49, 36.57, 35.04, 35.06 | 0.57 | True |

Median measured wall time **67.27 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 5.92 | 1,384.12 | 0.42 | 19,396.28 | zero cached tokens reported |
| 32768 | 18.37 | 1,783.60 | 0.32 | 101,636.46 | zero cached tokens reported |
| 65536 | 34.40 | 1,904.88 | 0.36 | 183,509.98 | zero cached tokens reported |
| 131072 | 69.20 | 1,894.00 | 0.42 | 308,551.36 | zero cached tokens reported |
| 262144 | 142.09 | 1,844.86 | 0.48 | 549,455.25 | zero cached tokens reported |
