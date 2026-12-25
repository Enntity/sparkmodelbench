#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Render a SparkModelBench result grouped by capability without querying the endpoint."""
import argparse
import json
from pathlib import Path
from statistics import median

from lanes import GROUPS
from lanes.context.prefill import verified_cold


def number(value):
    return "—" if value is None else f"{value:,.2f}"


def pct(value):
    return "—" if value is None else f"{value * 100:.1f}%"


def _render_lane(lane, result):
    lanes = result["lanes"]
    lines = []
    if lane == "fidelity":
        fid = lanes["fidelity"]
        lines.extend(["### Enntity · prompt NLL", "",
                      "Compare matching buckets and tokenizers. Lower NLL means higher geometric mean "
                      "probability on these tokens. Prompt logprobs cannot establish decode parity.", ""])
        if not fid.get("supported"):
            lines.extend([f"Unsupported: {fid.get('reason', 'unknown')}.", ""])
        else:
            lines.extend(["| Bucket | Scored tokens | Mean NLL (nats) | Perplexity | Non-finite | Seconds |",
                          "|---|---:|---:|---:|---:|---:|"])
            overall = "Overall" if (fid.get("long_32k") or {}).get("mean_nll") is not None else "Overall (short only)"
            for label, key in (("Short mix", "short"), ("Long 32K doc", "long_32k"), (overall, "overall")):
                row = fid.get(key)
                if not row:
                    continue
                if "skip" in row:
                    lines.append(f"| {label} | — | — | — | — | skipped ({row['skip']}) |")
                elif "error" in row:
                    lines.append(f"| {label} | — | — | — | — | error ({row['error']}) |")
                else:
                    nll_s = f"{row['mean_nll']:.5f}" if row.get("mean_nll") is not None else "—"
                    lines.append(f"| {label} | {row.get('scored_tokens', 0):,} | {nll_s} | "
                                 f"{number(row.get('ppl'))} | {row.get('non_finite', 0)} | {number(row.get('wall_s'))} |")
            lines.append("")
    elif lane == "determinism":
        det = lanes["determinism"]
        lines.extend(["### Batch-invariance & temp=0 determinism", "",
                      f"The same prompts at temperature 0, compared character by character. Batch size: **{det.get('batch_size')}**.", "",
                      "| Compared with the first reply | Same | Reasoning changed | Answer changed | Unverified | Failed |",
                      "|---|---:|---:|---:|---:|---:|"])
        for check, label in (("repeat", "Sent again"), ("batch", "Inside a busy batch"), ("prefix", "Read from the prefix cache")):
            row = (det.get("outcomes") or {}).get(check) or {}
            lines.append(f"| {label} | " + " | ".join(str(row.get(k, "—")) for k in (
                "same", "reasoning changed", "answer changed", "unverified", "failed")) + " |")
        lines.extend(["", "Unverified: the engine's own counters do not show whether its cache was used.", ""])
    elif lane == "sampling":
        smp = lanes["sampling"]
        lines.extend(["### Stock sampling (temp=1.0, top_p=1.0)", "",
                      f"Temp=0 repeats its reply: **{smp.get('temp0_repeats')}** · Sampled diverse: **{smp.get('sampled_diverse')}** "
                      f"· Single-stream decode: **{number(smp.get('decode_tokens_s'))} tok/s** "
                      f"· Stream gap p99: **{number(smp.get('gap_p99_ms'))} ms**.", ""])
        if smp.get("concurrency"):
            lines.extend(["| Sampled concurrency | Aggregate tok/s | Stream gap p99 (ms) | Fairness |", "|---:|---:|---:|---:|"])
            for lvl, row in smp["concurrency"].items():
                lines.append(f"| {lvl} | {number(row.get('aggregate_tokens_s'))} | "
                             f"{number(row.get('gap_p99_ms'))} | {number(row.get('fairness'))} |")
            lines.append("")
    elif lane == "bos_sink":
        snk = lanes["bos_sink"]
        lines.extend(["### DeepSeek-V4.1 BOS sink (unscored)", ""])
        if "skip" in snk:
            lines.extend([f"Skipped: {snk['skip']}.", ""])
        else:
            part = lambda name: f"**{snk[name]['broken']}/{snk[name]['replies']}**"
            lines.extend([f"Short replies that broke off into noise: **{snk['broken']}/{snk['replies']}** "
                          f"(temperature 0: {part('greedy')} · thinking off: {part('thinking_off')} · thinking on: {part('thinking_on')}). "
                          + (f"{snk['errors']} requests failed. " if snk["errors"] else "")
                          + ("" if snk["evidence"] == "logprobs" else "The server gave no logprobs, so only visible damage was counted. ")
                          + "The model itself does this; some engines correct it.", ""])
    elif lane == "quality":
        lines.extend(["### RigMark Quality · task completion", "", "| Task | Checks passed | Finished | Seconds | Output tokens |",
                      "|---|---|---|---:|---:|"])
        for task, row in lanes["quality"].items():
            lines.append(f"| {task} | {row['passed']} | {row['finished']} | {number(row['wall_s'])} | "
                         f"{row['tokens'] if row['tokens'] is not None else '—'} |")
        lines.append("")
    elif lane == "computer_use":
        cu = lanes["computer_use"]
        res = cu.get("resolution") or [1920, 1080]
        lines.extend(["### Computer use", "",
                      f"Resolution: **{res[0]}×{res[1]}** · Overall: **{cu.get('passed', 0)}/{cu.get('total', 0)}** "
                      f"({pct(cu.get('pass_rate'))}) in {number(cu.get('wall_s'))} s.", "",
                      "| Track | Passed | Notes |",
                      "|---|---:|---|",
                      f"| UI grounding | {cu.get('grounding_passed', 0)}/{cu.get('grounding_total', 0)} | Single-frame pixel grounding |",
                      f"| Multi-step GUI agent | {cu.get('agent_passed', 0)}/{cu.get('agent_total', 0)} | Multi-turn screenshot + tool-call loop ({number(cu.get('agent_median_wall_s'))} s median) |",
                      f"| Concurrent vision | {cu.get('concurrent_passed', 0)}/{cu.get('concurrent_total', 0)} | {number(cu.get('concurrent_images_s'))} img/s ({number(cu.get('concurrent_wall_s'))} s) |",
                      ""])
    elif lane == "pacing":
        pc = lanes["pacing"]
        lines.extend(["### Interactive pacing & smoothness (Poisson)", "",
                      f"Rate: **{pc.get('rate_rps')} req/s** · Measured: **{pc.get('completed_requests')}/{pc.get('measured_requests')}** "
                      f"· SLO goodput: **{pct(pc.get('goodput_rate'))}**.", "",
                      "A stream gap is the pause between two pieces of streamed text. One piece can hold several tokens.", "",
                      "| Metric | Value |", "|---|---:|",
                      f"| Stream gap p50 / p95 / p99 (ms) | {number(pc.get('gap_p50_ms'))} / {number(pc.get('gap_p95_ms'))} / {number(pc.get('gap_p99_ms'))} |",
                      f"| Requests with a pause over {number(pc.get('long_pause_s'))} s | {pct(pc.get('long_pause_share'))} |",
                      f"| Max freeze gap (s) | {number(pc.get('max_gap_s'))} |",
                      f"| Jitter ratio (p99 / p50) | {number(pc.get('jitter_ratio'))}× |",
                      f"| Smooth chunks (<={int(pc.get('smooth_budget_ms') or 50)} ms) | {pct(pc.get('smooth_share'))} |",
                      f"| Stream fairness (Jain) | {number(pc.get('fairness'))} |",
                      f"| TTFT p50 / p95 (s) | {number(pc.get('ttft_p50_s'))} / {number(pc.get('ttft_p95_s'))} |",
                      f"| Answer only: TTFT p95 (s) / stream gap p99 (ms) | {number(pc.get('answer_ttft_p95_s'))} / {number(pc.get('answer_gap_p99_ms'))} |",
                      f"| Latest send after schedule (s) | {number(pc.get('max_send_delay_s'))} |",
                      ""])
    elif lane == "prefill_stall":
        ps = lanes["prefill_stall"]
        lines.extend(["### Background load control (no prefill)" if ps.get("control") else "### Long-prefill interference", ""])
        if "skip" in ps:
            lines.extend([f"Skipped: {ps['skip']}.", ""])
        else:
            lines.extend([
                f"Active decode streams: **{ps.get('decode_streams')}** · Cold prefill depth: **{ps.get('prefill_depth'):,}** tokens "
                f"· Valid repeats: **{ps.get('valid_repeats')}/{ps.get('repeats')}**"
                + (f" ({ps['why_not']})" if ps.get("why_not") else "") + ".", "",
                "| Metric | Value |", "|---|---:|",
                f"| Streams writing when the long prompt was sent | {pct(ps.get('decode_overlap_rate'))} |",
                f"| Short probes answered | {ps.get('probes_answered')}/{ps.get('probes_sent')} |",
                f"| Decode p99 stall (s) | {number(ps.get('decode_p99_stall_s'))} |",
                f"| Decode max stall (s) | {number(ps.get('decode_max_stall_s'))} |",
                f"| Short probe TTFT p50 (s) | {number(ps.get('probe_ttft_p50_s'))} |",
                f"| Short probe TTFT p95 (s) | {number(ps.get('probe_ttft_p95_s'))} |",
                f"| Cold prefill TTFT (s) | {number(ps.get('cold_prefill_ttft_s'))} |",
                ""])
    elif lane == "c4":
        lines.extend(["### SparkGLM · staggered C4", "", "| Round | Wall (s) | Stream TTFT (s) | Longest visible gap (s) | Full streams |",
                      "|---|---:|---|---:|---|"])
        valid = []
        for name, r in lanes["c4"].items():
            ttft = ", ".join(number(s["ttft_s"]) for s in r["streams"])
            gaps = [s["max_visible_gap_s"] for s in r["streams"] if s["max_visible_gap_s"] is not None]
            lines.append(f"| {name} | {number(r['wall_s'])} | {ttft} | {number(max(gaps, default=None))} | {r['complete']} |")
            if name != "warmup" and r["complete"]:
                valid.append(r["wall_s"])
        if len(valid) == result["protocol"]["c4"]["repetitions"]:
            lines.extend(["", f"Median measured wall time **{number(median(valid))} s**."])
        lines.append("")
    elif lane == "decode":
        lines.extend(["### RigMark · generation, median", "", "| Workload | Tok/s | Last output (s) | Output tokens | Gates |",
                      "|---|---:|---:|---:|---:|"])
        for name, r in lanes["decode"].items():
            gates = r["gate"]
            lines.append(f"| {name} | {number(r['tokens_s'])} | {number(r['last_s'])} | "
                         f"{median(r['output_tokens']):g} | {gates['passed']}/{gates['total']} |")
        lines.append("")
    elif lane == "rewrite":
        rw = lanes["rewrite"]
        lines.extend(["### New text and repeated text (unscored)", "",
                      "One request at a time, each with the same kind of 1,000-token file in its prompt. "
                      "Cold writes an unrelated new file. Warm returns the file with three small edits.", "",
                      "| Reply | Tok/s | Already in the request | Output tokens |", "|---|---:|---:|---:|"])
        for kind, name in (("cold", "Cold: new file"), ("warm", "Warm: edited file")):
            r = rw[kind]
            lines.append(f"| {name} | {number(r['tokens_s'])} | {pct(r['repeated_share'])} | {median(r['output_tokens']):g} |")
        lines.extend(["", f"Warm against cold: **{number(rw['speedup'])}×** · Edited files exactly right: **{rw['exact']}/{rw['rounds']}**.", ""])
    elif lane == "concurrency":
        plan = result["protocol"]["concurrency"]
        lines.extend(["### RigMark · concurrency", "",
                      f"{plan['workload'].capitalize()} prompts started together, {plan['output']} output tokens each, "
                      f"median of {plan['rounds']} rounds. Aggregate throughput includes prefill and scheduling.", "",
                      "| Requests | Aggregate tok/s | Per-stream tok/s | Per-stream TTFT (s) |", "|---:|---:|---:|---:|"])
        for level, r in lanes["concurrency"].items():
            lines.append(f"| {level} | {number(r['aggregate_tokens_s'])} | {number(r['stream_tokens_s'])} | "
                         f"{number(r['stream_ttft_s'])} |")
        lines.append("")
    elif lane == "sessions":
        lines.extend(["### High-concurrency multi-turn sessions (32 / 64)", "",
                      "| Sessions | Completion | Aggregate tok/s | TTFT p50 (s) | TTFT p95 (s) | Stream gap p99 (ms) | Max gap (s) | Fairness | Wall (s) |",
                      "|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
        for level, r in lanes["sessions"].items():
            lines.append(f"| {level} | {pct(r.get('completion_rate'))} | {number(r.get('aggregate_tokens_s'))} | "
                         f"{number(r.get('ttft_p50_s'))} | {number(r.get('ttft_p95_s'))} | "
                         f"{number(r.get('gap_p99_ms'))} | {number(r.get('max_gap_s'))} | "
                         f"{number(r.get('fairness'))} | {number(r.get('wall_s'))} |")
        lines.append("")
    elif lane == "prefill":
        lines.extend(["### Prefill · new prompts and immediate replays", ""])
        chat_only = any("chat-only" in r.get("skip", "") for r in lanes["prefill"].values())  # before prompts went as chat
        if chat_only:
            lines.extend(["Skipped on this chat-only endpoint. Exact-depth prefill requires RigMark's token-ID completion path.", ""])
        else:
            lines.extend(["| Prompt tokens | First TTFT (s) | First tok/s | Replay TTFT (s) | Replay tok/s | First cache evidence |",
                          "|---:|---:|---:|---:|---:|---|"])
        skipped = []
        for depth, r in lanes["prefill"].items():
            if "skip" in r:
                skipped.append(str(depth))
            else:
                first, replay = r["cold"], r["warm_replay"]
                verified = verified_cold(r, depth)
                evidence = "only the chat template reused" if any(first["cached_tokens"]) else "zero cached tokens reported"
                lines.append(f"| {depth} | {number(first['ttft_s'])} | {number(first['tokens_s'])} | "
                             f"{number(replay['ttft_s'])} | {number(replay['tokens_s'])} | "
                             f"{evidence if verified else 'unverified'} |")
        if skipped and not chat_only:
            lines.extend(["", "Outside the declared context limit including output reserve: " + ", ".join(skipped) + "."])
        lines.append("")
    elif lane == "needles":
        ndl = lanes["needles"]
        lines.extend(["### Enntity · long-context 2-hop needles", "",
                      f"Overall: **{ndl.get('passed', 0)}/{ndl.get('total', 0)}** "
                      f"({number((ndl.get('pass_rate') or 0) * 100)}%) in {number(ndl.get('wall_s'))} s.", "",
                      "| Target depth | Median prompt tokens | Passed | Seconds |",
                      "|---:|---:|---:|---:|"])
        for depth, row in (ndl.get("depths") or {}).items():
            if "skip" in row:
                lines.append(f"| {depth} | — | skipped ({row['skip']}) | — |")
            else:
                pt = f"{row['prompt_tokens_median']:,}" if row.get("prompt_tokens_median") is not None else "—"
                lines.append(f"| {depth} | {pt} | {row['passed']}/{row['total']} | {number(row.get('wall_s'))} |")
        lines.append("")
    elif lane == "kv_retention":
        kv = lanes["kv_retention"]
        lines.extend(["### Multi-session KV retention & NVMe offload", ""])
        if "skip" in kv:
            lines.extend([f"Skipped: {kv['skip']}.", ""])
        else:
            lines.extend([
                f"Sessions warmed: **{kv.get('sessions')}** × **{kv.get('session_tokens'):,}** tokens "
                f"(working set **{kv.get('working_set_tokens', 0):,}** tokens).", "",
                "| Metric | Value |", "|---|---:|",
                f"| Replay cache hit rate | {pct(kv.get('cache_hit_rate'))} |",
                f"| Cold TTFT median (s) | {number(kv.get('cold_ttft_median_s'))} |",
                f"| Replay TTFT median (s) | {number(kv.get('replay_ttft_median_s'))} |",
                f"| Replay speedup | {number(kv.get('replay_speedup_median'))}× |",
                f"| Exact cold-vs-replay parity | {pct(kv.get('exact_replay_rate'))} |",
                ""])
    elif lane == "compliance":
        cmp = lanes["compliance"]
        lines.extend(["### API & full-feature compliance", "",
                      f"Passed: **{cmp.get('passed', 0)}/{cmp.get('total', 0)}** ({pct(cmp.get('pass_rate'))}).", "",
                      "| Check | Result |", "|---|---|"])
        for feat, ok in (cmp.get("checks") or {}).items():
            lines.append(f"| {feat} | {'pass' if ok else 'fail'} |")
        lines.append("")
    return lines


def render(result):
    lanes = result["lanes"]
    meta = result["appliance"]
    lines = [f"# {result['model']} · SparkModelBench · Unscored Protocol 5 preview", "",
             f"{meta['hardware']} · {meta['serving_engine']}", "",
             "Serving measurements and quality tasks by **Alex Ellis, OpenFaaS Ltd**. "
             "[RigMark](https://github.com/alexellis/rigmark) · "
             "[RigMark Quality](https://github.com/alexellis/rigmark-quality). "
             "Protocol 5 organizes 17 lanes into 6 capability groups: correctness & fidelity, "
             "agents & computer use, pacing & smoothness, concurrency & throughput, long context & KV cache, "
             "and API compliance.", "",
             f"Comparison `{result['comparison_id']}` · suite `{result['suite'][:12]}`", ""]
    for idx, group in enumerate(GROUPS, 1):
        present = [lane for lane in group["lanes"] if lane in lanes]
        if not present:
            continue
        lines.extend([f"## {idx}. {group['label']}", "", f"*{group['exposes']}.*", ""])
        for lane in present:
            lines.extend(_render_lane(lane, result))
    boot = result.get("boot_times") or {}
    extra_feats = result.get("extra_features") or []
    energy = result.get("energy")
    if boot or extra_feats or energy:
        lines.extend(["## Operations & Extra Features", "",
                      "*Experimental report. No measurements here affect SparkIndex.*", ""])
        if boot:
            lines.extend(["### Boot times", "", "| Mode | Seconds |", "|---|---:|"])
            if boot.get("cold_s") is not None:
                lines.append(f"| Cold boot | {number(boot.get('cold_s'))} |")
            if boot.get("warm_s") is not None:
                lines.append(f"| Warm boot | {number(boot.get('warm_s'))} |")
            if boot.get("note"):
                lines.extend(["", f"Note: {boot['note']}"])
            lines.append("")
        if energy:
            lines.extend(["### Energy and heat", "",
                          f"{dict(wall='Wall', system='Whole-system', gpu='GPU')[energy['scope']]} power of {energy['nodes']} Spark{'s' if energy['nodes'] > 1 else ''}, "
                          f"read every second.{' This leaves out the CPU, memory, network and power supply, so it is GPU-only.' if energy['scope'] == 'gpu' else ''} "
                          "Each lane counts from start to finish, prompts and pauses included. "
                          "Heat is the hottest GPU, and the longest any GPU spent slowed by it.", "",
                          "| Lane | Seconds | Average W | Energy (kJ) | J per 1,000 output tokens | Peak GPU °C | Slowed by heat (s) |",
                          "|---|---:|---:|---:|---:|---:|---:|"])
            for row in energy["lanes"]:
                heat = f"{number(row.get('max_gpu_c'))} | {number(row.get('thermal_slowdown_s'))} |"
                lines.append(f"| {row['lane']} | {number(row['seconds'])} | — | skipped ({row['skip']}) | — | {heat}" if "skip" in row else
                             f"| {row['lane']} | {number(row['seconds'])} | {number(row['watts'])} | "
                             f"{number(row['joules'] / 1000)} | {number(row.get('joules_per_1k_output_tokens'))} | {heat}")
            lines.append("")
        if extra_feats:
            lines.extend(["### Extra features supported", ""])
            for item in extra_feats:
                if isinstance(item, dict):
                    name = item.get("name", "")
                    note = item.get("note", "")
                    lines.append(f"- **{name}**" + (f" — {note}" if note else ""))
                else:
                    lines.append(f"- **{item}**")
            lines.append("")
    for lane, error in result["errors"].items():
        lines.append(f"**{lane} harness error** — {error}")
    return "\n".join(lines).rstrip() + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path)
    args = parser.parse_args()
    print(render(json.loads(args.result.read_text())), end="")
