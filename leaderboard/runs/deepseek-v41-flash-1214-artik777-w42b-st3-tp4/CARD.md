# DeepSeek-V4.1-Flash-1214-DERISKED-FP8-Pico · SparkModelBench

4x NVIDIA DGX Spark (GB10, 512 GiB UMA, GPU capped at 2200 MHz, CPU capped at 1800 MHz) · artik777/DeepSeek-V4.1-Flash-1214-4x-DGX-Spark v1.1.0 (9fcf11cb4debb65f718136e0e5d6c0d443421caf, exp-rd-mega42b + prod-w42b)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `682a9f77f66b`

Ranked Protocol 5 · varied decode · seed SHA-256 `9efd19fb161af5c4f1a3776cbfebc5743463479e5f858f630bc132fb3e2562ca`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 7.40 | 970 |
| node-idempotency | True | True | 16.10 | 2492 |
| go-worker-pool | True | True | 81.30 | 3031 |
| go-transfer-ledger | True | True | 74.40 | 4701 |
| statement-redact | True | True | 130.90 | 17407 |
| stock-transfer | True | True | 2.40 | 362 |
| payment-recovery | True | True | 5.40 | 683 |
| ticket-routing | True | True | 2.00 | 234 |
| evidence-revisions | True | True | 1.60 | 258 |
| multilingual-evidence | True | True | 2.40 | 308 |
| long-context-retrieval | True | True | 1.50 | 126 |
| security-boundary | True | True | 4.40 | 529 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29122 | 3.64 | 0 | 14.43 |
| Long 32K doc | 31,430 | 0.55906 | 1.75 | 0 | 5.18 |
| Overall | 54,957 | 0.87250 | 2.39 | 0 | 19.61 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 54.78 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 6.57 |
| 32768 | 19,115 | 6/6 | 9.41 |
| 65536 | 38,155 | 6/6 | 16.34 |
| 131072 | 72,325 | 6/6 | 22.46 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 173.53 | 32.23 | 5559 | 5/5 |
| prose | 124.55 | 16.88 | 2058 | 5/5 |
| structured | 269.05 | 2.93 | 716 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 118.97 | 132.66 | 0.20 |
| 2 | 159.30 | 91.83 | 0.20 |
| 4 | 244.37 | 67.72 | 0.27 |
| 8 | 368.82 | 52.52 | 0.35 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 9.10 | 0.83, 0.85, 0.87, 0.87 | 0.87 | True |
| 1 | 9.02 | 0.80, 0.85, 0.85, 0.86 | 0.86 | True |
| 2 | 8.91 | 0.80, 0.84, 0.85, 0.87 | 0.84 | True |
| 3 | 8.91 | 0.81, 0.84, 0.86, 0.88 | 0.85 | True |

Median measured wall time **8.91 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.45 | 18,416.81 | 0.01 | 598,567.88 | zero cached tokens reported |
| 32768 | 1.46 | 22,484.89 | 0.01 | 2,548,650.54 | zero cached tokens reported |
| 65536 | 2.86 | 22,923.27 | 0.02 | 4,212,095.89 | zero cached tokens reported |
| 131072 | 5.71 | 22,940.83 | 0.02 | 7,150,291.86 | zero cached tokens reported |
| 262144 | 11.60 | 22,595.72 | 0.02 | 12,375,790.77 | zero cached tokens reported |
