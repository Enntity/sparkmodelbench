# Shared answer references

Each linked JSON contains the upstream file manifest, launch command, immutable image, request bodies and visible outputs. The SHA-256 of the entire file is pinned in [responses.py](../responses.py) and in every comparison. The launch ID hashes the container ID. The first process returns token bytes and log probabilities. Two more processes answer without tracing. All 24 answers must match the independent key exactly, including case, punctuation and a normal stop.

See [Protocol 6](../../docs/protocol6.md#shared-answer-references) for reproduction and the one-command supplement. The active comparison uses answers-v3. Changes to the prompts or checkpoint require a new version and fresh comparisons. The test covers eight public, constrained tasks. Scores are specific to the model and workload. A result at one client says nothing about four-client behavior.

## Muse Glimmer 1.5 30B

[Answer evidence](Muse-Glimmer-1.5-30B-answers-v3.json) · [Meta BF16 weights](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/tree/4bc2b4050e6e7ea0d989131dbe55d7eb5b1a72aa) · [Prompt pass 1](muse-glimmer-15-30b-bf16-nll-1.json) · [Pass 2](muse-glimmer-15-30b-bf16-nll-2.json) · [Pass 3](muse-glimmer-15-30b-bf16-nll-3.json)

The text reference uses Meta’s full BF16 checkpoint, BF16 KV and low reasoning effort on one GB10. It uses the original template with no assistant model. The two NVFP4 startup attempts with vLLM 0.33.0rc1.dev806 and 0.36.0 stopped before serving because the loader expected full-width embeddings. Neither contributed evidence. The BF16 trace retains final answer bytes only. Meta’s tokenizer assigns 200008 to the end of a turn and 200001 to the end of text.

## MiniCPM5 15B A2.5B

[Answer evidence](MiniCPM5-15B-A2.5B-answers-v3.json) · [OpenBMB BF16 weights](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B/tree/060a32668a2363f99451509bac436c103e7c5268) · [Prompt pass 1](minicpm5-15b-bf16-nll-1.json) · [Pass 2](minicpm5-15b-bf16-nll-2.json) · [Pass 3](minicpm5-15b-bf16-nll-3.json)

This is the 15B MoE text model, separate from MiniCPM-o 5.5. The reference uses the original BF16 weights and KV, with thinking on and no drafter. The first pilot with a Qwen parser exposed two template newlines in the final channel and the long lookup returned `06FBEA` instead of `6C5404`. Disabling thinking missed three other tasks. The long lookup now uses the stack task’s explicit key and value labels, with the same 768 values and the same independent answer. A diagnostic lookup succeeded before the three new starts.

The reference client receives the raw output and splits it only at the [template’s](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B/blob/060a32668a2363f99451509bac436c103e7c5268/chat_template.jinja) single `</think>` followed by two line feeds. Challenger servers should expose the final answer in the content channel. The grader does not trim candidate answers.

## Reproduce the Glimmer and MiniCPM5 prompt measurements

For each model the prompt receipts and the answer bank share three launch IDs. Each model produced 24 exact answers with normal stops on vLLM 0.36.0. Each ID is the SHA-256 of one full container ID without its newline. Start the pinned vLLM image on one GB10 with the listed arguments and read-only weights at the path in the command. Verify each LFS file’s SHA-256 and the Git blob ID of each smaller file against the bank. Run the following from the benchmark checkout for each fresh server before [collecting its eight answers](../../docs/protocol6.md#shared-answer-references). Use a different output path per start.

```sh
python3 - <<'PYTHON' > prompt-pass-1.json
import json
from fidelity import measure_fidelity
summary, raw = measure_fidelity("http://127.0.0.1:18888", "baseline", None,
                                "fidelity_corpus.json", 40960, False, {})
assert summary["supported"] and "mean_nll" in summary["long_32k"]
print(json.dumps(raw, indent=2, allow_nan=False))
PYTHON
```

The server uses its publisher’s generation configuration with the harness’s greedy requests. The first start records token probabilities for the visible answers. Both later starts use ordinary calls. For Glimmer all three passes produced the same summed negative log likelihood on each of 46 short chunks and one long chunk. The board uses the median after rounding each pass to four decimals. These launches supply no speed measurements or candidate decode credit.

## DeepSeek-V4.1-Flash-1214

[Reference and all three passes](DeepSeek-V4.1-Flash-1214-answers-v3.json) · [DeepSeek's pinned checkpoint](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/tree/1589ebaad349c28fa53ee02584ff0b48c1728522) · [GB10 capture and replay](ds41f1214/README.md).

Three independent starts of DeepSeek's Python reference returned 24 exact answers with normal stops. Each pass generated the same 94 visible tokens across eight prompts. The longest input used 8,159 tokens. Use chat mode with thinking disabled. This reference applies to the 1214 checkpoint only.

## Inkling-2-Mini

[Reference and all three passes](Inkling-2-Mini-answers-v3.json) · [thinkingmachines/Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini/tree/b85c3cfa615fc413cc9af3379f491b963f3b586a) · vLLM 0.36.0 on one NVIDIA GB10.

In the pilot the model missed key 382 on the long stack task and the extractor did not recognize the model's end marker. We labeled the keys and values explicitly and added support for that marker. One launch had insufficient KV capacity. On the second qualifying server the capture client rejected a null logprobs field on an untraced request. We corrected the client and collected the entire plain pass with prefix caching disabled. All three servers returned eight correct final answers.

### Maintainer reproductions

We kept the original result, settings and speed measurements in each run directory. Each link below points to the separate capture on one GB10. The candidate used the named zero-effort setting after a preliminary SparkInkling Strict request series with a numeric setting returned HTTP 400. Both settings produce the same level in the original template.

* SparkInkling 0.5.6 used `bash start.sh --mode strict up` and `bash start.sh --mode spark up` with image `ghcr.io/enntity/atlas-sparkinkling@sha256:b04155731cbbefa89b8aae473b54618038b5fa2173f582e9dc35e61f32011a48`. [Strict](../runs/inkling-sparkinkling-056-strict-p6/answers.json) consistently missed the first long lookup. [Spark](../runs/inkling-sparkinkling-056-spark-p6/answers.json) matched all 32 replies.
* [Tessera 0.8.25 bit325](../runs/inkling-kindlingai-tessera-v0825-bit325-tp1/answers.json) used the [submitted arm64 binary, recipe and model](../runs/inkling-kindlingai-tessera-v0825-bit325-tp1/entry.json), with local paths for offline operation. All eight serial pairs completed. A length stop on the long stack task left seven valid pairs at four clients. Only the serial comparison earns points.
* [Vade 0.4.0](../runs/inkling-vade-v040/answers.json) used build `58ac4d7fc342dfa086f792686a93fa7fcadeb752`, the original checkpoint and `vade up inkling --context 1048576 --bind 127.0.0.1:8897`. We checked all six bundle files. The first offline run fell back to the built-in drafter. We excluded it and supplied the original [vendor manifest](https://dl.vade.lol/vade/drafters/manifest.json) and verified files from a local cache. The worker reported an active overlay and a 49,152-row shortlist. The final replies and stops were the same with both drafters. The last value of the first long lookup was `06FBEA` instead of `6C5404` in all four passes.
  * [Overlay](https://dl.vade.lol/vade/drafters/inkling_2_mini/inkling-2-mini-v040-overlay.safetensors) SHA-256 `61c8c9214874893a63c9fbfa71842546aeada37e39ed68b61cbb4e321ef8798c`
  * [Shortlist](https://dl.vade.lol/vade/drafters/inkling_2_mini/inkling-2-mini-v040-49k.npy) SHA-256 `93f0a1d3b32cad7ab3bec60f6f735ea8892ed2a7a5a91d4629c199c81851403e`
* [Projected Far v3](../runs/inkling-projected-far-b4580a1-tp1/answers.json) matched all 32 replies. We used the [published build](https://github.com/chrismaddern/inkling-gb10-pub/tree/b4580a12db78677f1c80d2b61260b92c4298efde) with SGLang image manifest `sha256:ee7b5f2e97a68a122f172f26bbb6bc76f7f3e505999f302059364fd4d44eefaf` and the specified overlay. The head library reproduced SHA-256 `5069728f068c24047b763fd9550d8d4a08526464af77298a7878b39e411cd581` twice. Two startup attempts stopped at memory guards before serving. We waited for all background builds and transfers to finish, released clean staging file cache, and used the published clean shard handoff after load. We kept both guards in force. A private socket relay forwarded requests directly to the serving process in place of the original run's archive gateway. The [earlier generation capture](../runs/inkling-projected-far-b4580a1-tp1/generation.json) remains available.
* [Knapcio 2.9.8](../runs/inkling-knapcio-v298/answers.json) returned the same incorrect `06FBEA` lookup value on both passes at both loads. We used the original [426bc92 source](https://github.com/knapcio/Inkling-2-Mini-1x-DGX-Spark/tree/426bc928f46a245212f72f2dfe776283b80307da), [base checkpoint](https://huggingface.co/thinkingmachines/Inkling-2-Mini/tree/ed40e7da625f594fc9c4990f5f66be24873c22d7) and [DFlash2](https://huggingface.co/incoai/Inkling-2-Mini-DFlash2/tree/4f9088ea66c21f2b99ed657d1941c306b03e84d2). The [archived launch](https://github.com/Enntity/sparkinkling/blob/main/results/2026-12-01-competitors/raw/knapcio-v2.9.8/launch.log) pins the exact image `lmsysorg/sglang@sha256:efac853b46811ccb760545b7b29e7119bdf907537ccf6e863fac3011fe8b98de`, overlay settings, DFlash2 file hashes, KV12S and 270,336-token context. We used local read-only inputs, isolated networking and a socket relay. We selected the recorded commit because the release tag resolved to a different commit at reproduction time.

## Qwen4-35B-A3B

[Reference and all three passes](Qwen4-35B-A3B-answers-v3.json) · [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/c93e56b88723044caa5fb44d752795e41f7a0cc8) · vLLM 0.36.0 with original BF16 weights on one NVIDIA GB10.

The nonthinking pilot missed Python reverse iteration and stack order. Low reasoning effort passed the pilot but reversed stack order after a restart. We clarified “top (newest) to bottom (oldest)” without changing the key. Three diagnostic calls matched. After freezing this wording we collected eight correct answers on each of three newly started servers. The last two starts used ordinary calls. Only visible answer bytes are compared.

### SparkQwen 0.9.3

We ran `bash start.sh --model qwen4 --mode strict up` and `bash start.sh --model qwen4 --mode spark up` separately on one GB10, using the [original release](https://github.com/Enntity/sparkqwen/tree/24a2188d24412cd4ae2c7f553aa699330d9f8c07) and `ghcr.io/enntity/atlas-sparkqwen@sha256:2a3c204755f67181b1a5b988ce6718de0500a8b52915e3fa3b682c554f5aaaa1`.

* [Strict, official FP8](../runs/qwen4-35b-a3b-sparkqwen-strict-093-p6/answers.json) matched all 16 serial replies. Both four-client passes hit the token limit on the first long lookup without a final answer. That load earns zero.
* [Spark, NVFP4](../runs/qwen4-35b-a3b-sparkqwen-spark-093-p6/answers.json) matched all 32 replies.

### Qwen4 podium reproductions

* [Vade 0.2.10](../runs/qwen4-35b-a3b-vade-v0210/answers.json) matched all 32 replies on one GB10. We used [the vendor archive](https://dl.vade.lol/vade/main/vade-0.2.10-13df354-linux-aarch64-gb10.tar.gz) with SHA-256 `debbe16f213e37499ac8833c8c9bdf0e397746da6ec21bfc2329020b7fe380e5` and verified each file in the release manifest. The manifest expands the original build to `13df3540dcc5d37f69b222a02aabeac4e317efd0`. We ran `vade up qwen4 --draft dflash2 --draft-dir /draft --bind 127.0.0.1:8897` with [official FP8](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/tree/7e689cc8aa1658cac9c3186dacd502852f312385) and [DFlash2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2/tree/cb9d9b21871526620506c9a6fb4d3f5ffff1bdc7). The first offline base lacked curl and could not start the service. The capture used the reference container as an offline base with the original Vade executables. The historical submission specifies the drafter by name only. The linked revision is the one we verified for this reproduction.
* [Alssndr0 vLLM](../runs/qwen4-35b-a3b-alssndr0-vllm-5f0f086/answers.json) matched all 32 replies. We used [the published recipe](https://github.com/Alssndr0/qwen4-35b-a3b-spark-vllm/tree/5f0f0868539e3a3be7ab7cc9ef34d2469ffcd01d) with its pinned v1 image `sha256:0ce8fa44f839e35f36d061eac777957f6a6a112efb13aace53304572237e6b34`, both RadixArk revisions, the 49,152-token hot list, default CPU set, scheduler and 0.80 GPU utilization. All 29 engine file checks passed. We built the recipe kernels offline and used a private socket relay and private shared memory in place of a host network port and host IPC. The adaptive KV allocation reported 6,044,705 tokens on this host.
* [ALDRISE 8.3.1](../runs/qwen4-35b-a3b-aldrise-v831/answers.json) used a CUDA 13.0 source rebuild of [4fb6cde](https://github.com/Aldrise/aldrise-qwen4-spark/tree/4fb6cde15ec3935744b2760e00cbd273bfcbf9da) on one GB10. We ran the native engine and HTTP server in an offline container with a local socket relay. We used `HOST=127.0.0.1 PORT=8014 MODEL_DIR=/radix QUANT_CAL=/cal bash scripts/start_aldrise_v82_native.sh --verify-hashes start`. The launcher verified 34 sidecars and 11 checkpoint shards. The unified decode configuration matched the original digest. Rebuilt SHA-256 values were `dfbc844c2011704f0356cbdc3d7aa99a79813729ea05f232763c60c22043cc5f` for q4_engine and `f739b7ea248f0c89547535c571aeec5bc382b9ba5b42d68530b41f009fe26e4c` for q4_http. The second stack value differed on both serial passes. The Python list differed in one four-client pass.
* [Tessera 0.8.25 v3-24g](../runs/qwen4-35b-a3b-kindlingai-tessera-v0825-v3-24g-tp1/answers.json) matched all 32 replies. We used [the submitted release, recipe, 16 slots, FP8 KV and adaptive drafter](../runs/qwen4-35b-a3b-kindlingai-tessera-v0825-v3-24g-tp1/entry.json) with the model and drafter paths mapped to verified offline files.
* [Tessera 0.8.25 v3-48g](../runs/qwen4-35b-a3b-kindlingai-tessera-v0825-v3-48g-tp1/answers.json) matched all 32 replies. We used the [published 6-bit variant](../runs/qwen4-35b-a3b-kindlingai-tessera-v0825-v3-48g-tp1/entry.json) with its adaptive DFlash2 drafter, FP8 KV, 5,242,880 cache tokens and 1,048,576 maximum context. We mapped the verified model files to local paths for offline use.

### Qwen4 on two Sparks

[Tessera k4 TP2](../runs/qwen4-35b-a3b-kindlingai-tessera-v080-k4-tp2/answers.json) matched all 32 replies. We built [6671fd6](https://github.com/kindlingai/tessera/tree/6671fd614ba2cda055e091d5e746c5571f3eef30) from the recorded development commit with Rust 1.99.1 and the locked dependencies. The checkout reports its package version as 0.1.0 with that full commit. We used the same arm64 binary on both Sparks, SHA-256 `1ec3bc0950be105697ed581cd4116c6c1c5bceb7475d5b14125fec58437524c2`.

We used the default full PLE [recipe](https://github.com/kindlingai/recipes/tree/e23e8157dae80fc361c746cf617325835a854525/qwen4-35b-a3b/dgx-spark/2x/exlr8-tessera) with verified local [k4 files](https://huggingface.co/kindlingai/Qwen4-35B-A3B-exlr8-k2-k3-k4/tree/73fae1d0c5861237fa3f8b046edf25f8b27bdb4f) and [DFlash2](https://huggingface.co/kindlingai/Qwen4-35B-A3B-DFlash2-exlr8-k4/tree/ec4c13c2345b646b92a2dcff0f6715f6da517fb8). The 40,960,917,504-byte PLE file was assembled from local BF16 shards and matched the original SHA-256 `e777baa9cd999d82c13ff4abefdf3ba2fe50be385ede6b959313bf99526536bd` on both hosts. We passed local model and draft paths in place of the recipe's remote downloads. Both ranks used 16 slots, 6,291,456 pooled FP8 KV tokens, 1,048,576 context, adaptive block-8 drafting and FP8 ARX over two direct 200 Gb/s RoCEv2 lanes. We used a private relay for peer setup and local API access. The engine confirmed both RDMA lanes. We omitted optional system-wide memory compaction and observed lowering fallback warnings during sizing and load.

## NemoChonk-Nano-95B-A7B-Preview

[Reference and all three passes](NemoChonk-Nano-95B-A7B-Preview-answers-v3.json) · [mistralai/NemoChonk-Nano-95B-A7B-Preview](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/001e8a39c5a0559a4da5683056bcc5547f0a2a18) · vLLM 0.36.0rc1.dev1139+g17d1fbeb2 on one GB10 with the official checkpoint and Mistral tokenizer, loader and reasoning parser.

The first server could not reserve 92% of device memory. We used 86% with an unchanged 8 GiB KV allocation. A pilot gave a valid Unicode escape where the key specified a backslash escape. We specified the requested spelling in the prompt. The long SQL task also exposed a recurring off-by-one lookup. The pilot and a subsequent cold run chose the record following the requested ID. Numeric labels, a zero-based hint, XML rows and repeated keys did not reliably fix it. We kept the same 768 values, indices and expected SQL and put each value before its key in a sentence. Three diagnostic calls matched. We froze the task before testing any contender and restarted qualification from scratch. No candidate data was used to pick the layout.

| SQL lookup at keys 641 and 382 | First value | Second value |
|---|---|---|
| Independent key | `0BF543` | `2329BC` |
| Initial pilot | `EFA566` (key 642) | `2329BC` |
| Labeled rows on a new server | `0BF543` | `8CCFB2` (key 383) |
| Final wording on three new servers | `0BF543` | `2329BC` |

The JSON pilot used `\u0022` instead of `\"`. Both encode a double quote. The final request explicitly asks for a backslash escape. Historical pilots are excluded from all scores.

### Public source builds

These submissions identify the build by full source commit. We rebuilt the pinned releases for GB10 with CUDA 13.0. For a source build, the digests below identify the **reproduction**. They differ from the original binary digests where those were recorded. These comparisons establish behavior of the named source and settings on this host. They cannot attest to the exact executable or process that produced a historical speed measurement.

SparkChonk used the Atlas commit and tree in each release's install manifest. We used the original checkpoint and DFlash2 files with `bash start.sh --mode MODE --profile auto serve`. The native checkpoint revision [734979ee](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/734979ee6f2e51b194a223139ce58b00f7a6dde2) differs from the reference only in README content. We verified the model file identities independently.

| Release | Atlas commit | Rebuilt executable SHA-256 |
|---|---|---|
| 0.7.0 | `f25a2a1026a87ec48f43b652318fcee592838b5a` | `1b5678bc8f26f4bf557de3a69c7c1d60f871b2195eb9e4301fdb93257eb576af` |
| 0.8.0 | `25c512e415994fe68c5dfaae94a5889d1e5fd799` | `b9c377c36354d119d0073420acb73bdfb4f51c6af5d960ebfb5bcb2bd10e52d9` |
| 0.8.3 | `faf00e363ea44d8bd4ac9a2f4fab28107029d432` | `343a7598436b15554bbb07f1db919935ed574605926c9df66a4d50789f8509bb` |

* [SparkChonk 0.8.0 Spark](../runs/nemochonk-nano-95b-a7b-sparkchonk-080-dgx-spark-tp1/answers.json) matched all 32 replies.
* [SparkChonk 0.7.0 Strict](../runs/nemochonk-nano-95b-a7b-sparkchonk-070-strict-dgx-spark-tp1/answers.json) matched all 32 replies.
* [SparkChonk 0.8.3 Strict](../runs/nemochonk-nano-95b-a7b-sparkchonk-083-strict-dgx-spark-tp1-p6/answers.json) matched all 32 replies.
* [SparkChonk 0.8.3 Spark](../runs/nemochonk-nano-95b-a7b-sparkchonk-083-dgx-spark-tp1-p6/answers.json) inserted a space after the escaped quote in the label on both serial passes. That changes the JSON string. All 16 four-client replies matched.
* [spark.cu v12 Crown](../runs/nemochonk-nano-95b-a7b-spark-cu-v1200-crown-dgx-spark-tp1/answers.json) matched all 32 replies. We rebuilt [ec12ece](https://github.com/andginja/spark.cu/tree/ec12ecead8182401eb5ea7a41566a8206ce788d8) and used the [submitted preset and draft files](../runs/nemochonk-nano-95b-a7b-spark-cu-v1200-crown-dgx-spark-tp1/entry.json). The DFlash2 and EAGLE3 hashes matched. Our executable SHA-256 was `3617f46b3b0397360f4163db4cca1ea74f91abf450ba8a60dd751ff00cef6686`. The submission records `18075e976ddd7284b7f421c0f47196a521d9b571e95921ad3774a61082a36977`.
* [SmallTide 0.4.3 Strict](../runs/nemochonk-nano-95b-a7b-smalltide-043-strict-c76520f-dgx-spark-tp1/answers.json) matched all 32 replies. We rebuilt [c76520f](https://github.com/raspy135/SmallTide/tree/c76520f9e894247c263b0cca583c512d5ae61bf8) with Rust 1.100.1 and used [the 28 submitted environment settings](../runs/nemochonk-nano-95b-a7b-smalltide-043-strict-c76520f-dgx-spark-tp1/entry.json). Preflight rejected the default `mistral-nano` alias before any prompts. We set `SMALLTIDE_MODEL_ID=mistralai/NemoChonk-Nano-95B-A7B-Preview` to match the original and ran `smalltide-cli serve`. SHA-256 was `24ba0f5011097aeb7c6ef2863b4b5e8b68fc585d846ab9e63fb5d6a029abf2e7` for our executable and `7d4ad788fedd99c60e0f4e6b770488e006f6a0f3bb028b1f0457826dde3384f0` for the packed experts.

### Released binaries

* [Tortoise 0.1.41](../runs/nemochonk-nano-95b-a7b-tortoise-v0141/answers.json) matched all 32 replies. We used the [published arm64 executable](https://github.com/einfachllm/tortoise/releases/tag/v0.1.41) with SHA-256 `eb82907133a92a20fedac409a89c8e3b1637d752fa076a14db14d4572e965370` and `tortoise nemochonk --no-tui --port 8000 --host 127.0.0.1 --models-dir /models --max-context 1048576 --max-slots 10`.

## MiniCPM-o 5.5

[Reference and three passes](MiniCPM-o-5.5-answers-v3.json) · [OpenBMB original checkpoint](https://huggingface.co/openbmb/MiniCPM-o-5_5/tree/22e33b1e4e59ae15bf1ea925605e6c79917dfd32) · [Text model preparation, launch and pilot](minicpmo55/README.md).

All three fresh vLLM servers returned all eight expected answers with normal stops. This covers the original BF16 language backbone on one GB10. The initial no-thinking pilot missed the Python and stack tasks. We enabled thinking on both endpoints and kept the task text, expected answers and 3,072-token limit unchanged.

### SparkOmni 0.4.1

For the [supplement](../runs/minicpm-o-55-sparkomni-041-tp1/answers.json), we rebuilt the [published server and pinned Glitter SDK](../runs/minicpm-o-55-sparkomni-041-tp1/REPRODUCE.md) from revision `7769c0067a451536dba3de2a77406d648249a4e5`. We checked all 20 pack digests and used the original native launch on one GB10 with dense FP8 attention, NVFP4 weights and DSpark-15 enabled. With that server running, execute the following command in a clean copy of the run without the supplement.

```sh
python3 verify_answers.py minicpm-o-55-sparkomni-041-tp1 --base-url http://127.0.0.1:18818
```

All 16 serial and 16 four-client responses matched exactly and stopped normally. Both four-client passes overlapped. A separate reasoning channel was present on 31 of 32 replies. The original performance and visible-v2 receipts are unchanged. The earlier no-thinking free-form probe measured 14.11% mean shared token prefix at both loads. See the recipe for the different prompts and comparison rules.
