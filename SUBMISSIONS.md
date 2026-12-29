# SparkModelBench submission rules

**New submissions can use [Protocol 6](docs/protocol6.md) or ranked Protocol 5 during the preview.** SparkIndex 2.3 stays the default. The [optional serving diagnostics](docs/protocol5-preview.md) contributed by Christopher Owen use a separate preview runner and do not count toward admission or scoring.

## Protocol 5 cutoff

Only measurements already admitted on main through [354160e](https://github.com/Enntity/sparkmodelbench/commit/354160e5683e963b9803ab30959783c06121c75d) retain their earlier protocol. The cutoff is admission, regardless of PR opening date. Pending submissions and new measurements require a **fresh ranked run of all submitted lanes** on one build and setup. Update from main, initialize the pinned submodules, use [run.py](README.md#run) in a fresh directory and include the complete bundle. Replace pending Protocol 4 bundles on your PR. Do not splice old lanes into a new receipt, edit a version field or use a preview report. Supplements to existing measurements may still document capabilities without changing performance evidence.

Use a fresh trial seed. Reuse it only for a declared matched comparison. General-purpose prefix caches, speculative decoding and cross-request reuse are allowed with disclosure. Benchmark detection, precomputed answers, benchmark-specific routing or shortcuts, priming with test answers and selecting seeds for favorable results are prohibited. Keep the workload and request controls intact.

Reviewers should verify the trial, suite revision, pinned tools and raw requests in `rigmark.json`. Investigate every duplicate-output warning and suspicious timing pattern before admission. A repeated answer warrants review and carries no automatic score penalty. The frozen `leaderboard/pre5_results.json` records only already published result hashes. Never add an exception to admit a pending submission.


We compare **the serving build people can run**. We welcome original engines, forks, wrappers, tuning profiles, patched engines and packaged distributions. Give the upstream team credit and identify what you changed. These rules apply to everyone, including Enntity.

## What qualifies

1. **Publish the measured build before submitting.** Provide either a versioned recipe with everything needed to build and launch it, or an obtainable versioned binary or image with its digest and launch instructions. A public binary is fine. Private builds, unreleased previews, missing overlays, invitation-only artifacts and promises to release later do not qualify.
2. **Point to exactly what ran.** A reader must be able to obtain the tested revision, patches, launch settings, model, tokenizer, draft weights and any conversions. Document license or download requirements. Link the exact package, not a project home, upstream-only checkout, run card, moving branch or same-name release on a different engine. If that build cannot be published, benchmark the available release and submit its own receipts.
3. **Show the lineage.** Keep a stable package identifier. Name the package publisher separately from the upstream engine and author or project. Identify the engine revision, forks, patches and their sources in the public recipe. Credit reused work, respect licenses and describe your own contribution accurately. Packaging and configuration are valid contributions. An engine change needs a distinct, clearly identified run.
4. **Disclose anything that changes the comparison.** Include hardware and topology, GPU clock policy, checkpoint and revision, target and cache precision, quantization, expert trimming, drafting, sampling overrides, thinking limits, cache policy and any difference between prompt scoring and generation. Record failed or incomplete lanes and known repeatability problems. Prompt NLL cannot validate a change that only runs during decode.
5. **Preserve the evidence.** Use the [current protocol](README.md) and its pinned tools. Add a new directory under `leaderboard/runs/<unique-slug>/`. Include the original `result.json`, `entry.json`, run card and supporting raw receipts, including any concurrency sweep, fidelity data and checksum manifest produced. Keep original results intact. Never replace earlier measurements, mix builds across lanes, hand-edit a score or delete failed tasks. Explain corrections in the metadata. Keep secrets and personal information out of the bundle.

## Protocol 6 evidence

Follow the [capture and review guide](docs/protocol6.md). Keep the existing ranked bundle, all four raw C4 files when run, and `generation.json`. Use the same configuration throughout. Disclose execution changes in the [execution profile](execution.example.json). A partial reference, unsupported API or unstable reference can leave a load unscored. Reference comparisons require separate maintainer review. Never edit `leaderboard/generation_reviews.json` to approve your own submission. Use [a generation-only supplement](docs/protocol6.md#add-decode-fidelity-to-an-existing-run) to add evidence to an existing entry in a separate PR. Establish the identical build and configuration. In 2.4, runs with both reviewed decode loads scored rank ahead of partial and unmeasured runs.

## Engine families and ranking

Each engine family gets **one ranked row per model and hardware tier**. We select the highest exact SparkIndex among qualifying runs separately for All engines and Official weights. Full features is a badge and ranks nothing. Exact ties within a family favor the later test date, then the greater run ID. Every valid run keeps its score, credit and receipts. Expand the representative row or show other runs to compare configurations. Only representatives earn ranks, medals and performance awards.

- Versions, presets, clocks, context sizes, KV settings, quantizations and weight suppliers stay together. Changing a package name, publisher, repository or wrapper alone cannot create another place. For example, ArcFlash Sprint, Turbo and Quality compete for one place.
- An independently maintained fork can qualify as a separate family. Link the upstream revision and document substantive implementation changes and how to obtain the fork. Shared upstream code alone does not settle family identity.
- Maintainers may approve **at most two rows** when a family offers distinct, reproducible performance and strict modes with materially different precision guarantees. Show the launch settings and serving paths for both. The strict representative must run its checkpoint unmodified (`badges.unchanged`). The other comes from the performance runs that do not. A preset name or a second quant alone is insufficient. The same rules apply to Enntity.
- Use a stable package ID. Describe any requested distinction in the PR. Leave [the registry](leaderboard/engine_families.json) to maintainers. New package IDs get provisional groupings in local builds until reviewed. Grouping applies to all historical runs and leaves SparkIndex 2.3 scoring and its package references intact.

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

## Feature support

**All engines** accepts specialized builds. Disclose what the benchmarked configuration actually serves. **Full features** requires verified support for every capability of the original model. **Official weights** independently requires the model maker’s own release, [run unmodified](README.md#serving-precision). Somebody else’s quant shows its publisher and ranks under All engines. A build can qualify for either, both or neither. Always disclose missing features, including on official weights. All engines and Official weights each rank the best qualifying run per engine family and approved mode within a model and hardware tier. These checks leave the default SparkIndex 2.3 rankings unchanged. Only confirmed restrictions reduce the feature component of the [2.4 preview](README.md#sparkindex-24-preview).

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

### Record checks for new measurements

For every new or replaced measurement, record a check for each applicable scoring feature (vision, tools, reasoning and context) or disclose its restriction. Use the command below with the exact benchmarked setup. A recorded timeout or inconclusive response meets the attempt requirement and earns no verification. A skipped probe needs a documented restriction or a supplement. A recorded context limit below native documents the reduction. Explain partial support in the notes. Reviewers should reconcile claims against the flags and receipts, including any repeated failures.

PR validation compares changed result files with the base revision. Run `python3 leaderboard/build.py --check --evidence-since origin/main` after staging new results. Existing measurements need no retroactive probe. A supplement for the same build and configuration can update the preview without changing 2.3.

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

Existing runs may add evidence without changing their 2.3 scores. Use the same command with `--supplement-result PATH/TO/result.json` and a fresh `--out` directory. Preserve the original receipt and checksums. Prove that the reproduced build and configuration are identical, including the original engine commit, image digest or equivalent reproducible build evidence for historical receipts. The reviewer must reconcile the supplied package revision with the historical recipe and receipt before approval. Otherwise submit a fresh run. Historical backfill uses recorded text completion gates, successful tool exchanges, declared limits and [reviewed disclosures](leaderboard/historical_features.json). A reported feature alone never qualifies.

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
- [ ] Check family lineage across existing packages, including different publishers. Assign each new package in `leaderboard/engine_families.json` before publication. Only maintainers may approve family assignments or precision mode splits. Rebuild and run `python3 leaderboard/build.py --check --require-families`. Verify representatives under all three filters and confirm grouping alone leaves scores intact.
- [ ] Verify the publisher, base engine, upstream credit, distinct package ID, and version. Check all disclosures above against the actual serving paths. Do not give an automated community run Enntity verification. Apply the same standard to house entries.
- [ ] Match capability disclosures against the trusted original-model profile, launch command and actual endpoint. Treat unknowns as unverified. Review any probe receipt with `python3 -m leaderboard.capabilities leaderboard/runs/<slug>` from trusted code. Compare requests and responses, including supplements, and confirm model identity, configuration and absence of restarts. Never run submitter-supplied checks. Reject attempts to change profiles or approve one’s own evidence.
- [ ] Only maintainers may add the printed run ID and review digest to [capability_reviews.json](leaderboard/capability_reviews.json) after checking the evidence. The digest binds the entry, reference profile, exact result hash, release and probe data. Record the review on the PR. The builder replays standard checks offline. Review changes again if any evidence changes. Missing feature evidence excludes a run from Full features. Assess Official weights separately using the checkpoint, its publisher, serving math and KV evidence. A known limitation must remain visible.
- [ ] For generation supplements, verify the same build and configuration and unchanged original files. [Collect the matched reference and review the digest](docs/protocol6.md#compare-ordinary-generation) from trusted code. Confirm both load statuses, preview representatives and unchanged 2.3 standings after rebuilding.
- [ ] Check the raw bundle, supplied checksum manifest, protocol and upstream pins, all lane results, task counts, clock settings, quality and precision evidence. Investigate inconsistent repeat runs and material anomalies. Preserve the original bundles and history. Check the submission does not change policy, grader or historical exceptions to qualify itself.
- [ ] Run the checks above, inspect score and ranking changes and confirm CI on the reviewed revision. A green validator verifies structure. It cannot establish artifact availability or equivalence. Recheck after any push.
- [ ] **Hold submissions with missing, private, mismatched or unverifiable builds.** Explain the specific issue and request the exact public release or a new run of the downloadable build. Escalate unresolved questions to maintainers. Do not infer misconduct from a mismatch.
- [ ] After publication check the deployed data, visible upstream credit, download target, feature labels, category eligibility, receipt links and scores.

## Existing measurements

A generation supplement preserves the original receipts and 2.3 standings. The maintainer inventory in [historical_builds.json](leaderboard/historical_builds.json) binds the existing run ID and original result digest to its recorded base and access. A missing historical base means no separate upstream was established in the review. `legacy` retains existing source information without certifying the release. `reference` points to supporting notes only. Private, unreleased or unavailable builds have no download action anywhere on the board. Report a broken or mismatched build so maintainers can suppress its link pending review.

Do not add new exceptions. Restore a withheld link only after a maintainer matches the exact published build to the original receipt. Submit a different build as a new measurement.
