# DeepSeek-V4.1-Flash-1214 · SparkModelBench

4x NVIDIA GB10 (128 GB unified LPDDR5X each, 512 GB total): 2x NVIDIA DGX Spark (FE) + 1x ASUS Ascent GX10 + 1x Acer Veriton GN100; 8 external cooling fans; Ubuntu signed R595 595.112.07, kernel 7.0.0-1025-nvidia, nohz_full=18,19, spark-clock-control v11.2 NVML dynamic thermal cap <=2520 MHz (underclocked vs 3003 MHz stock boost) · Cohorra/cohorra-ds41-fast v1.0.0 @ 209c75cb (MIT fork of knapcio/ds41-fast v0.18.0 + strictly lossless optimizations: DS41_A4_8K_OPT=1, DS41_PREFILL_CSA2_PRUNE=0, DS41_DSPARK_WAIT_L2PF=1, DS41_PREFILL_HYBRID_16K_MIN_M=7168, DS41_FORCE_PREFILL_FAST=31, DS41_AR_FENCE1=1, DS41_RING_RT_PRIO=10, DS41_YTREE_FORK_CONT=0, DS41_THINKING_RESERVE_TOKENS=4096 [min_max=8192, max_pct=25], CUDA 13.5.79, libcublasLt 13.11.0.59, TP=4 Switchless Ring)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `c8c6d8d79144`

Ranked Protocol 5 · varied decode · seed SHA-256 `eb0e1f13d4166889219bc4f48fb6006784bd245c6d9e089c6886469c759889f3`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 10.40 | 1273 |
| node-idempotency | True | True | 17.60 | 2474 |
| go-worker-pool | True | True | 76.60 | 6816 |
| go-transfer-ledger | True | True | 64.30 | 5569 |
| statement-redact | True | True | 239.80 | 37224 |
| stock-transfer | True | True | 3.20 | 386 |
| payment-recovery | True | True | 5.50 | 726 |
| ticket-routing | True | True | 2.20 | 199 |
| evidence-revisions | True | True | 2.00 | 258 |
| multilingual-evidence | True | True | 2.20 | 308 |
| long-context-retrieval | True | True | 1.80 | 98 |
| security-boundary | True | True | 6.20 | 631 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29618 | 3.66 | 0 | 14.62 |
| Long 32K doc | 31,430 | 0.55353 | 1.74 | 0 | 5.43 |
| Overall | 54,957 | 0.87145 | 2.39 | 0 | 20.04 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 44.75 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 6.52 |
| 32768 | 19,115 | 6/6 | 10.10 |
| 65536 | 38,155 | 6/6 | 12.29 |
| 131072 | 72,325 | 6/6 | 15.84 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 151.64 | 38.59 | 5875 | 5/5 |
| prose | 97.72 | 21.08 | 2396 | 5/5 |
| structured | 202.23 | 3.90 | 767 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 109.00 | 119.06 | 0.21 |
| 2 | 148.33 | 82.00 | 0.24 |
| 4 | 220.40 | 60.24 | 0.29 |
| 8 | 316.23 | 42.67 | 0.35 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 13.57 | 1.13, 1.24, 1.40, 1.58 | 0.42 | True |
| 1 | 13.01 | 1.04, 1.15, 1.30, 1.65 | 0.58 | True |
| 2 | 13.64 | 1.04, 1.16, 1.33, 1.53 | 0.60 | True |
| 3 | 13.15 | 1.05, 1.16, 1.34, 1.55 | 0.44 | True |

Median measured wall time **13.15 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.63 | 12,971.08 | 0.01 | 1,533,795.17 | zero cached tokens reported |
| 32768 | 1.93 | 17,000.27 | 0.01 | 5,212,853.96 | zero cached tokens reported |
| 65536 | 3.83 | 17,109.38 | 0.01 | 8,839,492.85 | zero cached tokens reported |
| 131072 | 7.58 | 17,292.39 | 0.01 | 12,747,714.45 | zero cached tokens reported |
| 262144 | 15.36 | 17,061.78 | 0.02 | 15,928,059.30 | zero cached tokens reported |
