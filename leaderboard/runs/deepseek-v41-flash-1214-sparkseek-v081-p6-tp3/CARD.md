# sparkseek · SparkModelBench

3x NVIDIA DGX Spark GB10, 128 GB per node, driver 580.196.07, dynamic sparkgov · SparkSeek v0.8.1 @ 6ca007d140e95fb475f63f2e4300ba1518b74716, Enntity/atlas @ 1b1f6e31421262e8b972ec127e7b4a46b1f13f0d with OneCopy

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `fe5c0a9c8f50`

Ranked Protocol 6 · varied decode · seed SHA-256 `e26314644a5152c8064870909ad7dc39f51a89577f6504c6056a5af8d2180a9e`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.00 | 1066 |
| node-idempotency | True | True | 20.40 | 1920 |
| go-worker-pool | True | True | 106.10 | 6351 |
| go-transfer-ledger | True | True | 87.40 | 5787 |
| statement-redact | False | True | 256.20 | 22988 |
| stock-transfer | True | True | 5.70 | 393 |
| payment-recovery | True | True | 8.30 | 693 |
| ticket-routing | True | True | 3.10 | 183 |
| evidence-revisions | True | True | 3.00 | 258 |
| multilingual-evidence | True | True | 3.90 | 309 |
| long-context-retrieval | True | True | 2.70 | 126 |
| security-boundary | True | True | 7.90 | 497 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29793 | 3.66 | 0 | 32.03 |
| Long 32K doc | 31,430 | 0.55663 | 1.74 | 0 | 23.85 |
| Overall | 54,957 | 0.87398 | 2.40 | 0 | 55.89 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 78.63 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 8.22 |
| 32768 | 19,115 | 6/6 | 11.65 |
| 65536 | 38,155 | 6/6 | 18.27 |
| 131072 | 72,325 | 6/6 | 40.49 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 90.87 | 55.21 | 4899 | 5/5 |
| prose | 61.89 | 27.84 | 1683 | 5/5 |
| structured | 120.62 | 6.36 | 763 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 67.92 | 72.63 | 0.26 |
| 2 | 97.57 | 52.93 | 0.31 |
| 4 | 144.66 | 41.25 | 0.38 |
| 8 | 178.38 | 25.99 | 0.57 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 19.78 | 1.47, 1.89, 2.35, 2.80 | 1.46 | True |
| 1 | 19.72 | 1.42, 1.84, 2.30, 2.75 | 1.47 | True |
| 2 | 19.55 | 1.42, 1.84, 2.29, 2.72 | 1.45 | True |
| 3 | 19.48 | 1.43, 1.86, 2.32, 2.79 | 1.48 | True |

Median measured wall time **19.55 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.81 | 10,179.75 | 0.01 | 1,147,660.41 | zero cached tokens reported |
| 32768 | 2.71 | 12,089.59 | 0.01 | 2,869,352.01 | zero cached tokens reported |
| 65536 | 5.39 | 12,160.46 | 0.04 | 1,878,575.93 | zero cached tokens reported |
| 131072 | 10.72 | 12,221.46 | 0.06 | 2,179,846.66 | zero cached tokens reported |
| 262144 | 20.91 | 12,534.60 | 0.26 | 999,672.04 | zero cached tokens reported |
