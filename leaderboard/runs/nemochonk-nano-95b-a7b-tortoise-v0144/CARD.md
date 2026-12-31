# nemochonk-nano-95b-a7b-preview · SparkModelBench

1x NVIDIA DGX Spark (GB10, sm_121, 128 GB unified LPDDR5X) · Tortoise v0.1.44 (ef626768, native Rust + CUDA 13.0 sm_121, public release aarch64 binary sha256:491c3207915a7efe8784a5b6f0389d782db77da7d2838343037765b9895e254f)

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `70892f440610`

Ranked Protocol 6 · varied decode · seed SHA-256 `b9c608eee9a5b4f6cd7527cdbfdcb06b2daccb3fb5ae9f25dbe081c8bc977873`

## RigMark Quality · task completion

| Task | Checks passed | Finished | Seconds | Output tokens |
|---|---|---|---:|---:|
| python-expiry | True | True | 12.40 | 1196 |
| node-idempotency | True | True | 19.00 | 2007 |
| go-worker-pool | True | True | 144.70 | 11443 |
| go-transfer-ledger | True | True | 108.20 | 9325 |
| statement-redact | True | True | 93.70 | 9893 |
| stock-transfer | True | True | 1.90 | 164 |
| payment-recovery | True | True | 6.00 | 568 |
| ticket-routing | True | True | 1.60 | 117 |
| evidence-revisions | True | True | 2.10 | 193 |
| multilingual-evidence | True | True | 2.30 | 201 |
| long-context-retrieval | True | True | 2.90 | 88 |
| security-boundary | True | True | 5.80 | 555 |

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |
|---|---:|---:|---:|---:|---:|
| Short mix | 22,711 | 1.45457 | 4.28 | 0 | 19.46 |
| Long 32K doc | 29,673 | 0.65692 | 1.93 | 0 | 11.59 |
| Overall | 52,384 | 1.00274 | 2.73 | 0 | 31.04 |

## Enntity · long-context 2-hop needles

Overall: **24/24** (100.00%) in 141.52 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 9,580 | 6/6 | 11.06 |
| 32768 | 19,100 | 6/6 | 20.05 |
| 65536 | 38,140 | 6/6 | 38.17 |
| 131072 | 72,310 | 6/6 | 72.24 |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 114.45 | 40.89 | 4775 | 4/5 |
| prose | 96.67 | 18.15 | 1683 | 5/5 |
| structured | 149.02 | 6.89 | 1002 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 89.64 | 95.28 | 0.17 |
| 2 | 142.17 | 78.39 | 0.20 |
| 4 | 210.25 | 57.44 | 0.46 |
| 8 | 278.92 | 38.87 | 0.55 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 18.94 | 2.45, 4.02, 6.88, 7.55 | 1.26 | True |
| 1 | 18.56 | 2.25, 3.81, 6.68, 7.25 | 1.27 | True |
| 2 | 18.81 | 2.26, 3.83, 6.83, 7.54 | 1.35 | True |
| 3 | 18.28 | 2.26, 3.81, 6.67, 7.05 | 1.29 | True |

Median measured wall time **18.56 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.21 | 6,798.15 | 0.00 | 4,558,708.96 | zero cached tokens reported |
| 32768 | 4.84 | 6,770.50 | 0.00 | 9,950,804.74 | zero cached tokens reported |
| 65536 | 10.12 | 6,472.91 | 0.01 | 12,309,541.70 | zero cached tokens reported |
| 131072 | 21.92 | 5,980.59 | 0.01 | 15,212,627.67 | zero cached tokens reported |
| 262144 | 50.38 | 5,203.34 | 0.02 | 15,929,027.16 | zero cached tokens reported |
