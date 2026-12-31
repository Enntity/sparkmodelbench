# muse-glimmer-1.5-30b · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121, 128 GB unified LPDDR5X) · Tortoise v0.1.46 (03d85e1e, native Rust + CUDA 13.0 sm_121, public release aarch64 binary sha256:94b316eae7b52747f712ee4a6cfe5e4ae8cd2cf271fd99625b261e43edcff0e3)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `b6460788a488`

Ranked Protocol 6 · varied decode · seed SHA-256 `270fff5e8682857c8cec4f8ede44b1fb171473d6481828daea9d8fcc24867aec`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.10 | 1241 |
| node-idempotency | True | True | 15.60 | 1693 |
| go-worker-pool | True | True | 54.00 | 2637 |
| go-transfer-ledger | True | True | 46.30 | 2558 |
| statement-redact | True | True | 38.10 | 2528 |
| stock-transfer | True | True | 3.10 | 393 |
| payment-recovery | True | True | 5.50 | 585 |
| ticket-routing | True | True | 2.30 | 216 |
| evidence-revisions | True | True | 3.10 | 377 |
| multilingual-evidence | False | True | 3.10 | 397 |
| long-context-retrieval | True | True | 5.80 | 107 |
| security-boundary | True | True | 6.30 | 318 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,302 | 1.36621 | 3.92 | 0 | 12.95 |
| Long 32K doc | 28,907 | 0.61343 | 1.85 | 0 | 12.89 |
| Overall | 51,209 | 0.94127 | 2.56 | 0 | 25.84 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 143.88 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,717 | 6/6 | 13.59 |
| 32768 | 19,237 | 6/6 | 19.67 |
| 65536 | 38,277 | 6/6 | 35.78 |
| 131072 | 72,447 | 6/6 | 74.84 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 106.20 | 20.73 | 2193 | 5/5 |
| prose | 32.86 | 46.63 | 1545 | 5/5 |
| structured | 219.35 | 4.46 | 938 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 62.98 | 65.80 | 0.19 |
| 2 | 78.75 | 43.52 | 0.25 |
| 4 | 140.32 | 39.98 | 0.42 |
| 8 | 235.62 | 32.86 | 0.67 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 38.51 | 5.32, 9.63, 14.10, 18.38 | 0.41 | True |
| 1 | 38.54 | 5.32, 9.62, 14.07, 18.35 | 0.41 | True |
| 2 | 37.08 | 15.50, 19.80, 6.98, 11.40 | 0.41 | True |
| 3 | 38.88 | 10.21, 14.67, 7.13, 17.97 | 0.40 | True |

Median measured wall time **38.54 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 2.40 | 3,415.65 | 0.07 | 111,663.92 | zero cached tokens reported |
| 32768 | 11.60 | 2,824.45 | 0.08 | 425,232.61 | zero cached tokens reported |
| 65536 | 28.76 | 2,278.68 | 0.09 | 765,607.48 | zero cached tokens reported |
| 131072 | 78.85 | 1,662.25 | 0.09 | 1,467,410.04 | zero cached tokens reported |
| 262144 | 242.75 | 1,079.92 | 0.10 | 2,673,411.11 | zero cached tokens reported |
