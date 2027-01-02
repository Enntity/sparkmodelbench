# mistralai/NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each), Ubuntu 24.04.5, kernel 6.17.0-1032-nvidia, driver 580.173.02, vm.compaction_proactiveness=0 · PlusTen-AI/Mistral-5-Nano-TP1-2 v1.2.29 @ 8f6548da917ae3cb6b112f46dd478884efd44619 (C++/CUDA engine), ./start.sh (ops defaults)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `m5n-r2-tp2-p6` · suite `ce3c465b4b84`

Ranked Protocol 6 · varied decode · seed SHA-256 `bb16e27ca9239ab4c66e7ddea21a631c01f5f030963eee8433cc8c5faa279a19`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 8.10 | 843 |
| node-idempotency | True | True | 23.00 | 2396 |
| go-worker-pool | True | True | 118.40 | 8344 |
| go-transfer-ledger | True | True | 108.80 | 8862 |
| statement-redact | True | True | 80.10 | 7495 |
| stock-transfer | True | True | 1.60 | 151 |
| payment-recovery | True | True | 3.60 | 423 |
| ticket-routing | True | True | 1.40 | 129 |
| evidence-revisions | True | True | 1.60 | 195 |
| multilingual-evidence | True | True | 1.90 | 217 |
| long-context-retrieval | True | True | 2.10 | 75 |
| security-boundary | True | True | 6.20 | 640 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45277 | 4.27 | 0 | 10.29 |
| Long 32K doc | 29,673 | 0.64682 | 1.91 | 0 | 4.25 |
| Overall | 52,384 | 0.99624 | 2.71 | 0 | 14.54 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 43.43 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 5.31 |
| 32768 | 19,100 | 6/6 | 7.50 |
| 65536 | 38,140 | 6/6 | 11.51 |
| 131072 | 72,310 | 6/6 | 19.11 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 118.71 | 45.12 | 5364 | 5/5 |
| prose | 117.82 | 21.37 | 2420 | 5/5 |
| structured | 243.44 | 3.91 | 995 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 101.32 | 106.34 | 0.13 |
| 2 | 157.42 | 86.00 | 0.19 |
| 4 | 251.25 | 71.14 | 0.37 |
| 8 | 394.81 | 56.42 | 0.47 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 13.78 | 1.62, 2.25, 2.90, 3.55 | 0.86 | True |
| 1 | 13.56 | 1.62, 2.27, 2.93, 3.58 | 0.86 | True |
| 2 | 14.53 | 1.71, 2.40, 3.10, 3.86 | 0.89 | True |
| 3 | 14.22 | 1.72, 2.53, 3.25, 3.95 | 0.98 | True |

Median measured wall time **14.22 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.81 | 10,053.85 | 0.01 | 593,408.19 | zero cached tokens reported |
| 32768 | 3.27 | 10,025.81 | 0.02 | 1,536,456.14 | zero cached tokens reported |
| 65536 | 6.69 | 9,800.34 | 0.03 | 2,145,907.01 | zero cached tokens reported |
| 131072 | 13.94 | 9,404.82 | 0.04 | 3,140,502.20 | zero cached tokens reported |
| 262144 | 31.38 | 8,355.12 | 0.06 | 4,326,522.53 | zero cached tokens reported |
