// SPDX-License-Identifier: AGPL-3.0-only
// Additional measurements are displayed here only. No ranking inputs.
const esc = (v) => String(v ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const unit = (v, suffix) => Number.isFinite(v) ? v.toLocaleString("en-US", {maximumFractionDigits: 3}) + suffix : "—";
const pct = (v) => Number.isFinite(v) ? Math.round(100 * v) + "%" : "—";
const pair = (a, b) => Number.isFinite(a) && Number.isFinite(b) ? a + "/" + b : "—";
function grid(headers, rows) {
  return '<div class="preview-grid" tabindex="0"><table><thead><tr>' + headers.map(h => '<th scope="col">' + esc(h) + '</th>').join("") +
    "</tr></thead><tbody>" + rows.map(([name, ...cells]) => '<tr><th scope="row">' + esc(name) + "</th>" +
      cells.map(c => "<td>" + esc(c) + "</td>").join("") + "</tr>").join("") + "</tbody></table></div>";
}

export function report({id, build, note, measurements}) {
  const rows = measurements.filter(r => r.summary && !r.summary.skip);
  const lane = name => rows.filter(r => r.lane === name).map(r => r.summary);
  const pace = lane("pacing").sort((a,b) => a.rate_rps - b.rate_rps);
  const stalls = lane("prefill_stall").sort((a,b) => a.decode_streams - b.decode_streams || a.prefill_depth - b.prefill_depth);
  const body = [];
  for (const det of lane("determinism")) {
    const keys = ["same", "reasoning changed", "answer changed", "unverified", "failed"];
    body.push("<h4>Repeatability at temperature zero</h4>" + grid(["Comparison", "Same", "Reasoning changed", "Answer changed", "Unverified", "Failed"],
      Object.entries(det.outcomes || {}).map(([k, v]) => [k, ...keys.map(x => v[x])])));
  }
  if (pace.length) body.push("<h4>Mixed arrivals</h4>" + grid(["Requests/s", "Completed", "Answer seen", "On target", "First text p95", "Gap p99", "Max gap", "Pause >0.5 s"],
    pace.map(p => [p.rate_rps, pair(p.completed_requests, p.measured_requests), pair(p.answer_requests, p.measured_requests), pct(p.goodput_rate), unit(p.ttft_p95_s, " s"),
      unit(p.gap_p99_ms, " ms"), unit(p.max_gap_s, " s"), pct(p.long_pause_share)])) +
    "<p>On target requires completion, first text within 1 s (short) or 3 s (long), and p99 gaps up to 60 ms when measurable. Length stops count as completed. Answer seen requires visible text. Pauses count streams that returned text. Gaps are between streamed chunks, including reasoning.</p>");
  if (stalls.length) body.push("<h4>Short requests during background generation</h4>" +
    grid(["Target streams", "Long prompt", "Overlap", "Valid trials", "Probes with text", "First text p50", "Gap p99"],
      stalls.map(s => [s.decode_streams, s.control ? "None" : unit(s.prefill_depth, " tokens") + (s.cold_verified ? "" : "*"),
        pct(s.decode_overlap_rate), pair(s.valid_repeats, s.repeats), pair(s.probes_answered, s.probes_sent), unit(s.probe_ttft_p50_s, " s"), unit(s.decode_p99_stall_s, " s")])) +
    "<p>Overlap shows the share of target streams already writing at the start of the trial window. First text includes queueing and reasoning. A dash means no measurement. * Cold cache unverified.</p>");
  for (const s of lane("sampling")) body.push("<h4>Sampling at temperature one</h4><p>Single stream " + unit(s.decode_tokens_s, " tok/s") +
    " · " + Object.entries(s.concurrency || {}).map(([n,v]) => "C" + esc(n) + " total " + unit(v.aggregate_tokens_s, " tok/s")).join(" · ") + "</p>");
  for (const r of rows.filter(r => r.summary.values)) {
    body.push("<h4>" + esc(r.lane.replaceAll("_", " ")) + "</h4>" +
      grid(["Measurement", "Result"], Object.entries(r.summary.values).map(([k,v]) =>
        [k, typeof v === "boolean" ? (v ? "Yes" : "No") : v])));
  }
  for (const r of measurements) {
    if (r.error || r.summary?.skip || r.summary?.why_not) body.push("<p>" + esc(r.name) + " · " + esc(r.error || r.summary.skip || r.summary.why_not) + "</p>");
  }
  return '<details class="p5-report"><summary>' + esc(build) + '</summary><p>' + esc(note) + "</p>" + '<p class="p5-scroll">Scroll tables sideways for more measurements.</p>' + body.join("") +
    '<p><a href="data/preview/' + encodeURIComponent(id) + '.json">Measurements and settings (JSON)</a></p></details>';
}

export function panel(reports) {
  return '<summary>Quality and serving details · Protocol 5 preview</summary>' +
    '<p>Unscored experiments. These trials use different models and builds. They do not change SparkIndex or rank. <a href="https://github.com/Enntity/sparkmodelbench/blob/main/docs/protocol5-preview.md">How to read the results</a></p>' +
    reports.map(report).join("");
}
