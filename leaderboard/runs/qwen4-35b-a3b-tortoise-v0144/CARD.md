# qwen4-35b-a3b-nvfp4 · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121, 128 GB unified LPDDR5X) · Tortoise v0.1.44 (ef626768, native Rust + CUDA 13.0 sm_121, public release aarch64 binary sha256:491c3207915a7efe8784a5b6f0389d782db77da7d2838343037765b9895e254f)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `70892f440610`

Ranked Protocol 6 · varied decode · seed SHA-256 `cae28873f22f7076f152dd4b3541c5f6a1ffa238d9fac1b0943a57cf393ce886`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 9.60 | 1044 |
| node-idempotency | True | True | 16.40 | 2164 |
| go-worker-pool | True | True | 187.20 | 2949 |
| go-transfer-ledger | True | True | 70.70 | 3264 |
| statement-redact | True | True | 49.10 | 4672 |
| stock-transfer | True | True | 3.60 | 354 |
| payment-recovery | True | True | 5.20 | 589 |
| ticket-routing | True | True | 2.00 | 166 |
| evidence-revisions | True | True | 2.40 | 283 |
| multilingual-evidence | True | True | 2.60 | 314 |
| long-context-retrieval | True | True | 3.10 | 69 |
| security-boundary | True | True | 7.80 | 794 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.32807 | 3.77 | 0 | 21.54 |
| Long 32K doc | 31,466 | 0.61680 | 1.85 | 0 | 24.09 |
| Overall | 55,671 | 0.92605 | 2.52 | 0 | 45.63 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 210.88 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 15.53 |
| 32768 | 38,153 | 6/6 | 29.61 |
| 65536 | 76,233 | 6/6 | 57.51 |
| 131072 | 144,573 | 6/6 | 108.23 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 164.37 | 34.28 | 5663 | 3/5 |
| prose | 104.32 | 19.03 | 1935 | 5/5 |
| structured | 261.10 | 4.53 | 1233 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 135.24 | 142.98 | 0.10 |
| 2 | 174.99 | 94.17 | 0.12 |
| 4 | 212.42 | 64.99 | 0.17 |
| 8 | 298.60 | 43.29 | 0.32 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 19.13 | 3.95, 4.06, 7.30, 4.29 | 1.05 | True |
| 1 | 19.44 | 3.92, 4.07, 7.63, 4.49 | 1.03 | True |
| 2 | 23.28 | 4.05, 4.30, 7.61, 4.61 | 1.19 | True |
| 3 | 16.67 | 3.96, 4.02, 7.14, 4.15 | 1.02 | True |

Median measured wall time **19.44 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.04 | 7,895.77 | 0.02 | 394,719.09 | zero cached tokens reported |
| 32768 | 4.02 | 8,150.28 | 0.03 | 1,139,954.77 | zero cached tokens reported |
| 65536 | 8.06 | 8,126.73 | 0.03 | 2,104,154.63 | zero cached tokens reported |
| 131072 | 15.96 | 8,212.97 | 0.04 | 3,251,680.77 | zero cached tokens reported |
| 262144 | 31.95 | 8,204.50 | 0.06 | 4,805,572.87 | zero cached tokens reported |
