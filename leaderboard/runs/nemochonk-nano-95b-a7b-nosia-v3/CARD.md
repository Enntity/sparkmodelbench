# mistralai/NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

One NVIDIA DGX Spark GB10, 128 GB unified memory, Linux ARM64 · Nosia Nano 9.0.0 (ebd22b448d592032a1545418283341b7a506e7e3)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ecc51d7b4747`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 14.20 | 1029 |
| node-idempotency | True | True | 27.00 | 2093 |
| go-worker-pool | True | True | 202.60 | 12181 |
| go-transfer-ledger | True | True | 127.80 | 8122 |
| statement-redact | False | True | 78.00 | 5389 |
| stock-transfer | True | True | 3.70 | 228 |
| payment-recovery | False | True | 5.80 | 419 |
| ticket-routing | True | True | 2.20 | 138 |
| evidence-revisions | True | True | 2.90 | 213 |
| multilingual-evidence | True | True | 2.60 | 187 |
| long-context-retrieval | True | True | 3.90 | 73 |
| security-boundary | True | True | 4.70 | 359 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.49959 | 4.48 | 0 | 11.42 |
| Long 32K doc | 29,673 | 0.67549 | 1.97 | 0 | 7.67 |
| Overall | 52,384 | 1.03278 | 2.81 | 0 | 19.09 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 82.32 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 9.07 |
| 32768 | 19,100 | 6/6 | 12.93 |
| 65536 | 38,140 | 6/6 | 22.17 |
| 131072 | 72,310 | 6/6 | 38.15 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 81.33 | 60.21 | 4856 | 5/5 |
| prose | 76.34 | 31.84 | 2418 | 5/5 |
| structured | 105.08 | 9.19 | 945 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 74.41 | 78.18 | 0.18 |
| 2 | 100.42 | 53.97 | 0.33 |
| 4 | 134.09 | 37.48 | 0.63 |
| 8 | 177.82 | 24.79 | 1.23 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 28.05 | 3.37, 6.02, 8.76, 11.48 | 0.91 | True |
| 1 | 28.38 | 3.30, 5.91, 8.60, 11.40 | 0.91 | True |
| 2 | 28.12 | 3.33, 5.96, 8.65, 11.43 | 0.90 | True |
| 3 | 28.41 | 3.30, 5.92, 8.65, 11.50 | 0.92 | True |

Median measured wall time **28.38 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.60 | 5,134.01 | 0.00 | 4,015,686.27 | zero cached tokens reported |
| 32768 | 7.05 | 4,649.45 | 0.00 | 13,331,163.55 | zero cached tokens reported |
| 65536 | 15.67 | 4,182.18 | 0.00 | 17,906,010.93 | zero cached tokens reported |
| 131072 | 35.98 | 3,642.46 | 0.01 | 18,321,498.46 | zero cached tokens reported |
| 262144 | 91.34 | 2,870.02 | 0.01 | 25,793,958.48 | zero cached tokens reported |
