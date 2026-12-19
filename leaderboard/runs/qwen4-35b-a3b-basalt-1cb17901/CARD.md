# Qwen4-35B-A3B · SparkModelBench

1x NVIDIA RTX Spark N1X (GB10 SoC, sm_121), 128 GB unified LPDDR5x · Basalt 1CB17901 (20261215-c4c6: C4-D + C6 on 2256142468 + #2331 + #2323), Windows 11 ARM64, CUDA 13.5.37

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `sparkmodelbench-v1` · suite `88d3fe5f7562`

## Enntity · prompt NLL

Compare matching buckets and tokenizers. Lower NLL means higher geometric mean probability on these tokens. Prompt logprobs cannot establish decode parity.

Unsupported: echo: server response omitted echo prompt logprobs; prompt_logprobs: server response omitted prompt_logprobs prompt logprobs; sglang_generate: HTTP 404: {"error": {"message": "not found"}}.

## Enntity · long-context 2-hop needles

Overall: **18/18** (100.00%) in 127.77 s.

| Target depth | Median prompt tokens | Passed | Seconds |
|---:|---:|---:|---:|
| 16384 | 19,113 | 6/6 | 19.41 |
| 32768 | 38,153 | 6/6 | 36.62 |
| 65536 | 76,233 | 6/6 | 71.74 |
| 131072 | — | skipped (context limit (131072) including output reserve) | — |

## RigMark · generation, median

| Workload | Tok/s | Last output (s) | Output tokens | Gates |
|---|---:|---:|---:|---:|
| code | 200.58 | 19.70 | 4015 | 5/5 |
| prose | 106.26 | 13.33 | 1386 | 5/5 |
| structured | 303.05 | 3.09 | 798 | 5/5 |

## RigMark · concurrency

Code prompts started together, 256 output tokens each, median of 3 rounds. Aggregate throughput includes prefill and scheduling.

| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |
|---:|---:|---:|---:|
| 1 | 112.43 | 145.76 | 0.53 |
| 2 | 165.07 | 112.91 | 0.77 |
| 4 | 219.69 | 82.34 | 1.37 |
| 8 | 319.36 | 60.59 | 1.67 |

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 17.80 | 2.90, 7.32, 3.60, 8.10 | 1.20 | True |
| 1 | 17.80 | 2.95, 10.10, 3.69, 5.39 | 1.17 | True |
| 2 | 17.92 | 2.89, 10.20, 3.64, 5.38 | 1.20 | True |
| 3 | 18.31 | 3.00, 10.79, 4.05, 5.99 | 1.36 | True |

Median measured wall time **17.92 s**.

## RigMark · prefill

| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |
|---:|---:|---:|---:|---:|---|
| 8192 | 1.26 | 6,493.88 | 0.22 | 36,779.13 | zero cached tokens reported |
| 32768 | 4.77 | 6,863.95 | 0.38 | 86,068.05 | zero cached tokens reported |
| 65536 | 9.63 | 6,806.22 | 0.44 | 150,249.55 | zero cached tokens reported |

Outside the declared context limit including output reserve: 131072, 262144.

## Windows run notes

RTX Spark N1X on Windows 11 ARM64. This is a community run on a local Basalt build. It does not establish DGX Spark Linux performance. The runner used Python to launch the pinned RigMark bench script and forward slashes for Git tree lookups on Windows. The quality lane was not requested. The context limit leaves no output reserve at 131072.

The HTTP endpoint did not expose prompt logprobs. The unedited suite receipt records unsupported fidelity. The separate basalt-solo-nll.json is a supplementary teacher-forced Basalt solo score on the same corpus and binary, not the serving path or an official HTTP score. It is not included in the benchmark score.
