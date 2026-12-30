# qwen4-35b-a3b-nvfp4 · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121, 128 GB unified LPDDR5X) · Tortoise v0.1.42 (af92cd1f, native Rust + CUDA 13.0 sm_121, public release aarch64 binary sha256:a69aa69a68a8f82de393809345f324b44bb0c2edf6858a7813683556c35e7a1d)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `9966b6c3dd84`

Ranked Protocol 6 · varied decode · seed SHA-256 `fd773468233301165f24b7ebd0cce0af60ab0a01d2ce4223d87496b8e8a2b2ee`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.30 | 1070 |
| node-idempotency | True | True | 20.20 | 2568 |
| go-worker-pool | True | True | 49.30 | 1924 |
| go-transfer-ledger | True | True | 168.40 | 11350 |
| statement-redact | False | True | 91.50 | 9233 |
| stock-transfer | True | True | 4.30 | 382 |
| payment-recovery | True | True | 6.90 | 725 |
| ticket-routing | True | True | 2.10 | 166 |
| evidence-revisions | True | True | 2.60 | 265 |
| multilingual-evidence | True | True | 2.80 | 317 |
| long-context-retrieval | True | True | 3.80 | 94 |
| security-boundary | True | True | 5.70 | 556 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.32716 | 3.77 | 0 | 35.39 |
| Long 32K doc | 31,466 | 0.62090 | 1.86 | 0 | 35.43 |
| Overall | 55,671 | 0.92797 | 2.53 | 0 | 70.82 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 226.50 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 16.35 |
| 32768 | 38,153 | 6/6 | 30.95 |
| 65536 | 76,233 | 6/6 | 61.45 |
| 131072 | 144,573 | 6/6 | 117.75 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 140.87 | 31.60 | 4232 | 5/5 |
| prose | 97.54 | 18.02 | 1749 | 5/5 |
| structured | 264.99 | 4.75 | 1239 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 126.11 | 134.32 | 0.13 |
| 2 | 151.39 | 85.02 | 0.20 |
| 4 | 218.79 | 63.86 | 0.30 |
| 8 | 296.53 | 43.85 | 0.45 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 24.49 | 4.81, 4.51, 9.13, 5.74 | 0.74 | True |
| 1 | 24.11 | 4.22, 3.95, 8.76, 5.17 | 0.79 | True |
| 2 | 25.02 | 4.55, 4.44, 9.06, 5.78 | 0.92 | True |
| 3 | 24.41 | 5.20, 4.83, 9.09, 5.82 | 0.65 | True |

Median measured wall time **24.41 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.10 | 7,446.92 | 0.02 | 444,348.02 | zero cached tokens reported |
| 32768 | 4.43 | 7,401.48 | 0.03 | 1,336,323.97 | zero cached tokens reported |
| 65536 | 8.82 | 7,429.65 | 0.03 | 2,126,963.52 | zero cached tokens reported |
| 131072 | 17.65 | 7,427.07 | 0.04 | 3,435,701.18 | zero cached tokens reported |
| 262144 | 35.88 | 7,306.43 | 0.06 | 4,504,502.03 | zero cached tokens reported |
