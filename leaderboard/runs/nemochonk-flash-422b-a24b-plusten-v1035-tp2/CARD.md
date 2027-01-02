# mistralai/NemoChonk-Flash-422B-A24B-Preview · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each), Ubuntu 24.04.5, kernel 6.17.0-1032-nvidia, driver 580.173.02, vm.compaction_proactiveness=0 · PlusTen-AI/Mistral-5-Flash-TP2 v1.0.35 @ 9d8afc2650cc4493d12c74b323619aa8307e97de (C++/CUDA engine), ./start.sh (ops defaults)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `m5f-p6` · suite `ce3c465b4b84`

Ranked Protocol 6 · varied decode · seed SHA-256 `cd67622147cf8c6c60eae8516538c1aba1aa5ee925e897dd439cba199d0655bc`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 16.00 | 918 |
| node-idempotency | True | True | 30.20 | 1782 |
| go-worker-pool | True | True | 255.80 | 10529 |
| go-transfer-ledger | True | True | 119.30 | 5206 |
| statement-redact | True | True | 85.10 | 3747 |
| stock-transfer | True | True | 3.70 | 191 |
| payment-recovery | True | True | 8.80 | 464 |
| ticket-routing | True | True | 2.20 | 103 |
| evidence-revisions | True | True | 2.90 | 153 |
| multilingual-evidence | True | True | 4.00 | 223 |
| long-context-retrieval | True | True | 5.60 | 86 |
| security-boundary | True | True | 5.80 | 281 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.34668 | 3.84 | 0 | 28.19 |
| Long 32K doc | 29,673 | 0.58942 | 1.80 | 0 | 10.06 |
| Overall | 52,384 | 0.91773 | 2.50 | 0 | 38.26 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 101.15 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 9.87 |
| 32768 | 19,100 | 6/6 | 15.83 |
| 65536 | 38,140 | 6/6 | 27.27 |
| 131072 | 72,310 | 6/6 | 48.18 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 56.74 | 89.56 | 4997 | 5/5 |
| prose | 45.14 | 32.94 | 1484 | 5/5 |
| structured | 83.81 | 11.44 | 955 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 49.39 | 52.20 | 0.30 |
| 2 | 70.92 | 39.46 | 0.41 |
| 4 | 104.88 | 29.12 | 0.70 |
| 8 | 162.88 | 23.04 | 1.14 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 34.94 | 4.55, 8.14, 11.82, 15.51 | 3.40 | True |
| 1 | 33.63 | 4.52, 8.18, 11.89, 15.63 | 3.38 | True |
| 2 | 33.30 | 4.56, 8.17, 11.78, 15.45 | 3.38 | True |
| 3 | 33.89 | 4.61, 8.21, 11.85, 15.52 | 3.39 | True |

Median measured wall time **33.63 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.22 | 3,691.19 | 0.01 | 756,347.52 | zero cached tokens reported |
| 32768 | 8.61 | 3,806.44 | 0.02 | 1,789,427.70 | zero cached tokens reported |
| 65536 | 17.67 | 3,708.53 | 0.02 | 2,773,540.99 | zero cached tokens reported |
| 131072 | 35.35 | 3,707.32 | 0.03 | 4,141,426.27 | zero cached tokens reported |
| 262144 | 76.15 | 3,442.30 | 0.05 | 5,316,244.17 | zero cached tokens reported |
