# mistralai/NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory), Ubuntu 24.04.5, kernel 6.17.0-1032-nvidia, driver 580.173.02, vm.compaction_proactiveness=0 · PlusTen-AI/Mistral-5-Nano-TP1-2 v1.2.29 @ 8f6548da917ae3cb6b112f46dd478884efd44619 (C++/CUDA engine), ./start-tp1.sh (ops defaults)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `m5n-r2-tp1-p6` · suite `ce3c465b4b84`

Ranked Protocol 6 · varied decode · seed SHA-256 `9d66e661a86a442120033391d3de552c33b98adde2a6b92c6fdacac551dd7778`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 16.60 | 1189 |
| node-idempotency | True | True | 31.40 | 2184 |
| go-worker-pool | True | True | 302.20 | 17619 |
| go-transfer-ledger | True | True | 137.70 | 7237 |
| statement-redact | True | True | 150.20 | 9035 |
| stock-transfer | True | True | 2.50 | 151 |
| payment-recovery | True | True | 7.60 | 560 |
| ticket-routing | True | True | 2.30 | 140 |
| evidence-revisions | True | True | 2.60 | 199 |
| multilingual-evidence | True | True | 2.90 | 202 |
| long-context-retrieval | True | True | 4.00 | 109 |
| security-boundary | True | True | 6.40 | 421 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45114 | 4.27 | 0 | 15.65 |
| Long 32K doc | 29,673 | 0.64690 | 1.91 | 0 | 7.22 |
| Overall | 52,384 | 0.99558 | 2.71 | 0 | 22.87 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 69.92 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 8.03 |
| 32768 | 19,100 | 6/6 | 11.94 |
| 65536 | 38,140 | 6/6 | 18.79 |
| 131072 | 72,310 | 6/6 | 31.16 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 74.30 | 92.63 | 6649 | 4/5 |
| prose | 70.34 | 39.88 | 2986 | 5/5 |
| structured | 160.07 | 6.02 | 973 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 61.15 | 64.03 | 0.20 |
| 2 | 96.87 | 55.01 | 0.31 |
| 4 | 159.74 | 43.64 | 0.54 |
| 8 | 243.68 | 34.36 | 0.72 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 22.41 | 2.65, 4.37, 6.07, 7.79 | 1.41 | True |
| 1 | 22.45 | 2.68, 4.43, 6.12, 7.82 | 1.42 | True |
| 2 | 22.18 | 2.64, 4.32, 6.00, 7.73 | 1.40 | True |
| 3 | 22.46 | 2.64, 4.31, 6.00, 7.71 | 1.41 | True |

Median measured wall time **22.45 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.33 | 6,140.92 | 0.02 | 497,419.39 | zero cached tokens reported |
| 32768 | 5.41 | 6,061.52 | 0.02 | 1,373,286.95 | zero cached tokens reported |
| 65536 | 11.10 | 5,904.13 | 0.03 | 1,953,907.16 | zero cached tokens reported |
| 131072 | 23.30 | 5,625.75 | 0.05 | 2,487,465.13 | zero cached tokens reported |
| 262144 | 50.59 | 5,181.82 | 0.07 | 4,051,809.95 | zero cached tokens reported |
