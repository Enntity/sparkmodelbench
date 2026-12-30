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
