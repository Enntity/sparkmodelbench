# deepseek-ai/DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each), Ubuntu 24.04.5, kernel 6.17.0-1032-nvidia, driver 580.173.02, vm.compaction_proactiveness=0 · PlusTen-AI/Deepseek-V4.1-1214-TP2 v1.0.41 @ 25dc3e82f4004bbe3f5d70aa6c329cd347ca8e72 (C++/CUDA engine), ./start.sh (ops defaults)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `dsv41-p6` · suite `ce3c465b4b84`

Ranked Protocol 6 · varied decode · seed SHA-256 `deb2f7a3f92643ffe770d373aa9451739faeaa885a898b70733e3291ee31ed8e`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.10 | 987 |
| node-idempotency | True | True | 21.00 | 2039 |
| go-worker-pool | True | True | 71.90 | 4597 |
| go-transfer-ledger | True | True | 72.00 | 4595 |
| statement-redact | True | True | 174.30 | 14170 |
| stock-transfer | True | True | 5.60 | 456 |
| payment-recovery | True | True | 8.90 | 742 |
| ticket-routing | True | True | 2.80 | 194 |
| evidence-revisions | True | True | 3.20 | 269 |
| multilingual-evidence | True | True | 3.80 | 315 |
| long-context-retrieval | True | True | 5.50 | 127 |
| security-boundary | True | True | 11.00 | 710 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30651 | 3.69 | 0 | 27.07 |
| Long 32K doc | 31,430 | 0.56036 | 1.75 | 0 | 15.35 |
| Overall | 54,957 | 0.87978 | 2.41 | 0 | 42.43 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 109.38 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 13.88 |
| 32768 | 19,115 | 6/6 | 18.58 |
| 65536 | 38,155 | 6/6 | 30.60 |
| 131072 | 72,325 | 6/6 | 46.32 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 94.30 | 48.02 | 4514 | 4/5 |
| prose | 61.37 | 36.45 | 2220 | 5/5 |
| structured | 120.75 | 6.55 | 770 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 71.61 | 77.41 | 0.28 |
| 2 | 100.47 | 55.17 | 0.40 |
| 4 | 147.49 | 41.41 | 0.56 |
| 8 | 193.69 | 27.48 | 0.78 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 30.87 | 4.20, 12.16, 15.70, 5.64 | 1.48 | True |
| 1 | 30.05 | 4.17, 12.13, 15.67, 5.64 | 1.51 | True |
| 2 | 29.87 | 4.16, 12.10, 15.63, 5.61 | 1.50 | True |
| 3 | 29.83 | 4.17, 12.10, 15.64, 5.62 | 1.50 | True |

Median measured wall time **29.87 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.23 | 3,679.20 | 0.01 | 709,940.20 | zero cached tokens reported |
| 32768 | 7.78 | 4,209.64 | 0.02 | 1,853,079.23 | zero cached tokens reported |
| 65536 | 14.60 | 4,488.13 | 0.03 | 2,382,087.82 | zero cached tokens reported |
| 131072 | 27.93 | 4,692.11 | 0.04 | 3,258,876.18 | zero cached tokens reported |
| 262144 | 54.83 | 4,780.97 | 0.06 | 4,472,760.16 | zero cached tokens reported |
