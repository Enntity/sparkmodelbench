# DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), sparkgov v0.1.4 balanced --no-cpu + spark-low-latency + spark-pm-qos (15 us) · TensorFold zig-dsv41 (ArcFlash v1.7.0, ashhart/TensorFold @ 1ce28b9630b8 + 310 patches 0001..0311 excl. 0293)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `0b95b9496bae`

Ranked Protocol 6 · varied decode · seed SHA-256 `55ad18cdcb738e0bc670b75d4fc9db2293858cdc4bcfc8e94e1d403990571b19`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 9.80 | 926 |
| node-idempotency | True | True | 21.60 | 2188 |
| go-worker-pool | True | True | 174.60 | 14358 |
| go-transfer-ledger | True | True | 92.70 | 6388 |
| statement-redact | True | True | 200.40 | 18313 |
| stock-transfer | True | True | 4.80 | 426 |
| payment-recovery | True | True | 7.50 | 733 |
| ticket-routing | True | True | 2.80 | 183 |
| evidence-revisions | True | True | 2.70 | 262 |
| multilingual-evidence | True | True | 3.40 | 312 |
| long-context-retrieval | True | True | 4.00 | 127 |
| security-boundary | True | True | 10.70 | 817 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30574 | 3.69 | 0 | 28.71 |
| Long 32K doc | 31,430 | 0.56150 | 1.75 | 0 | 18.37 |
| Overall | 54,957 | 0.88011 | 2.41 | 0 | 47.08 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 74.31 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 9.61 |
| 32768 | 19,115 | 6/6 | 12.27 |
| 65536 | 38,155 | 6/6 | 20.52 |
| 131072 | 72,325 | 6/6 | 31.91 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 119.52 | 46.37 | 5593 | 5/5 |
| prose | 71.94 | 28.20 | 1974 | 5/5 |
| structured | 138.14 | 5.74 | 777 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 77.53 | 84.82 | 0.29 |
| 2 | 111.83 | 62.20 | 0.38 |
| 4 | 160.62 | 45.32 | 0.56 |
| 8 | 210.43 | 29.84 | 0.92 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 22.42 | 4.73, 4.23, 8.90, 5.05 | 1.26 | True |
| 1 | 21.80 | 4.59, 4.08, 8.70, 4.87 | 1.26 | True |
| 2 | 21.89 | 4.60, 4.08, 8.73, 4.89 | 1.23 | True |
| 3 | 21.74 | 4.59, 4.07, 8.68, 4.86 | 1.25 | True |

Median measured wall time **21.80 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.44 | 5,708.15 | 0.04 | 186,258.02 | zero cached tokens reported |
| 32768 | 4.85 | 6,755.43 | 0.05 | 651,088.86 | zero cached tokens reported |
| 65536 | 9.49 | 6,908.15 | 0.05 | 1,269,905.25 | zero cached tokens reported |
| 131072 | 18.97 | 6,910.70 | 0.05 | 2,425,417.74 | zero cached tokens reported |
| 262144 | 38.71 | 6,771.43 | 0.06 | 4,355,347.32 | zero cached tokens reported |
