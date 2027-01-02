# mistralai/NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each), Ubuntu 24.04.5, kernel 6.17.0-1032-nvidia, driver 580.173.02, vm.compaction_proactiveness=0 · PlusTen-AI/Mistral-5-Nano-TP1-2 v1.2.27 @ 233b27508d9d1db36e8ff8d705bd10ac4a661de0 (C++/CUDA engine), ./start.sh (ops defaults)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `m5n-ab-p6` · suite `ce3c465b4b84`

Ranked Protocol 6 · varied decode · seed SHA-256 `03926d958ded3476d96ca40c1095e7591204105975512264e5112670dca457ad`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 7.90 | 843 |
| node-idempotency | True | True | 22.00 | 2396 |
| go-worker-pool | True | True | 136.40 | 10090 |
| go-transfer-ledger | True | True | 95.30 | 7683 |
| statement-redact | True | True | 79.10 | 7495 |
| stock-transfer | True | True | 1.60 | 151 |
| payment-recovery | True | True | 3.70 | 423 |
| ticket-routing | True | True | 1.40 | 129 |
| evidence-revisions | True | True | 1.70 | 195 |
| multilingual-evidence | True | True | 1.90 | 217 |
| long-context-retrieval | True | True | 2.20 | 75 |
| security-boundary | True | True | 6.20 | 640 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45277 | 4.27 | 0 | 10.20 |
| Long 32K doc | 29,673 | 0.64682 | 1.91 | 0 | 4.53 |
| Overall | 52,384 | 0.99624 | 2.71 | 0 | 14.73 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 45.09 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 5.33 |
| 32768 | 19,100 | 6/6 | 7.71 |
| 65536 | 38,140 | 6/6 | 12.06 |
| 131072 | 72,310 | 6/6 | 19.99 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 117.87 | 43.50 | 5111 | 4/5 |
| prose | 118.02 | 21.95 | 2526 | 5/5 |
| structured | 275.67 | 3.73 | 980 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 98.11 | 103.80 | 0.15 |
| 2 | 153.91 | 86.97 | 0.23 |
| 4 | 252.38 | 72.37 | 0.38 |
| 8 | 404.57 | 57.15 | 0.51 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 13.93 | 1.75, 2.54, 3.35, 4.18 | 0.91 | True |
| 1 | 14.50 | 1.76, 2.56, 3.37, 4.18 | 0.91 | True |
| 2 | 14.18 | 1.76, 2.57, 3.37, 4.21 | 0.91 | True |
| 3 | 14.06 | 1.77, 2.60, 3.41, 4.24 | 0.91 | True |

Median measured wall time **14.18 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.91 | 8,997.45 | 0.01 | 695,179.91 | zero cached tokens reported |
| 32768 | 3.53 | 9,286.44 | 0.02 | 1,554,459.20 | zero cached tokens reported |
| 65536 | 7.16 | 9,152.29 | 0.03 | 2,419,016.68 | zero cached tokens reported |
| 131072 | 14.81 | 8,852.78 | 0.03 | 4,048,180.86 | zero cached tokens reported |
| 262144 | 32.64 | 8,030.93 | 0.04 | 5,979,425.65 | zero cached tokens reported |
