# NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · ArcFlash NCN v1.1.0 (based on spark.cu v12.2.0)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `e97343a0a64e`

Ranked Protocol 6 · varied decode · seed SHA-256 `4f7a86383043f9471a45ba086cbab4ea51bc270b16272c17ff031d28abb883b2`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.30 | 1183 |
| node-idempotency | True | True | 17.50 | 1792 |
| go-worker-pool | True | True | 111.30 | 6890 |
| go-transfer-ledger | True | True | 95.60 | 6880 |
| statement-redact | True | True | 58.20 | 4690 |
| stock-transfer | True | True | 2.60 | 210 |
| payment-recovery | True | True | 5.00 | 420 |
| ticket-routing | True | True | 1.60 | 127 |
| evidence-revisions | True | True | 2.10 | 191 |
| multilingual-evidence | True | True | 2.00 | 195 |
| long-context-retrieval | True | True | 2.10 | 73 |
| security-boundary | True | True | 6.60 | 611 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45636 | 4.29 | 0 | 11.98 |
| Long 32K doc | 29,673 | 0.65618 | 1.93 | 0 | 7.67 |
| Overall | 52,384 | 1.00310 | 2.73 | 0 | 19.64 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 56.30 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 5.10 |
| 32768 | 19,100 | 6/6 | 6.98 |
| 65536 | 38,140 | 6/6 | 12.09 |
| 131072 | 72,310 | 6/6 | 32.13 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 110.19 | 29.39 | 3008 | 5/5 |
| prose | 97.02 | 23.32 | 2182 | 5/5 |
| structured | 303.90 | 3.44 | 1005 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 96.89 | 102.86 | 0.16 |
| 2 | 154.40 | 83.33 | 0.17 |
| 4 | 249.01 | 66.97 | 0.20 |
| 8 | 370.04 | 49.33 | 0.28 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 14.12 | 1.41, 1.85, 2.29, 2.72 | 1.45 | True |
| 1 | 13.76 | 1.40, 1.83, 2.27, 2.70 | 1.44 | True |
| 2 | 14.07 | 1.40, 1.84, 2.27, 2.71 | 1.44 | True |
| 3 | 13.68 | 1.41, 1.83, 2.26, 2.70 | 1.43 | True |

Median measured wall time **13.76 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.76 | 10,747.64 | 0.00 | 11,838,150.29 | zero cached tokens reported |
| 32768 | 2.80 | 11,694.45 | 0.00 | 41,742,675.16 | zero cached tokens reported |
| 65536 | 5.76 | 11,377.25 | 0.00 | 66,534,010.15 | zero cached tokens reported |
| 131072 | 12.04 | 10,887.41 | 0.00 | 87,556,446.23 | zero cached tokens reported |
| 262144 | 26.01 | 10,079.48 | 0.00 | 102,600,391.39 | zero cached tokens reported |
