# Protocol 5 preview

[Quality and serving details](https://enntity.github.io/sparkmodelbench/#preview) shows experimental measurements above the ranked results. New ranked measurements use [Protocol 6](protocol6.md) and SparkIndex 2.3. The separate 17-lane preview predates the ranked release. Its experimental receipts cannot be submitted for ranking. These reports add no points, penalties, eligibility requirements, reference speeds or tie-breakers. Missing reports have no effect. Christopher Owen contributed the workloads in [#206](https://github.com/Enntity/sparkmodelbench/pull/206).

## Run a diagnostic

Use a dedicated endpoint and a fresh output directory. Initialize the pinned submodules with `git submodule update --init --recursive`. Use the same prerequisites as the [standard runner](../README.md) and set `OPENAI_API_KEY` only for an endpoint you trust.

```sh
python3 screen_preview.py --base-url http://localhost:8000 --model MODEL \
  --context 32768 --portable --out runs/screen
```

The short screen schedules mixed arrivals at 0.25, 0.75 and 1.5 requests/s for 24 seconds each after 3 seconds of warmup. It also checks repeatability, runs paired short probes at 4, 8 and 16 background streams with and without a 16K prompt, then checks sampling. Requests can extend well beyond the arrival window. A slow or single-slot server can take many minutes. These small samples expose failure modes. Use longer repeated trials before comparing tails.

For the full-length workload, fill out `appliance.json` from `upstream/rigmark/metadata.example.json` and select lanes explicitly. The complete 17-lane run includes very large context and cache tests.

```sh
python3 run_preview.py --base-url http://localhost:8000 --model MODEL \
  --metadata appliance.json --out runs/p5 --lanes pacing determinism sampling --rate 0.75
python3 run_preview.py --base-url http://localhost:8000 --model MODEL \
  --metadata appliance.json --out runs/control --lanes prefill_stall --streams 8 --control
python3 run_preview.py --base-url http://localhost:8000 --model MODEL \
  --metadata appliance.json --out runs/stall --lanes prefill_stall --streams 8
```

See `python3 run_preview.py --help` for groups and [preview.json](../preview.json) for budgets. The groups cover correctness, agents, smoothness, concurrency, context and API compatibility. Use `--portable` consistently when the server rejects extended chat fields. Portable sampling omits the seed for non-greedy generation. Record launch flags, context, cache state, slots, model, build, clocks and competing load.

## Interpret the measurements

- **Mixed arrivals** use a seeded Poisson schedule. Gaps measure time between client-visible streamed text chunks, which can contain multiple tokens. On target requires a completed request, first text within 1 s for short prompts or 3 s for long ones, and p99 gap at most 60 ms when measurable. A length stop counts as completion. Reasoning counts as text. Check visible answers and failures alongside the timing.
- **Repeatability** checks exact output under repeated requests, changed batch composition and prefix reuse at temperature zero. Inspect reasoning and final answers separately. Unverified cache reuse and truncated answers limit what can be concluded. Identical output alone says nothing about task success.
- **Interference** compares the wait for a short request against a matching baseline with no long prompt. Check slot saturation, valid repeats, probe coverage and cold-cache evidence first. Time waiting for a free slot can dominate both measurements.
- **Sampling** measures throughput with non-greedy generation. Match settings and output lengths before comparing it with greedy decode.

## Publish a report

```sh
python3 preview_report.py runs/screen --id my-build-screen --build 'Engine, version, model, hardware' \
  --revision "$(git rev-parse HEAD)" --note 'Launch settings, coverage and limitations'
python3 leaderboard/build.py
```

Review the summary and settings in `site/data/preview/` for sensitive data and missing trials. Keep raw endpoint logs private. Include evidence for reviewers and disclose partial runs. The board displays the four diagnostic lanes above. Full runs also show selected measurements for the other lanes. Raw outputs stay in the local result bundle. Only use `--run` for an existing Protocol 4 ID with the same verified build, hardware and settings. Otherwise the report appears only in the separate panel. Never put preview results in `leaderboard/runs/`.
