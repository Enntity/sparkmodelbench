# SparkOmni 0.4.3 on one DGX Spark

This run used the [public SparkOmni 0.4.3 engine commit](https://github.com/Enntity/sparkomni/tree/cacf30202e0491443114d9ebb54fb2229f566940) (`cacf30202e0491443114d9ebb54fb2229f566940`), its [pinned Glitter SDK](https://github.com/Enntity/glitter/tree/20130f11b643034ba276782b011e0fb5aa7759ac) (`20130f11b643034ba276782b011e0fb5aa7759ac`), and the [published Sparkle v1.2.0 NVFP4 + MXFP8 prefill pack](https://huggingface.co/Enntity/MiniCPM-o-5_5-NVFP4-Sparkle/tree/b3c87b755764201af0e14510ec8c7854f6a66a8a) (`b3c87b755764201af0e14510ec8c7854f6a66a8a`, `minicpmo-5.5.glit` 22.82 GiB, 2,441 tensors). The pack contains the model, tokenizer, media assets, and OpenBMB DSpark-15 drafter, and passed all 20 checksums in `install/minicpmo-5.5-nvfp4.sha256`. The host ran Ubuntu 24.04.5 LTS, CUDA 13.0.88, NVIDIA driver 580.196.07, and `sparkgov 0.1.3` balanced profile with dynamic clocks (`gpu_clock_capped: false`).

## Native server

Run from a clean checkout of SparkOmni at commit `cacf30202e0491443114d9ebb54fb2229f566940` (the `v0.4.3` tag adds only README, results, citation, and card assets on top of identical `sparkle/` and `install/` sources):

```sh
git clone https://github.com/Enntity/sparkomni.git
cd sparkomni
git checkout cacf30202e0491443114d9ebb54fb2229f566940
export SPARKOMNI_PREFIX="$PWD/../omni-install"
GLITTER_BUILD_JOBS=16 ./install/build.sh --native --prefix "$SPARKOMNI_PREFIX"
./start.sh fetch
repo="$PWD"
pack="$HOME/models/minicpmo-5.5-nvfp4.sparkle"
(cd "$pack" && sha256sum -c "$repo/install/minicpmo-5.5-nvfp4.sha256")
"$SPARKOMNI_PREFIX/bin/sparkomni-server" --model "$pack" \
  --host 127.0.0.1 --port 18818 --max-ctx 262144 \
  --slot-ctx 32768 --max-concurrent 8 --chunk 16384
```

Default settings were used with no environment overrides (`Prefill=MXFP8`, `Attn=Dense-FP8`, `DSpark=ON`, `Audio=ON`, `Vision=ON`, `TTS=ON`, inline mid-chunk `near_end` GDN checkpoints enabled, `GLITTER_MINICPMO_TOOL_LOOP_LIMIT=3`). `reasoning_effort=low` applies a 4,096-token thinking safety cap (capped at 3/4 of `max_tokens` when `max_tokens >= 1024`; `medium`: 8,192; `high`: 16,384; `xhigh`: unlimited) with a post-forced-`</think>` non-empty visible-token guard.

## Measurement

Run from clean `Enntity/sparkmodelbench` at commit `4af4797b0627` with both pinned submodules (`rigmark@946394fa`, `rigmark-quality@818ce278`) and the standard offline `rigmark-quality-runtime:0.4` image. Set `RUN` to this receipt directory:

```sh
jq .execution "$RUN/result.json" > execution.json
jq .appliance "$RUN/result.json" > appliance.json
python3 run.py --protocol 6 --execution execution.json --metadata appliance.json \
  --base-url http://127.0.0.1:18818 --model sparkomni --effort low \
  --capabilities MiniCPM-o-5.5 --build-revision cacf30202e0491443114d9ebb54fb2229f566940 \
  --lanes decode prefill c4 quality needles fidelity concurrency \
  --out runs/minicpm-o-55-sparkomni-043-tp1
```

## Coverage

All seven lanes (`decode`, `prefill`, `c4`, `quality`, `needles`, `fidelity`, `concurrency`), Protocol 6 `visible-v2` decode fidelity (`8/8` usable serial pairs and `8/8` usable four-client pairs with full top-5 token logprobs and bytes), and all six inline `MiniCPM-o-5.5` capability probes (`text`, `chat`, `tools`, `reasoning`, `context` at `262143` tokens, `vision`) completed in one session on the same server with zero lane errors, passing **15/15** decode gates and **8/12** RigMark Quality tasks. `262144` exact prefill is automatically skipped by the runner because `262144 + 8 > context_limit`. Video and audio modalities are external to the automated probe suite and left `unverified`.
