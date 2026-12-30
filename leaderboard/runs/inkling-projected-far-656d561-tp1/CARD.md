# Inkling-2-Mini · SparkModelBench

1x NVIDIA DGX Spark GB10, 128 GB unified · Projected Far (SGLang), loopback streaming relay, isolated quality judge

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `7795f1059db6`

Ranked Protocol 5 · varied decode · seed SHA-256 `1ee4f9b9ec08b63469197ec51ef147746c43ccdfb554fec9e26ee7e84d6378a0`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 14.30 | 1227 |
| node-idempotency | True | True | 21.10 | 2038 |
| go-worker-pool | True | True | 281.90 | 3845 |
| go-transfer-ledger | True | True | 66.70 | 3940 |
| statement-redact | True | True | 32.10 | 1822 |
| stock-transfer | True | True | 3.50 | 228 |
| payment-recovery | True | True | 4.40 | 373 |
| ticket-routing | True | True | 2.90 | 168 |
| evidence-revisions | True | True | 4.50 | 395 |
| multilingual-evidence | True | True | 4.60 | 410 |
| long-context-retrieval | True | True | 5.80 | 216 |
| security-boundary | True | True | 5.90 | 419 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 29,490 | 1.09478 | 2.99 | 0 | 17.20 |
| Long 32K doc | 42,107 | 0.44168 | 1.56 | 0 | 11.54 |
| Overall | 71,597 | 0.71069 | 2.04 | 0 | 28.74 |

## Enntity · long-context 2-hop needles

Overall: **23/24** (95.83%) in 295.47 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 23.69 |
| 32768 | 19,104 | 6/6 | 35.88 |
| 65536 | 38,144 | 6/6 | 68.83 |
| 131072 | 72,314 | 5/6 | 167.07 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 96.44 | 32.41 | 2905 | 5/5 |
| prose | 60.64 | 22.07 | 1323 | 5/5 |
| structured | 151.96 | 7.95 | 1181 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 67.42 | 72.28 | 0.28 |
| 2 | 99.71 | 54.34 | 0.40 |
| 4 | 154.84 | 43.78 | 0.64 |
| 8 | 148.90 | 41.63 | 3.53 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 79.80 | 58.31, 62.40, 64.64, 65.04 | — | False |
| 1 | 25.34 | 5.10, 7.32, 9.56, 9.96 | 0.09 | False |
| 2 | 24.82 | 5.08, 7.30, 9.55, 9.94 | 0.09 | False |
| 3 | 24.53 | 5.10, 7.32, 9.57, 9.96 | 0.09 | False |

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.65 | 4,961.88 | 0.11 | 75,159.41 | zero cached tokens reported |
| 32768 | 6.90 | 4,747.48 | 0.16 | 200,807.69 | zero cached tokens reported |
| 65536 | 15.82 | 4,142.31 | 15.83 | 4,139.93 | zero cached tokens reported |
| 131072 | 38.26 | 3,425.66 | 38.24 | 3,427.34 | zero cached tokens reported |
| 262144 | 100.04 | 2,620.29 | 100.08 | 2,619.34 | zero cached tokens reported |
