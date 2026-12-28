# BeastLlama 1214 v1.5 Standard on two DGX Sparks

We ran the **Standard** profile (no overlay). The [v1.5 release](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/releases/tag/v1.5) distributes the [measured code](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/tree/f6156326c5d62a14c4a0064dfd126b5d7bbfb3bb) and the ARM64 binaries below. Use the [two-Spark instructions](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/v1.5/README.md) without `--unlocked`.

## What changed over v1.4

The [cumulative engine patch](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/f6156326c5d62a14c4a0064dfd126b5d7bbfb3bb/engine/beastllama-v15.patch) adds 1 file and modifies 8 files over v1.4:

- **Compact decode live tiles (`TF_DS_X3LD_COMPACT_TILES=1`):** new `compact_prep.cu` (41st fatbin, `dsv41_compact_prep.fatbin`) and `exl3_experts.zig` dispatch for strict TP2 `R=17..64`, stride 16, 385 expert IDs and 7 slots (adapting the idea credited to `wojo/ArcFlash-DSV41-1214-4M-2x-Spark`, Apache-2.0, `0258`).
- **sm_121a MXFP8 unit-scale MMA:** `pfdense_fp8.cuh` and `x3gm3_fp8.cu` updates (`wojo/ArcFlash-DSV41-1214-4M-2x-Spark`, Apache-2.0, `0252`).
- **Graph priming (`TF_DS_GRAPHS_PRIME=1`) with `TF_DS_GRAPH_CAP=64`:** primes short-row CUDA graphs at startup while capping pre-captured graphs at `59/64` so unified memory stays clear under load.
- **Sampled prefix cache and Wave 2c fairness:** unlocks prefix reuse and `callPrefixPlan` for sampled chat (`top_k <= 64`) and concurrent peers, guards untracked live stripe borrows (`reuse.saved`), fixes `encMidBetween` warm-delta row accounting, and caps idle warm cut-ins at 1 with a one-decode-round cooldown ahead of an idle cold head.

## Reproduce the appliance

- Two NVIDIA DGX Sparks (GB10, 128 GB unified memory each), TP2 over dual 200 Gb/s ConnectX-7 RoCE v2 rails, stock clocks, `vm.compaction_proactiveness=0`, `vm.swappiness=1`, `vm.vfs_cache_pressure=200`. Loopback API on Spark 1 with no competing inference traffic.
- [Original 1214 model](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/tree/8108c1f477ea07125394e8be834696f6f9b13cfe) and [StageB EXL3 checkpoint, tokenizer, chat template and K4 heads](https://huggingface.co/randomllama/DeepSeek-V4.1-Flash-1214-BeastLlama/tree/f98897839edc2dd2d2319576a88d3424bc6638d0). Native Engram shards 47 and 48, [v1.0 runtime kit](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/releases/tag/v1.0), and [published rank script](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/f6156326c5d62a14c4a0064dfd126b5d7bbfb3bb/serve/rank.sh) + [v15.env](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/f6156326c5d62a14c4a0064dfd126b5d7bbfb3bb/serve/v15.env).
- All 384 routed experts retained (6 active + shared), zero pruning, BF16 Engram exchange, FP8 window KV + packed 4-bit compressed rows, R32 compressed attention >=2,048 rows, native DSpark K4 strict verification, 8 streams, 1,050,624 shared KV positions, 768 MiB prompt cache per rank.

## Build identity

| Component | SHA-256 |
| --- | --- |
| `beastllama-1214-linux-arm64-v1.5.tar.gz` | `fd5890aaaede7cf463d04cdaad38f9a03f0fe5296fdf918165379eb395dd0806` |
| Server (`tensorfold-native`) | `d15d2d980845b8f9b61cf424cb85333045790aff6ac5188f36641b55327cda28` |
| Worker (`tf-dsv41-lanes`) | `3a4d8c7d7278b5e5c64929d64004c37fdf575740803e110856e32387216aeffa` |
| Patch (`beastllama-v15.patch`) | `fa2ef3248c898f6306c473917ec25ec93f378a1c14e19bfec3c5b67d408f93c9` |
| Env (`serve/v15.env`) | `3c9177366510132f0066bcc266476ebdecd2f3546be131cd69fbd9d925d49d9b` |
| Container image ID | `15b8de8baabe68e46afc51e88f3ccad5042013bafe8f244ec082ce0bb06d47e3` |

## Benchmark and results

SparkModelBench `37fb27adbbcf37410f4f4c4a93aefc220f0ef0f3`, RigMark `946394fa53db83a6865f6e3ae56594e1c299fb2a`, RigMark Quality `818ce2781b8e2dd060f77154655abf9dcea4441f`. Seven lanes at `xhigh` effort, zero errors. Capability receipt `capabilities.json` was collected via `--supplement-result` bound to commit `f6156326c5d62a14c4a0064dfd126b5d7bbfb3bb`; `capability_supplement.json` records the 11/11 reasoning effort checks from the original run window.

- **Quality:** 12/12 work products passed (`11/12` finished; `statement-redact` timed out at `304.7 s` with all 3 checks passing).
- **Fidelity:** short `1.302225`, 32K `0.558567`, overall `0.876926` (`nf=0`).
- **Staggered C4:** median wall `31.57 s`, worst visible gap `172.7 ms` (`172.5 / 172.7 / 162.7 ms`, down from `323.2 ms` in v1.4).
- **Decode & Prefill:** `73.42` code / `61.01` prose / `109.44` structured tok/s; prefill `4,400 / 5,669 / 5,729 / 5,663 / 5,439` tok/s; needles `24/24` (`97.58 s`); conc `55.05 / 74.91 / 102.23 / 140.42` tok/s.
- **Known limits:** on this commit-bound supplement run all `6/6` capability probes passed (`text`, `chat`, `tools`, `reasoning`, `context`, `vision`). In the initial pre-supplement run, the short no-system-message `text` probe returned `acc0ec5\n` instead of `acc0ec5f` (known DeepSeek 1214 short-message quirk). The 1M probe used repeated token IDs.

## Credits

Thanks to DeepSeek, Ash Hart, Albert Lee and the TensorFold contributors, Jay Leaton, MiaAI-Lab, Robert Wojciechowski (`wojo/ArcFlash-DSV41-1214-4M-2x-Spark`, Apache-2.0), ExLlamaV3, b12x, RigMark, RigMark Quality and the SparkModelBench maintainers. Thank you to [RunPod](https://www.runpod.io) (RunPod.io) for the on-demand multi-GPU compute behind our speculative drafter training, teacher capture and EXL3 precision calibration and polishing. All v1.5 tests ran on two local DGX Sparks.
