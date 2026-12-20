# nemochonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.173.02, GPU clocks at stock dynamic boost · devteapot/Sparkles v3.5.1 (314b4dd731f34223eb06bd219746a7f0092347b4, M5 Wave 19.1 R5 MSE-NVFP4 + selective MXFP8)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `184a89201a9c`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.80 | 1065 |
| node-idempotency | True | True | 20.70 | 1827 |
| go-worker-pool | True | True | 159.80 | 11317 |
| go-transfer-ledger | True | True | 100.90 | 6796 |
| statement-redact | False | True | 66.20 | 5244 |
| stock-transfer | True | True | 2.70 | 199 |
| payment-recovery | False | True | 5.80 | 481 |
| ticket-routing | True | True | 1.90 | 152 |
| evidence-revisions | True | True | 2.50 | 203 |
| multilingual-evidence | True | True | 2.50 | 201 |
| long-context-retrieval | True | True | 2.80 | 82 |
| security-boundary | True | True | 3.10 | 259 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45710 | 4.29 | 0 | 11.71 |
| Long 32K doc | 29,673 | 0.65245 | 1.92 | 0 | 7.94 |
| Overall | 52,384 | 1.00130 | 2.72 | 0 | 19.65 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 121.13 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 10.59 |
| 32768 | 19,100 | 6/6 | 17.89 |
| 65536 | 38,140 | 6/6 | 32.84 |
| 131072 | 72,310 | 6/6 | 59.81 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 93.42 | 56.09 | 5199 | 5/5 |
| prose | 72.81 | 20.28 | 1447 | 5/5 |
| structured | 142.35 | 6.77 | 945 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 81.21 | 84.88 | 0.15 |
| 2 | 118.30 | 64.47 | 0.16 |
| 4 | 192.25 | 52.14 | 0.19 |
| 8 | 284.54 | 38.18 | 0.23 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 18.29 | 2.55, 3.64, 4.77, 5.31 | 0.57 | True |
| 1 | 18.23 | 2.55, 3.62, 4.74, 5.27 | 0.57 | True |
| 2 | 18.28 | 2.55, 3.65, 4.76, 5.30 | 0.56 | True |
| 3 | 18.28 | 2.54, 3.63, 4.73, 5.27 | 0.56 | True |

Median measured wall time **18.28 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.97 | 8,398.64 | 0.00 | 1,830,614.52 | zero cached tokens reported |
| 32768 | 3.85 | 8,512.83 | 0.01 | 3,170,585.39 | zero cached tokens reported |
| 65536 | 7.94 | 8,252.72 | 0.01 | 4,405,189.22 | zero cached tokens reported |
| 131072 | 18.55 | 7,065.13 | 0.04 | 3,649,099.36 | zero cached tokens reported |
| 262144 | 38.87 | 6,744.24 | 0.06 | 4,493,229.58 | zero cached tokens reported |
