# glm-5.3-flash · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified LPDDR5X) · tesserax 0.1.0 commit=2bd7888fd8c79e3ddd9d468337ece1d11e3d5373 platform=aarch64-linux features=cuda

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ed6ad33dd10f`

Ranked Protocol 5 · varied decode · seed SHA-256 `e2fe4d482b39140513a47a03aadb60599d27c6b229578072384aa66d1a032ec4`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.30 | 512 |
| node-idempotency | True | True | 22.90 | 1017 |
| go-worker-pool | True | True | 59.80 | 1135 |
| go-transfer-ledger | True | True | 88.50 | 2153 |
| statement-redact | False | False | 143.80 | 16546 |
| stock-transfer | True | True | 5.10 | 149 |
| payment-recovery | True | True | 7.30 | 283 |
| ticket-routing | True | True | 3.80 | 114 |
| evidence-revisions | True | True | 2.90 | 93 |
| multilingual-evidence | True | True | 3.50 | 136 |
| long-context-retrieval | True | True | 9.80 | 40 |
| security-boundary | True | True | 9.40 | 271 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,380 | 1.52779 | 4.61 | 0 | 71.37 |
| Long 32K doc | 28,868 | 0.70096 | 2.02 | 0 | 78.84 |
| Overall | 51,248 | 1.06203 | 2.89 | 0 | 150.22 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 230.06 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 13,281 | 6/6 | 19.45 |
| 32768 | 26,436 | 6/6 | 33.39 |
| 65536 | 52,880 | 6/6 | 61.90 |
| 131072 | 100,064 | 6/6 | 115.32 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 53.45 | 33.96 | 1705 | 5/5 |
| prose | 27.81 | 41.02 | 1113 | 5/5 |
| structured | 113.57 | 6.73 | 720 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 42.18 | 45.43 | 0.46 |
| 2 | 62.68 | 34.53 | 0.98 |
| 4 | 86.72 | 24.83 | 1.31 |
| 8 | 135.37 | 19.39 | 1.73 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 64.86 | 11.12, 41.89, 31.33, 18.99 | 2.47 | True |
| 1 | 61.16 | 10.68, 30.42, 38.01, 17.49 | 2.56 | True |
| 2 | 60.83 | 10.69, 38.81, 28.93, 17.79 | 2.57 | True |
| 3 | 60.58 | 10.69, 38.50, 28.63, 17.49 | 2.30 | True |

Median measured wall time **60.83 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 4.36 | 1,878.24 | 0.15 | 52,953.76 | zero cached tokens reported |
| 32768 | 16.69 | 1,963.28 | 0.16 | 207,492.21 | zero cached tokens reported |
| 65536 | 33.32 | 1,966.93 | 0.16 | 409,571.84 | zero cached tokens reported |
| 131072 | 67.70 | 1,936.06 | 0.17 | 779,791.30 | zero cached tokens reported |
| 262144 | 139.80 | 1,875.14 | 0.18 | 1,466,072.36 | zero cached tokens reported |
