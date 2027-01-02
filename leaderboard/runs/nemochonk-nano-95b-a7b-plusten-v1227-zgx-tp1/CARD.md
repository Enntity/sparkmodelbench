# mistralai/NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1x HP ZGX Nano G1n AI Station (NVIDIA GB10, 128 GB unified memory), Ubuntu 24.04.5, kernel 6.17.0-1032-nvidia, driver 580.178.04, vm.compaction_proactiveness=0 · PlusTen-AI/Mistral-5-Nano-TP1-2 v1.2.27 @ 233b27508d9d1db36e8ff8d705bd10ac4a661de0 (C++/CUDA engine), ./start-tp1.sh (ops defaults)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `m5n-tp1-p6` · suite `ce3c465b4b84`

Ranked Protocol 6 · varied decode · seed SHA-256 `677debce1d83b6b02c405188b0fc603687e5fc0f79a3fcd416a2681146fac6aa`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 16.60 | 1189 |
| node-idempotency | True | True | 31.00 | 2184 |
| go-worker-pool | True | False | 317.60 | 13872 |
| go-transfer-ledger | True | True | 136.60 | 7163 |
| statement-redact | True | True | 148.10 | 9035 |
| stock-transfer | True | True | 2.60 | 151 |
| payment-recovery | True | True | 7.60 | 560 |
| ticket-routing | True | True | 2.40 | 140 |
| evidence-revisions | True | True | 2.70 | 199 |
| multilingual-evidence | True | True | 3.00 | 202 |
| long-context-retrieval | True | True | 1.60 | 109 |
| security-boundary | True | True | 6.30 | 421 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45114 | 4.27 | 0 | 15.16 |
| Long 32K doc | 29,673 | 0.64690 | 1.91 | 0 | 7.32 |
| Overall | 52,384 | 0.99558 | 2.71 | 0 | 22.48 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 21.85 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 4.71 |
| 32768 | 19,100 | 6/6 | 5.37 |
| 65536 | 38,140 | 6/6 | 5.71 |
| 131072 | 72,310 | 6/6 | 6.06 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 74.71 | 101.64 | 7728 | 3/5 |
| prose | 72.20 | 41.37 | 2899 | 5/5 |
| structured | 180.88 | 5.83 | 1018 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 60.41 | 63.66 | 0.24 |
| 2 | 95.09 | 53.22 | 0.37 |
| 4 | 160.00 | 44.33 | 0.56 |
| 8 | 247.97 | 35.22 | 0.68 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 22.79 | 2.84, 4.75, 6.67, 8.63 | 1.47 | True |
| 1 | 22.98 | 2.90, 4.83, 6.75, 8.69 | 1.50 | True |
| 2 | 22.94 | 2.82, 4.71, 6.61, 8.55 | 1.45 | True |
| 3 | 22.86 | 2.83, 4.71, 6.62, 8.55 | 1.45 | True |

Median measured wall time **22.94 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.45 | 5,632.99 | 0.01 | 529,815.03 | zero cached tokens reported |
| 32768 | 5.73 | 5,721.82 | 0.02 | 1,404,001.89 | zero cached tokens reported |
| 65536 | 11.67 | 5,616.26 | 0.03 | 1,912,398.96 | zero cached tokens reported |
| 131072 | 24.32 | 5,389.13 | 0.05 | 2,685,021.30 | zero cached tokens reported |
| 262144 | 52.58 | 4,985.98 | 0.06 | 4,074,354.99 | zero cached tokens reported |
