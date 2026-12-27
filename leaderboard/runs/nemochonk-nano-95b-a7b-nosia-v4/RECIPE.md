# Nosia Nano v4 · 270K on one DGX Spark

The package is [dilolabs/nosia-nano at `11e2799`](https://github.com/dilolabs/nosia-nano/tree/11e2799f8c4ca7b76b478604721ad499d40665b2).
This standalone Rust/CUDA engine reports 10.2.0. Use the exact commit
below: several engine changes followed the 10.2.0 release tag. The
leaderboard suffix `v4` identifies this submission. The engine was built
directly from the public tree without overlays.

## What ran

The standard profile completed all seven ranked lanes on 2026-12-26 UTC.
`result.json` records the plan declared before either measurement:
270,336 positions with eight sessions first, then 524,288 with four,
each on a fresh process with the same trial. The second run used the
`long-context` feature with grouped prefill and wide MTP disabled. It
was stopped at the operator's request during Quality, after decode,
prefill, staggered C4 and three Quality receipts. The comparison is
incomplete. All submitted data comes from the first run. There were
no retries or replacement trials.

All 15 decode gates, 12 Quality tasks and 24 two-hop queries passed.
The simultaneous sweep measured aggregate throughput including reasoning:
all 45 streams reached the 256-token limit with zero visible characters.
Staggered C4 produced visible output in all four rounds. All 15 cold
prefills reported zero cached tokens and all 15 replays reused the full
prefix. The sweep and the C4 rounds use different prompts and controls.

## Hardware and inputs

One DGX Spark GB10 (128 GB unified memory, TP=1, PP=1), Ubuntu 24.04.5
LTS ARM64, NVIDIA driver 580.196.07, stock dynamic clocks, no launcher
clock limit. Rust 1.100.0, GCC 13.3.0, CUDA 13.0.3, nvcc 13.0.88,
`sm_121a`, cuBLAS and cuBLASLt 13.1.1.3, CUDA runtime 13.0.96.
Use a reserved machine with sufficient free memory for one server.

Obtain [Mistral's checkpoint and tokenizer](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/9cd610c3f4de49ebdaed5ca745acee74757713d6)
under the [Mistral 5 Ecosystem Open-Weight License](https://github.com/dilolabs/nosia-nano/blob/11e2799f8c4ca7b76b478604721ad499d40665b2/MODEL-LICENSE.md).
Set `MODEL_DIR` to the absolute path containing the seven files in
`model.sha256`. The checkpoint contains the draft weights. Keep the
original files; the engine prepares its internal formats at load time.

```bash
git clone https://github.com/dilolabs/nosia-nano.git
cd nosia-nano
git checkout --detach 11e2799f8c4ca7b76b478604721ad499d40665b2
manifest="$PWD/model.sha256"
(cd "$MODEL_DIR" && sha256sum --strict -c "$manifest")
export CUDA_HOME=/usr/local/cuda-13.0
cargo fetch --locked
CARGO_TARGET_DIR="$PWD/target/standard" cargo build --release --frozen -j 4
sha256sum target/standard/release/nosia-nano
```

The measured native executable had SHA-256
`9350a0c98377cc1e8f9a575096b3b4dcb29f7f03aeb39d63ffcc03636151ce01`.
Compiler paths and temporary symbols can affect the hash of a rebuild.

## Serving recipe

Use an absolute `KEY_FILE` path inside a private directory. Store one
fresh random bearer token there with mode 0600 (32–256 printable ASCII
characters without spaces). Start one server with empty caches from
the engine checkout. Use a second terminal for the client.

```bash
env -i HOME="$HOME" PATH=/usr/bin:/bin LANG=C.UTF-8 \
  NANO_BIND=127.0.0.1 NANO_API_KEY_FILE="$KEY_FILE" \
  NANO_SESSIONS=8 NANO_MODE=fp4 NANO_PREFIX_POLICY=adaptive \
  NANO_GRAMMAR_CACHE_MIB=32 NANO_CONSTRAINED_MTP=1 NANO_SPARSE_DRAFT=1 \
  NANO_FAST_TOP_K=1 NANO_PARTIAL_TOP_K=1 NANO_PARALLEL_MASKS=0 \
  NANO_FUSED_PREFILL=1 NANO_NATIVE_EXPERT=1 NANO_SHARED_INT4=1 \
  NANO_GB10_DECODE_ATTENTION=1 NANO_GB10_FIRST_PAIR=1 NANO_GB10_FUSION=1 \
  NANO_GB10_KERNELS=1 NANO_GB10_PIPELINE=1 NANO_GB10_PROJECTIONS=1 \
  NANO_GROUP_PREFILL=1 NANO_WIDE_MTP=1 NANO_SPLIT_MTP=0 \
  "$PWD/target/standard/release/nosia-nano" "$MODEL_DIR" serve 18888
```

This run enabled grouped prefill for eligible short cold prompts and the
eight-session MTP verifier. Both options default to off. The server
uses continuous batching, six adaptive prefix snapshots per session
and exact token, image and cache scope checks before reuse. The logical
prefill window is 2,048 tokens. Eligible cold requests can combine 4,096
tokens in one pass and up to 8,192 in subsequent passes. Additional
session caches are allocated on demand. Prompt logprobs force recomputation.
Fast min-p, sparse W2, precise prefill and Q8 dense decode remain off
(INT4 group mask 15).
The served model name is the default.

## Precision and features

- Prefill uses NVFP4 large dense projections, MXFP4 expert weights and
  inputs, BF16 small projections and FP32 GDP recurrence. Greedy decode
  and verification use INT4 weights and Q8 activations on the dense
  path, with BF16 candidate rescoring. The compressed decoder also uses
  MXFP8 activations and retains FP4 routed expert weights.
  Ten routed experts, exact top-2,048 DSA and FP8
  index keys. The target K/V values are quantized to FP8 E4M3 in groups
  of 128, then stored dequantized in BF16.
- The first token and prompt logprobs use the full BF16 output head.
  Greedy decode scores 262,144 IDs in INT4 and rescores two candidates
  from each of 2,048 buckets in BF16. Prompt NLL measures neither the
  decode shortlist nor MTP verification.
- Adaptive Q8 drafting uses checkpoint MTP and target verification. A solo
  stream can use up to five generated proposals or one proposal followed
  by up to six tokens copied from matching prior text. An eligible batched
  pair uses one draft. Constrained MTP can use a mask of up to 256 IDs.
- Rust Tekken tokenizer, Mistral chat template, greedy sampling, low
  reasoning effort. Staggered C4 uses `enable_thinking=false` with the
  empty reasoning block. The BF16 vision encoder stays available.
  The seven scored lanes omit optional feature probes. The official
  prefill ladder ends at 262,144 tokens. The server's 270,336 positions
  cover only part of the model's 1,048,576-token reference window.

## Independent reproduction

Use the [ranked Protocol 5 runner](https://github.com/Enntity/sparkmodelbench/tree/e05afdd53725125615ebf58dcbf9f03c1d0f3e0c)
with Python 3.12.3 and Docker. It pins Alex Ellis and OpenFaaS's RigMark
at `946394fa53db83a6865f6e3ae56594e1c299fb2a` and Enntity's RigMark
Quality fork at `818ce2781b8e2dd060f77154655abf9dcea4441f`. The local
ARM64 Quality image ID was
`sha256:d42e5a04b076b0e2f16c997dd88b9dedad4c03ffbbee1c277d25ee8001306975`.
Its Dockerfile uses a base tag and package repositories; record your
own image ID when rebuilding.

```bash
git clone https://github.com/Enntity/sparkmodelbench.git
cd sparkmodelbench
git checkout --detach e05afdd53725125615ebf58dcbf9f03c1d0f3e0c
git submodule update --init --recursive
docker build -t rigmark-quality-runtime:0.4 upstream/rigmark-quality/quality_suite
docker image inspect --format '{{.Id}}' rigmark-quality-runtime:0.4
```

Set `KEY_FILE` to the same absolute path in the client terminal. Wait
for `GET http://127.0.0.1:18888/ready` to return `{"status":"ready"}` and
verify that the authenticated `/v1/models` reports 270,336 positions.
Use one loopback client with no other inference traffic. Draw a fresh
trial once for your run:

```bash
trial=$(python3 -c 'import secrets; print(secrets.token_hex(12))')
printf '%s\n' "$trial"
```

Use the `appliance` object in [result.json](result.json) as the schema
for `standard-appliance.json`. Enter the new trial in `trial`, the hash
of your binary in `serving_image` with the `sha256:` prefix, and your
own hardware, toolchain, scheduler, traffic and clock policy. Keep
the checkout at the pinned measurement revision. In the same shell:

```bash
OPENAI_API_KEY="$(cat "$KEY_FILE")" python3 -B run.py \
  --base-url http://127.0.0.1:18888 \
  --model mistralai/NemoChonk-Nano-95B-A7B-Preview \
  --metadata standard-appliance.json --out "runs/$trial-standard" \
  --comparison-id sparkmodelbench-v1 --trial "$trial" --effort low \
  --lanes decode prefill c4 quality needles fidelity concurrency
```

Keep the complete output directory, including any failures. The
[checksum manifest](SHA256SUMS) covers the original benchmark files.
The submission adds `entry.json` and this recipe.
