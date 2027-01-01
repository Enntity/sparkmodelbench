# SparkOmni 0.4.4 on one DGX Spark

This run used the [public SparkOmni 0.4.4 engine commit](https://github.com/Enntity/sparkomni/tree/eb0fdaf15d46205055e0f49e1d9c56016b050317) (`eb0fdaf15d46205055e0f49e1d9c56016b050317`), its [pinned Glitter SDK](https://github.com/Enntity/glitter/tree/20130f11b643034ba276782b011e0fb5aa7759ac) (`20130f11b643034ba276782b011e0fb5aa7759ac`), and the [published Sparkle v1.2.0 NVFP4 + MXFP8 prefill pack](https://huggingface.co/Enntity/MiniCPM-o-5_5-NVFP4-Sparkle/tree/b3c87b755764201af0e14510ec8c7854f6a66a8a) (`b3c87b755764201af0e14510ec8c7854f6a66a8a`, `minicpmo-5.5.glit` 22.82 GiB, 2,441 tensors). The pack contains the model, tokenizer, media assets, and OpenBMB DSpark-15 drafter, and matches all 20 checksums in `install/minicpmo-5.5-nvfp4.sha256`. The host ran Ubuntu 24.04.5 LTS, CUDA 13.0.88, NVIDIA driver 580.196.07, and `sparkgov 0.1.3` balanced profile with dynamic clocks (`gpu_clock_capped: false`).

## Native server

Run from a clean checkout of SparkOmni at commit `eb0fdaf15d46205055e0f49e1d9c56016b050317` (the `v0.4.4` tag adds only README, results, citation, and card assets on top of identical `sparkle/` and `install/` sources):

```sh
git clone https://github.com/Enntity/sparkomni.git
cd sparkomni
git checkout eb0fdaf15d46205055e0f49e1d9c56016b050317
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

Default settings were used with no environment overrides (`Prefill=MXFP8`, `Attn=Quest-Hybrid-FP8`, `DSpark=ON`, `Audio=ON`, `Vision=ON`, `TTS=ON`, `KV 15.39 GiB` across 8 banks, inline mid-chunk `near_end` GDN checkpoints enabled, `GLITTER_MINICPMO_TOOL_LOOP_LIMIT=3`). Under default `Quest-Hybrid-FP8`, prompts up to `16K` run 100% exact Dense FP8 across all 10 full-attention layers; past `16K`, retrieval layers `L4` and `L5` (mask `0x030`) stay exact Dense FP8 while the other 8 full-attention layers use per-8-token Quest NVFP4 selection (`K_mid + 0.5*K_rad`, `1,024` blocks = `8,192` exact tokens, `q_pool=1`, `MC=0`) + fused MXFP8 W16 FA-2 followed by an exact `512`-token Dense FP8 tail. Prompt logprobs share this exact prefill path with no dense override. Decode and DSpark-15 verify run 100% exact Dense FP8. Set `GLITTER_MINICPMO_FORCE_DENSE=1` to force all-layer Dense FP8.

## Measurement

Run from clean `Enntity/sparkmodelbench` at commit `dd1ea53be220` with both pinned submodules (`rigmark@946394fa`, `rigmark-quality@818ce278`) and the standard offline `rigmark-quality-runtime:0.4` image. Set `RUN` to this receipt directory:

```sh
jq .execution "$RUN/result.json" > execution.json
jq .appliance "$RUN/result.json" > appliance.json
python3 run.py --protocol 6 --execution execution.json --metadata appliance.json \
  --base-url http://127.0.0.1:18818 --model sparkomni --effort low \
  --capabilities MiniCPM-o-5.5 --build-revision eb0fdaf15d46205055e0f49e1d9c56016b050317 \
  --lanes decode prefill c4 quality needles fidelity concurrency \
  --out runs/minicpm-o-55-sparkomni-044-tp1
```

## Coverage

All seven lanes (`decode`, `prefill`, `c4`, `quality`, `needles`, `fidelity`, `concurrency`), Protocol 6 `answers-v3` shared answer capture (`8/8` serial pairs and `8/8` four-client overlap pairs; `32/32` exact responses matching the 3-start BF16 reference, pending maintainer review), and all six inline `MiniCPM-o-5.5` capability probes (`text`, `chat`, `tools`, `reasoning`, `context` at `262143` tokens, `vision`) completed in one session on the same server with zero lane errors, passing **15/15** decode gates and **8/12** RigMark Quality tasks. `262144` exact prefill is automatically skipped by the runner because `262144 + 8 > context_limit`. Video and audio modalities are external to the automated probe suite and left `unverified`.
