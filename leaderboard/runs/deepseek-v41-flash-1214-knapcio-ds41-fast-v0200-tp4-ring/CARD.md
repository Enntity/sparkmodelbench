# deepseek-v4.1-flash-1214 · SparkModelBench

4x NVIDIA DGX Spark (GB10, 128 GB unified LPDDR5X each, 512 GB total; 2200 MHz GPU clock cap) · knapcio/ds41-fast v0.20.0 (CUDA 13.5.79, 2200 MHz capped)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ced1dfe93974`

Ranked Protocol 5 · varied decode · seed SHA-256 `f09c99f17fc349d38f54c8386631d5cd1320c256e96c8844e150291a72b293e2`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.50 | 1273 |
| node-idempotency | True | True | 18.00 | 2474 |
| go-worker-pool | True | True | 77.60 | 6813 |
| go-transfer-ledger | True | True | 61.30 | 5170 |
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
| Short mix | 23,527 | 1.29618 | 3.66 | 0 | 26.58 |
| Long 32K doc | 31,430 | 0.55353 | 1.74 | 0 | 5.71 |
| Overall | 54,957 | 0.87145 | 2.39 | 0 | 32.29 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 47.21 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 7.53 |
| 32768 | 19,115 | 6/6 | 10.45 |
| 65536 | 38,155 | 6/6 | 12.90 |
| 131072 | 72,325 | 6/6 | 16.33 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 136.52 | 30.52 | 4056 | 5/5 |
| prose | 92.37 | 22.89 | 2096 | 5/5 |
| structured | 187.86 | 4.34 | 783 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 106.57 | 116.25 | 0.21 |
| 2 | 138.87 | 79.49 | 0.25 |
| 4 | 212.57 | 57.87 | 0.34 |
| 8 | 312.40 | 42.15 | 0.34 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 13.43 | 1.09, 1.17, 1.28, 1.40 | 1.18 | True |
| 1 | 13.55 | 1.08, 1.16, 1.27, 1.39 | 1.17 | True |
| 2 | 13.42 | 1.08, 1.16, 1.28, 1.41 | 1.18 | True |
| 3 | 13.41 | 1.08, 1.16, 1.28, 1.41 | 1.19 | True |

Median measured wall time **13.42 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.66 | 12,403.19 | 0.00 | 2,051,076.61 | zero cached tokens reported |
| 32768 | 1.92 | 17,087.79 | 0.01 | 6,862,408.38 | zero cached tokens reported |
| 65536 | 3.67 | 17,855.47 | 0.01 | 10,800,263.68 | zero cached tokens reported |
| 131072 | 7.27 | 18,040.31 | 0.01 | 16,699,197.35 | zero cached tokens reported |
| 262144 | 14.73 | 17,798.09 | 0.01 | 20,040,058.10 | zero cached tokens reported |
