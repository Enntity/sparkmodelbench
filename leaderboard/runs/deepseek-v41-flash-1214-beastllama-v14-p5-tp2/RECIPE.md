# BeastLlama 1214 v1.4 Standard on two DGX Sparks

We ran the Standard profile. The [v1.4 release](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/releases/tag/v1.4) distributes the [measured code](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/tree/0c3da7dadb052d1a5aead042c2235a068f24e91f) and the ARM64 binaries named below. Use the [two-Spark instructions](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/v1.4/README.md) and leave Unlocked off. No adapter was loaded.

## What changed

The [TensorFold base](https://github.com/bertholomus/TensorFold/tree/fbbc97132cd004237d9887b8d3185896efaedc5c) is the DeepSeek Zig port by Bertholomus AI, based on Ash Hart and the TensorFold contributors’ work. BeastLlama adds the SuperV2 StageB checkpoint, TP2 integration and the [cumulative engine patch](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/0c3da7dadb052d1a5aead042c2235a068f24e91f/engine/beastllama-v14.patch). See the [build recipe](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/0c3da7dadb052d1a5aead042c2235a068f24e91f/engine/README.md), [change history](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/0c3da7dadb052d1a5aead042c2235a068f24e91f/engine/NOTICE) and [credits](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/v1.4/CREDITS.md) for the full lineage.

Relative to v1.3, `lanes.zig` and `model.zig` allow up to two intervening decode turns for four to seven active streams during eligible short-prompt prefills. `TF_DS_V14_FAIR_SHORT_C8=2` enables the change. The streaming parser and CUDA kernel inputs stay the same. This build also supports sampled `top_k` through 64, rejects larger values before prefill and handles a floating-point edge case at the last nucleus candidate. Greedy decoding ignores `top_k`. No change is specific to this benchmark.

## Reproduce the appliance

- Two NVIDIA DGX Sparks with GB10 and 128 GB unified memory each, TP2 over two active 200 Gb/s ConnectX-7 RoCE v2 links per machine. Stock clock policy. Both hosts used `vm.compaction_proactiveness=0`, `vm.swappiness=1` and `vm.vfs_cache_pressure=200`. Monitoring remained on. The benchmark used the first Spark’s loopback API with no competing inference traffic.
- [Original 1214 model](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/tree/8108c1f477ea07125394e8be834696f6f9b13cfe) and [StageB EXL3 checkpoint, tokenizer, chat template and K4 heads](https://huggingface.co/randomllama/DeepSeek-V4.1-Flash-1214-BeastLlama/tree/f98897839edc2dd2d2319576a88d3424bc6638d0). Use the native model’s Engram shards 47 and 48, the [v1.0 runtime kit](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/releases/tag/v1.0) and the [rank packer](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/tree/0c3da7dadb052d1a5aead042c2235a068f24e91f/prepare). The container is public from NVIDIA NGC. NVIDIA's license and registry access terms apply.
- Mixed-precision EXL3 target weights with 2.95694 bits per routed expert weight including scales. Each layer retains all 384 routed experts. Tokens use six plus the shared expert. No pruning. BF16 Engram exchange. FP8 round trip for the local KV window and packed four-bit compressed rows with scales. Teacher-forced prompt NLL shares the checkpoint and does not measure decode scheduling.
- Native DSpark K4 proposals with strict target verification, suffix proposals, numeric proposal cap 23 and adaptive draft floor. R32 compressed attention starts at 2,048 rows. Eight streams, 1,048,576-token context per request, 1,050,624 shared KV positions, 768 MiB prompt cache per rank. Ordinary prefix reuse remains active. No priming with benchmark answers.
- Follow the [published rank script](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/0c3da7dadb052d1a5aead042c2235a068f24e91f/serve/rank.sh) and [serving environment](https://github.com/random-llama/DeepSeek-V4.1-Flash-1214-BeastLlama/blob/0c3da7dadb052d1a5aead042c2235a068f24e91f/serve/v14.env). We used prebuilt read-only mounts and a paired launch controller with host-specific paths. The serving arguments, model, runtime settings and binaries match Standard. The default generation controls are temperature 1, top-p 0.95, top-k 20, thinking high and a 32,768-token output budget before request overrides. Benchmark requests set their own controls including `xhigh` where supported. For thinking requests with a token limit of 512 or more and no positive thinking budget, the default reserves half the limit for reasoning, up to 4,096 tokens. The same rule applies to eligible plain chat from 128 tokens when no explicit effort or budget is supplied. The effort setting and this limit are separate.

## Build identity

| Component | SHA-256 |
| --- | --- |
| `beastllama-1214-linux-arm64-v1.4.tar.gz` | `c9477f1aa60f82ccc386d15b27681190d767d2179a42132fe50bf8e4a41ff6c2` |
| Server | `bac5816a94ad3c641efad1b89b256c498c2ae2ee8527f8a6fcc359d860547bee` |
| Worker | `6b6d670f70735120e3105017e442384b9bd90ad04c0b8f811fbe96b17615c1cb` |
| Patch | `b7885154e00be58f414006a66f46fd3c659b3ab197c326c8cf350a21170a4901` |
| NGC PyTorch ARM64 manifest | `7531d90bcbe0e43e1f7363029c7e145ce90eebeb494a7b4695fdba0329d7c3c3` |
| Container image ID | `15b8de8baabe68e46afc51e88f3ccad5042013bafe8f244ec082ce0bb06d47e3` |

## Benchmark

SparkModelBench `37fb27adbbcf37410f4f4c4a93aefc220f0ef0f3`, RigMark `946394fa53db83a6865f6e3ae56594e1c299fb2a`, RigMark Quality `818ce2781b8e2dd060f77154655abf9dcea4441f`. Use the pinned submodules and `run.py` with all seven lanes and the DeepSeek V4.1 Flash capabilities profile. The separate reasoning supplement records additional controls. The trial was generated once from the operating system random source. These are the arguments used on Spark 1 with the appliance metadata recorded under `appliance` in `result.json`. Use a fresh output directory and a new trial for independent reproduction.

```bash
python3 -B -u run.py --base-url http://127.0.0.1:8899/v1 \
  --model BeastLlama-dsv41-1214 --metadata appliance.json \
  --effort xhigh --trial "$(python3 -c 'import secrets; print(secrets.token_hex(12))')" \
  --lanes quality fidelity c4 prefill needles decode concurrency \
  --capabilities DeepSeek-V4.1-Flash --build-revision 0c3da7dadb052d1a5aead042c2235a068f24e91f \
  --out suite
```

[Original run card](CARD.md) · [Checksums](SHA256SUMS) · [Feature probes](capabilities.json) · [Reasoning supplement](capability_supplement.json)

## Results and limits

We ran all seven lanes on the same build and configuration. All 12 work products passed their checks. Eleven conversations finished. On the redaction task, three long tool turns produced 16,802 of 17,896 completion tokens. The model ran out of time before its final reply. The original 300-second deadline and timeout remain in the receipt.

Across the three measured four-stream runs, all 12 streams completed. The visible text had 2,601 intervals, with a 139.1 ms 95th percentile and a 158.4 ms 99th percentile using pooled nearest ranks. One gap reached 323.2 ms while the server processed a second 15K-token prompt. The short-prompt scheduling change requires at least four existing peers and at most 256 tokens in the incoming prompt. It does not apply to that case.

Median single-stream decode reached 70.34 tok/s for code, 62.54 tok/s for prose and 112.70 tok/s for structured output. The retrieval score was 24/24. The prompt NLL was 0.876926.

The context probe used a repeated input ID for 1,048,575 prompt tokens and one generated token. It verifies capacity. Long-document recall is tested separately. Distinct image probes passed. An additional private mixed-document test lost a distant detail when 4,000 words followed the last image. This also failed in a fresh session.

## Credits

Thanks to DeepSeek, Ash Hart, Albert Lee and the TensorFold contributors, Jay Leaton, MiaAI-Lab, ExLlamaV3, b12x, RigMark, RigMark Quality and the SparkModelBench maintainers. Thank you to [RunPod](https://www.runpod.io) (RunPod.io) for the on-demand multi-GPU compute behind our earlier speculative drafter training, teacher capture and EXL3 precision calibration and polishing. Your support helped us share this work freely with the local AI community. We ran these v1.4 tests on two local DGX Sparks.
