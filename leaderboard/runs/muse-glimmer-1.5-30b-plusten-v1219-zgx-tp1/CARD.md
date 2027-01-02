# meta-models/Muse-Glimmer-1.5 · SparkModelBench

1x HP ZGX Nano G1n AI Station (NVIDIA GB10, 128 GB unified memory), Ubuntu 24.04.5, kernel 6.17.0-1032-nvidia, driver 580.178.04, vm.compaction_proactiveness=0 · PlusTen-AI/Muse-Glimmer-1.5-TP1-2 v1.2.19 @ 766ebbc349ec089316479812f6edc60ab86ffb12 (C++/CUDA engine), ./start-tp1.sh (ops defaults)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `mg15-tp1-p6` · suite `ce3c465b4b84`

Ranked Protocol 6 · varied decode · seed SHA-256 `8f314cb19ba81251fc3dfe3d3a03a126b807f1b06658a24ce6a642029bdbbc9f`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.10 | 1075 |
| node-idempotency | True | True | 20.20 | 1607 |
| go-worker-pool | True | True | 60.00 | 2574 |
| go-transfer-ledger | True | True | 51.50 | 2382 |
| statement-redact | True | True | 47.80 | 2618 |
| stock-transfer | True | True | 5.40 | 429 |
| payment-recovery | True | True | 8.70 | 682 |
| ticket-routing | True | True | 3.20 | 227 |
| evidence-revisions | True | True | 4.40 | 395 |
| multilingual-evidence | False | True | 4.50 | 395 |
| long-context-retrieval | True | True | 1.50 | 101 |
| security-boundary | True | True | 7.00 | 274 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,302 | 1.32871 | 3.78 | 0 | 22.53 |
| Long 32K doc | 28,907 | 0.60172 | 1.83 | 0 | 15.16 |
| Overall | 51,209 | 0.91833 | 2.51 | 0 | 37.69 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 171.35 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,717 | 6/6 | 18.83 |
| 32768 | 19,237 | 6/6 | 26.79 |
| 65536 | 38,277 | 6/6 | 44.09 |
| 131072 | 72,447 | 6/6 | 81.64 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 89.22 | 20.99 | 1875 | 5/5 |
| prose | 29.85 | 54.23 | 1629 | 5/5 |
| structured | 215.46 | 4.73 | 940 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 53.25 | 56.95 | 0.33 |
| 2 | 82.41 | 52.83 | 0.50 |
| 4 | 133.85 | 45.12 | 1.12 |
| 8 | 210.85 | 35.35 | 1.02 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 47.27 | 6.96, 22.48, 27.12, 11.32 | 3.59 | True |
| 1 | 48.05 | 7.04, 22.56, 27.21, 11.41 | 3.60 | True |
| 2 | 48.34 | 6.91, 22.41, 27.05, 11.28 | 3.60 | True |
| 3 | 47.08 | 6.90, 22.39, 27.03, 11.26 | 3.59 | True |

Median measured wall time **48.05 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 3.55 | 2,306.81 | 0.02 | 439,791.70 | zero cached tokens reported |
| 32768 | 14.71 | 2,227.80 | 0.03 | 1,192,821.52 | zero cached tokens reported |
| 65536 | 31.96 | 2,050.47 | 0.04 | 1,723,588.35 | zero cached tokens reported |
| 131072 | 74.61 | 1,756.76 | 0.05 | 2,487,276.32 | zero cached tokens reported |
| 262144 | 192.41 | 1,362.40 | 0.08 | 3,449,580.88 | zero cached tokens reported |
