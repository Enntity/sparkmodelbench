# mistralai/NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

2x HP ZGX (NVIDIA GB10, 128 GB unified memory each) · Mistral 5 Nano Plus 1.1.7 (486952c), PlusTen-AI/Mistral-5-Nano-TP1-2 (C++/CUDA engine, ./start.sh TP2)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `mistral5-nano-plusten-v117-zgx` · suite `0e06745d48fa`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 9.40 | 864 |
| node-idempotency | True | True | 20.40 | 1908 |
| go-worker-pool | True | True | 130.40 | 8803 |
| go-transfer-ledger | True | True | 100.60 | 6775 |
| statement-redact | True | True | 94.10 | 8119 |
| stock-transfer | True | True | 1.70 | 151 |
| payment-recovery | True | True | 4.50 | 455 |
| ticket-routing | True | True | 1.60 | 129 |
| evidence-revisions | True | True | 2.20 | 208 |
| multilingual-evidence | True | True | 2.30 | 211 |
| long-context-retrieval | True | True | 3.00 | 126 |
| security-boundary | True | True | 5.00 | 454 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45179 | 4.27 | 0 | 10.35 |
| Long 32K doc | 29,673 | 0.64719 | 1.91 | 0 | 4.78 |
| Overall | 52,384 | 0.99602 | 2.71 | 0 | 15.13 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 49.56 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 5.80 |
| 32768 | 19,100 | 6/6 | 8.63 |
| 65536 | 38,140 | 6/6 | 13.41 |
| 131072 | 72,310 | 6/6 | 21.72 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 104.41 | 45.53 | 4678 | 5/5 |
| prose | 83.45 | 18.32 | 1500 | 5/5 |
| structured | 136.10 | 7.06 | 943 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 85.56 | 89.70 | 0.15 |
| 2 | 145.56 | 78.21 | 0.24 |
| 4 | 227.04 | 66.72 | 0.41 |
| 8 | 329.09 | 49.10 | 0.77 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 15.22 | 1.89, 2.86, 3.81, 4.79 | 1.00 | True |
| 1 | 15.38 | 1.91, 2.89, 3.85, 4.83 | 1.00 | True |
| 2 | 15.25 | 1.90, 2.85, 3.79, 4.77 | 1.00 | True |
| 3 | 14.94 | 1.88, 2.82, 3.78, 4.75 | 0.99 | True |

Median measured wall time **15.25 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.97 | 8,413.35 | 0.05 | 152,264.83 | zero cached tokens reported |
| 32768 | 3.74 | 8,762.95 | 0.07 | 498,987.35 | zero cached tokens reported |
| 65536 | 7.51 | 8,729.02 | 0.07 | 874,128.02 | zero cached tokens reported |
| 131072 | 15.47 | 8,471.47 | 0.09 | 1,393,626.86 | zero cached tokens reported |
| 262144 | 32.92 | 7,962.62 | 0.12 | 2,092,297.87 | zero cached tokens reported |
