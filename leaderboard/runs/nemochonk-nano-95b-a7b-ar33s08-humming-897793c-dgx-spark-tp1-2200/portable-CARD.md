# NemoChonk-Nano-95B-A7B-Preview · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.173.02, house protocol with a 2,200 MHz GPU ceiling (300 to 2200 MHz) · ar33s08 897793c295fd5be342b2960bc0a77b60dd293632 Humming, Mistral vLLM 16916ca8 + PR 7

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-house-2200-c4-supplement` · suite `a569d6d688ce`

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 33.76 | —, —, —, — | — | False |
| 1 | 33.38 | —, —, —, — | — | False |
| 2 | 33.84 | —, —, —, — | — | False |
| 3 | 33.62 | —, —, —, — | — | False |
