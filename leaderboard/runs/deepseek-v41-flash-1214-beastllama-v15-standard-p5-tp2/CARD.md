# BeastLlama-dsv41-1214 · SparkModelBench

2x NVIDIA DGX Spark GB10, 128 GB unified LPDDR5x per system, stock GPU clocks, clock cap reset on both · BeastLlama TensorFold Zig v1.5 Wave 2c. Native server d15d2d980845b8f9b61cf424cb85333045790aff6ac5188f36641b55327cda28, lane worker 3a4d8c7d7278b5e5c64929d64004c37fdf575740803e110856e32387216aeffa. CUDA 13.3, R32 compressed attention >= 2048 rows, compact X3LD decode tiles max_r=64.

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `37fb27adbbcf`

Ranked Protocol 5 · varied decode · seed SHA-256 `9ca207a9b87858b4cd4b2ace978be952f894e4cba991c9f0a1e7e250b1fc1c13`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 27.90 | 1606 |
| node-idempotency | True | True | 52.70 | 3299 |
| go-worker-pool | True | True | 176.80 | 8205 |
| go-transfer-ledger | True | True | 158.20 | 8816 |
| statement-redact | True | False | 304.70 | 17896 |
| stock-transfer | True | True | 11.20 | 528 |
| payment-recovery | True | True | 11.70 | 680 |
| ticket-routing | True | True | 4.90 | 185 |
| evidence-revisions | True | True | 4.70 | 258 |
| multilingual-evidence | True | True | 6.10 | 337 |
| long-context-retrieval | True | True | 4.40 | 90 |
| security-boundary | True | True | 8.90 | 447 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30222 | 3.68 | 0 | 76.23 |
| Long 32K doc | 31,430 | 0.55857 | 1.75 | 0 | 72.34 |
| Overall | 54,957 | 0.87693 | 2.40 | 0 | 148.57 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 97.58 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 13.27 |
| 32768 | 19,115 | 6/6 | 15.71 |
| 65536 | 38,155 | 6/6 | 25.38 |
| 131072 | 72,325 | 6/6 | 43.22 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 73.42 | 73.30 | 5423 | 5/5 |
| prose | 61.01 | 60.02 | 3642 | 5/5 |
| structured | 109.44 | 7.49 | 767 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 55.05 | 59.83 | 0.39 |
| 2 | 74.91 | 43.50 | 0.69 |
| 4 | 102.23 | 30.72 | 1.48 |
| 8 | 140.42 | 20.71 | 1.93 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 31.43 | 3.05, 6.48, 10.21, 14.21 | 0.16 | True |
| 1 | 32.37 | 3.06, 6.49, 10.34, 14.42 | 0.17 | True |
| 2 | 31.57 | 3.08, 6.51, 10.26, 14.28 | 0.17 | True |
| 3 | 31.55 | 3.06, 6.49, 10.28, 14.33 | 0.16 | True |

Median measured wall time **31.57 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.86 | 4,399.85 | 0.00 | 4,300,262.47 | zero cached tokens reported |
| 32768 | 5.78 | 5,669.34 | 0.00 | 8,938,352.43 | zero cached tokens reported |
| 65536 | 11.44 | 5,728.85 | 0.01 | 13,753,620.15 | zero cached tokens reported |
| 131072 | 23.15 | 5,662.90 | 0.01 | 13,188,971.62 | zero cached tokens reported |
| 262144 | 48.19 | 5,439.37 | 0.02 | 13,928,271.61 | zero cached tokens reported |
