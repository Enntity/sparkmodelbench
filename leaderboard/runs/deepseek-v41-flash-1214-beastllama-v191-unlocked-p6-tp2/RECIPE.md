# BeastLlama 1214 v1.9.1 Unlocked (`v15_ub06`) on two DGX Sparks

We ran the **Unlocked (`v15_ub06`)** profile with read-only paired `TFDSRK01` rank overlays over the unchanged SuperV2 StageB v1.0 base cache on the public **[BeastLlama v1.9.1](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/releases/tag/v1.9.1)** pure-exact release (`2936122d3cb3e036a0312243eca5fc4820ce072a`). The paired overlays are distributed in the [v1.5 release](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/releases/tag/v1.5) and mirrored on [Hugging Face](https://huggingface.co/randomllama/DeepSeek-V4.1-Flash-1214-BeastLlama/tree/main/unlocked/v15_ub06). Use `--unlocked` in the [two-Spark quick start](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/v1.9.1/README.md).

## What changed over v1.5

- **Split-tier direct NVMe prompt cache (`v1.6`/`v1.7`/`v1.7.1`):** `256 MiB` RAM tier + `64 GiB` direct NVMe eviction spill (`--prompt-cache-gib 0.25 --learn --learn-gib 64`, `TF_DS_NVME_SPILL=1`, `TF_DS_NVME_SPILL_MIN_TOKENS=65536`, `TF_DS_V17_NVME_DIRECT=1`) with shorter-snapshot disk recall fallback.
- **Engram scratch alias (`v1.7.1`):** `TF_DS_V17_ENGRAM_ALIAS=1` frees `746,586,112` bytes (~712 MiB) per Spark of arena memory.
- **L2 prefetch, bus pacing, CPU pinning & graph cap (`v1.8` + `v1.9` K0 fix):** `TF_DS_GRAPH_CAP=128`, `TF_DS_L2PF_{O,F,X}_MB=6/10.75/9`, `TF_DS_L2PF_PACE_GBPS=200`, `TF_DS_V17_L2PF_O_LATE=1`, `TF_DS_V17_BUS_PIECES=4`, `TF_DS_V17_BUS_LEAD_US=18`, `TF_DS_V18_ENGINE_CPU=19`.
- **Pure-exact defaults:** `TF_DS_V19_ATTN_CUDA=0` (exact Triton decode attention), `TF_DS_V19_IDLE_BUNDLE=0`, `TF_DS_V17_ADMIT_COALESCE_MS=0` (no cross-prompt global FP8 activation packing; `1.0000` batch parity), `TF_DS_V18_BLOCK_VERIFY=0`, `TF_DS_W3_LINEAR=0` (stock grouped EXL3 linear), `TF_DS_V17_RB_DECODE=0` (stock indexer).
- **Retained invariants:** 384/384 routed experts + 1 shared (zero runtime expert pruning), `TF_RDMA_F16=0`, native DSpark K4 strict target verification, 1,048,576-token context, native vision.

## Artifact SHA-256 Digests

| Artifact | SHA-256 |
| --- | --- |
| Release commit | `2936122d3cb3e036a0312243eca5fc4820ce072a` |
| `beastllama-1214-linux-arm64-v1.9.1.tar.gz` | `aadbbe6301e27e58b115cd97aef1ca12d9c750e7fb86c9fd9b1a1ae79b870a86` |
| `tensorfold-native` (rank 0) | `b854150216813ded4e7bcb5afc2a70e4e2d1e721969d8093197348669450bf78` |
| `tf-dsv41-lanes` (rank 1) | `5d5138d6819d6a479baeb64e32a59b1c10d1505fc76f3509cbcf7dde4a07519f` |
| `engine/beastllama-v191.patch` | `32d4a8317f0d20adc9271046e46eecda313718c70d78e412d330ddb840b37082` |
| `serve/v15.env` | `c8e0a8e0b674e3c701a940daab2fc483265513f49874d24ec24e00a7f34a77e5` |
| `serve/rank.sh` | `0aeeaa1a9e19f02ed6879b4f4638daaeb1554b05b7a99db89d37e1c822b95992` |
| `rank0of2-v15_ub06.ovl` | `af18b969ff18e862bddebbfd440500456fd0f99cdf408b22825a2b67c62a0306` |
| `rank1of2-v15_ub06.ovl` | `b518d49db336b33f32d588eccbd22c3df453d7723ff5cd8947dbf69676d5b9ba` |

## Reproduce the run

```bash
git clone --branch v1.9.1 --depth 1 https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama.git
cd DeepSeek-V4.1-Flash-1214-BeastLlama
python3 quickstart.py user@WORKER_FABRIC_IPV4 --unlocked
```

Then run SparkModelBench Protocol 6 (`b6460788a488d6c240ac838696a7666836573309`) with `--protocol 6 --effort xhigh --capabilities DeepSeek-V4.1-Flash --build-revision 2936122d3cb3e036a0312243eca5fc4820ce072a --lanes quality fidelity c4 prefill needles decode concurrency`.

## Compute acknowledgment

Thank you to [RunPod](https://www.runpod.io) (`RunPod.io`) for the on-demand multi-GPU cloud compute behind our speculative drafter training, teacher capture, and EXL3 precision calibration and polishing (shared freely with the local AI community). All v1.9.1 builds and Protocol 6 measurements executed on two local NVIDIA DGX Sparks.
