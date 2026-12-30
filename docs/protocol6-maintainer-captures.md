# Protocol 6 maintainer captures on December 30, 2026

The eight original submissions each included all 48 generation calls. Each call exhausted its output budget during reasoning. We repeated only the [generation check](protocol6.md#add-decode-fidelity-to-an-existing-run) with the corrected runner from [#281](https://github.com/Enntity/sparkmodelbench/pull/281). The files below are separate maintainer measurements. The original authors supplied the ranked workloads, apparatus descriptions and execution profiles. The original files and SHA256SUMS still describe their runs.

## How we measured

We used two independent 128 GB DGX Sparks, one server per device, TP1, with no other inference traffic on those devices. We passed each original result, appliance metadata, execution profile, build revision and model alias to the generation-only command. The runner reused that result’s challenge. It issued two ordinary batches and a traced batch for each load, with non-thinking requested throughout. The runner reached the isolated servers over a loopback tunnel. Its timings establish client overlap and do not replace any ranked timings.

We pinned the published weights, tokenizer files and auxiliary checkpoints. For offline Tessera launches we replaced remote auxiliary downloads with their local file arguments, keeping the original variants and scheduler settings. SHA-256 for the Linux ARM64 release binaries follows.

* Tortoise v0.1.41 `eb82907133a92a20fedac409a89c8e3b1637d752fa076a14db14d4572e965370`
* Tessera v0.8.25 `c62f58cc546b20f47b1ee2f2916ae28b6dfc65a0f1de699321e6cd85f20860b2`

## Candidate evidence

The counts describe pairs of eligible ordinary responses. The protocol checks for visible text, finish status, reasoning fields and overlap. It does not grade the correctness or usefulness of a reply. Refusals and planning prose can count as visible text. Each comparison still needs all eight stable reference traces for that load.

| Build and preset | Serial | Four clients | Usable candidate traces |
|---|---:|---:|---:|
| [Tortoise NemoChonk](../leaderboard/runs/nemochonk-nano-95b-a7b-tortoise-v0141/generation_supplement.json) | 8/8 | 8/8 | 0/16 |
| [Tortoise Qwen4](../leaderboard/runs/qwen4-35b-a3b-tortoise-v0141/generation_supplement.json) | 8/8 | 8/8 | 0/16 |
| [Tessera Inkling bit325](../leaderboard/runs/inkling-kindlingai-tessera-v0825-bit325-tp1/generation_supplement.json) | 8/8 | 8/8 | 16/16 |
| [Tessera NemoChonk](../leaderboard/runs/nemochonk-nano-95b-a7b-kindlingai-tessera-v0825-exlr8-dense-tp1/generation_supplement.json) | 5/8 | 5/8 | 8/16 |
| [Tessera Muse-Glimmer](../leaderboard/runs/muse-glimmer-1.5-30b-kindlingai-tessera-v0825-k3-tp1/generation_supplement.json) | 0/8 | 0/8 | 0/16 |
| [Tessera Qwen4 24 GB](../leaderboard/runs/qwen4-35b-a3b-kindlingai-tessera-v0825-v3-24g-tp1/generation_supplement.json) | 8/8 | 8/8 | 16/16 |
| [Tessera Qwen4 48 GB](../leaderboard/runs/qwen4-35b-a3b-kindlingai-tessera-v0825-v3-48g-tp1/generation_supplement.json) | 8/8 | 8/8 | 16/16 |
| [Projected Far Inkling](../leaderboard/runs/inkling-projected-far-b4580a1-tp1/generation_supplement.json) | 0/8 | 0/8 | 0/16 |

Tortoise returned ordinary text without token traces. One NemoChonk answer included planning prose in the visible channel. Several Tessera Inkling answers declined the task. We kept all responses. The ordinary comparisons use only the reference token boundaries.

Tessera NemoChonk returned reasoning on three short prompts in both ordinary passes at each load. Tessera Muse-Glimmer spent the full budget on reasoning throughout. Additional requests with alternative thinking controls were diagnostic only. Neither run qualifies for decode points. Increasing the budget, changing the prompts or dropping those prompts would change the comparison.

Tessera Qwen4 24 GB reported the same untuned machine warning as the original run. We used its disclosed 16 slots, FP8 KV, 2,097,152 cache tokens and 1,048,576 maximum length. The 48 GB variant used 5,242,880 cache tokens.

For Projected Far, two preliminary compiler runs outside the exact build wrapper produced the same different hash. We discarded those outputs from consideration. Two independent builds with the release’s pinned inputs and exact fixed-path compilation settings both returned `5069728f068c24047b763fd9550d8d4a08526464af77298a7878b39e411cd581`. Only the matching kernel ran. A cold startup stopped at the memory guard before serving. We repeated startup with the published target file cache handoff after loading. All 48 measured replies exhausted the budget during reasoning. This leaves both loads unmeasured.

A complete capture alone confers no points. See [the review procedure](protocol6.md#compare-ordinary-generation) for the independent baseline and digest checks required for credit.

## Independent comparisons

Each reference ran on a dedicated DGX Spark at TP1, with the original checkpoint tokenizer, BF16 compute and KV, four sequence slots, eager execution, no prefix cache and no speculative decoder. We used the same visible-v2 requests as each candidate, including its trial salt, with greedy decoding and the vLLM generation defaults for unspecified settings. Each run directory includes the reference responses in `generation_reference.json`. The separate [review hashes](../leaderboard/generation_reviews.json) bind each comparison to its candidate, entry and reference. Review confirms what we measured. Only a complete load can earn points.

| Candidate | Stable serial reference traces | Stable four-client reference traces |
|---|---:|---:|
| Tortoise Qwen4 0.1.41 | 4/8 | 1/8 |
| Tortoise Qwen4 0.1.42 | 4/8 | 2/8 |
| Tessera Qwen4 0.8.25, 24 GB | 4/8 | 1/8 |
| Tessera Qwen4 0.8.25, 48 GB | 4/8 | 1/8 |
| SparkQwen 0.9.3 Spark | 4/8 | 1/8 |
| SparkQwen 0.9.3 Strict | 4/8 | 1/8 |
| Tessera Inkling 0.8.25 bit325 | 0/8 | 0/8 |

We used vLLM 0.36.0, image `vllm/vllm-openai@sha256:9007d5ec6d68eaa46ce396b0c69fa260e970a7ac16be78e89d74c07ebba42fea` for both families.

* **Qwen4** used `Qwen/Qwen4-35B-A3B@c93e56b88723044caa5fb44d752795e41f7a0cc8` in BF16, with the qwen4 tokenizer and reasoning parser, language-only mode, 15,360 maximum tokens and 0.92 GPU memory utilization. All 288 calls returned visible text. The long prompts diverged across greedy repeats or the traced call. A separate test of batch-invariant execution stopped at startup because this build does not support it for PLE_SHORT_CONV_ATTN. No measurements used that setting.
* **Inkling** used `thinkingmachines/Inkling-2-Mini@b85c3cfa615fc413cc9af3379f491b963f3b586a` with its published NVFP4/MXFP8 weights, the inkling reasoning parser, default template reasoning effort 0.0, 16,384 maximum tokens and 0.84 GPU memory utilization. All 48 reference responses used their budgets for reasoning and returned no visible answer.

These loads remain unmeasured. The zero points reflect insufficient reference evidence. Repeating the candidate run cannot make the reference stable.

### NemoChonk reference compatibility

We tested the original `mistralai/NemoChonk-Nano-95B-A7B-Preview@001e8a39c5a0559a4da5683056bcc5547f0a2a18` weights with vLLM `0.36.0rc1.dev1139+g17d1fbeb2`, image `vllm/vllm-openai@sha256:44256a3158975a59cb083484ec24f18aefdac2e1ee7e31a2ae3b123e9fac75b1`. We used the Mistral tokenizer, config, load format and reasoning parser with a 16,384 token limit and 0.84 GPU memory utilization.

The compatibility check failed before reference collection. The native tokenizer rejected `chat_template_kwargs` with HTTP 400. A separate diagnostic with `reasoning_effort=none` also returned 400. The checkpoint accepts low, high or max. At low effort, both an ordinary call and a traced call spent all 64 tokens on reasoning. Substituting low effort would change the request. We excluded those diagnostics from scoring. The eligible Tortoise and SparkChonk responses remain available for a compatible independent reference.
