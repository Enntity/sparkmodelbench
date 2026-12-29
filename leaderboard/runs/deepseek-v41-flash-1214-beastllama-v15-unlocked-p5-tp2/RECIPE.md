# BeastLlama 1214 v1.5 Unlocked (`v15_ub06`) on two DGX Sparks

We ran the **Unlocked (`v15_ub06`)** profile with read-only paired `TFDSRK01` rank overlays over the unchanged SuperV2 StageB v1.0 base cache. The [v1.5 release](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/releases/tag/v1.5) distributes the [measured code](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/tree/f6156326c5d62a14c4a0064dfd126b5d7bbfb3bb), ARM64 binaries, and both overlays (also mirrored on [Hugging Face](https://huggingface.co/randomllama/DeepSeek-V4.1-Flash-1214-BeastLlama/tree/main/unlocked/v15_ub06)). Use `--unlocked` in the [two-Spark quick start](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/v1.5/README.md).

## What changed over v1.4

Same v1.5 engine as Standard (1 file added, 8 files modified in [beastllama-v15.patch](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/f6156326c5d62a14c4a0064dfd126b5d7bbfb3bb/engine/beastllama-v15.patch): compact live decode tiles `R<=64`, `sm_121a` MXFP8 unit-scale MMA, graph priming with `TF_DS_GRAPH_CAP=64`, sampled prefix cache `top_k <= 64`, Wave 2c single idle warm cut-in + cooldown), plus the paired **`v15_ub06`** read-only overlays (`258` entries and `1,226,139,648` payload bytes per rank, targeting attention `wq_b`/`wo_b` across layers `15..39` alongside retained base edits).

## Reproduce the appliance

- Two NVIDIA DGX Sparks (GB10, 128 GB unified memory each), TP2 over dual 200 Gb/s ConnectX-7 RoCE v2 rails, stock clocks, `vm.compaction_proactiveness=0`, `vm.swappiness=1`, `vm.vfs_cache_pressure=200`. Loopback API on Spark 1 with no competing inference traffic.
- [Original 1214 model](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/tree/8108c1f477ea07125394e8be834696f6f9b13cfe), [StageB EXL3 checkpoint and K4 heads](https://huggingface.co/randomllama/DeepSeek-V4.1-Flash-1214-BeastLlama/tree/f98897839edc2dd2d2319576a88d3424bc6638d0), native Engram shards 47 and 48, [v1.0 runtime kit](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/releases/tag/v1.0), and [serve/rank.sh](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/f6156326c5d62a14c4a0064dfd126b5d7bbfb3bb/serve/rank.sh) + [serve/v15.env](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/f6156326c5d62a14c4a0064dfd126b5d7bbfb3bb/serve/v15.env) + [runtime/unlocked.json](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/f6156326c5d62a14c4a0064dfd126b5d7bbfb3bb/runtime/unlocked.json).
- All 384 routed experts retained (6 active + shared), zero pruning, BF16 Engram exchange, FP8 window KV + packed 4-bit compressed rows, R32 compressed attention >=2,048 rows, native DSpark K4 strict verification, 8 streams, 1,050,624 shared KV positions, 768 MiB prompt cache per rank.

## Build and overlay identity

| Component | SHA-256 |
| --- | --- |
| `beastllama-1214-linux-arm64-v1.5.tar.gz` | `fd5890aaaede7cf463d04cdaad38f9a03f0fe5296fdf918165379eb395dd0806` |
| Server (`tensorfold-native`) | `d15d2d980845b8f9b61cf424cb85333045790aff6ac5188f36641b55327cda28` |
| Worker (`tf-dsv41-lanes`) | `3a4d8c7d7278b5e5c64929d64004c37fdf575740803e110856e32387216aeffa` |
| Patch (`beastllama-v15.patch`) | `fa2ef3248c898f6306c473917ec25ec93f378a1c14e19bfec3c5b67d408f93c9` |
| Env (`serve/v15.env`) | `3c9177366510132f0066bcc266476ebdecd2f3546be131cd69fbd9d925d49d9b` |
| `rank0of2-v15_ub06.ovl` (1,226,160,844 B) | `af18b969ff18e862bddebbfd440500456fd0f99cdf408b22825a2b67c62a0306` |
| `rank1of2-v15_ub06.ovl` (1,226,161,474 B) | `b518d49db336b33f32d588eccbd22c3df453d7723ff5cd8947dbf69676d5b9ba` |
| Container image ID | `15b8de8baabe68e46afc51e88f3ccad5042013bafe8f244ec082ce0bb06d47e3` |

## Benchmark and results

SparkModelBench `37fb27adbbcf37410f4f4c4a93aefc220f0ef0f3`, RigMark `946394fa53db83a6865f6e3ae56594e1c299fb2a`, RigMark Quality `818ce2781b8e2dd060f77154655abf9dcea4441f`. Seven lanes at `xhigh` effort, zero errors. Capability receipt `capabilities.json` was collected via `--supplement-result` bound to commit `f6156326c5d62a14c4a0064dfd126b5d7bbfb3bb`; `capability_supplement.json` records the 11/11 reasoning effort checks from the original run window.

- **Quality:** 12/12 work products passed (`11/12` finished; `statement-redact` timed out at `304.5 s` with all 3 checks passing).
- **Fidelity:** short `1.301326`, 32K `0.559781`, overall `0.877236` (`nf=0`).
- **Staggered C4:** median wall `31.35 s`, worst visible gap `167.8 ms` (`167.8 / 167.6 / 166.5 ms`, down from `323.2 ms` in v1.4).
- **Decode & Prefill:** `70.48` code / `50.70` prose / `108.66` structured tok/s; prefill `4,424 / 5,692 / 5,763 / 5,691 / 5,457` tok/s; needles `24/24` (`102.23 s`); conc `53.62 / 75.20 / 106.12 / 139.92` tok/s.
- **Known limits:** prose decode is lower than Standard (`50.7` vs `61.0 tok/s`). On the commit-bound supplement run, `5/6` capability probes passed (`chat`, `tools`, `reasoning`, `context`, `vision`); `text` returned `bf0\nc9741` instead of `bf0c9741` (known DeepSeek 1214 short no-system-message newline-split quirk; the pre-supplement run passed `6/6`). In separate ReceiptBench 0.4.1 Tool-Eval hardmode runs, Thinking ON scored `96` (0 warnings, fixing `TC-58`) while Thinking OFF scored `86` (1 benign `TC-74` turn-batching warning, 0 security issues). Bare direct Chinese 1989 Tiananmen/Beijing student protest prompts still trigger a canned refusal. The 1M probe used repeated token IDs.

## Credits

Thanks to DeepSeek, Ash Hart, Albert Lee and the TensorFold contributors, Jay Leaton, MiaAI-Lab, Robert Wojciechowski (`wojo/ArcFlash-DSV41-1214-4M-2x-Spark`, Apache-2.0), ExLlamaV3, b12x, RigMark, RigMark Quality and the SparkModelBench maintainers. Thank you to [RunPod](https://www.runpod.io) (RunPod.io) for the on-demand multi-GPU compute behind our speculative drafter training, teacher capture and EXL3 precision calibration and polishing. All v1.5 `lorafit12` training and official benchmark runs executed on two local DGX Sparks.
