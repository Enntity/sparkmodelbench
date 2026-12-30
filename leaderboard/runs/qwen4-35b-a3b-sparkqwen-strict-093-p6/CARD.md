# qwen4-35b-a3b-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified, Ubuntu 24.04.5, driver 580.196.07, dynamic sparkgov, uncapped) · SparkQwen 0.9.3 (strict) @ 24a2188d24412cd4ae2c7f553aa699330d9f8c07, Enntity/atlas 6d651cb5a32810c8d00947996a4dc6c7f6d61247

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ec42470de920`

Ranked Protocol 6 · varied decode · seed SHA-256 `538f5e11a47d9e027dc375357443c20aade22e3752487578fb8051d6fd1dabaf`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 18.80 | 830 |
| node-idempotency | True | True | 28.80 | 2606 |
| go-worker-pool | True | True | 85.70 | 3469 |
| go-transfer-ledger | True | True | 85.30 | 4082 |
| statement-redact | True | True | 64.30 | 4049 |
| stock-transfer | True | True | 10.70 | 464 |
| payment-recovery | True | True | 13.10 | 567 |
| ticket-routing | True | True | 7.60 | 344 |
| evidence-revisions | True | True | 5.80 | 290 |
| multilingual-evidence | True | True | 6.00 | 309 |
| long-context-retrieval | True | True | 9.30 | 135 |
| security-boundary | False | True | 14.40 | 845 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.31669 | 3.73 | 0 | 35.21 |
| Long 32K doc | 31,466 | 0.60714 | 1.84 | 0 | 35.36 |
| Overall | 55,671 | 0.91565 | 2.50 | 0 | 70.56 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 294.03 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 16.53 |
| 32768 | 38,153 | 6/6 | 30.84 |
| 65536 | 76,233 | 6/6 | 61.40 |
| 131072 | 144,573 | 6/6 | 185.26 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 102.30 | 52.26 | 5466 | 5/5 |
| prose | 62.33 | 23.00 | 1423 | 5/5 |
| structured | 183.77 | 6.26 | 1278 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 89.19 | 94.81 | 0.18 |
| 2 | 111.01 | 59.65 | 0.24 |
| 4 | 173.19 | 47.73 | 0.31 |
| 8 | 250.55 | 35.04 | 0.48 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 27.82 | 3.37, 6.07, 8.80, 11.67 | 1.27 | True |
| 1 | 28.17 | 3.40, 6.07, 8.80, 11.58 | 1.27 | True |
| 2 | 27.20 | 3.35, 6.01, 8.71, 11.47 | 1.30 | True |
| 3 | 28.89 | 3.34, 6.00, 8.69, 11.48 | 1.33 | True |

Median measured wall time **28.17 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.58 | 5,176.78 | 0.02 | 339,931.12 | zero cached tokens reported |
| 32768 | 6.24 | 5,255.24 | 0.03 | 1,193,386.26 | zero cached tokens reported |
| 65536 | 12.46 | 5,261.92 | 0.03 | 2,029,355.30 | zero cached tokens reported |
| 131072 | 25.48 | 5,144.67 | 0.04 | 2,982,162.36 | zero cached tokens reported |
| 262144 | 54.93 | 4,772.02 | 0.06 | 4,417,884.29 | zero cached tokens reported |
