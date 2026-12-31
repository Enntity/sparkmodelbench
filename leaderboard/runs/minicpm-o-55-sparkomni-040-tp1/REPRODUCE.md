# SparkOmni 0.4.0 on one DGX Spark

This run used the [native release](https://github.com/Enntity/sparkomni/tree/83a103de9938cd17cd48d5620c26681a859d72a6), its [pinned Glitter SDK](https://github.com/Enntity/glitter/tree/20130f11b643034ba276782b011e0fb5aa7759ac) and the [published NVFP4 pack](https://huggingface.co/Enntity/MiniCPM-o-5_5-NVFP4-Sparkle/tree/aaa9fb2fa0b3a358a5aed56e7f316b5cfc2c17d1). The pack contains the model, tokenizer, media assets and DSpark-15 drafter. The original model and drafter are from OpenBMB. The pack passed the release SHA-256 manifest. The host used CUDA 13.0.88 and sparkgov 0.1.3 balanced with dynamic clocks.

## Native server

Run the following from a clean checkout of the SparkOmni revision above. The benchmark used the native HTTP endpoint directly.

```sh
export SPARKOMNI_PREFIX="$PWD/../omni-install"
GLITTER_BUILD_JOBS=12 ./install/build.sh --native --prefix "$SPARKOMNI_PREFIX"
./start.sh fetch
pack="$HOME/models/minicpmo-5.5-nvfp4.sparkle"
manifest="$PWD/install/minicpmo-5.5-nvfp4.sha256"
(cd "$pack" && sha256sum -c "$manifest")
"$SPARKOMNI_PREFIX/bin/sparkomni-server" --model "$pack" \
  --host 127.0.0.1 --port 18818 --max-ctx 262144 \
  --slot-ctx 32768 --max-concurrent 8 --chunk 16384
```

## Measurement

Use the clean SparkModelBench suite recorded in result.json and both pinned submodules. Build the normal offline RigMark quality image. Set RUN to this receipt directory. The harness chooses a fresh trial.

```sh
jq .execution "$RUN/result.json" > execution.json
jq .appliance "$RUN/result.json" > appliance.json
python3 run.py --protocol 6 --execution execution.json --metadata appliance.json \
  --base-url http://127.0.0.1:18818 --model sparkomni --portable --effort default \
  --capabilities MiniCPM-o-5.5 --build-revision 83a103de9938cd17cd48d5620c26681a859d72a6 \
  --lanes decode prefill c4 quality needles fidelity concurrency --out runs/omni
```

## Coverage

The server accepted text and rejected an integer array on the completions endpoint. Portable mode skips exact-depth prefill. The C4 client permits early stops and the scorer requires 400 output tokens on every stream for round completion. The first stream of each measured round reported 18,096 input tokens, no cached tokens and a median 0.983 seconds to first output. This gives an effective 18,413 tokens/s including client and serving overhead. It does not count toward the prefill lane.

All 15 decode output gates passed. Quality passed 9 of 12 tasks. The generated JavaScript failed on a null input. The worker-pool solution had a race, and 334 identical write calls contributed to a timeout. The PDF solution changed other text on the public case and left sender names visible in both hidden cases. Two-hop retrieval passed 2 of 24 queries. Eleven misses returned the six digits of the intermediate code alone. The other misses include one output limit. There were no request errors on retrieval. Only one of the 12 measured C4 streams reached the full output count.

Text, chat, tool calls and vision passed the automated probes. The reasoning reply omitted a reasoning channel. The context probe sent a repeated token description that the endpoint rejected. Audio and video remain unverified. Both ordinary generation loads produced eight usable pairs each, including overlap at four clients. The API returned no token traces for the 16 optional logprob requests. An independent reference and maintainer review are still needed for decode fidelity points.
