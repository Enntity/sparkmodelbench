# qwen4-35b-a3b · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified, Ubuntu 24.04.4, driver 580.173.02, uncapped stock GB10 clocks) · SmallTide 0.4.5 (smalltide-cli, SM121, commit ae817db945780f9c03070b116c26eec7f48f8853, binary sha256:cdc840850b87d95fa0cbdb7377fb97ebc3d7c9119b76527dd8b1795eb71fc36b)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `49c49b01f64c`

Ranked Protocol 6 · varied decode · seed SHA-256 `31ddfe19d144f89b76c3a8ccfe45cc1093f12d1578e7b490341a927d16f85457`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 19.30 | 1436 |
| node-idempotency | True | True | 88.80 | 7991 |
| go-worker-pool | True | True | 53.20 | 2471 |
| go-transfer-ledger | True | True | 274.80 | 22022 |
| statement-redact | True | False | 304.40 | 20051 |
| stock-transfer | True | True | 7.20 | 395 |
| payment-recovery | True | True | 10.80 | 670 |
| ticket-routing | True | True | 5.70 | 266 |
| evidence-revisions | True | True | 3.80 | 245 |
| multilingual-evidence | True | True | 5.20 | 385 |
| long-context-retrieval | True | True | 5.50 | 186 |
| security-boundary | True | True | 17.90 | 1066 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 24,205 | 1.31554 | 3.73 | 0 | 30.14 |
| Long 32K doc | 31,466 | 0.60871 | 1.84 | 0 | 29.17 |
| Overall | 55,671 | 0.91603 | 2.50 | 0 | 59.30 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 280.25 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 19.13 |
| 32768 | 38,153 | 6/6 | 37.23 |
| 65536 | 76,233 | 6/6 | 74.58 |
| 131072 | 144,573 | 6/6 | 149.31 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 94.78 | 54.34 | 4832 | 5/5 |
| prose | 59.79 | 31.21 | 1858 | 5/5 |
| structured | 155.10 | 8.08 | 1226 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 77.98 | 82.50 | 0.19 |
| 2 | 111.93 | 61.18 | 0.21 |
| 4 | 199.06 | 55.45 | 0.31 |
| 8 | 256.63 | 37.33 | 0.50 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 26.40 | 2.80, 4.79, 9.85, 5.82 | 1.33 | True |
| 1 | 26.84 | 2.75, 4.67, 9.63, 5.63 | 1.31 | True |
| 2 | 26.18 | 2.78, 4.67, 9.55, 5.60 | 1.30 | True |
| 3 | 25.38 | 2.75, 4.63, 9.56, 5.58 | 1.31 | True |

Median measured wall time **26.18 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.26 | 6,495.12 | 0.00 | 2,025,216.32 | zero cached tokens reported |
| 32768 | 4.92 | 6,662.61 | 0.01 | 6,995,730.14 | zero cached tokens reported |
| 65536 | 9.93 | 6,597.50 | 0.01 | 11,599,292.04 | zero cached tokens reported |
| 131072 | 20.33 | 6,445.85 | 0.01 | 17,432,105.33 | zero cached tokens reported |
| 262144 | 42.89 | 6,111.63 | 0.01 | 21,501,312.34 | zero cached tokens reported |
