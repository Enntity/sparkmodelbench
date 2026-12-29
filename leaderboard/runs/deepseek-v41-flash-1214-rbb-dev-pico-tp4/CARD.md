# deepseek-v4.1-flash-1214 · SparkModelBench

4x Dell Pro Max with GB10 (NVIDIA DGX Spark platform), 128 GB each · Pico (dsgb10), github.com/rbb-dev/deepseek-v4.1-flash-4x-dgx-spark at 62b71f3f01a2 (engine 045d6647, front end a1c56f59)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `b177e248c215`

Ranked Protocol 5 · varied decode · seed SHA-256 `61a00616f01c36a677765db9ad4c7a9f8275a5456f197b13f37581945d393f3e`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 7.50 | 1097 |
| node-idempotency | True | True | 13.40 | 2095 |
| go-worker-pool | True | True | 53.30 | 4246 |
| go-transfer-ledger | True | True | 44.80 | 3319 |
| statement-redact | True | True | 98.50 | 12953 |
| stock-transfer | True | True | 2.90 | 386 |
| payment-recovery | True | True | 5.30 | 760 |
| ticket-routing | True | True | 2.60 | 273 |
| evidence-revisions | True | True | 1.90 | 258 |
| multilingual-evidence | True | True | 2.20 | 308 |
| long-context-retrieval | True | True | 1.90 | 126 |
| security-boundary | True | True | 5.50 | 567 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29481 | 3.65 | 0 | 14.67 |
| Long 32K doc | 31,430 | 0.55486 | 1.74 | 0 | 7.98 |
| Overall | 54,957 | 0.87163 | 2.39 | 0 | 22.65 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 41.42 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 6.06 |
| 32768 | 19,115 | 6/6 | 7.62 |
| 65536 | 38,155 | 6/6 | 11.75 |
| 131072 | 72,325 | 6/6 | 15.99 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 151.53 | 36.08 | 5287 | 5/5 |
| prose | 101.55 | 24.19 | 2479 | 5/5 |
| structured | 207.19 | 3.84 | 766 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 102.33 | 109.90 | 0.16 |
| 2 | 151.82 | 83.65 | 0.20 |
| 4 | 222.57 | 62.22 | 0.24 |
| 8 | 304.04 | 42.63 | 0.35 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 13.37 | 1.01, 1.23, 1.50, 1.75 | 0.41 | True |
| 1 | 13.37 | 1.00, 1.26, 1.50, 1.71 | 0.44 | True |
| 2 | 13.20 | 1.00, 1.27, 1.52, 1.73 | 0.44 | True |
| 3 | 13.20 | 1.00, 1.24, 1.48, 1.69 | 0.45 | True |

Median measured wall time **13.20 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.57 | 14,400.50 | 0.00 | 2,480,920.65 | zero cached tokens reported |
| 32768 | 1.82 | 17,988.75 | 0.01 | 5,997,071.74 | zero cached tokens reported |
| 65536 | 3.60 | 18,225.21 | 0.01 | 6,222,559.82 | zero cached tokens reported |
| 131072 | 7.17 | 18,280.99 | 0.01 | 9,010,862.09 | zero cached tokens reported |
| 262144 | 14.52 | 18,052.23 | 0.04 | 6,813,359.32 | zero cached tokens reported |
