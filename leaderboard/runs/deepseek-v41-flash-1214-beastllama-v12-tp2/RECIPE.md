# BeastLlama 1214 v1.2 (r0e1) on two DGX Sparks

**Public release:** [random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama `v1.2`](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/releases/tag/v1.2) (`d626848d64956c68a17a4b4a962015bcf06bf22f`).

**12/12 RigMark Quality work checks passed; 11/12 conversations finished.** Total Quality wall time dropped to **747.5 s** (vs 795.0 s on `v1.0` `c66a`). `statement-redact` timed out at 304.4 s including grading while passing its public check and both hidden checks. The [original scorecard](CARD.md) lists every task.

All 15 decode completion gates and all 24 two-hop needles passed (**103.14 s**, vs 117.77 s on `v1.0`). Across three staggered C4 rounds (all 12 streams delivering 400 tokens with zero reported cached prompt tokens), median wall time was **31.98 s** (vs 33.93 s on `v1.0`), worst first token was **14.99 s** (vs 17.04 s), and longest visible pause was **300.05 ms** (vs 485.17 ms; warmup 321.66 ms). Cold prefill averaged **5,129.0 tok/s** across 8K-262K (`8K 4,282.6`, `32K 5,441.2`, `64K 5,367.2`, `131K 5,395.9`, `262K 5,158.0` / `50.822 s`).

## Configuration

- **Hardware:** 2x NVIDIA DGX Spark (GB10, 128 GB unified LPDDR5x each), TP=2, dual-rail ConnectX-7 RoCE v2, stock GPU clocks. Client ran on rank 0 loopback with SparkDash monitoring active and no competing inference traffic.
- **Weights:** [DeepSeek-V4.1-Flash-1214](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/tree/8108c1f477ea07125394e8be834696f6f9b13cfe) quantized to [BeastLlama SuperV2 StageB EXL3](https://huggingface.co/randomllama/DeepSeek-V4.1-Flash-1214-BeastLlama) (2.95694 bits per routed expert weight including scales; all 384 routed experts retained, 6 routed + shared; zero pruning).
- **Serving binaries:** Rebuilt directly from the public `v1.2` patch over TensorFold `fbbc97132cd004237d9887b8d3185896efaedc5c`.
- **v1.2 prefill & reliability improvements (all verified bit-exact / parity-clean):**
  - W1 one-pass expert-split MoE (`PANEL_ROWS=16384`) and 2-pass FP8 `BM=128` gate/up (`TF_DS_X3GM_GU128_2P=1`).
  - `R32_DENSE=1` (`BM=128`) + 4-slice batched `wo_a` (`TF_DS_R32_WOA_G4=1`), `TF_R32_CUT=1`, `TF_DS_V12_SHARD_QKV=1`, `TF_DS_V12_ASYNC_X_JOIN=1`.
  - Full-layer Engram NVMe prefetch (`TF_DS_V12_ENGRAM_PREFETCH_FULL=1`), BF16 Engram exchange, owned-row cold Engram, early member-0 gather fence.
  - Triton attention retained (`TF_R32_ATTN=0`, `TF_R32_ATTN_QREG=0`) and NVF4 off (`TF_DS_X3GM_NVF4=0`) for full tool safety and 32K NLL parity (`0.558402`).
- **Context & scheduling:** 1,048,576 context ceiling, vision enabled, 8 concurrent slots, 1,050,624 shared KV positions, 768 MiB prefix cache (`--prompt-cache-gib 0.75`), 2,048-row prefill members (up to 8 grouped), FP8 window KV + packed 4-bit compressed rows with scales, native DSpark K4 with strict target verification, widened numeric suffix proposals (cap 23), adaptive primary draft floor (`TF_DS_V11_ADAPTIVE_DRAFT=1`).
- **Full serving flags:** published at [`serve/v12.env`](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/d626848d64956c68a17a4b4a962015bcf06bf22f/serve/v12.env).
- **Suite details:** `sparkmodelbench` suite `736e3fdae0b8de5df6711d2b8671ba4764c2ff4f`, RigMark `946394fa53db83a6865f6e3ae56594e1c299fb2a`, RigMark Quality `818ce2781b8e2dd060f77154655abf9dcea4441f`. Six-lane trial `0373ef0ab840a68c549e34eb` merged with the matching concurrency sweep (`7919fe462ca6afb2fc2ded05`) on the exact same live binaries without restart. Effort `xhigh` where supported; requested temperature zero honored. Dedicated kernel timing and parity probes were off.

## Checksums

| Artifact | SHA-256 |
|---|---|
| Release commit | `d626848d64956c68a17a4b4a962015bcf06bf22f` |
| `beastllama-1214-linux-arm64-v1.2.tar.gz` | `7aff08f9d4f6455d51cab6b33b2d3c2649f062d5084bdbe303d585cf55ea580f` |
| `tensorfold-native` (head) | `dc77c7ba12416fd55699dc2fa59c5a4ece99c06109931ad78969437d30f57199` |
| `tf-dsv41-lanes` (worker) | `460c218fdb169cfc170c11869599ce04dcd7912ccda20f2e449560f0cbd1fac0` |
| `beastllama-v12.patch` | `0aa2dbf6050cc5f2aff1ce33548949d05f1617f2adffe662b1aa20c5387e300c` |
| Serving image | `sha256:3ae523b253bef75fb3dc292ff36cfffe369912424e77c731f7dff4bf313d74eb` |
| [result.json](result.json) | `b7fc8405ed56374c9e2334b41bb95c715f8169f35786a681d585cd8d39e4240c` |
| [concurrency.json](concurrency.json) | `ba35a4c78ae1345d4426a49975d18902bec8b8cb694321af3cf7acd971ed98cc` |
| [CARD.md](CARD.md) | `d9710701c670c21b1131cc07278e275dae9663dff0162252235caf19e203ca6d` |
| [CARD.smb_out.md](CARD.smb_out.md) | `068037fd8201cd21028dbe5e74990744483edb4970dd9414e099bcaeb5f2bb9a` |

## Credits

Thank you to DeepSeek, Jay Leaton and the [TensorFold contributors](https://github.com/ashhart/TensorFold) (Apache-2.0), and turboderp for [ExLlamaV3](https://github.com/turboderp-org/exllamav3) (MIT). Alex Ellis and OpenFaaS Ltd created RigMark and RigMark Quality (MIT). Enntity maintains SparkModelBench (AGPL-3.0-only).

Thank you to [RunPod](https://www.runpod.io) (`RunPod.io`) for providing the on-demand multi-GPU cloud compute behind our speculative drafter training, teacher capture, and EXL3 calibration/polishing breakthroughs shared freely with the local AI community. This benchmark ran entirely on our two local DGX Sparks.
