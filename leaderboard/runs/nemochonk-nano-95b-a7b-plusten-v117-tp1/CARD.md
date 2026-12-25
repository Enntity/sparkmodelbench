# mistralai/NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1x NVIDIA DGX Spark (GB10, 128 GB unified memory) · Mistral 5 Nano Plus 1.1.7 (486952c), PlusTen-AI/Mistral-5-Nano-TP1-2 (C++/CUDA engine, ./start.sh TP2)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `mistral5-nano-plusten-v117-spark-tp1` · suite `0e06745d48fa`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 18.30 | 1108 |
| node-idempotency | True | True | 28.10 | 1673 |
| go-worker-pool | True | True | 263.00 | 12993 |
| go-transfer-ledger | True | True | 188.80 | 9578 |
| statement-redact | True | True | 134.60 | 7244 |
| stock-transfer | True | True | 3.60 | 200 |
| payment-recovery | True | True | 11.20 | 664 |
| ticket-routing | True | True | 2.40 | 130 |
| evidence-revisions | True | True | 3.30 | 204 |
| multilingual-evidence | True | True | 3.40 | 205 |
| long-context-retrieval | True | True | 3.80 | 73 |
| security-boundary | True | True | 6.10 | 358 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45064 | 4.27 | 0 | 15.38 |
| Long 32K doc | 29,673 | 0.64625 | 1.91 | 0 | 7.53 |
| Overall | 52,384 | 0.99499 | 2.70 | 0 | 22.90 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 76.08 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 8.86 |
| 32768 | 19,100 | 6/6 | 12.86 |
| 65536 | 38,140 | 6/6 | 20.52 |
| 131072 | 72,310 | 6/6 | 33.84 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 65.57 | 69.12 | 4464 | 5/5 |
| prose | 64.57 | 30.83 | 1870 | 5/5 |
| structured | 83.94 | 11.43 | 943 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 52.56 | 55.04 | 0.24 |
| 2 | 85.45 | 46.55 | 0.38 |
| 4 | 137.24 | 39.77 | 0.66 |
| 8 | 205.18 | 30.61 | 1.24 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 23.69 | 2.93, 4.93, 6.95, 8.98 | 1.51 | True |
| 1 | 24.54 | 2.97, 5.00, 7.00, 9.04 | 1.53 | True |
| 2 | 23.63 | 2.88, 4.87, 6.87, 8.91 | 1.50 | True |
| 3 | 23.77 | 2.90, 4.88, 6.88, 8.90 | 1.50 | True |

Median measured wall time **23.77 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.46 | 5,612.95 | 0.08 | 104,825.40 | zero cached tokens reported |
| 32768 | 5.69 | 5,756.31 | 0.09 | 373,420.25 | zero cached tokens reported |
| 65536 | 11.55 | 5,675.39 | 0.10 | 653,575.74 | zero cached tokens reported |
| 131072 | 24.08 | 5,442.73 | 0.12 | 1,120,493.77 | zero cached tokens reported |
| 262144 | 52.23 | 5,019.13 | 0.15 | 1,796,712.86 | zero cached tokens reported |
