# mistral-nano · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified, Ubuntu 24.04.4, driver 580.173.02, uncapped stock GB10 clocks) · SmallTide 0.4.5 (smalltide-cli, SM121, commit ae817db945780f9c03070b116c26eec7f48f8853, binary sha256:cdc840850b87d95fa0cbdb7377fb97ebc3d7c9119b76527dd8b1795eb71fc36b)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `49c49b01f64c`

Ranked Protocol 6 · varied decode · seed SHA-256 `3e87d2564aeb0f11229550fc04b6e55d400bd8df4c0d73f0516e4acc0fb55ffc`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.50 | 1184 |
| node-idempotency | True | True | 30.60 | 2361 |
| go-worker-pool | True | True | 172.10 | 10906 |
| go-transfer-ledger | True | True | 122.00 | 7600 |
| statement-redact | True | True | 120.10 | 8510 |
| stock-transfer | True | True | 2.30 | 146 |
| payment-recovery | True | True | 11.10 | 787 |
| ticket-routing | True | True | 2.20 | 139 |
| evidence-revisions | True | True | 2.70 | 190 |
| multilingual-evidence | True | True | 2.30 | 178 |
| long-context-retrieval | True | True | 2.80 | 79 |
| security-boundary | True | True | 6.10 | 402 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45478 | 4.28 | 0 | 32.44 |
| Long 32K doc | 29,673 | 0.64957 | 1.91 | 0 | 29.48 |
| Overall | 52,384 | 0.99867 | 2.71 | 0 | 61.92 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 126.03 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 10.99 |
| 32768 | 19,100 | 6/6 | 19.25 |
| 65536 | 38,140 | 6/6 | 34.23 |
| 131072 | 72,310 | 6/6 | 61.56 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 77.44 | 59.31 | 4722 | 5/5 |
| prose | 68.31 | 37.75 | 2771 | 5/5 |
| structured | 212.89 | 4.92 | 1002 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 64.95 | 68.18 | 0.19 |
| 2 | 107.31 | 56.34 | 0.22 |
| 4 | 164.52 | 44.14 | 0.28 |
| 8 | 236.51 | 31.21 | 0.32 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 18.87 | 1.97, 2.96, 3.95, 4.96 | 2.01 | True |
| 1 | 18.60 | 1.95, 2.93, 3.91, 4.91 | 2.00 | True |
| 2 | 18.58 | 1.95, 2.93, 3.92, 4.91 | 2.00 | True |
| 3 | 18.78 | 1.95, 2.95, 3.93, 4.93 | 2.00 | True |

Median measured wall time **18.60 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.06 | 7,759.49 | 0.01 | 628,028.21 | zero cached tokens reported |
| 32768 | 4.07 | 8,058.46 | 0.01 | 3,905,601.91 | zero cached tokens reported |
| 65536 | 8.29 | 7,900.33 | 0.01 | 6,943,844.04 | zero cached tokens reported |
| 131072 | 17.45 | 7,511.76 | 0.01 | 10,484,082.55 | zero cached tokens reported |
| 262144 | 39.59 | 6,620.90 | 0.02 | 13,184,328.32 | zero cached tokens reported |
