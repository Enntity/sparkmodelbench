# DeepSeek-V4.1-Flash-1214 · SparkModelBench

2x ASUS Ascent GX10 (NVIDIA GB10, DGX Spark class, 128 GB unified memory each), unlocked clocks, sparkgov v0.1.4 balanced --no-cpu + spark-low-latency + spark-pm-qos (15 us), vm.swappiness=1, vm.vfs_cache_pressure=200 · TensorFold zig-dsv41 (ArcFlash v1.8.0 @ 60b6017, ashhart/TensorFold @ 1ce28b96 + 333 patches 0001..0334 excl. 0293)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `974ee636f9ad`

Ranked Protocol 6 · varied decode · seed SHA-256 `08842a045eace68a45f058fd24fc6a3c20a2481ac9872ead9a0de755ea6215dc`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.30 | 1104 |
| node-idempotency | True | True | 31.00 | 2976 |
| go-worker-pool | True | True | 117.50 | 8367 |
| go-transfer-ledger | True | True | 110.30 | 7882 |
| statement-redact | False | False | 184.90 | 16773 |
| stock-transfer | True | True | 4.80 | 404 |
| payment-recovery | True | True | 8.10 | 707 |
| ticket-routing | True | True | 3.00 | 201 |
| evidence-revisions | True | True | 3.20 | 291 |
| multilingual-evidence | True | True | 3.60 | 317 |
| long-context-retrieval | True | True | 4.10 | 127 |
| security-boundary | True | True | 8.70 | 626 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30858 | 3.70 | 0 | 29.75 |
| Long 32K doc | 31,430 | 0.56040 | 1.75 | 0 | 18.50 |
| Overall | 54,957 | 0.88070 | 2.41 | 0 | 48.25 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 85.51 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 10.12 |
| 32768 | 19,115 | 6/6 | 14.53 |
| 65536 | 38,155 | 6/6 | 25.23 |
| 131072 | 72,325 | 6/6 | 35.63 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 102.76 | 47.01 | 4598 | 4/5 |
| prose | 69.12 | 26.59 | 1818 | 5/5 |
| structured | 132.09 | 6.23 | 775 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 76.78 | 84.39 | 0.30 |
| 2 | 111.93 | 61.95 | 0.40 |
| 4 | 157.67 | 43.85 | 0.59 |
| 8 | 212.93 | 30.59 | 0.93 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 23.12 | 2.75, 4.56, 9.29, 5.38 | 1.28 | True |
| 1 | 22.94 | 2.64, 4.45, 9.16, 5.27 | 1.27 | True |
| 2 | 22.71 | 2.63, 4.45, 9.16, 5.28 | 1.27 | True |
| 3 | 22.85 | 2.63, 4.44, 9.17, 5.27 | 1.26 | True |

Median measured wall time **22.85 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.44 | 5,698.00 | 0.05 | 168,639.48 | zero cached tokens reported |
| 32768 | 5.02 | 6,528.36 | 0.05 | 632,050.00 | zero cached tokens reported |
| 65536 | 9.85 | 6,652.23 | 0.06 | 1,187,935.03 | zero cached tokens reported |
| 131072 | 19.75 | 6,635.71 | 0.06 | 2,334,152.51 | zero cached tokens reported |
| 262144 | 40.43 | 6,484.56 | 0.06 | 4,149,292.48 | zero cached tokens reported |
