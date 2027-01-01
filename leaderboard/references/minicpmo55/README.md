# MiniCPM-o 5.5 text reference

This comparison uses the original BF16 language backbone of [OpenBMB MiniCPM-o 5.5](https://huggingface.co/openbmb/MiniCPM-o-5_5/tree/22e33b1e4e59ae15bf1ea925605e6c79917dfd32) on one NVIDIA GB10. It covers text only. Neither the candidate engine nor the candidate quantization is involved in reference generation.

## Text model

OpenBMB's [model initializer](https://huggingface.co/openbmb/MiniCPM-o-5_5/blob/22e33b1e4e59ae15bf1ea925605e6c79917dfd32/modeling_minicpmo.py#L135-L148) builds the language model from the parent's text settings. Its architecture is Qwen3_5MoeForCausalLM. The pinned vLLM image recognizes earlier MiniCPM-O multimodal wrappers, so the text endpoint loads this submodel directly. The [preparation script](prepare.py) checks the source files, removes the outer `llm.` namespace and copies every language tensor byte without conversion. It omits the vision, resampler, audio and speech modules. Normal text positions are used. The tokenizer loads through the generic fast backend with the original tokenizer.json and chat template. Check all prepared files against [the digests measured on the reference host](prepared.sha256).

Run from the repository root with Python 3.11 or later. Use a fresh directory with about 80 GiB free. Each source shard is verified before extraction. The text payload has 693 BF16 tensors totaling 69,319,976,192 bytes.

```sh
recipe=leaderboard/references/minicpmo55
python3 "$recipe/prepare.py" text
(cd text && sha256sum --check "../$recipe/prepared.sha256")
```

## Three cold starts

Use the launch in the [bank](../MiniCPM-o-5.5-answers-v3.json). All three starts use greedy requests with thinking enabled, one live sequence, no prefix caching, no drafter, eager execution, BF16 weights and BF16 KV. The 40,960-token reference window covers the comparison workloads. It does not measure the released model's full context. Use a dedicated machine and stop the container between starts. Each launch identifier is SHA-256 of the container ID without a newline.

```bash
set -euo pipefail
bank=leaderboard/references/MiniCPM-o-5.5-answers-v3.json
base=http://127.0.0.1:18888
mkdir captures
mapfile -t cmd < <(jq -r '.command[]' "$bank")
for i in 1 2 3; do
  cid=$(docker run -d --restart=no --network host --gpus device=0 \
    --security-opt no-new-privileges=true --shm-size 12g --memory 114g \
    --mount type=bind,src="$PWD/text",dst=/weights/mini,readonly \
    -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 -e VLLM_NO_USAGE_STATS=1 -e DO_NOT_TRACK=1 \
    --entrypoint "${cmd[0]}" "$(jq -r .image "$bank")" "${cmd[@]:1}")
  trap 'docker stop -t 60 "$cid"' EXIT
  printf %s "$cid" | sha256sum > "captures/launch-$i"
  for attempt in {1..360}; do
    curl -fs "$base/v1/models" > "captures/models-$i" && break
    sleep 2
  done
  jq -e '.data | any(.id=="baseline")' "captures/models-$i"
  flags=()
  if [[ $i == 1 ]]; then flags+=(--trace); fi
  python3 reference_answers.py MiniCPM-o-5.5 --base-url "$base" \
    "${flags[@]}" --out "captures/start-$i.jsonl"
  python3 - "captures/fidelity-$i.json" <<'PY'
import fidelity, json, sys
from leaderboard import policy
from pathlib import Path
out = Path(sys.argv[1])
summary, raw = fidelity.measure_fidelity("http://127.0.0.1:18888", "baseline", "",
    "fidelity_corpus.json", 40960, False, dict(skip_tokens=32, timeout_s=900))
with out.open("x") as f:
    json.dump(raw, f, allow_nan=False)
assert summary["supported"] and summary["long_32k"]["scored_tokens"]
policy.validate_nll(summary, out)
PY
  docker stop -t 60 "$cid"
  trap - EXIT
done
```

The [native template](https://huggingface.co/openbmb/MiniCPM-o-5_5/blob/22e33b1e4e59ae15bf1ea925605e6c79917dfd32/chat_template.jinja#L81-L90) emits the opening tag before generation and separates the reasoning from the final answer with `</think>` followed by two line feeds. On this raw reference endpoint the capture tool requires that delimiter exactly once. It preserves the entire suffix, including whitespace, and reconstructs it from complete generated tokens on the traced start. The candidate API supplies its own visible content. The candidate path and scorer receive no new stripping or normalization.

## Previous probe and pilot

The initial no-thinking pilot matched 6/8. It gave the wrong second Python value and the wrong lower stack item. That failed pass is excluded. In a separate diagnostic, enabling the checkpoint's thinking mode resolved both. The tasks, key, token budget and sampling controls were unchanged. Only new servers supplied the qualifying evidence.

The [earlier visible-v2 comparison](../../runs/minicpm-o-55-sparkomni-041-tp1/generation_reference.json) uses the original 0.4.1 candidate receipt and the no-thinking server. It measures stable free-form token prefixes on a different workload. For that reproduction use the same image and launch with the last argument set to `{"enable_thinking":false}`. Use a copy of the original submission from 974ee63 without later supplements. Run the command below with its path as RUN.

```sh
python3 -m leaderboard.protocol6 "$RUN" --base-url http://127.0.0.1:18888 \
  --model baseline --revision 'vLLM a2bcb5657a881a002e79d0adab3c6b5e39436121 BF16, openbmb/MiniCPM-o-5_5 22e33b1e4e59ae15bf1ea925605e6c79917dfd32, language backbone only, BF16 KV'
```

All eight traces qualified in each load. The candidate shared a mean fraction of 0.141113 of the stable reference prefixes at both loads. That metric is sensitive to wording. It is separate from the constrained answer check and from the short and 32K prompt comparisons. Never add points from both generation probes.

## SparkOmni 0.4.3 response supplement

The [answers](../../runs/minicpm-o-55-sparkomni-043-tp1/answers.json) came from a fresh instance of the [original native build and launch](../../runs/minicpm-o-55-sparkomni-043-tp1/REPRODUCE.md) on one idle DGX Spark. We rebuilt commit `cacf30202e0491443114d9ebb54fb2229f566940` with its pinned Glitter SDK, verified all 20 pack checksums at revision `b3c87b755764201af0e14510ec8c7854f6a66a8a` and checked MXFP8 prefill, Dense FP8 attention, DSpark-15 and eight banks at startup. The host used CUDA 13.0.88, driver 580.196.07 and sparkgov 0.1.3 balanced. No speed lanes were repeated.

Use a clean copy of the runner with the [original receipt directory](https://github.com/Enntity/sparkmodelbench/tree/1b4dde429f576fca7aca2bad6d1a36a7e3b1f2e4/leaderboard/runs/minicpm-o-55-sparkomni-043-tp1) before the supplement. Keep the earlier generation capture.

```sh
python3 verify_answers.py minicpm-o-55-sparkomni-043-tp1 --base-url http://127.0.0.1:18818
```

All 32 visible answers matched the same key with normal stops, including both overlapping four-client passes.
