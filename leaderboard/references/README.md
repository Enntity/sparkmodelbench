# Shared answer references

Each linked JSON contains the upstream file manifest, launch command, immutable image, request bodies and visible outputs. The SHA-256 of the entire file is pinned in [responses.py](../responses.py) and in every comparison. The launch ID hashes the container ID. The first server returns token bytes and log probabilities. Two more servers answer without tracing. All 24 answers must match the independent key exactly, including case, punctuation and a normal stop.

See [Protocol 6](../../docs/protocol6.md#shared-answer-references) for reproduction and the one-command supplement. The active comparison uses answers-v3. Changes to the prompts or checkpoint require a new version and fresh comparisons. The test covers eight public, constrained tasks. Scores are specific to the model and workload. A result at one client says nothing about four-client behavior.

## Inkling-2-Mini

[Reference and all three passes](Inkling-2-Mini-answers-v3.json) · [thinkingmachines/Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini/tree/b85c3cfa615fc413cc9af3379f491b963f3b586a) · vLLM 0.36.0 on one NVIDIA GB10.

In the pilot the model missed key 382 on the long stack task and the extractor did not recognize the model's end marker. We labeled the keys and values explicitly and added support for that marker. One launch had insufficient KV capacity. On the second qualifying server the capture client rejected a null logprobs field on an untraced request. We corrected the client and collected the entire plain pass with prefix caching disabled. All three servers returned eight correct final answers.

### Maintainer reproductions

We kept the original result, settings and speed measurements in each run directory. Each link below points to the separate capture on one GB10. The candidate used the named zero-effort setting after a preliminary SparkInkling Strict request series with a numeric setting returned HTTP 400. Both settings produce the same level in the original template.

* SparkInkling 0.5.6 used `bash start.sh --mode strict up` and `bash start.sh --mode spark up` with image `ghcr.io/enntity/atlas-sparkinkling@sha256:b04155731cbbefa89b8aae473b54618038b5fa2173f582e9dc35e61f32011a48`. [Strict](../runs/inkling-sparkinkling-056-strict-p6/answers.json) consistently missed the first long lookup. [Spark](../runs/inkling-sparkinkling-056-spark-p6/answers.json) matched all 32 replies.
* [Tessera 0.8.25 bit325](../runs/inkling-kindlingai-tessera-v0825-bit325-tp1/answers.json) used the [submitted arm64 binary, recipe and model](../runs/inkling-kindlingai-tessera-v0825-bit325-tp1/entry.json), with local paths for offline operation. All eight serial pairs completed. A length stop on the long stack task left seven valid pairs at four clients. Only the serial comparison earns points.

## Qwen4-35B-A3B

[Reference and all three passes](Qwen4-35B-A3B-answers-v3.json) · [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/c93e56b88723044caa5fb44d752795e41f7a0cc8) · vLLM 0.36.0 with original BF16 weights on one NVIDIA GB10.

The nonthinking pilot missed Python reverse iteration and stack order. Low reasoning effort passed the pilot but reversed stack order after a restart. We clarified “top (newest) to bottom (oldest)” without changing the key. Three diagnostic calls matched. After freezing this wording we collected eight correct answers on each of three newly started servers. The last two starts used ordinary calls. Only visible answer bytes are compared.

### SparkQwen 0.9.3

We ran `bash start.sh --model qwen4 --mode strict up` and `bash start.sh --model qwen4 --mode spark up` separately on one GB10, using the [original release](https://github.com/Enntity/sparkqwen/tree/24a2188d24412cd4ae2c7f553aa699330d9f8c07) and `ghcr.io/enntity/atlas-sparkqwen@sha256:2a3c204755f67181b1a5b988ce6718de0500a8b52915e3fa3b682c554f5aaaa1`.

* [Strict, official FP8](../runs/qwen4-35b-a3b-sparkqwen-strict-093-p6/answers.json) matched all 16 serial replies. Both four-client passes hit the token limit on the first long lookup without a final answer. That load earns zero.
* [Spark, NVFP4](../runs/qwen4-35b-a3b-sparkqwen-spark-093-p6/answers.json) matched all 32 replies.

### Qwen4 podium reproductions

* [Vade 0.2.10](../runs/qwen4-35b-a3b-vade-v0210/answers.json) matched all 32 replies on one GB10. We used [the vendor archive](https://dl.vade.lol/vade/main/vade-0.2.10-13df354-linux-aarch64-gb10.tar.gz) with SHA-256 `debbe16f213e37499ac8833c8c9bdf0e397746da6ec21bfc2329020b7fe380e5` and verified each file in the release manifest. The manifest expands the original build to `13df3540dcc5d37f69b222a02aabeac4e317efd0`. We ran `vade up qwen4 --draft dflash2 --draft-dir /draft --bind 127.0.0.1:8897` with [official FP8](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/tree/7e689cc8aa1658cac9c3186dacd502852f312385) and [DFlash2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2/tree/cb9d9b21871526620506c9a6fb4d3f5ffff1bdc7). The first offline base lacked curl and could not start the service. The capture used the reference container as an offline base with the original Vade executables. The historical submission specifies the drafter by name only. The linked revision is the one we verified for this reproduction.
