# DeepSeek-V4.1-Flash-1214-DERISKED-FP8-Pico · SparkModelBench

4x NVIDIA DGX Spark (GB10, 512 GiB UMA, GPU capped at 2200 MHz, CPU capped at 1800 MHz) · artik777/DeepSeek-V4.1-Flash-1214-4x-DGX-Spark v1.0.0 (083215f4fc862b3e8a467eabd38003b208002436, exp-rd-mega38 + dsfront-1214-w39)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `ced1dfe93974`

Ranked Protocol 5 · varied decode · seed SHA-256 `8307d9b4f89bb3e9ec85d87624a90ad406a81bde6c2491b158985b9ec7a37a9a`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 7.60 | 970 |
| node-idempotency | True | True | 17.40 | 2445 |
| go-worker-pool | True | True | 66.00 | 3011 |
| go-transfer-ledger | True | True | 74.50 | 4416 |
| statement-redact | False | False | 135.50 | 19096 |
| stock-transfer | True | True | 3.00 | 364 |
| payment-recovery | True | True | 7.20 | 869 |
| ticket-routing | True | True | 1.70 | 207 |
| evidence-revisions | True | True | 2.00 | 258 |
| multilingual-evidence | True | True | 2.20 | 308 |
| long-context-retrieval | True | True | 0.60 | 97 |
| security-boundary | True | True | 4.30 | 529 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 23,527 | 1.29122 | 3.64 | 0 | 14.54 |
| Long 32K doc | 31,430 | 0.56150 | 1.75 | 0 | 5.11 |
| Overall | 54,957 | 0.87389 | 2.40 | 0 | 19.65 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 18.01 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,595 | 6/6 | 3.23 |
| 32768 | 19,115 | 6/6 | 3.93 |
| 65536 | 38,155 | 6/6 | 5.42 |
| 131072 | 72,325 | 6/6 | 5.43 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 163.05 | 32.70 | 5397 | 5/5 |
| prose | 124.12 | 14.46 | 1771 | 5/5 |
| structured | 266.48 | 2.99 | 758 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 137.92 | 138.84 | 0.01 |
| 2 | 171.82 | 89.01 | 0.02 |
| 4 | 245.58 | 64.18 | 0.03 |
| 8 | 318.52 | 41.16 | 0.07 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 9.27 | 0.81, 0.85, 0.86, 0.86 | 0.83 | True |
| 1 | 9.39 | 0.81, 0.84, 0.86, 0.86 | 0.84 | True |
| 2 | 9.43 | 0.81, 0.85, 0.87, 0.88 | 0.86 | True |
| 3 | 9.31 | 0.81, 0.87, 0.86, 0.86 | 0.86 | True |

Median measured wall time **9.39 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 0.45 | 18,362.77 | 0.01 | 897,458.37 | zero cached tokens reported |
| 32768 | 1.48 | 22,130.63 | 0.01 | 3,491,901.11 | zero cached tokens reported |
| 65536 | 2.90 | 22,629.45 | 0.01 | 5,470,907.42 | zero cached tokens reported |
| 131072 | 5.75 | 22,802.58 | 0.02 | 7,508,277.48 | zero cached tokens reported |
| 262144 | 11.69 | 22,421.66 | 0.02 | 12,188,209.04 | zero cached tokens reported |
