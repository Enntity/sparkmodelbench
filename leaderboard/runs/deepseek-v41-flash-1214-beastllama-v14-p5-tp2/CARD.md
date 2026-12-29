# BeastLlama-dsv41-1214 · SparkModelBench

2x NVIDIA DGX Spark GB10, 128 GB unified LPDDR5x per system, stock GPU clocks, clock cap reset on both · BeastLlama TensorFold Zig v1.4. Native server bac5816a94ad3c641efad1b89b256c498c2ae2ee8527f8a6fcc359d860547bee, lane worker 6b6d670f70735120e3105017e442384b9bd90ad04c0b8f811fbe96b17615c1cb. CUDA 13.3, R32 compressed attention for 2048 rows and up.

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `37fb27adbbcf`

Ranked Protocol 5 · varied decode · seed SHA-256 `24afaba43ddd8ba61220c306502d8557374b5276ae109a677a7b27d9253ac899`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 28.40 | 1606 |
| node-idempotency | True | True | 53.40 | 3299 |
| go-worker-pool | True | True | 174.20 | 8106 |
| go-transfer-ledger | True | True | 159.40 | 8816 |
| statement-redact | True | False | 304.50 | 17896 |
| stock-transfer | True | True | 11.20 | 528 |
| payment-recovery | True | True | 11.70 | 680 |
| ticket-routing | True | True | 4.90 | 185 |
| evidence-revisions | True | True | 4.70 | 258 |
| multilingual-evidence | True | True | 6.10 | 337 |
| long-context-retrieval | True | True | 4.40 | 90 |
| security-boundary | True | True | 9.00 | 447 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.30222 | 3.68 | 0 | 76.15 |
| Long 32K doc | 31,430 | 0.55857 | 1.75 | 0 | 72.05 |
| Overall | 54,957 | 0.87693 | 2.40 | 0 | 148.21 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 96.99 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 13.28 |
| 32768 | 19,115 | 6/6 | 15.58 |
| 65536 | 38,155 | 6/6 | 25.18 |
| 131072 | 72,325 | 6/6 | 42.95 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 70.34 | 78.64 | 5446 | 5/5 |
| prose | 62.54 | 60.20 | 3055 | 5/5 |
| structured | 112.70 | 7.62 | 776 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 55.44 | 60.29 | 0.39 |
| 2 | 82.73 | 45.94 | 0.55 |
| 4 | 103.77 | 30.85 | 1.47 |
| 8 | 141.54 | 21.16 | 1.94 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 32.25 | 3.09, 6.50, 10.24, 14.28 | 0.17 | True |
| 1 | 31.58 | 3.06, 6.72, 10.43, 14.49 | 0.32 | True |
| 2 | 31.60 | 3.04, 6.43, 10.19, 14.17 | 0.17 | True |
| 3 | 32.16 | 3.06, 6.47, 10.29, 14.30 | 0.20 | True |

Median measured wall time **31.60 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.85 | 4,430.85 | 0.00 | 4,047,430.83 | zero cached tokens reported |
| 32768 | 5.74 | 5,709.68 | 0.00 | 11,698,679.04 | zero cached tokens reported |
| 65536 | 11.40 | 5,749.15 | 0.01 | 11,812,545.06 | zero cached tokens reported |
| 131072 | 23.14 | 5,663.24 | 0.01 | 13,673,273.52 | zero cached tokens reported |
| 262144 | 47.58 | 5,510.02 | 0.02 | 13,901,681.07 | zero cached tokens reported |
