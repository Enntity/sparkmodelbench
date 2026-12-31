# SparkOmni 0.4.1 on one DGX Spark

This run used the [public v0.4.1 release](https://github.com/Enntity/sparkomni/tree/7769c0067a451536dba3de2a77406d648249a4e5), its [pinned Glitter SDK](https://github.com/Enntity/glitter/tree/20130f11b643034ba276782b011e0fb5aa7759ac), and the [published NVFP4 pack](https://huggingface.co/Enntity/MiniCPM-o-5_5-NVFP4-Sparkle/tree/aaa9fb2fa0b3a358a5aed56e7f316b5cfc2c17d1). The pack contains the model, tokenizer, media assets, and OpenBMB DSpark-15 drafter, and passed all 20 checksums in `install/minicpmo-5.5-nvfp4.sha256`. The host ran Ubuntu 24.04.5 LTS, CUDA 13.0.88, NVIDIA driver 580.196.07, and `sparkgov 0.1.3` balanced profile with dynamic clocks (`gpu_clock_capped: false`).

## Native server

Run from a clean checkout of SparkOmni `v0.4.1` (`7769c0067a451536dba3de2a77406d648249a4e5`):

```sh
git clone --depth 1 --branch v0.4.1 https://github.com/Enntity/sparkomni.git
cd sparkomni
export SPARKOMNI_PREFIX="$PWD/../omni-install"
GLITTER_BUILD_JOBS=12 ./install/build.sh --native --prefix "$SPARKOMNI_PREFIX"
./start.sh fetch
repo="$PWD"
pack="$HOME/models/minicpmo-5.5-nvfp4.sparkle"
(cd "$pack" && sha256sum -c "$repo/install/minicpmo-5.5-nvfp4.sha256")
"$SPARKOMNI_PREFIX/bin/sparkomni-server" --model "$pack" \
  --host 127.0.0.1 --port 18818 --max-ctx 262144 \
  --slot-ctx 32768 --max-concurrent 8 --chunk 16384
```

Default settings were used with no environment overrides (`Attn=Dense-FP8`, `DSpark=ON`, `Audio=ON`, `Vision=ON`, `TTS=ON`, `GLITTER_MINICPMO_TOOL_LOOP_LIMIT=3`).

## Measurement

Run from clean `Enntity/sparkmodelbench` at commit `3cd14c5b8b89779d3f4dcc3f63effeb3677a9a54` with both pinned submodules (`rigmark@946394fa`, `rigmark-quality@818ce278`) and the standard offline `rigmark-quality-runtime:0.4` image. Set `RUN` to this receipt directory:

```sh
jq .execution "$RUN/result.json" > execution.json
jq .appliance "$RUN/result.json" > appliance.json
python3 run.py --protocol 6 --execution execution.json --metadata appliance.json \
  --base-url http://127.0.0.1:18818 --model sparkomni --effort low \
  --capabilities MiniCPM-o-5.5 --build-revision 7769c0067a451536dba3de2a77406d648249a4e5 \
  --lanes decode prefill c4 quality needles fidelity concurrency \
  --out runs/minicpm-o-55-sparkomni-041-tp1
```

## Coverage

All seven lanes (`decode`, `prefill`, `c4`, `quality`, `needles`, `fidelity`, `concurrency`), Protocol 6 `visible-v2` decode fidelity (`8/8` usable serial pairs and `8/8` usable four-client pairs with full top-5 token logprobs and bytes), and all six inline `MiniCPM-o-5.5` capability probes (`text`, `chat`, `tools`, `reasoning`, `context` at `262143` tokens, `vision`) completed in one session on the same server with zero lane errors. `262144` exact prefill is automatically skipped by the runner because `262144 + 8 > context_limit`. Video and audio modalities are external to the automated probe suite and left `unverified`.
