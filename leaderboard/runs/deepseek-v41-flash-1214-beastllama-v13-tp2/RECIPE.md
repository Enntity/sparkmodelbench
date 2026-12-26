# BeastLlama 1214 v1.3 on two DGX Sparks

**Public release:** [random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama `v1.3`](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/releases/tag/v1.3) (commit `99304495ecc30a6fe4981de27b2100cf8d24999f`).

- **Hardware:** 2x NVIDIA DGX Spark GB10 (128 GB unified LPDDR5x each), stock GPU clocks (clock cap reset on both), dual-rail ConnectX-7 RoCE v2 RDMA (2 active 200 Gb/s ports), TP=2. Benchmark ran on rank 0 loopback with SparkDash monitoring active and no competing inference traffic.
- **Weights:** [DeepSeek-V4.1-Flash-1214](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/tree/8108c1f477ea07125394e8be834696f6f9b13cfe) quantized to [BeastLlama SuperV2 StageB EXL3](https://huggingface.co/randomllama/DeepSeek-V4.1-Flash-1214-BeastLlama) (2.95694 bits per routed expert weight including scales; all 384 routed experts retained, 6 routed + shared; zero pruning).
- **Serving binaries:** Exact published `v1.3` ARM64 rebuild over pinned TensorFold `fbbc97132cd004237d9887b8d3185896efaedc5c` (`beastllama-v13.patch`).
- **v1.3 delta over v1.2.1:** Exact 1-file code change in `zig/src/families/dsv41/r32_attn.zig` adding `TF_R32_ATTN_MIN_ROWS=2048` (floor `129`). Short tool turns (`< 2,048` rows) remain 100% on Triton for tool safety while long prefill chunks (`>= 2,048` rows) use R32 compressed attention (`TF_R32_ATTN=1`, `TF_R32_ATTN_MODE=comp`, `TF_R32_ATTN_QREG=0`). Keeps v1.2.1's restored CUDA 13.3.73 `dsv41_ops.fatbin` (`542a7b971349...`), standalone `engram_bf16.cubin` (`803a182c...`), and dead NVF4 removal (`TF_DS_X3GM_NVF4=0`).
- **Retained v1.2/v1.1 stack:** W1 one-pass expert-split MoE (`PANEL_ROWS=16384`), 2-pass FP8 `BM=128` gate/up (`TF_DS_X3GM_GU128_2P=1`), `R32_DENSE=1` (`BM=128`) + 4-slice batched `wo_a` (`TF_DS_R32_WOA_G4=1`), `TF_R32_CUT=1`, `TF_DS_V12_SHARD_QKV=1`, `TF_DS_V12_ASYNC_X_JOIN=1`, full-layer Engram NVMe prefetch (`TF_DS_V12_ENGRAM_PREFETCH_FULL=1`), BF16 Engram exchange, owned-row cold Engram, early member-0 gather fence, and `TF_RDMA_F16=0`.
- **Context & scheduling:** 1,048,576 context ceiling, vision enabled, 8 concurrent slots, 1,050,624 shared KV positions, 768 MiB prefix cache (`--prompt-cache-gib 0.75`), 2,048-row prefill members (up to 8 grouped), FP8 window KV + packed 4-bit compressed rows with scales, native DSpark K4 with strict target verification, widened numeric suffix proposals (cap 23), adaptive primary draft floor (`TF_DS_V11_ADAPTIVE_DRAFT=1`).
- **Full serving flags:** published at [`serve/v13.env`](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/99304495ecc30a6fe4981de27b2100cf8d24999f/serve/v13.env).
- **Suite details:** `sparkmodelbench` suite `354160e5683e963b9803ab30959783c06121c75d`, RigMark `946394fa53db83a6865f6e3ae56594e1c299fb2a`, RigMark Quality `818ce2781b8e2dd060f77154655abf9dcea4441f`. Six-lane trial (`cb362d0c2c1b3d4c8ecb135b`) merged with the matching concurrency sweep (`d4c07e95b7c5fb758118d910`) on the exact same live binaries without restart. Effort `xhigh` where supported; requested temperature zero honored. Dedicated kernel timing and parity probes were off.

## Checksums

| Artifact | SHA-256 |
|---|---|
| Release commit | `99304495ecc30a6fe4981de27b2100cf8d24999f` |
| `beastllama-1214-linux-arm64-v1.3.tar.gz` | `ea34fcaf423c7b9a526b2eeaf2d7d0b02dc957b6b043a47d466cd284e1aaa92c` |
| `tensorfold-native` (head) | `d34fe1152110977688d2791b7d6c4cc61b8eecbaab1a4d83e237ec17baab80a0` |
| `tf-dsv41-lanes` (worker) | `adcf6fb627ff3796d3171ed48b551f473496f7e2b47e38e5d31ceb7dd0a4c908` |
| `beastllama-v13.patch` | `7e83b9697511f832f0b1ffc65c3e104ccea464248625d72510dce5629c62df1c` |
| Serving image | `sha256:3ae523b253bef75fb3dc292ff36cfffe369912424e77c731f7dff4bf313d74eb` |
| [result.json](result.json) | `46fa411fc7acbca0739d654e2830d90884cf29cfa806f7f98f612e4def1adbdd` |
| [result.smb_out.json](result.smb_out.json) | `f648b21a9f89a2d7a047bb88b854dd86816c7309f4d7638d3caff6fa8d333462` |
| [concurrency.json](concurrency.json) | `b0186e834b54e08c78d9d26ebe374543f7e9528310f08251cbe9c8e6900c6195` |
| [CARD.md](CARD.md) | `d68af37a8946a4e2ca3af9ff66039c66788338465bd5e33a8275c9d7dfa46705` |
| [CARD.smb_out.md](CARD.smb_out.md) | `dee54aff47748ad1fb3e310ee3674cfd44057e2546d7d1fa1c2732d04fb3ad55` |

## Credits

Thank you to DeepSeek, Jay Leaton and the [TensorFold contributors](https://github.com/ashhart/TensorFold) (Apache-2.0), and turboderp for [ExLlamaV3](https://github.com/turboderp-org/exllamav3) (MIT). Alex Ellis and OpenFaaS Ltd created RigMark and RigMark Quality (MIT). Enntity maintains SparkModelBench (AGPL-3.0-only).

Thank you to [RunPod](https://www.runpod.io) (`RunPod.io`) for providing the on-demand multi-GPU cloud compute behind our speculative drafter training, teacher capture, and EXL3 calibration/polishing work shared freely with the local AI community. This benchmark ran entirely on our two local DGX Sparks.
