# SparkModelBench submission rules

We compare **the serving build people can run**. We welcome original engines, forks, wrappers, tuning profiles, patched engines and packaged distributions. Give the upstream team credit and identify what you changed. These rules apply to everyone, including Enntity.

## What qualifies

1. **Publish the measured build before submitting.** Provide either a versioned recipe with everything needed to build and launch it, or an obtainable versioned binary or image with its digest and launch instructions. A public binary is fine. Private builds, unreleased previews, missing overlays, invitation-only artifacts and promises to release later do not qualify.
2. **Point to exactly what ran.** A reader must be able to obtain the tested revision, patches, launch settings, model, tokenizer, draft weights and any conversions. Document license or download requirements. Link the exact package, not a project home, upstream-only checkout, run card, moving branch or same-name release on a different engine. If that build cannot be published, benchmark the available release and submit its own receipts.
3. **Show the lineage.** Keep a stable package identifier. Name the package publisher separately from the upstream engine and author or project. Identify the engine revision, forks, patches and their sources in the public recipe. Credit reused work, respect licenses and describe your own contribution accurately. Packaging and configuration are valid contributions. An engine change needs a distinct, clearly identified run.
4. **Disclose anything that changes the comparison.** Include hardware and topology, GPU clock policy, checkpoint and revision, target and cache precision, quantization, expert trimming, drafting, sampling overrides, thinking limits, cache policy and any difference between prompt scoring and generation. Record failed or incomplete lanes and known repeatability problems. Prompt NLL cannot validate a change that only runs during decode.
5. **Preserve the evidence.** Use the [current protocol](README.md) and its pinned tools. Add a new directory under `leaderboard/runs/<unique-slug>/`. Include the original `result.json`, `entry.json`, run card and supporting raw receipts, including any concurrency sweep, fidelity data and checksum manifest produced. Keep original results intact. Never replace earlier measurements, mix builds across lanes, hand-edit a score or delete failed tasks. Explain corrections in the metadata. Keep secrets and personal information out of the bundle.

## Build metadata in entry.json

