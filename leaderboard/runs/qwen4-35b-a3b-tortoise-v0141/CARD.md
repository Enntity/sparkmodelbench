# qwen4-35b-a3b-nvfp4 · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121, 128 GB unified LPDDR5X) · Tortoise v0.1.41 (ae90a23b, native Rust + CUDA 13.0 sm_121, public release aarch64 binary sha256:eb82907133a92a20fedac409a89c8e3b1637d752fa076a14db14d4572e965370)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `8a2fcce50cc2`

Ranked Protocol 6 · varied decode · seed SHA-256 `b7753776b557fed1cff23378173494075dc76d2b34bca8725d7b0a86dbf6ad6b`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.50 | 1070 |
| node-idempotency | True | True | 20.20 | 2628 |
| go-worker-pool | True | True | 49.90 | 2074 |
| go-transfer-ledger | True | True | 77.80 | 4092 |
| statement-redact | False | False | 163.70 | 16567 |
| stock-transfer | True | True | 3.90 | 382 |
| payment-recovery | True | True | 6.30 | 691 |
| ticket-routing | True | True | 2.00 | 166 |
| evidence-revisions | True | True | 2.50 | 265 |
| multilingual-evidence | True | True | 2.80 | 317 |
| long-context-retrieval | True | True | 3.40 | 94 |
| security-boundary | True | True | 5.60 | 556 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.32716 | 3.77 | 0 | 24.21 |
| Long 32K doc | 31,466 | 0.61979 | 1.86 | 0 | 26.45 |
| Overall | 55,671 | 0.92734 | 2.53 | 0 | 50.66 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 218.67 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 16.21 |
| 32768 | 38,153 | 6/6 | 30.28 |
| 65536 | 76,233 | 6/6 | 59.12 |
| 131072 | 144,573 | 6/6 | 113.06 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 148.45 | 29.35 | 4319 | 5/5 |
| prose | 101.05 | 11.22 | 1125 | 5/5 |
| structured | 262.94 | 5.32 | 1323 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 133.25 | 140.35 | 0.12 |
| 2 | 176.03 | 93.12 | 0.12 |
| 4 | 235.17 | 68.00 | 0.27 |
| 8 | 275.28 | 42.15 | 0.35 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 23.81 | 4.14, 3.90, 8.38, 5.01 | 0.79 | True |
| 1 | 23.41 | 4.08, 3.88, 8.28, 4.86 | 0.81 | True |
| 2 | 23.73 | 4.12, 3.82, 8.09, 4.84 | 0.73 | True |
| 3 | 22.49 | 4.30, 3.88, 7.99, 4.75 | 0.61 | True |

Median measured wall time **23.41 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.05 | 7,814.94 | 0.02 | 435,351.01 | zero cached tokens reported |
| 32768 | 4.03 | 8,123.90 | 0.02 | 1,467,114.39 | zero cached tokens reported |
| 65536 | 8.06 | 8,132.82 | 0.03 | 2,459,229.24 | zero cached tokens reported |
| 131072 | 16.19 | 8,097.48 | 0.03 | 3,881,774.57 | zero cached tokens reported |
| 262144 | 34.18 | 7,670.50 | 0.06 | 4,546,848.44 | zero cached tokens reported |
