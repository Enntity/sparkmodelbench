# deepseek-v4.1-flash-1214 · SparkModelBench

3x NVIDIA DGX Spark (GB10, 128 GB unified LPDDR5X each, 384 GB total; 2200 MHz GPU clock cap) · knapcio/ds41-fast v0.20.0 (CUDA 13.5.79, 2200 MHz capped)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ced1dfe93974`

Ranked Protocol 5 · varied decode · seed SHA-256 `8a1e29490bd821b860b38b9b1e725ad388985af443ee210cc8eae6d6ce838dc0`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 13.40 | 1023 |
| node-idempotency | True | True | 25.50 | 2761 |
| go-worker-pool | True | True | 81.90 | 5719 |
| go-transfer-ledger | True | True | 62.80 | 4310 |
| statement-redact | True | True | 79.00 | 6794 |
| stock-transfer | True | True | 4.20 | 393 |
| payment-recovery | True | True | 6.60 | 653 |
| ticket-routing | True | True | 2.70 | 194 |
| evidence-revisions | True | True | 2.60 | 262 |
| multilingual-evidence | True | True | 3.20 | 331 |
| long-context-retrieval | True | True | 2.10 | 91 |
| security-boundary | True | True | 6.90 | 523 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29592 | 3.65 | 0 | 17.51 |
| Long 32K doc | 31,430 | 0.55450 | 1.74 | 0 | 6.31 |
| Overall | 54,957 | 0.87190 | 2.39 | 0 | 23.82 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 58.88 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 9.96 |
| 32768 | 19,115 | 6/6 | 13.27 |
| 65536 | 38,155 | 6/6 | 15.80 |
| 131072 | 72,325 | 6/6 | 19.85 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 113.59 | 45.64 | 5133 | 5/5 |
| prose | 73.43 | 25.82 | 1878 | 5/5 |
| structured | 151.07 | 5.26 | 765 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 79.32 | 85.76 | 0.26 |
| 2 | 114.61 | 61.76 | 0.31 |
| 4 | 173.41 | 47.08 | 0.33 |
| 8 | 235.64 | 31.60 | 0.42 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 16.56 | 1.32, 1.62, 1.97, 2.33 | 1.43 | True |
| 1 | 16.96 | 1.32, 1.62, 1.97, 2.33 | 1.43 | True |
| 2 | 16.23 | 1.32, 1.62, 1.97, 2.33 | 1.42 | True |
| 3 | 16.58 | 1.31, 1.61, 1.96, 2.33 | 1.44 | True |

Median measured wall time **16.58 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.79 | 10,363.06 | 0.00 | 2,338,566.94 | zero cached tokens reported |
| 32768 | 2.37 | 13,803.28 | 0.01 | 5,595,628.42 | zero cached tokens reported |
| 65536 | 4.55 | 14,399.99 | 0.01 | 10,784,268.55 | zero cached tokens reported |
| 131072 | 9.01 | 14,546.61 | 0.01 | 12,367,616.53 | zero cached tokens reported |
| 262144 | 18.18 | 14,415.77 | 0.01 | 19,748,681.63 | zero cached tokens reported |
