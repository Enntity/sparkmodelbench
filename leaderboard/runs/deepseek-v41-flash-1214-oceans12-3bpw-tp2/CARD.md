# deepseek-v4.1-flash-1214 · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each, 256 GB total) · Ocean's 12, fork of jjang-ai/janght-cuda ds41j, 685db33f6ed57525e83aef577607593f862d1100

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `37fb27adbbcf`

Ranked Protocol 5 · varied decode · seed SHA-256 `e2773df4e4721ec481b87e9f0b53a6670aafc6ee3a61c09f08070f556b31af29`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.10 | 1172 |
| node-idempotency | True | True | 19.50 | 1711 |
| go-worker-pool | True | True | 70.10 | 3951 |
| go-transfer-ledger | True | True | 61.10 | 3658 |
| statement-redact | True | True | 170.90 | 12600 |
| stock-transfer | True | True | 5.60 | 345 |
| payment-recovery | True | True | 10.30 | 709 |
| ticket-routing | True | True | 3.90 | 184 |
| evidence-revisions | True | True | 4.10 | 258 |
| multilingual-evidence | True | True | 4.20 | 296 |
| long-context-retrieval | True | True | 4.60 | 87 |
| security-boundary | True | True | 10.00 | 649 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.31733 | 3.73 | 0 | 112.10 |
| Long 32K doc | 31,430 | 0.56634 | 1.76 | 0 | 142.83 |
| Overall | 54,957 | 0.88784 | 2.43 | 0 | 254.93 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 106.67 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 14.48 |
| 32768 | 19,115 | 6/6 | 20.46 |
| 65536 | 38,155 | 6/6 | 27.89 |
| 131072 | 72,325 | 6/6 | 43.84 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 94.05 | 53.62 | 5404 | 5/5 |
| prose | 66.97 | 31.20 | 2041 | 5/5 |
| structured | 139.14 | 5.96 | 784 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 69.75 | 79.36 | 0.46 |
| 2 | 97.96 | 54.34 | 0.52 |
| 4 | 140.41 | 38.52 | 0.65 |
| 8 | 173.40 | 24.07 | 0.88 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 27.15 | 4.02, 6.94, 9.88, 12.78 | 1.67 | True |
| 1 | 26.79 | 3.80, 10.54, 13.48, 4.61 | 1.65 | True |
| 2 | 27.15 | 3.80, 6.70, 9.65, 12.54 | 1.66 | True |
| 3 | 26.76 | 3.81, 10.54, 13.48, 4.62 | 1.64 | True |

Median measured wall time **26.79 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.02 | 4,050.40 | 0.01 | 882,473.34 | zero cached tokens reported |
| 32768 | 6.64 | 4,931.99 | 0.02 | 1,932,759.23 | zero cached tokens reported |
| 65536 | 13.45 | 4,872.99 | 0.01 | 4,344,736.14 | zero cached tokens reported |
| 131072 | 27.25 | 4,809.42 | 0.02 | 6,149,284.54 | zero cached tokens reported |
| 262144 | 58.44 | 4,485.61 | 0.03 | 8,222,835.63 | zero cached tokens reported |
