# Inkling-2-Mini · SparkModelBench

NVIDIA DGX Spark (GB10, 128 GB unified) · inkling-gb10 v0.259.2 (b972688b0524; sm_121a, native BF16 vision, 1M KV12S, WGEMM_W13 + 0-ULP fused NVFP4 quant & discard.L2, PF_CTRL_WINDOW=256/MLP=256, SINGLE_PASS_8K w/ inline ckpt guard, ACTIVE_CHUNK=7808 balanced, WIDE_STRUCT_V2, D5_BATCH_WINDOW=512, C4/SWA_SPLITS=6/3, BATCH_SAM, HOT_RECENT, SOLO_KV_REUSE, DEC_BANK_ALIAS, KVW_CACHE, FUSE_127, custom-dflash2-v8-w4a4 + hot_r4_49k, OpenAI + Anthropic API, numeric/preset reasoning_effort)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `845690e9851f`

Ranked Protocol 6 · varied decode · seed SHA-256 `7443bc004027159737aded0a3a53706794a7cf7ae6e00ee71b6221521ccad222`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 11.90 | 1029 |
| node-idempotency | True | True | 23.80 | 2186 |
| go-worker-pool | True | True | 77.30 | 4280 |
| go-transfer-ledger | True | True | 68.40 | 4033 |
| statement-redact | True | True | 32.50 | 2090 |
| stock-transfer | True | True | 3.80 | 243 |
| payment-recovery | True | True | 4.30 | 372 |
| ticket-routing | True | True | 2.30 | 163 |
| evidence-revisions | True | True | 4.70 | 395 |
| multilingual-evidence | True | True | 4.90 | 428 |
| long-context-retrieval | True | True | 5.20 | 217 |
| security-boundary | True | True | 5.40 | 374 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 29,490 | 1.09480 | 2.99 | 0 | 15.08 |
| Long 32K doc | 42,107 | 0.44281 | 1.56 | 0 | 9.81 |
| Overall | 71,597 | 0.71136 | 2.04 | 0 | 24.89 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 132.59 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 14.83 |
| 32768 | 19,104 | 6/6 | 21.80 |
| 65536 | 38,144 | 6/6 | 34.13 |
| 131072 | 72,314 | 6/6 | 61.83 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 92.36 | 32.95 | 2965 | 5/5 |
| prose | 60.28 | 24.11 | 1438 | 5/5 |
| structured | 296.52 | 3.94 | 1084 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 66.81 | 71.96 | 0.28 |
| 2 | 104.84 | 55.97 | 0.32 |
| 4 | 158.50 | 43.82 | 0.37 |
| 8 | 217.60 | 29.39 | 0.41 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 28.60 | 2.95, 4.99, 7.06, 9.14 | 1.59 | True |
| 1 | 28.53 | 2.94, 4.98, 7.02, 9.09 | 1.58 | True |
| 2 | 28.92 | 2.94, 4.98, 7.02, 9.09 | 1.58 | True |
| 3 | 28.59 | 2.93, 4.98, 7.01, 9.08 | 1.58 | True |

Median measured wall time **28.59 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.51 | 5,429.92 | 0.03 | 283,058.64 | zero cached tokens reported |
| 32768 | 6.33 | 5,176.19 | 0.03 | 979,494.23 | zero cached tokens reported |
| 65536 | 13.91 | 4,711.52 | 0.04 | 1,692,343.45 | zero cached tokens reported |
| 131072 | 32.82 | 3,993.90 | 0.05 | 2,496,371.77 | zero cached tokens reported |
| 262144 | 86.05 | 3,046.35 | 0.08 | 3,370,239.90 | zero cached tokens reported |
