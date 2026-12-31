# qwen3.8-flash-next-nvfp4 · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121, 128 GB unified LPDDR5X) · Tortoise v0.1.44 (ef626768, native Rust + CUDA 13.0 sm_121, public release aarch64 binary sha256:491c3207915a7efe8784a5b6f0389d782db77da7d2838343037765b9895e254f)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `70892f440610`

Ranked Protocol 6 · varied decode · seed SHA-256 `6b16509f661e42ffb06aecd096b91446e42081e06723a7bb136e2c6b3896291f`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 33.60 | 2176 |
| node-idempotency | True | True | 87.10 | 6312 |
| go-worker-pool | True | True | 122.90 | 6601 |
| go-transfer-ledger | True | True | 263.80 | 14945 |
| statement-redact | False | False | 230.30 | 16597 |
| stock-transfer | True | True | 9.60 | 562 |
| payment-recovery | True | True | 12.00 | 789 |
| ticket-routing | True | True | 6.50 | 346 |
| evidence-revisions | True | True | 5.70 | 370 |
| multilingual-evidence | True | True | 7.20 | 446 |
| long-context-retrieval | True | True | 9.40 | 315 |
| security-boundary | True | True | 13.50 | 814 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.45303 | 4.28 | 0 | 38.48 |
| Long 32K doc | 31,466 | 0.61901 | 1.86 | 0 | 40.80 |
| Overall | 55,671 | 0.98163 | 2.67 | 0 | 79.28 |

## Enntity · long-context 2-hop needles

Overall: **21/24** (87.50%) in 503.19 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,131 | 6/6 | 39.14 |
| 32768 | 38,171 | 6/6 | 68.24 |
| 65536 | 76,251 | 6/6 | 127.94 |
| 131072 | 144,591 | 3/6 | 267.87 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 90.58 | 18.22 | 1591 | 5/5 |
| prose | 54.36 | 27.39 | 1476 | 5/5 |
| structured | 115.65 | 11.80 | 1327 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 69.49 | 74.13 | 0.24 |
| 2 | 70.44 | 40.36 | 0.38 |
| 4 | 118.17 | 34.08 | 0.60 |
| 8 | 167.88 | 22.96 | 0.78 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 38.52 | 8.59, 14.59, 17.95, 7.90 | 2.32 | True |
| 1 | 36.12 | 8.56, 14.93, 18.57, 8.18 | 2.56 | True |
| 2 | 33.80 | 8.40, 14.32, 17.65, 7.69 | 2.31 | True |
| 3 | 37.10 | 8.38, 14.29, 17.62, 7.69 | 2.30 | True |

Median measured wall time **36.12 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.46 | 3,331.99 | 0.04 | 192,413.39 | zero cached tokens reported |
| 32768 | 8.45 | 3,879.14 | 0.05 | 718,013.89 | zero cached tokens reported |
| 65536 | 16.77 | 3,907.91 | 0.05 | 1,327,634.06 | zero cached tokens reported |
| 131072 | 33.54 | 3,908.10 | 0.06 | 2,039,745.41 | zero cached tokens reported |
| 262144 | 66.99 | 3,913.05 | 0.09 | 3,058,927.86 | zero cached tokens reported |
