# deepseek-v4.1-flash-1214 · SparkModelBench

4x Dell Pro Max with GB10, 128 GB each · rbb-dev Pico 2027.01, rbb-dev/deepseek-v4.1-flash-4x-dgx-spark @ 44d45144b0698e39b7fedddc453e4b57cc0eca00

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `c31bcc793656`

Ranked Protocol 6 · varied decode · seed SHA-256 `54b2605892b133866fbb00812df4dc4df5502606ea7626c4b861622d8f0c5522`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 7.40 | 1097 |
| node-idempotency | True | True | 13.10 | 2095 |
| go-worker-pool | True | True | 53.30 | 4246 |
| go-transfer-ledger | True | True | 43.90 | 3256 |
| statement-redact | True | True | 97.90 | 12953 |
| stock-transfer | True | True | 2.70 | 386 |
| payment-recovery | True | True | 5.10 | 760 |
| ticket-routing | True | True | 2.50 | 273 |
| evidence-revisions | True | True | 1.70 | 258 |
| multilingual-evidence | True | True | 2.00 | 308 |
| long-context-retrieval | True | True | 1.80 | 126 |
| security-boundary | True | True | 5.50 | 567 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29481 | 3.65 | 0 | 14.10 |
| Long 32K doc | 31,430 | 0.55486 | 1.74 | 0 | 7.90 |
| Overall | 54,957 | 0.87163 | 2.39 | 0 | 22.00 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 40.50 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 5.92 |
| 32768 | 19,115 | 6/6 | 7.44 |
| 65536 | 38,155 | 6/6 | 11.50 |
| 131072 | 72,325 | 6/6 | 15.64 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 144.49 | 32.65 | 4695 | 5/5 |
| prose | 99.74 | 20.02 | 2097 | 5/5 |
| structured | 302.30 | 2.68 | 779 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 105.01 | 112.14 | 0.17 |
| 2 | 155.07 | 85.31 | 0.20 |
| 4 | 228.31 | 63.27 | 0.25 |
| 8 | 326.61 | 45.29 | 0.33 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 13.29 | 0.99, 1.19, 1.49, 1.76 | 0.25 | True |
| 1 | 13.07 | 0.99, 1.24, 1.46, 1.81 | 0.23 | True |
| 2 | 13.10 | 0.99, 1.22, 1.46, 1.75 | 0.25 | True |
| 3 | 12.82 | 0.99, 1.22, 1.45, 1.71 | 0.25 | True |

Median measured wall time **13.07 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.55 | 14,794.88 | 0.00 | 2,705,416.12 | zero cached tokens reported |
| 32768 | 1.81 | 18,135.77 | 0.01 | 4,923,076.92 | zero cached tokens reported |
| 65536 | 3.56 | 18,425.97 | 0.01 | 6,110,582.75 | zero cached tokens reported |
| 131072 | 7.13 | 18,388.21 | 0.02 | 6,833,428.91 | zero cached tokens reported |
| 262144 | 14.41 | 18,195.60 | 0.03 | 8,895,585.19 | zero cached tokens reported |
