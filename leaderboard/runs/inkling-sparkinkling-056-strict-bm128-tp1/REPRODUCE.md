# Reproduction

Use the public SparkInkling 0.5.6 engine image with the Strict launcher change. The pinned Atlas build has both expert prefill implementations. The launcher selects BM128 for Strict by setting `ATLAS_NO_INKLING2_MOE_BM256=1`. Spark mode, checkpoints, attention, context, prefix caching, draft verification, tool handling, prompt rendering and token budgets stay unchanged.

From the SparkInkling checkout at the revision in entry.json, first verify the original Thinking Machines checkpoint and incoai DFlash2 files. The measured recipe mounted that checkout’s `install/serve.py` over the existing image’s Python entry point. Set MODEL_PATH and DRAFT_PATH to the absolute local checkpoint and DFlash2 directories.

```sh
docker run --rm --network host --gpus device=0 --ipc host --memory 114g --shm-size 16g \
  --mount type=bind,src="$MODEL_PATH",dst=/model,readonly \
  --mount type=bind,src="$DRAFT_PATH",dst=/draft,readonly \
  --mount type=bind,src="$PWD/install/serve.py",dst=/opt/atlas/serve.py,readonly \
  -e MODEL_PATH=/model -e DRAFTER_PATH=/draft -e SPARKINKLING_MODE=strict \
  -e SPARKINKLING_DRAFTER=dflash2 -e SPARKINKLING_LOOPCD=off \
  -e SPARKINKLING_PROFILE=default -e SERVED_MODEL_NAME=inkling-2-mini-atlas \
  -e SPARKINKLING_TOOL_GUARD=stream -e SPARKINKLING_TOOL_GUARD_MAX_BYTES=1048576 \
  ghcr.io/enntity/atlas-sparkinkling@sha256:494da79240c3783c9a2297d2ecc9c1e489eab44c916756bb2083c7b1b451e3a3
```

The measurement retained the CUDA compilation cache across restarts. Model state was fresh. The release image’s install tree is 7912e49a6796c69db6f69e5f1d628ad0c273be61. Independently verify the exact flags and release pins in result.json. The machine ran on dynamic clocks with no competing inference.

Use SparkModelBench at 974ee636f9ad72a21b3c4ddd5400f4631ffa1002 with its pinned submodules. Set RUN to this receipt directory.

```sh
jq .execution "$RUN/result.json" > execution.json
jq .appliance "$RUN/result.json" > appliance.json
python3 run.py --protocol 6 --execution execution.json --metadata appliance.json \
  --base-url http://127.0.0.1:8895 --model inkling-2-mini-atlas \
  --capabilities Inkling-2-Mini --build-revision "$(jq -r .build_revision "$RUN/entry.json")" \
  --lanes decode prefill c4 quality needles fidelity concurrency --out runs/ink-bm128
```
