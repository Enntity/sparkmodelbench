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
