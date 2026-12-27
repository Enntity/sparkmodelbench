# mistralai/NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

One NVIDIA DGX Spark GB10, 128 GB unified memory, Ubuntu 24.04.5 LTS ARM64 · Nosia Nano 10.2.0 (11e2799f8c4ca7b76b478604721ad499d40665b2)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `e05afdd53725`

Ranked Protocol 5 · varied decode · seed SHA-256 `968c90f44cca56aae48eff3222637d4f30997be3103a3b030e864066855ea490`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.00 | 916 |
| node-idempotency | True | True | 18.90 | 1702 |
| go-worker-pool | True | True | 155.10 | 10517 |
| go-transfer-ledger | True | True | 117.70 | 7477 |
| statement-redact | True | True | 110.00 | 8910 |
| stock-transfer | True | True | 2.70 | 216 |
| payment-recovery | True | True | 6.00 | 520 |
| ticket-routing | True | True | 2.30 | 185 |
| evidence-revisions | True | True | 1.90 | 170 |
| multilingual-evidence | True | True | 2.30 | 198 |
| long-context-retrieval | True | True | 3.30 | 108 |
| security-boundary | True | True | 4.10 | 352 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.49892 | 4.48 | 0 | 10.81 |
| Long 32K doc | 29,673 | 0.67673 | 1.97 | 0 | 7.22 |
| Overall | 52,384 | 1.03319 | 2.81 | 0 | 18.04 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 60.75 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 7.73 |
| 32768 | 19,100 | 6/6 | 10.33 |
| 65536 | 38,140 | 6/6 | 16.20 |
| 131072 | 72,310 | 6/6 | 26.49 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 93.54 | 65.86 | 6140 | 5/5 |
| prose | 93.86 | 33.34 | 3114 | 5/5 |
| structured | 116.23 | 7.78 | 908 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 80.75 | 86.11 | 0.20 |
| 2 | 112.82 | 60.80 | 0.31 |
| 4 | 160.73 | 43.40 | 0.39 |
| 8 | 218.51 | 29.10 | 0.53 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 23.65 | 2.49, 4.69, 6.94, 9.26 | 0.80 | True |
| 1 | 23.74 | 2.49, 4.70, 6.95, 9.27 | 0.80 | True |
| 2 | 23.59 | 2.48, 4.67, 6.92, 9.26 | 0.80 | True |
| 3 | 23.44 | 2.48, 4.67, 6.92, 9.25 | 0.80 | True |

Median measured wall time **23.59 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.10 | 7,428.14 | 0.00 | 4,617,812.85 | zero cached tokens reported |
| 32768 | 4.28 | 7,648.35 | 0.00 | 10,929,953.30 | zero cached tokens reported |
| 65536 | 9.27 | 7,069.98 | 0.00 | 19,040,092.97 | zero cached tokens reported |
| 131072 | 21.67 | 6,047.50 | 0.01 | 16,823,514.31 | zero cached tokens reported |
| 262144 | 57.83 | 4,533.25 | 0.01 | 25,607,502.20 | zero cached tokens reported |
