# meta-models/Muse-Glimmer-1.5 · SparkModelBench

2x NVIDIA DGX Spark (GB10, 128 GB unified memory each), Ubuntu 24.04.5, kernel 6.17.0-1032-nvidia, driver 580.173.02, vm.compaction_proactiveness=0 · PlusTen-AI/Muse-Glimmer-1.5-TP1-2 v1.2.20 @ 6c007562982b3b8d9cb75c4c88f3057f1b65ec2f (C++/CUDA engine), ./start.sh (ops defaults)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `mg15-ab-p6` · suite `ce3c465b4b84`

Ranked Protocol 6 · varied decode · seed SHA-256 `4917e10f2a1bfe63a57f8b98d7d169f8ed187f04505064206c53b04fdad91b2a`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 8.40 | 1108 |
| node-idempotency | True | True | 11.90 | 1610 |
| go-worker-pool | True | True | 44.80 | 2555 |
| go-transfer-ledger | True | True | 42.10 | 2601 |
| statement-redact | True | True | 32.20 | 2599 |
| stock-transfer | True | True | 3.00 | 403 |
| payment-recovery | True | True | 5.20 | 684 |
| ticket-routing | True | True | 1.90 | 223 |
| evidence-revisions | True | True | 2.50 | 368 |
| multilingual-evidence | False | True | 4.70 | 570 |
| long-context-retrieval | True | True | 5.60 | 97 |
| security-boundary | True | True | 4.20 | 285 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,302 | 1.32944 | 3.78 | 0 | 15.10 |
| Long 32K doc | 28,907 | 0.60176 | 1.83 | 0 | 8.56 |
| Overall | 51,209 | 0.91867 | 2.51 | 0 | 23.66 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 100.09 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,717 | 6/6 | 11.59 |
| 32768 | 19,237 | 6/6 | 16.11 |
| 65536 | 38,277 | 6/6 | 25.81 |
| 131072 | 72,447 | 6/6 | 46.58 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 155.12 | 12.69 | 1997 | 5/5 |
| prose | 52.66 | 30.81 | 1628 | 5/5 |
| structured | 363.00 | 2.83 | 940 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 91.77 | 99.04 | 0.22 |
| 2 | 158.53 | 91.58 | 0.37 |
| 4 | 250.96 | 77.86 | 0.57 |
| 8 | 345.48 | 55.97 | 0.78 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 30.77 | 4.32, 13.83, 18.11, 6.57 | 2.59 | True |
| 1 | 31.21 | 4.34, 13.85, 18.12, 6.59 | 2.58 | True |
| 2 | 31.13 | 4.37, 13.89, 18.15, 6.62 | 2.58 | True |
| 3 | 31.18 | 4.40, 13.92, 18.18, 6.65 | 2.59 | True |

Median measured wall time **31.18 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.52 | 3,252.09 | 0.01 | 642,056.59 | zero cached tokens reported |
| 32768 | 8.53 | 3,843.18 | 0.02 | 1,764,471.49 | zero cached tokens reported |
| 65536 | 17.87 | 3,666.59 | 0.03 | 2,557,901.72 | zero cached tokens reported |
| 131072 | 41.18 | 3,183.05 | 0.04 | 3,177,888.23 | zero cached tokens reported |
| 262144 | 105.86 | 2,476.41 | 0.06 | 4,239,822.74 | zero cached tokens reported |
