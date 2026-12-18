# nemochonk-nano · SparkModelBench

1× NVIDIA DGX Spark, GB10 (SM121), 128 GB unified memory, Ubuntu 24.04, driver 580.173.02, house protocol with a 2,200 MHz GPU ceiling (300 to 2200 MHz) · tonyd2wild E32 340d87d68cd44bc9f7c4ee44d89de993028b1b9a, Mistral vLLM 16916ca8

Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. [RigMark](https://github.com/alexellis/rigmark) · [RigMark Quality](https://github.com/alexellis/rigmark-quality). Enntity adds staggered C4, prompt NLL, and 2-hop long-context needles.

Comparison `nano-house-2200-c4-supplement` · suite `a569d6d688ce`

## SparkGLM · staggered C4

| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |
|---|---:|---|---:|---|
| warmup | 32.43 | —, —, —, — | — | False |
| 1 | 31.69 | —, —, —, — | — | False |
| 2 | 32.00 | —, —, —, — | — | False |
| 3 | 32.52 | —, —, —, — | — | False |
