# sparkchonk-nano · SparkModelBench

1× NVIDIA RTX Spark N1X laptop (6144-core Blackwell RTX GPU, SM121, WSL2 Ubuntu 24.04, 96 GiB CUDA-visible) · SparkChonk 0.1.1-rc.1 (Spark), Atlas 0e143154bbef734174f620f4f27ad1e9fd406294

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `6ad5e2af4c72`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 18.10 | 1200 |
| node-idempotency | True | True | 27.50 | 2031 |
| go-worker-pool | True | True | 177.90 | 10552 |
| go-transfer-ledger | True | True | 107.10 | 5140 |
| statement-redact | False | True | 55.40 | 3748 |
| stock-transfer | True | True | 3.80 | 204 |
| payment-recovery | True | True | 6.40 | 385 |
| ticket-routing | True | True | 3.00 | 178 |
| evidence-revisions | True | True | 3.00 | 191 |
| multilingual-evidence | True | True | 3.60 | 240 |
| long-context-retrieval | True | True | 4.10 | 82 |
| security-boundary | True | True | 4.60 | 344 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.50898 | 4.52 | 0 | 13.93 |
| Long 32K doc | 29,673 | 0.68544 | 1.98 | 0 | 7.27 |
| Overall | 52,384 | 1.04248 | 2.84 | 0 | 21.20 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 197.26 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 15.31 |
| 32768 | 19,100 | 6/6 | 27.50 |
| 65536 | 38,140 | 6/6 | 52.22 |
| 131072 | 72,310 | 6/6 | 102.23 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 83.36 | 49.77 | 4124 | 5/5 |
| prose | 76.95 | 15.96 | 1173 | 5/5 |
| structured | 97.00 | 10.08 | 937 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 76.63 | 82.13 | 0.23 |
| 2 | 107.39 | 62.18 | 0.65 |
| 4 | 153.07 | 44.67 | 0.88 |
| 8 | 152.52 | 44.45 | 4.20 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 27.27 | 3.22, 17.02, 12.89, 8.80 | 6.59 | True |
| 1 | 27.09 | 3.17, 17.06, 12.95, 8.83 | 6.27 | True |
| 2 | 26.95 | 3.16, 17.04, 12.91, 8.80 | 6.26 | True |
| 3 | 26.78 | 3.21, 16.87, 12.77, 8.65 | 6.24 | True |

Median measured wall time **26.95 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.69 | 4,858.39 | 0.03 | 290,136.36 | zero cached tokens reported |
| 32768 | 6.69 | 4,900.37 | 0.04 | 938,722.89 | zero cached tokens reported |
| 65536 | 14.05 | 4,663.82 | 0.04 | 1,739,093.51 | zero cached tokens reported |
| 131072 | 33.76 | 3,882.34 | 0.05 | 2,416,430.07 | zero cached tokens reported |
| 262144 | 96.07 | 2,728.68 | 0.08 | 3,132,808.30 | zero cached tokens reported |
