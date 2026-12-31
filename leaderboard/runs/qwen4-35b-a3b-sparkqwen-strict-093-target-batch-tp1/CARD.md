# qwen4-35b-a3b-atlas · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified, Ubuntu 24.04.5, driver 580.196.07, sparkgov 0.1.3 balanced, dynamic clocks) · SparkQwen 0.9.3 (strict) @ 24a2188d24412cd4ae2c7f553aa699330d9f8c07, Enntity/atlas 6d651cb5a32810c8d00947996a4dc6c7f6d61247

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `c0c4fedd1d1f`

Ranked Protocol 6 · varied decode · seed SHA-256 `2460d60cf77a16be362bd617dae3da26707c6b15904adcfa3a8a2de96f768662`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 18.90 | 858 |
| node-idempotency | True | True | 32.80 | 2830 |
| go-worker-pool | True | True | 72.50 | 2747 |
| go-transfer-ledger | True | True | 165.50 | 7731 |
| statement-redact | False | True | 66.90 | 4110 |
| stock-transfer | True | True | 10.80 | 464 |
| payment-recovery | True | True | 13.10 | 567 |
| ticket-routing | True | True | 7.60 | 344 |
| evidence-revisions | True | True | 5.90 | 290 |
| multilingual-evidence | True | True | 6.00 | 309 |
| long-context-retrieval | True | True | 9.10 | 135 |
| security-boundary | False | True | 14.40 | 845 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.31669 | 3.73 | 0 | 35.09 |
| Long 32K doc | 31,466 | 0.60714 | 1.84 | 0 | 34.39 |
| Overall | 55,671 | 0.91565 | 2.50 | 0 | 69.48 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 227.10 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 16.09 |
| 32768 | 38,153 | 6/6 | 29.73 |
| 65536 | 76,233 | 6/6 | 59.55 |
| 131072 | 144,573 | 6/6 | 121.73 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 100.04 | 44.01 | 4422 | 4/5 |
| prose | 65.73 | 27.66 | 1808 | 5/5 |
| structured | 208.60 | 6.48 | 1205 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 89.16 | 94.69 | 0.17 |
| 2 | 65.21 | 33.64 | 0.35 |
| 4 | 103.18 | 27.07 | 0.52 |
| 8 | 104.36 | 27.34 | 5.22 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 31.08 | 3.30, 5.95, 8.60, 11.30 | 1.21 | True |
| 1 | 31.08 | 3.28, 5.91, 8.58, 11.28 | 1.21 | True |
| 2 | 31.02 | 3.28, 5.92, 8.57, 11.26 | 1.21 | True |
| 3 | 30.96 | 3.26, 5.87, 8.51, 11.18 | 1.20 | True |

Median measured wall time **31.02 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.51 | 5,432.81 | 0.02 | 407,339.27 | zero cached tokens reported |
| 32768 | 5.82 | 5,628.00 | 0.02 | 1,363,572.05 | zero cached tokens reported |
| 65536 | 11.89 | 5,513.87 | 0.03 | 2,340,237.11 | zero cached tokens reported |
| 131072 | 24.61 | 5,326.38 | 0.04 | 3,288,309.08 | zero cached tokens reported |
| 262144 | 53.82 | 4,870.71 | 0.05 | 5,141,388.98 | zero cached tokens reported |
