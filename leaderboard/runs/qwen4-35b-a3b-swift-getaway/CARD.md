# Qwen/Qwen4-35B-A3B · SparkModelBench

1× NVIDIA DGX Spark GB10, 128 GB unified · Swift Getaway 4188ef188c7f6365d55080f55a00226bffaf71f9 on ALDRISE V5.9.2 (42ec68eb1f2b)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ea9b26760e03`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 5.80 | 836 |
| node-idempotency | True | True | 9.30 | 1756 |
| go-worker-pool | False | True | 40.10 | 2515 |
| go-transfer-ledger | True | True | 50.40 | 2903 |
| statement-redact | False | True | 20.20 | 2332 |
| stock-transfer | True | True | 3.10 | 424 |
| payment-recovery | True | True | 4.40 | 637 |
| ticket-routing | True | True | 1.70 | 207 |
| evidence-revisions | True | True | 2.10 | 274 |
| multilingual-evidence | True | True | 2.50 | 317 |
| long-context-retrieval | True | True | 3.70 | 250 |
| security-boundary | False | True | 6.10 | 739 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.32283 | 3.75 | 0 | 11.63 |
| Long 32K doc | 31,466 | 0.61786 | 1.85 | 0 | 7.38 |
| Overall | 55,671 | 0.92437 | 2.52 | 0 | 19.00 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 196.12 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 15.01 |
| 32768 | 38,153 | 6/6 | 27.48 |
| 65536 | 76,233 | 6/6 | 52.77 |
| 131072 | 144,573 | 6/6 | 100.86 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 229.95 | 10.86 | 2369 | 5/5 |
| prose | 123.06 | 14.07 | 1732 | 5/5 |
| structured | 409.46 | 2.90 | 1132 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 154.17 | 186.50 | 0.15 |
| 2 | 207.72 | 113.86 | 0.21 |
| 4 | 304.23 | 88.86 | 0.36 |
| 8 | 424.84 | 63.64 | 0.64 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 16.67 | 2.02, 3.70, 5.41, 7.17 | 0.58 | True |
| 1 | 17.15 | 2.13, 3.74, 5.43, 7.18 | 0.58 | True |
| 2 | 16.87 | 2.13, 3.73, 5.44, 7.19 | 0.57 | True |
| 3 | 16.48 | 2.14, 3.74, 5.44, 7.19 | 0.57 | True |

Median measured wall time **16.87 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.88 | 9,320.06 | 0.02 | 447,797.09 | zero cached tokens reported |
| 32768 | 3.42 | 9,582.19 | 0.02 | 1,513,463.58 | zero cached tokens reported |
| 65536 | 6.92 | 9,463.42 | 0.03 | 2,664,931.69 | zero cached tokens reported |
| 131072 | 14.17 | 9,247.18 | 0.03 | 4,080,443.31 | zero cached tokens reported |
| 262144 | 29.57 | 8,865.60 | 0.05 | 5,725,543.30 | zero cached tokens reported |
