# deepseek-v4.1-flash-1214 · SparkModelBench

4x NVIDIA DGX Spark (GB10 sm_121a, 128 GB unified LPDDR5X each, 512 GB total): 2x NVIDIA DGX Spark + 1x ASUS GX10 + 1x Lenovo 30KL · knapcio/ds41-fast v0.15.0+PR55 (main d29e908, includes the #54 sparknet control-payload fix): custom C++/CUDA engine (libds41_fast.so, CUDA 13.0 build) + Rust OpenAI/Anthropic server (ds41-serve); CUDA 13.5 build NOT used (host driver 580.178.04)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `dsv41-1214-ds41fast-v015-tp4ring-20261223` · suite `f0c5f848e64a`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.30 | 1273 |
| node-idempotency | True | True | 18.90 | 2474 |
| go-worker-pool | True | True | 91.40 | 6813 |
| go-transfer-ledger | True | True | 75.60 | 5344 |
| statement-redact | False | False | 84.10 | 8724 |
| stock-transfer | True | True | 3.80 | 386 |
| payment-recovery | False | True | 6.50 | 726 |
| ticket-routing | True | True | 2.60 | 199 |
| evidence-revisions | True | True | 2.40 | 258 |
| multilingual-evidence | True | True | 2.90 | 308 |
| long-context-retrieval | True | True | 1.80 | 98 |
| security-boundary | True | True | 6.80 | 631 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29618 | 3.66 | 0 | 16.77 |
| Long 32K doc | 31,430 | 0.55353 | 1.74 | 0 | 5.14 |
| Overall | 54,957 | 0.87145 | 2.39 | 0 | 21.92 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 49.91 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 7.98 |
| 32768 | 19,115 | 6/6 | 11.12 |
| 65536 | 38,155 | 6/6 | 13.63 |
| 131072 | 72,325 | 6/6 | 17.18 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 136.57 | 36.18 | 4899 | 5/5 |
| prose | 83.11 | 19.09 | 1553 | 5/5 |
| structured | 181.38 | 3.98 | 691 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 97.67 | 106.23 | 0.22 |
| 2 | 133.64 | 73.01 | 0.26 |
| 4 | 200.40 | 55.14 | 0.35 |
| 8 | 286.14 | 39.67 | 0.35 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 13.83 | 1.12, 1.25, 1.41, 1.57 | 1.21 | True |
| 1 | 13.89 | 1.12, 1.23, 1.38, 1.53 | 1.20 | True |
| 2 | 13.91 | 1.13, 1.24, 1.40, 1.55 | 1.20 | True |
| 3 | 13.88 | 1.12, 1.23, 1.38, 1.53 | 1.21 | True |

Median measured wall time **13.89 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.70 | 11,677.82 | 0.05 | 178,272.98 | zero cached tokens reported |
| 32768 | 2.12 | 15,417.61 | 0.04 | 751,197.82 | zero cached tokens reported |
| 65536 | 4.17 | 15,729.99 | 0.04 | 1,464,818.95 | zero cached tokens reported |
| 131072 | 8.21 | 15,964.40 | 0.05 | 2,758,771.65 | zero cached tokens reported |
| 262144 | 16.45 | 15,931.17 | 0.05 | 4,903,003.78 | zero cached tokens reported |
