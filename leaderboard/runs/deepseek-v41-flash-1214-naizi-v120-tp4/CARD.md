# DeepSeek-V4.1-Flash-1214-0104 · SparkModelBench

4x NVIDIA DGX Spark GB10 (512 GiB UMA, 2197 MHz) · NaiZi v1.2.0

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `37fb27adbbcf`

Ranked Protocol 5 · varied decode · seed SHA-256 `88bfff7fb861446783cf56eae92ff97a77d6d1546b953472bf3bc8a7ce288c4f`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.30 | 1049 |
| node-idempotency | True | True | 22.70 | 2040 |
| go-worker-pool | True | True | 120.20 | 9125 |
| go-transfer-ledger | True | True | 78.40 | 5150 |
| statement-redact | True | False | 302.90 | 28804 |
| stock-transfer | True | True | 6.70 | 443 |
| payment-recovery | True | True | 10.40 | 687 |
| ticket-routing | True | True | 3.50 | 226 |
| evidence-revisions | True | True | 3.50 | 289 |
| multilingual-evidence | True | True | 5.30 | 418 |
| long-context-retrieval | True | True | 2.70 | 126 |
| security-boundary | True | True | 11.80 | 846 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29397 | 3.65 | 0 | 128.07 |
| Long 32K doc | 31,430 | 0.55161 | 1.74 | 0 | 158.02 |
| Overall | 54,957 | 0.86942 | 2.39 | 0 | 286.09 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 93.45 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 10.29 |
| 32768 | 19,115 | 6/6 | 16.23 |
| 65536 | 38,155 | 6/6 | 24.72 |
| 131072 | 72,325 | 6/6 | 42.21 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 102.21 | 54.46 | 5508 | 5/5 |
| prose | 72.79 | 27.11 | 1988 | 5/5 |
| structured | 133.12 | 5.92 | 762 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 115.25 | 126.70 | 0.21 |
| 2 | 153.73 | 83.96 | 0.29 |
| 4 | 207.73 | 62.21 | 0.39 |
| 8 | 307.07 | 44.34 | 0.60 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 15.79 | 1.16, 1.33, 1.53, 1.75 | 1.22 | True |
| 1 | 14.98 | 1.16, 1.32, 1.54, 1.75 | 1.25 | True |
| 2 | 15.56 | 1.16, 1.32, 1.58, 1.99 | 1.43 | True |
| 3 | 14.42 | 1.16, 1.32, 1.52, 1.73 | 1.23 | True |

Median measured wall time **14.98 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.62 | 13,183.96 | 0.00 | 5,450,432.47 | zero cached tokens reported |
| 32768 | 1.95 | 16,823.72 | 0.00 | 11,707,038.23 | zero cached tokens reported |
| 65536 | 3.77 | 17,365.70 | 0.00 | 17,210,084.03 | zero cached tokens reported |
| 131072 | 7.49 | 17,511.67 | 0.00 | 30,467,689.45 | zero cached tokens reported |
| 262144 | 15.06 | 17,407.10 | 0.01 | 24,306,351.41 | zero cached tokens reported |
