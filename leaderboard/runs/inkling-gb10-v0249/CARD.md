# Inkling-2-Mini · SparkModelBench

NVIDIA DGX Spark (GB10, 128 GB unified) · inkling-gb10 v0.249 (a3d134ef02e3c0301034feb81159cdd8b2a877bc; sm_121a, native BF16 vision, 1M KV12S, FAR2+PINGPONG, SWA_INT, CTRL_WINDOW=192, DFlash2 v6 m16n8k16 TC batch + recent-256 + auto-DDTree n=8)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `845690e9851f`

Ranked Protocol 6 · varied decode · seed SHA-256 `ca1e9713345568a330d43736fbb1615d9266c475cd01b1cd2eccd90eb54fa7c0`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 15.20 | 1047 |
| node-idempotency | True | True | 24.60 | 2146 |
| go-worker-pool | True | True | 101.00 | 4647 |
| go-transfer-ledger | True | True | 71.80 | 3849 |
| statement-redact | True | True | 36.90 | 2376 |
| stock-transfer | True | True | 4.00 | 241 |
| payment-recovery | True | True | 5.90 | 412 |
| ticket-routing | True | True | 3.10 | 162 |
| evidence-revisions | True | True | 5.90 | 419 |
| multilingual-evidence | True | True | 5.60 | 409 |
| long-context-retrieval | True | True | 6.80 | 271 |
| security-boundary | True | True | 5.40 | 382 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 29,490 | 1.09307 | 2.98 | 0 | 15.59 |
| Long 32K doc | 42,107 | 0.44272 | 1.56 | 0 | 11.06 |
| Overall | 71,597 | 0.71059 | 2.04 | 0 | 26.65 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 146.31 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,584 | 6/6 | 16.00 |
| 32768 | 19,104 | 6/6 | 23.20 |
| 65536 | 38,144 | 6/6 | 37.44 |
| 131072 | 72,314 | 6/6 | 69.67 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 91.05 | 37.13 | 3273 | 5/5 |
| prose | 60.21 | 23.96 | 1396 | 5/5 |
| structured | 310.63 | 4.02 | 1159 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 67.07 | 72.50 | 0.30 |
| 2 | 102.32 | 55.18 | 0.35 |
| 4 | 142.03 | 38.48 | 0.43 |
| 8 | 163.95 | 21.12 | 0.41 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 31.23 | 3.56, 6.15, 8.75, 11.40 | 1.26 | True |
| 1 | 30.76 | 3.57, 6.14, 8.72, 11.35 | 1.24 | True |
| 2 | 30.59 | 3.55, 6.11, 8.70, 11.33 | 1.24 | True |
| 3 | 30.42 | 3.56, 6.13, 8.71, 11.34 | 1.24 | True |

Median measured wall time **30.59 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.89 | 4,332.84 | 0.03 | 301,398.09 | zero cached tokens reported |
| 32768 | 7.48 | 4,381.97 | 0.03 | 1,033,788.69 | zero cached tokens reported |
| 65536 | 16.05 | 4,082.36 | 0.04 | 1,720,375.91 | zero cached tokens reported |
| 131072 | 37.29 | 3,514.92 | 0.05 | 2,539,908.92 | zero cached tokens reported |
| 262144 | 95.81 | 2,736.12 | 0.08 | 3,417,382.58 | zero cached tokens reported |
