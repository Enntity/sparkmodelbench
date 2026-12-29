# DeepSeek-V4.1-Flash-1214-DERISKED-FP8-Pico · SparkModelBench

4x NVIDIA DGX Spark (GB10, 512 GiB UMA, GPU capped at 2200 MHz, CPU capped at 1800 MHz) · artik777/DeepSeek-V4.1-Flash-1214-4x-DGX-Spark v1.2.0 (6121fd48a629105baabd027f0cfba03605491af7, exp-rd-mega42b + prod-w42b + dsgx10-vision sidecar)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `4948c677f2cf`

Ranked Protocol 5 · varied decode · seed SHA-256 `c0321b01e8a9d6ac1f604f67deed5265714e437ec2ca1470c8675cc14e2c18f4`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 6.90 | 970 |
| node-idempotency | True | True | 17.80 | 2621 |
| go-worker-pool | True | True | 72.80 | 4092 |
| go-transfer-ledger | True | True | 70.30 | 3984 |
| statement-redact | True | True | 69.50 | 8717 |
| stock-transfer | True | True | 2.90 | 377 |
| payment-recovery | True | True | 5.50 | 699 |
| ticket-routing | True | True | 1.60 | 207 |
| evidence-revisions | True | True | 1.70 | 258 |
| multilingual-evidence | True | True | 2.00 | 308 |
| long-context-retrieval | True | True | 0.90 | 129 |
| security-boundary | True | True | 4.40 | 529 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29122 | 3.64 | 0 | 14.45 |
| Long 32K doc | 31,430 | 0.55866 | 1.75 | 0 | 5.17 |
| Overall | 54,957 | 0.87227 | 2.39 | 0 | 19.63 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 36.99 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 3.52 |
| 32768 | 19,115 | 6/6 | 7.44 |
| 65536 | 38,155 | 6/6 | 13.31 |
| 131072 | 72,325 | 6/6 | 12.72 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 173.36 | 29.47 | 4916 | 5/5 |
| prose | 122.53 | 15.43 | 1868 | 5/5 |
| structured | 274.20 | 2.90 | 712 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 121.79 | 129.59 | 0.20 |
| 2 | 158.55 | 90.26 | 0.20 |
| 4 | 242.46 | 67.35 | 0.26 |
| 8 | 371.77 | 52.26 | 0.36 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 9.23 | 0.83, 0.86, 0.87, 0.88 | 0.83 | True |
| 1 | 9.05 | 0.82, 0.85, 0.86, 0.87 | 0.84 | True |
| 2 | 9.01 | 0.81, 0.86, 0.85, 0.88 | 0.87 | True |
| 3 | 9.06 | 0.81, 0.85, 0.86, 0.86 | 0.84 | True |

Median measured wall time **9.05 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.45 | 18,183.19 | 0.01 | 655,989.75 | zero cached tokens reported |
| 32768 | 1.48 | 22,076.67 | 0.01 | 3,291,942.94 | zero cached tokens reported |
| 65536 | 2.90 | 22,619.08 | 0.01 | 4,877,642.16 | zero cached tokens reported |
| 131072 | 5.72 | 22,911.87 | 0.01 | 10,205,715.18 | zero cached tokens reported |
| 262144 | 11.60 | 22,599.06 | 0.02 | 11,903,192.12 | zero cached tokens reported |
