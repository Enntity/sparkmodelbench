# BeastLlama-dsv41-1214 · SparkModelBench

2x NVIDIA DGX Spark GB10, 128 GB unified LPDDR5x per system, stock GPU clocks, clock cap reset on both · BeastLlama TensorFold Zig v1.3 (CUDA 13.3 dsv41_ops + v1.2 prefill fatbins + engram_bf16.cubin + row-gated R32 comp attention >=2048 rows, dead NVF4 removed)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `354160e5683e`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 27.30 | 1606 |
| node-idempotency | True | True | 53.30 | 3299 |
| go-worker-pool | True | True | 165.10 | 8055 |
| go-transfer-ledger | True | True | 159.90 | 8816 |
| statement-redact | True | False | 304.50 | 17896 |
| stock-transfer | True | True | 11.20 | 528 |
| payment-recovery | True | True | 11.80 | 680 |
| ticket-routing | True | True | 4.90 | 185 |
| evidence-revisions | True | True | 4.70 | 258 |
| multilingual-evidence | True | True | 6.10 | 337 |
| long-context-retrieval | True | True | 4.20 | 90 |
| security-boundary | True | True | 9.10 | 447 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30222 | 3.68 | 0 | 76.08 |
| Long 32K doc | 31,430 | 0.55857 | 1.75 | 0 | 72.04 |
| Overall | 54,957 | 0.87693 | 2.40 | 0 | 148.12 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 97.53 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 13.31 |
| 32768 | 19,115 | 6/6 | 15.70 |
| 65536 | 38,155 | 6/6 | 25.38 |
| 131072 | 72,325 | 6/6 | 43.14 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 72.88 | 76.75 | 5575 | 5/5 |
| prose | 48.84 | 39.70 | 1923 | 5/5 |
| structured | 138.56 | 5.35 | 702 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 54.54 | 59.53 | 0.40 |
| 2 | 80.57 | 45.65 | 0.56 |
| 4 | 104.33 | 31.02 | 1.50 |
| 8 | 141.82 | 21.00 | 1.97 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 31.71 | 3.06, 6.48, 10.28, 14.28 | 0.17 | True |
| 1 | 31.35 | 3.05, 6.45, 10.20, 14.20 | 0.18 | True |
| 2 | 31.40 | 3.05, 6.44, 10.17, 14.19 | 0.16 | True |
| 3 | 31.42 | 3.03, 6.45, 10.16, 14.15 | 0.16 | True |

Median measured wall time **31.40 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.85 | 4,429.07 | 0.00 | 4,316,122.23 | zero cached tokens reported |
| 32768 | 5.72 | 5,726.35 | 0.00 | 8,035,311.43 | zero cached tokens reported |
| 65536 | 11.34 | 5,778.26 | 0.01 | 13,659,024.59 | zero cached tokens reported |
| 131072 | 22.94 | 5,712.73 | 0.01 | 11,623,980.13 | zero cached tokens reported |
| 262144 | 47.97 | 5,464.37 | 0.02 | 13,184,328.32 | zero cached tokens reported |
