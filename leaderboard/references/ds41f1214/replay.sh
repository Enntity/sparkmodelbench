#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-only
# Run from the SparkModelBench root with a local snapshot and a new output directory.
set -euo pipefail
weights=$(realpath "$1")
mkdir "$2"
out=$(realpath "$2")
export PYTHONPATH="$PWD"
recipe=leaderboard/references/ds41f1214
cp "$recipe"/{reference.py,check.py,fit.py,assemble.py,numerical.py,storage.py,audit.py} "$out/"
mkdir "$out/upstream"
cp -L "$weights"/inference/{README.md,config.json,convert.py,engram.py,generate.py,image_processor.py,kernel.py,model.py,requirements.txt,run.sh,vision.py} "$out/upstream/"
mkdir -p "$out/weights/encoding"
# Resolve cache symlinks once, including the two large Engram tables.
cp -L "$weights"/{model.safetensors.index.json,tokenizer.json,tokenizer_config.json,config.json,chat_template.jinja} "$out/weights/"
cp -L "$weights/encoding/encoding.py" "$out/weights/encoding/"
mounts=()
for file in "$weights"/model-*.safetensors; do
    touch "$out/weights/$(basename "$file")"
    mounts+=(-v "$(realpath "$file"):/weights/$(basename "$file"):ro")
done
cd "$out"
rev=1589ebaad349c28fa53ee02584ff0b48c1728522
curl -fsSL "https://huggingface.co/api/models/deepseek-ai/DeepSeek-V4.1-Flash-1214/revision/$rev?blobs=true" -o hf.json
(cd "$weights" && sha256sum model-*.safetensors) > hashes
python3 check.py "$weights"
python3 fit.py
python3 - <<'PY'
import json
from pathlib import Path
from leaderboard import responses as r
from assemble import digest
bank=r.reference(r.DS1214)
Path("requests.json").write_text(json.dumps([q for q,_ in r.cases(r.DS1214)]))
assert json.loads(Path("verified.json").read_text())==bank["files"]
for f,h in bank["recipe_sha256"].items():
    assert digest(f)==h,f
PY
image='vllm/vllm-openai@sha256:24541db891c590e3a4022c7206c3ebb00e4be35442f54c20f2edf12eddfef4bf'
args=(--gpus all --network none
    --label "io.enntity.owner=${OWNER:-local}" --label io.enntity.job=ds41f1214-reference
    -v "$PWD:/job" -v "$out/weights:/weights:ro" "${mounts[@]}" -w /job
    -e PYTHONPATH=/job/upstream:/weights/encoding -e HF_HUB_OFFLINE=1
    -e TILELANG_CACHE_DIR=/job/tilecache -e PYTORCH_ALLOC_CONF=expandable_segments:True
    --entrypoint python3)
for script in storage.py numerical.py; do
    docker run --rm "${args[@]}" "$image" -u "$script"
done
for i in 1 2 3; do
    mode=plain
    if [[ "$i" == 1 ]]; then mode=trace; fi
    docker run --restart=no --cidfile "p$i.cid" "${args[@]}" "$image" -u reference.py "p$i.jsonl" "$mode"
    docker rm "$(cat "p$i.cid")"
done
docker run --rm "${args[@]}" "$image" -u audit.py p{1,2,3}.jsonl
python3 assemble.py
