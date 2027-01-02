# DeepSeek-V4.1-Flash-1214 decode reference

This text-only reference uses [DeepSeek’s 1214 release](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/tree/1589ebaad349c28fa53ee02584ff0b48c1728522) and the publisher’s [inference implementation](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/tree/1589ebaad349c28fa53ee02584ff0b48c1728522/inference). The [answer bank](../DeepSeek-V4.1-Flash-1214-answers-v3.json) covers eight fixed Protocol 6 text prompts. It contains no speed measurements or candidate scores. The older BeastLlama Phase 17 submission predates 1214 and is excluded.

## Configuration

Each launch uses one NVIDIA GB10, batch size one, a 16,384-token window and greedy decoding. DeepSeek’s original `encoding.py` renders the user message in `chat` mode. Candidates receive `chat_template_kwargs.enable_thinking=false`. The limit is 3,072 new tokens. Only the original end token, ID 1, counts as a normal stop. No prompt cache, drafter, vision input, grammar, answer key or candidate server participates in generation. The pinned vLLM container supplies PyTorch and TileLang. DeepSeek's Python model runs directly without an HTTP adapter.

The two physical machines used the same image, inputs and driver. Each verified all 48 safetensors shards (510,296,712,944 bytes) against the release's LFS SHA-256 values. The manifest also checks the Git blob IDs of the code, tokenizer, template, configuration and weight index. We supplied the pinned inference directory separately because it was absent from the local snapshot. The tokenizer emitted a Transformers configuration warning about the model type. The fast tokenizer loaded all 129,280 IDs and passed the publisher's compressed vocabulary size check.

## Changes for GB10

* [reference.py](reference.py) loads the original dense tensors. It follows DeepSeek's single-rank `convert.py` handling of `wo_a` and interprets packed expert weights as FP4. It skips vision and unused speculative layers. The 40 text layers, native FP8 and MXFP4 formats, original scales, KV quantization, gate, expert ordering and hyper-connections come from the publisher.
* To keep the working set within unified memory, the loader gathers Engram rows by their original hash IDs, restores their order, and reads the routed experts selected by the original gate. A single reusable expert receives their weight and scale bytes in turn. [storage.py](storage.py) checked repeated and boundary Engram IDs and seven expert calls across six distinct experts against direct safetensors reads. The sampled bytes and BF16 results matched exactly.
* The original sparse attention launch requested 141,312 bytes of shared memory and failed on GB10. [fit.py](fit.py) processes 16 independent heads per call, with 64 threads and one pipeline stage. The 64-key tiles, masking, sink and reduction logic are unchanged. [numerical.py](numerical.py) compares the result against a separate FP32 calculation with 51, 76, 128, 179 and 640 keys. Maximum relative L2 error was 0.001971 rounded up. This checks the port on sampled data. It does not establish bitwise equality to a different GPU architecture.

## Capture and replay

A two-case pilot matched the Python and stack keys. It is excluded. The three qualifying processes consumed the same eight requests in order. The traced and first ordinary processes ran independently on separate Sparks with overlapping wall time. The second ordinary process started fresh after the traced process exited. No process reused model state. Only the traced process recorded visible token bytes and log probabilities, computed from its actual FP32 output logits. Each launch ID is the SHA-256 of its container ID without a newline.

Use a complete local snapshot at the pinned revision including `inference/` and `encoding/`, Docker with NVIDIA GPU access, Python 3.11+ and a new output directory. From the repository root, run

```bash
bash leaderboard/references/ds41f1214/replay.sh "$SNAPSHOT" "$OUTPUT"
```

The script fetches the file manifest and runs the checks before inference. It can run the three fresh processes sequentially on one GB10. [audit.py](audit.py) regenerates the encoded prompts and decodes the saved output IDs. [assemble.py](assemble.py) requires the independently computed keys, stop IDs, matching prompt digests and identical generated token sequences across all starts. It then calls SparkModelBench’s standard bank validator. Fresh container IDs change the complete file hash.

For an existing 1214 entry, serve the original candidate configuration and run `python3 verify_answers.py "$SLUG" --base-url "$URL"`. Review the new receipt separately. Existing runs and their scores are unchanged by the reference alone.

The publisher’s [MIT notice](LICENSE-DeepSeek) applies to the upstream code and adapted portions.
