# deepseek-v4.1-flash-1214 · SparkModelBench

4x NVIDIA DGX Spark (GB10, 128 GB unified LPDDR5X each, 512 GB total; stock clocks, uncapped) · knapcio/ds41-fast v0.18.0 TP=4 Switchless Ring (CUDA 13.5.79, sparknet v0.8.0)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `7e5b724b34df`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.60 | 1273 |
| node-idempotency | True | True | 17.90 | 2474 |
| go-worker-pool | True | True | 76.90 | 6816 |
| go-transfer-ledger | True | True | 61.00 | 5170 |
| statement-redact | False | False | 140.40 | 16916 |
| stock-transfer | True | True | 3.40 | 386 |
| payment-recovery | True | True | 6.00 | 726 |
| ticket-routing | True | True | 2.30 | 199 |
| evidence-revisions | True | True | 2.20 | 258 |
| multilingual-evidence | True | True | 2.70 | 308 |
| long-context-retrieval | True | True | 1.80 | 98 |
| security-boundary | True | True | 6.50 | 631 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29618 | 3.66 | 0 | 16.26 |
| Long 32K doc | 31,430 | 0.55353 | 1.74 | 0 | 5.17 |
| Overall | 54,957 | 0.87145 | 2.39 | 0 | 21.43 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 47.32 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 7.50 |
| 32768 | 19,115 | 6/6 | 10.47 |
| 65536 | 38,155 | 6/6 | 12.96 |
| 131072 | 72,325 | 6/6 | 16.39 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 142.83 | 35.56 | 5155 | 5/5 |
| prose | 88.32 | 21.35 | 1959 | 5/5 |
| structured | 194.77 | 2.50 | 456 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 106.81 | 116.47 | 0.21 |
| 2 | 137.66 | 79.30 | 0.25 |
| 4 | 213.50 | 58.06 | 0.34 |
| 8 | 311.85 | 42.06 | 0.35 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 13.58 | 1.09, 1.18, 1.30, 1.42 | 1.18 | True |
| 1 | 13.92 | 1.08, 1.16, 1.28, 1.41 | 1.18 | True |
| 2 | 12.99 | 1.09, 1.17, 1.29, 1.42 | 1.18 | True |
| 3 | 13.41 | 1.08, 1.17, 1.28, 1.41 | 1.18 | True |

Median measured wall time **13.41 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.66 | 12,405.56 | 0.00 | 1,973,975.90 | zero cached tokens reported |
| 32768 | 1.94 | 16,909.06 | 0.01 | 5,730,675.06 | zero cached tokens reported |
| 65536 | 3.72 | 17,601.20 | 0.01 | 9,025,754.03 | zero cached tokens reported |
| 131072 | 7.46 | 17,571.23 | 0.01 | 13,769,513.60 | zero cached tokens reported |
| 262144 | 14.97 | 17,508.42 | 0.01 | 19,154,172.15 | zero cached tokens reported |
