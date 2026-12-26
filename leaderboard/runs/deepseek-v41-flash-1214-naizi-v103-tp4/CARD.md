# DeepSeek-V4.1-Flash-1214-0104 · SparkModelBench

4x NVIDIA DGX Spark (GB10, 128 GB UMA each) · NaiZi v1.0.3 (7bd410f7ea547c2b401e56502969ae977f4d5846)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `37fb27adbbcf`

Ranked Protocol 5 · varied decode · seed SHA-256 `f1762d4bc69d3379b32397fd6f3ee545c1489719c4d60709733fd7f72d9469c9`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 16.90 | 1274 |
| node-idempotency | True | True | 32.60 | 2915 |
| go-worker-pool | True | True | 87.20 | 6355 |
| go-transfer-ledger | True | True | 58.10 | 3475 |
| statement-redact | True | True | 193.80 | 16133 |
| stock-transfer | True | True | 6.00 | 346 |
| payment-recovery | True | True | 8.70 | 536 |
| ticket-routing | True | True | 3.70 | 213 |
| evidence-revisions | True | True | 4.00 | 325 |
| multilingual-evidence | True | True | 4.40 | 335 |
| long-context-retrieval | True | True | 2.90 | 126 |
| security-boundary | True | True | 11.10 | 956 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29612 | 3.66 | 0 | 129.21 |
| Long 32K doc | 31,430 | 0.55329 | 1.74 | 0 | 160.47 |
| Overall | 54,957 | 0.87129 | 2.39 | 0 | 289.67 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 100.47 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 12.92 |
| 32768 | 19,115 | 6/6 | 18.70 |
| 65536 | 38,155 | 6/6 | 28.43 |
| 131072 | 72,325 | 6/6 | 40.42 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 95.55 | 48.56 | 4505 | 5/5 |
| prose | 66.41 | 30.16 | 2181 | 5/5 |
| structured | 129.22 | 6.19 | 761 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 98.90 | 107.84 | 0.23 |
| 2 | 146.61 | 83.72 | 0.31 |
| 4 | 191.36 | 55.74 | 0.41 |
| 8 | 274.31 | 39.71 | 0.61 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 17.20 | 1.44, 1.78, 2.24, 2.77 | 1.33 | True |
| 1 | 16.20 | 1.46, 1.81, 2.29, 2.83 | 1.32 | True |
| 2 | 17.32 | 1.41, 1.77, 2.23, 2.77 | 1.32 | True |
| 3 | 16.37 | 1.41, 1.77, 2.24, 2.77 | 1.33 | True |

Median measured wall time **16.37 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.63 | 13,083.80 | 0.00 | 5,501,678.98 | zero cached tokens reported |
| 32768 | 1.95 | 16,828.89 | 0.00 | 13,991,460.29 | zero cached tokens reported |
| 65536 | 3.77 | 17,370.27 | 0.00 | 17,746,005.96 | zero cached tokens reported |
| 131072 | 7.49 | 17,497.20 | 0.01 | 22,559,724.61 | zero cached tokens reported |
| 262144 | 15.09 | 17,373.50 | 0.01 | 23,476,983.70 | zero cached tokens reported |