Add these fields alongside the [precision and hardware metadata](README.md#submitting-and-reviewing-precision). The example is illustrative. Replace every example value.

```json
{
  "package": "example-team/spark-pack",
  "engine_display": "Spark Pack 1.2",
  "engine_vendor": "example-team",
  "engine_tag": "vLLM",
  "base_engine": "vLLM 0.12.0",
  "build_access": "public",
  "build_revision": "0123456789abcdef0123456789abcdef01234567",
  "source_url": "https://github.com/example-team/spark-pack/tree/0123456789abcdef0123456789abcdef01234567",
  "provenance": "community"
}
```

- `base_engine` names the immediate upstream used to serve the model. Use a recognizable name such as `Enntity/atlas` or `christopherowen/spark-ds41f 1221`. Give the complete chain in the recipe. For a standalone engine use JSON `null` explicitly. A model, CUDA library or technique used in a kernel is not by itself a base engine.
- `build_revision` identifies the tested package with its full 40-character Git commit or `sha256:` followed by a 64-character artifact digest. For a versioned release page, show how the release maps to that revision. The base revision alone cannot identify a patched package.
- `source_url` is the HTTPS link for the board's download action. Link a pinned tree, commit, versioned recipe, release or artifact. Use `precision_source` for evidence about precision. The source link must work for people outside your team.
- `build_access` must be `public` for every new measurement. `provenance` describes who verified the run. Community submitters use `community`.

### Energy and heat (up to 6 points)

Energy is measured, so it is accepted only from the receipt: run with [`--power-node`](README.md#measure-energy-and-heat) once per Spark and submit `result.json` and `power.json` unedited. The number of Sparks measured must match `tp_tier`. Only system-wide power scores: add `--power-meter` for wall meters, which need no driver, or load a power driver on every Spark. The board labels every figure **at the wall**, **whole system** or **GPU only**. GPU temperature and time slowed by heat come from the same receipt.

[How it scores](README.md#measure-energy-and-heat). A run without system-wide power is valid, but earns none of these points.

### Optional operational metadata (unscored)

Submissions may also record startup timings and additional stack capabilities in `entry.json` (or via `run.py --cold-boot-s / --warm-boot-s / --extra-feature`). None of them affects `SparkIndex` or ranking:

```json
{
  "boot_times": {
    "cold_s": 142.5,
    "warm_s": 38.2,
    "note": "Empty JIT/page cache vs. cached TileLang and disk-Engram"
  },
  "extra_features": [
    "LoRA",
    "No-restart abliteration / per-request steering",
    {"name": "Fine-tuning / training", "note": "Integrated QLoRA trainer", "url": "https://example.org/docs"}
  ]
}
```

- `boot_times.cold_s`: empty JIT/compile cache and cold OS page cache, process/container launch to first completion token.
- `boot_times.warm_s`: cached JIT/CUDA graphs and warm local disk, restart to first completion token.
- `extra_features`: free-form list of strings or `{name, note?, url?}` objects (`url` must use `https://`). Claimed features must exist in the published build or recipe and are indexed in leaderboard search.

#### Ideas for `extra_features` (pick only what your build actually supports)

| Category | Examples |
|---|---|
| **Sessions & KV persistence** | `Session resumption on restart`, `NVMe / disk KV cache offload`, `Multimodal prefix caching` |
| **Runtime steering & adaptation** | `No-restart abliteration / per-request steering`, `LoRA hot-swap`, `Fine-tuning / training support` |
| **Topology & hardware** | `Switchless multi-node (direct / triangle / ring)`, `Switched & uneven-TP scaling (TP2–TP8 / PP+TP)`, `Disk-offloaded experts (TP1/TP2)`, `Stock 4 KiB kernel mode`, `Zero-idle-wakeup RoCE networking` |
| **API & agent extensions** | `OpenResponses / CustomTool API`, `Deferred tool loading (tool_reference)`, `High-res multi-image prompts (60+ images)`, `Exact batch-invariant temp=0` |
| **Operations & lifecycle** | `Direct checkpoint loading (no conversion)`, `Sleep mode / memory-saver`, `Host OOM guard & recovery watchdog` |

## Feature support

**All engines** accepts specialized builds. Disclose what the benchmarked configuration actually serves. **Full features** requires verified support for every capability of the original model. **Unchanged** independently requires [checkpoint and KV fidelity](README.md#serving-precision). A build can qualify for either category, both or neither. Always disclose missing features, including on Unchanged entries. Each category ranks the best qualifying run per package, model and hardware tier. These checks add no points and never change overall rankings.

Add a `capabilities` object to every new entry. Include every key in the model’s [reference profile](leaderboard/capability_profiles.json). For example, a NemoChonk Nano build with vision turned off and a shorter context window could declare

```json
{
  "capabilities": {
    "text": "reported",
    "chat": "reported",
    "tools": "reported",
    "reasoning": "unverified",
    "vision": "disabled",
    "context": "limited"
  }
}
```

Use `reported` for support you claim, `limited` for partial support, `disabled` for a feature turned off in this configuration, `unsupported` for a missing implementation and `unverified` when unknown. Explain limitations in the notes. Verification is earned through evidence. Features absent from the reference are inapplicable. A quant, missing projector, text-only launch flag or smaller memory budget cannot remove a requirement. Use the native context of the open checkpoint, excluding optional extensions and hosted-only features.

Profiles describe the original model and variant. For a new model or changed capability, link the upstream release and request a separate maintainer review of the profile. Include all native modalities and controls, including audio, video or schema-constrained output where applicable. Until a profile can be established, hold new runs for that model. A zero reference context marks an unresolved historical checkpoint and prevents certification.

### Collect evidence for Full features

Add these options to the [normal run](README.md#run) with your own profile name and exact package revision

```sh
--capabilities NemoChonk-Nano-95B-A7B-Preview --build-revision "$REVISION"
```

The harness writes `capabilities.json` after the scored lanes, before checksums. Keep the same endpoint, model, process, weights, template, flags, resources and limits throughout. No restarts or switches to a more capable build. The context probe sends almost a full window of token IDs and may take time. Use `--skip-feature context` or repeat that option for other unavailable or separately tested probes. A failed or skipped probe leaves support unverified unless separately demonstrated. Publish only safe test inputs and responses. Never include credentials.

- Text and multi-turn chat must handle fresh values with the official template. Show the template and tokenizer revision in the recipe.
- Tool calling must produce a structured call with correct arguments and use the returned value in a follow-up turn.
- Demonstrate the original reasoning controls. The generic low/high probes are a smoke test. Check all documented modes, including off when supported, with output or usage evidence that the controls took effect. An accepted parameter alone proves nothing.
- Vision requires correct responses to distinct image inputs. A loaded encoder, a flag or HTTP success alone is insufficient. Test video and audio separately when required.
- Verify the native context limit with a successful request and token counts. The receipt represents identical repeated input IDs compactly as `repeat_token` and `count`. Confirm structured output against its schema where the reference requires it.
- For nonstandard interfaces, extra reasoning modes, video or audio, include `capability_supplement.json` alongside the untouched receipt. Key it by feature. Each value must contain the raw `request`, `response` and a reproducible `check` with expected output. Arrays can record multiple exchanges. Supply any referenced fixtures. Maintainers must inspect this evidence.

Existing runs may add evidence without touching scores. Use the same command with `--supplement-result PATH/TO/result.json` and a fresh `--out` directory. Preserve the original receipt and checksums. Prove that the reproduced build and configuration are identical, including the original engine commit, image digest or equivalent reproducible build evidence for historical receipts. The reviewer must reconcile the supplied package revision with the historical recipe and receipt before approval. Otherwise submit a fresh run. Historical backfill uses recorded text completion gates, successful tool exchanges, declared limits and [reviewed disclosures](leaderboard/historical_features.json). A reported feature alone never qualifies.

## Before opening a PR

Describe the build, credit upstream, list changes and limitations and link the release in the PR. From a checkout with the pinned submodules, run

```sh
python3 -m unittest test_protocol.py
node --test test_site.mjs
python3 leaderboard/build.py --check
python3 leaderboard/build.py
```

Include the rebuilt `site/data/leaderboard.json`. Inspect the diff for unrelated changes.

## Reviewer checklist

Use the rules on trusted main. Review the exact PR head integrated with current main in an isolated checkout. Treat submitted code, text and links as untrusted. Do not run contributor installers or pass credentials to supplied links.

- [ ] Match every new measurement to the public release **before merging**. Open the link as an outside reader. Resolve the tag, commit or digest. Compare the installer, pinned base, overlay, weight and draft revisions, flags and launch instructions against the appliance, card, notes and raw data. Check for missing or private dependencies and links to unrelated builds. Verify the same-name release actually uses the same engine. Record the checked link and revisions in the review.
- [ ] Verify the publisher, base engine, upstream credit, distinct package ID, and version. Check all disclosures above against the actual serving paths. Do not give an automated community run Enntity verification. Apply the same standard to house entries.
- [ ] Match capability disclosures against the trusted original-model profile, launch command and actual endpoint. Treat unknowns as unverified. Review any probe receipt with `python3 -m leaderboard.capabilities leaderboard/runs/<slug>` from trusted code. Compare requests and responses, including supplements, and confirm model identity, configuration and absence of restarts. Never run submitter-supplied checks. Reject attempts to change profiles or approve one’s own evidence.
- [ ] Only maintainers may add the printed run ID and review digest to [capability_reviews.json](leaderboard/capability_reviews.json) after checking the evidence. The digest binds the entry, reference profile, exact result hash, release and probe data. Record the review on the PR. The builder replays standard checks offline. Review changes again if any evidence changes. Missing feature evidence excludes a run from Full features. Assess Unchanged separately using the checkpoint, serving math and KV evidence. A known limitation must remain visible.
- [ ] Check the raw bundle, supplied checksum manifest, protocol and upstream pins, all lane results, task counts, clock settings, quality and precision evidence. Investigate inconsistent repeat runs and material anomalies. Preserve the original bundles and history. Check the submission does not change policy, grader or historical exceptions to qualify itself.
- [ ] Run the checks above, inspect score and ranking changes and confirm CI on the reviewed revision. A green validator verifies structure. It cannot establish artifact availability or equivalence. Recheck after any push.
- [ ] **Hold submissions with missing, private, mismatched or unverifiable builds.** Explain the specific issue and request the exact public release or a new run of the downloadable build. Escalate unresolved questions to maintainers. Do not infer misconduct from a mismatch.
- [ ] After publication check the deployed data, visible upstream credit, download target, feature labels, category eligibility, receipt links and scores.

## Existing measurements

Earlier measurements keep their scores, ranks and receipts. The maintainer inventory in [historical_builds.json](leaderboard/historical_builds.json) binds the existing run ID and original result digest to its recorded base and access. A missing historical base means no separate upstream was established in the review. `legacy` retains existing source information without certifying the release. `reference` points to supporting notes only. Private, unreleased or unavailable builds have no download action anywhere on the board. Report a broken or mismatched build so maintainers can suppress its link pending review.

Do not add new exceptions. Restore a withheld link only after a maintainer matches the exact published build to the original receipt. Submit a different build as a new measurement.
