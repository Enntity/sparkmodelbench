// SPDX-License-Identifier: AGPL-3.0-only
// Turns leaderboard.json into answers. No DOM here, so node can test it.

export const REPO = "https://github.com/Enntity/sparkmodelbench";

export const has = (v) => v !== null && v !== undefined;
const fixed = (digits) => (v) => v.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
export const one = fixed(1);
export const whole = fixed(0);
export const pct = (v) => `${Math.round(v * 100)}%`;
export const seconds = (v) => (v < 0.005 ? "<0.01" : fixed(v < 1 ? 2 : 1)(v)) + " s";
export const signed = (v) => (Math.abs(v) < 0.0005 ? "" : v > 0 ? "+" : "−") + Math.abs(v).toFixed(3);
export const slug = (v) => String(v ?? "").toLowerCase().replace(/[^a-z0-9]+/g, "");
const count = (n, noun) => `${n} ${noun}${n === 1 ? "" : "s"}`;
export const sparks = (n) => count(n, "Spark");
// Replay times. Two decimals under ten seconds, so a close race still shows a gap.
export const clock = (v, total) => v.toFixed(total < 10 ? 2 : 1);

const FULL_KV = new Set(["bf16", "fp16", "exact"]);

export function isLosslessRun(run) {
  if (typeof run?.badges?.lossless === "boolean") return run.badges.lossless;
  return run?.checkpoint_use === "as_shipped"
    && run?.precision?.target === "native"
    && FULL_KV.has(run?.precision?.kv);
}

// What someone wants the engine for. Each use ranks by one published measurement.
export const USES = {
  everything: { label: "everything", note: "SparkIndex 3.0: quality, computer use, concurrency, long context, fidelity and energy", head: "SparkIndex, out of 100", value: (e) => e.index, show: one, max: 100 },
  code: { field: "code", label: "writing code", note: "Fastest at streaming code", head: "Code, tokens per second", value: (e) => e.code, show: one, say: (e) => `Writes code at ${whole(e.code)} tokens a second` },
  computer_use: { field: "computer_use", label: "computer use", note: "Best high-res UI grounding, GUI agent loops and concurrent vision", head: "Computer use tasks passed", value: (e) => (e.cuTotal ? e.cuPassed / e.cuTotal : null), show: pct, max: 100, say: (e) => `Passes ${e.cuPassed} of ${e.cuTotal} computer-use checks` },
  documents: { field: "read", label: "long documents", note: "Fastest at reading a 32K-token prompt", head: "32K prompt, tokens read per second", value: (e) => e.read, show: whole, say: (e) => `Reads a 32K-token prompt in ${seconds(e.wait32)}` },
  users: { label: "many users at once", note: "Highest concurrent throughput across 64, 32 or 8 sessions", head: "Concurrent throughput, total tok/s", value: (e) => e.sessions64 ?? e.sixtyFour ?? e.sessions32 ?? e.thirtyTwo ?? e.eight, show: one, say: (e) => `Serves concurrent sessions at ${whole(e.sessions64 ?? e.sixtyFour ?? e.sessions32 ?? e.thirtyTwo ?? e.eight)} tokens a second combined` },
  answers: { label: "correct answers", note: "Best at tasks, long-context recall, prompt predictions and determinism", head: "Correctness, recall and determinism points, out of 28.5", value: (e) => e.correct, show: one, max: 28.5, say: (e) => `Earns ${one(e.correct)} of 28.5 correctness and fidelity points` },
};

// better: 1 when higher wins, -1 when lower wins, 0 when neither does.
// Ordered by the same 6 capability groups as protocol.json, CARD.md, and board.mjs.
export const FACTS = [
  { group: "overall", label: "Weights & math", hint: "lossless reference math or quantized", value: (e) => e.weights.label, show: String, better: 0, words: true },
  { group: "overall", label: "SparkIndex", hint: "full score, out of 100", value: (e) => e.index, show: one, better: 1 },
  // 1. Correctness & Fidelity
  { group: "correctness", label: "Prompt NLL vs reference", hint: "full marks at +0.015 or less", field: "nll", value: (e) => e.nll, show: signed, better: 0 },
  { group: "correctness", label: "Batch-invariance (temp=0)", hint: "solo vs busy batch exact match", value: (e) => e.detRate, show: pct, better: 1 },
  { group: "correctness", label: "Short replies that break off", hint: "DeepSeek-V4.1 BOS sink (unscored)", value: (e) => (e.sink ? e.sink.broken / e.sink.replies : null), show: (v, e) => `${e.sink.broken}/${e.sink.replies}`, better: -1, only: (model) => /DeepSeek-V4\.1/i.test(model) },
  { group: "correctness", label: "Stock sampling (T=1.0)", hint: "sampled decode tok/s", value: (e) => e.samplingDecode, show: one, better: 1 },
  // 2. Agents & Computer Use
  { group: "agents", label: "Agent tasks passed", hint: "out of 12", field: "tasks", value: (e) => e.tasks, show: String, better: 1 },
  { group: "agents", label: "Computer use", hint: "high-res UI grounding + GUI agent", field: "computer_use", value: (e) => (e.cuTotal ? e.cuPassed / e.cuTotal : null), show: (v, e) => `${e.cuPassed}/${e.cuTotal}`, better: 1 },
  // 3. Pacing & Smoothness
  { group: "smoothness", label: "Smoothness (stream gap p99)", hint: "p99 pause between pieces of streamed text, mixed traffic", value: (e) => e.gapP99, show: (v) => `${one(v)} ms`, better: -1 },
  { group: "smoothness", label: "Interactive goodput", hint: "requests meeting TTFT & stream-gap SLOs", value: (e) => e.pacingGoodput, show: pct, better: 1 },
  { group: "smoothness", label: "Prefill tail stall (131K)", hint: "decode p99 stall during cold prefill", value: (e) => e.stallP99, show: seconds, better: -1 },
  { group: "smoothness", label: "Four long requests", hint: "time to finish all four", field: "four", value: (e) => e.four, show: seconds, better: -1 },
  // 4. Concurrency & Throughput
  { group: "concurrency", label: "Writes code", hint: "tokens per second", field: "code", value: (e) => e.code, show: one, better: 1 },
  { group: "concurrency", label: "Writes prose", hint: "tokens per second", field: "prose", value: (e) => e.prose, show: one, better: 1 },
  { group: "concurrency", label: "Writes a new file", hint: "cold: nothing to copy, tok/s (unscored)", value: (e) => e.rewrite?.cold_tokens_s, show: one, better: 1 },
  { group: "concurrency", label: "Returns a file with edits", hint: "warm: mostly repeated text, tok/s (unscored)", value: (e) => e.rewrite?.warm_tokens_s, show: one, better: 1 },
  { group: "concurrency", label: "Eight requests at once", hint: "short code prompts, total tok/s", value: (e) => e.eight, show: one, better: 1 },
  { group: "concurrency", label: "32 requests at once", hint: "short code prompts, total tok/s", value: (e) => e.thirtyTwo, show: one, better: 1 },
  { group: "concurrency", label: "64 requests at once", hint: "short code prompts, total tok/s", value: (e) => e.sixtyFour, show: one, better: 1 },
  { group: "concurrency", label: "32 concurrent sessions", hint: "multi-turn long-context tok/s", value: (e) => e.sessions32, show: one, better: 1 },
  { group: "concurrency", label: "64 concurrent sessions", hint: "multi-turn long-context tok/s", value: (e) => e.sessions64, show: one, better: 1 },
  { group: "concurrency", label: "Energy, one request at a time", hint: "joules per 1,000 output tokens", value: (e) => e.energyDecode, show: joules, better: -1, alike: (e) => e.energyScope === "GPU only" },
  { group: "concurrency", label: "Energy, many requests at once", hint: "joules per 1,000 output tokens", value: (e) => e.energyMany, show: joules, better: -1, alike: (e) => e.energyScope === "GPU only" },
  // 5. Long Context & KV Cache
  { group: "context", label: "Reads a 32K prompt", hint: "cold prefill", field: "read", value: (e) => e.wait32, show: seconds, better: -1 },
  { group: "context", label: "Reads it again", hint: "cached replay", value: (e) => e.again, show: seconds, better: -1 },
  { group: "context", label: "Long-context lookups", hint: "share correct (16K–1M)", field: "lookups", value: (e) => (e.lookupsOf ? e.lookups / e.lookupsOf : null), show: (v, e) => `${e.lookups}/${e.lookupsOf}`, better: 1 },
  { group: "context", label: "Multi-session KV retention", hint: "replay cache hit rate (>3M working set)", value: (e) => e.kvHitRate, show: pct, better: 1 },
  // 6. API & Feature Compliance
  { group: "compliance", label: "API & feature compliance", hint: "verified capabilities", value: (e) => (e.complianceTotal ? e.compliancePassed / e.complianceTotal : null), show: (v, e) => `${e.compliancePassed}/${e.complianceTotal}`, better: 1 },
  // Operations & Extra Features (unscored)
  { group: "ops", label: "Cold boot", hint: "empty JIT/page cache to first token", value: (e) => e.coldBoot, show: seconds, better: -1 },
  { group: "ops", label: "Warm boot", hint: "cached JIT/graphs to first token", value: (e) => e.warmBoot, show: seconds, better: -1 },
  { group: "ops", label: "Extra features", hint: "additional stack capabilities (unscored)", value: (e) => (e.extraFeatures.length ? e.extraFeatures.map((f) => f.name).join(" · ") : null), show: String, better: 0, words: true },
];

// Whole-system and GPU-only power are different measurements, so a figure always names its scope.
function joules(v, e) { return `${whole(v)} J (${e.energyScope})`; }

function clockPolicy(run) {
  if (run.gpu_clock_limit_mhz) return `${whole(run.gpu_clock_limit_mhz)} MHz cap`;
  return run.gpu_clock_capped === false ? "uncapped GPU clock" : "";
}

// The receipt names the exact checkpoint: "unsloth/Model-GGUF (UD-Q4_K_XL)" is the unsloth UD-Q4_K_XL quant.
function quantName(run) {
  const [, org, repo, file] = /^([\w.-]+)\/([\w.-]+)(?: \(([\w.-]+))?/.exec(run.appliance.model) || [];
  if (!org) return null;
  const model = [run.model_display, run.model_family].find((m) => (file || repo).toLowerCase().startsWith(m.toLowerCase() + "-"));
  return `${org} ${(file || repo).slice(model ? model.length + 1 : 0)}`;
}

// Lossless requires native original weights as shipped, reference math (no in-memory quantization), and full/exact KV.
function servedWeights(run) {
  const { target, kv } = run.precision;
  const lossless = isLosslessRun(run);
  if (lossless) {
    return {
      lossless: true,
      unchanged: true,
      what: "original weights",
      label: "Original weights, lossless",
      says: "It serves the original weights with reference math and full-precision KV.",
    };
  }
  if (run.badges.native) {
    const name = quantName(run);
    const what = name ? `${name} quant` : "quantized weights";
    return {
      lossless: false,
      unchanged: true,
      what,
      label: `${!name ? what[0].toUpperCase() + what.slice(1) : what}, unchanged`,
      says: `It serves a quantized checkpoint (${what}).`,
    };
  }
  if (run.checkpoint_use === "modified") {
    return {
      lossless: false,
      unchanged: false,
      label: "Altered weights or math",
      says: "It alters the weights or quantizes in-memory math.",
    };
  }
  if (run.checkpoint_use === "as_shipped" && kv !== "unknown") {
    const format = kv === "other-reduced" ? "" : kv.toUpperCase();
    return {
      lossless: false,
      unchanged: false,
      label: `Compressed KV cache${format && `: ${format}`}`,
      says: `It keeps the weights but compresses its KV cache${format && ` to ${format}`}.`,
    };
  }
  return {
    lossless: false,
    unchanged: false,
    label: "Weights not verified",
    says: "It isn’t verified as lossless reference math.",
  };
}

// The measured round behind the published median, if it recorded when all four requests began writing.
function fourRound(c4) {
  const round = c4?.rounds.find((r) => r.round !== "warmup" && r.wall_s === c4.median_wall_s);
  return round?.ttfts_s.length === 4 && round.ttfts_s.every(has) ? round : null;
}

// Numbers that need a footnote, by field. The page stars each one and shows its footnote with it.
function starsFor({ quality_note, metrics: { decode, prefill, c4, quality, needles, fidelity } }) {
  const stars = {};
  for (const [kind, { gate_passed: passed, gate_total: of }] of Object.entries(decode || {})) {
    if (passed < of) stars[kind] = `Only ${passed} of ${of} ${kind} replies finished with a valid answer, so this speed earns no badge.`;
  }
  const cold = prefill?.["32768"];
  if (has(cold?.cold_tokens_s) && cold.cold_cache_verified === false) stars.read = "The server didn’t confirm it read the 32K prompt from scratch, so this reading speed earns no badge.";
  if (c4?.all_complete === false) stars.four = "In the four-request test, some replies ended without a complete visible answer, so this time earns no badge.";
  if (quality?.has_footnote) stars.tasks = quality_note;
  if (needles?.total && needles.depths_run < needles.depths_total) stars.lookups = `Lookups ran at ${needles.depths_run} of ${needles.depths_total} prompt lengths.`;
  if (fidelity?.supported && fidelity.long_32k_status !== "verified" && has(fidelity.short_delta_nll)) stars.nll = "NLL was measured on the short texts only.";
  return stars;
}
const SPEEDS = ["code", "prose", "structured", "read", "four"];
export const unsound = (e, field) => SPEEDS.includes(field) && Boolean(e.stars[field]); // measured, but it can't win
export const starred = (e, field, text) => text + (e.stars[field] ? "*" : "");

const names = {
  text: "Text", chat: "Multi-turn chat", tools: "Tool calling", streaming_tools: "Streaming tool calls", reasoning: "Reasoning",
  thinking_toggle: "Thinking toggle", context: "Context", vision: "Vision", video: "Video",
  audio: "Audio", structured: "Structured output", completions: "/v1/completions", cached_tokens: "Cache counters",
};

function support(run) {
  const { status, features = {}, context } = run.capabilities || {};
  const complete = status === "complete";
  const limits = Object.entries(features).filter(([, v]) => ["disabled", "unsupported", "limited"].includes(v));
  const summary = complete ? "Full features" : limits.length
    ? limits.map(([k, v]) => `${names[k] || k} ${v}`).join(" · ") : "Features unverified";
  const details = Object.entries(features).map(([key, value]) => {
    const size = key === "context" && context ? ` (native ${whole(context)})` : "";
    return `${names[key] || key}${size} · ${value === "reported" ? "reported, unverified" : value}`;
  });
  return { complete, summary, details, limited: limits.length > 0 };
}

function toEngine(run) {
  const { decode, prefill, concurrency, sessions, computer_use: cu, determinism: det,
    prefill_stall: stall, pacing, kv_retention: kvRet, sampling, compliance: cmp, c4, quality, needles, fidelity } = run.metrics;
  const s = run.composite.subscores;
  const deltas = [fidelity?.short_delta_nll, fidelity?.long_32k_delta_nll].filter(has);
  const receipts = `${REPO}/tree/main/leaderboard/runs/${encodeURIComponent(run.id)}`;
  const https = (url) => (url?.startsWith("https://") ? url : null);
  const device = run.hardware_group.replace(/^\d+\s*[×x]\s*/i, "");
  const clock = clockPolicy(run);
  const access = run.build_access;
  const source = ["public", "legacy"].includes(access) ? https(run.source_url) : null;
  const unavailable = access === "private" ? "Private build" : access === "unreleased" ? "Unreleased build"
    : !source && access !== "reference" ? "Build unavailable" : "";
  const capFeatures = run.capabilities?.features || {};
  const capVerified = Object.values(capFeatures).filter((v) => v === "verified").length;
  const compliancePassed = cmp?.total ? cmp.passed : (Object.keys(capFeatures).length ? capVerified : null);
  const complianceTotal = cmp?.total ? cmp.total : (Object.keys(capFeatures).length ? 11 : null);
  const extraFeatures = (run.extra_features || []).map((item) => (
    typeof item === "string"
      ? { name: item.trim(), note: "", url: null }
      : { name: String(item?.name || "").trim(), note: String(item?.note || "").trim(), url: https(item?.url) }
  )).filter((f) => f.name);
  const coldBoot = run.boot_times?.cold_s ?? null;
  const warmBoot = run.boot_times?.warm_s ?? null;
  const bootNote = run.boot_times?.note || "";
  const energy = run.energy?.joules_per_1k_output_tokens ?? {};

  const engine = {
    id: run.id, model: run.model_family, tier: Number(run.tp_tier.match(/^tp(\d+)/)[1]),
    full: run.engine_display, variant: run.model_display, archived: run.is_current_best === false,
    setup: [run.precision_short, device === "DGX Spark" ? "" : device, clock, run.engine_vendor === "Enntity" ? "Made by Enntity" : ""].filter(Boolean).join(" · "),
    support: support(run), base: run.base_engine || "", unavailable, private: Boolean(unavailable), source, receipts, card: https(run.card_url),
    reference: access === "reference" ? https(run.source_url) : null,
    date: run.date, package: run.package, detail: run.precision_detail, context: run.context_limit, notes: run.notes, pillars: run.composite.pillars,
    index: run.composite.total, exact: run.composite.total_exact,
    // Task speed is left out: this ranks being right, not being quick.
    correct: (s.task_checks || 0) + (s.decode_gates || 0) + (s.needles || 0) + (s.fidelity_short || 0) + (s.fidelity_32k || 0) + (s.determinism || 0),
    code: decode?.code?.tokens_s, prose: decode?.prose?.tokens_s, structured: decode?.structured?.tokens_s,
    wait32: prefill?.["32768"]?.cold_ttft_s,
    read: prefill?.["32768"]?.cold_tokens_s, again: prefill?.["32768"]?.replay_ttft_s,
    eight: concurrency?.["8"]?.aggregate_tokens_s, stream: concurrency?.["8"]?.stream_tokens_s, streamWait: concurrency?.["8"]?.stream_ttft_s,
    thirtyTwo: concurrency?.["32"]?.aggregate_tokens_s,
    sixtyFour: concurrency?.["64"]?.aggregate_tokens_s,
    sessions32: sessions?.["32"]?.aggregate_tokens_s,
    sessions64: sessions?.["64"]?.aggregate_tokens_s,
    cuPassed: cu?.total ? cu.passed : null,
    cuTotal: cu?.total || null,
    detRate: det?.prompts ? det.batch_invariant_rate : null,
    sink: run.metrics.bos_sink ?? null,
    rewrite: run.metrics.rewrite ?? null,
    detPass: det?.prompts ? det.batch_invariant : null,
    stallP99: stall && !stall.skip ? stall.decode_p99_stall_s : null,
    stallProbeP50: stall && !stall.skip ? stall.probe_ttft_p50_s : null,
    gapP99: pacing?.gap_p99_ms ?? null,
    pacingGoodput: pacing?.goodput_rate ?? null,
    pacingFairness: pacing?.fairness ?? null,
    kvHitRate: kvRet && !kvRet.skip ? kvRet.cache_hit_rate : null,
    samplingDecode: sampling?.decode_tokens_s ?? null,
    compliancePassed,
    complianceTotal,
    coldBoot,
    warmBoot,
    bootNote,
    energy,
    energyScope: { wall: "at the wall", system: "whole system", gpu: "GPU only" }[run.energy?.scope] ?? "",
    energyDecode: energy.decode ?? null,
    heat: run.heat ?? null,
    energyPoints: run.energy && run.energy.scope !== "gpu" ? run.composite.pillars.efficiency : null,
    energyMany: energy.concurrency ?? null,
    extraFeatures,
    four: c4?.median_wall_s, fourRound: fourRound(c4), tasks: quality?.passed, tasksOf: quality?.total, lookups: needles?.passed, lookupsOf: needles?.total,
    clock, ours: run.engine_vendor === "Enntity", stars: starsFor(run),
    nll: deltas.length ? Math.max(...deltas) : null,
    weights: servedWeights(run), badges: run.badges, temperature: run.fixed_temperature,
  };
  engine.words = [
    engine.full, engine.support.summary, ...engine.support.details, engine.base, engine.unavailable,
    run.engine_vendor, engine.model, engine.variant, engine.setup, device, run.gpu_clock_limit_mhz,
    engine.detail, run.appliance.drafter, engine.weights.label, engine.weights.lossless ? "lossless" : "quantized",
    badgeWords(engine), ...extraFeatures.flatMap((f) => [f.name, f.note]),
  ].join(" ").toLowerCase();
  return engine;
}

// Short names keep a one-word mode such as (Strict), because it changes what you run. Then falling back to the full name, then the model variant, until each is unique.
function nameEngines(engines) {
  const options = [(e) => /^[^(·[]+ \([A-Z][a-z]+\)/.exec(e.full)?.[0] || e.full.split(/ \(| · | \[/)[0], (e) => e.full, (e) => `${e.full}, ${e.variant}`, (e) => `${e.full}, ${e.id}`];
  for (const e of engines) e.name = options.map((f) => f(e)).find((name, i) => engines.filter((x) => options[i](x) === name).length === 1);
}

// Select within the eligible runs before deduplicating packages. Never mutate overall ranks.
function categoryRuns(runs) {
  const seen = new Set();
  const rows = [...runs].sort((a, b) => b.exact - a.exact || b.date.localeCompare(a.date) || b.id.localeCompare(a.id))
    .map((e) => {
      const key = e.package || e.id, archived = seen.has(key);
      seen.add(key);
      return { ...e, archived, name: archived ? `${e.full} (archived)` : e.full };
    });
  nameEngines(rows.filter((e) => !e.archived));
  return rows;
}

export function category(group, state) {
  const showPrivate = Boolean(state?.private);
  if (state?.quantized) return showPrivate ? group.quantizedAll : group.quantizedPublic;
  return showPrivate ? group.losslessAll : group.losslessPublic;
}

export function loadBoard(data) {
  const engines = data.runs.map(toEngine), groups = new Map();
  for (const e of engines) {
    const key = `${e.model}/${e.tier}`;
    if (!groups.has(key)) groups.set(key, { model: e.model, tier: e.tier, engines: [] });
    if (!e.archived) groups.get(key).engines.push(e);
    else e.name = `${e.full} (archived)`;
  }
  for (const g of groups.values()) {
    nameEngines(g.engines);
    const runs = engines.filter((e) => e.model === g.model && e.tier === g.tier);
    const lossless = runs.filter((e) => e.weights.lossless);
    const quantized = runs.filter((e) => !e.weights.lossless);
    g.losslessPublic = categoryRuns(lossless.filter((e) => !e.private));
    g.losslessAll = categoryRuns(lossless);
    g.quantizedPublic = categoryRuns(quantized.filter((e) => !e.private));
    g.quantizedAll = categoryRuns(quantized);
    g.lossless = g.losslessPublic;
    g.quantized = g.quantizedPublic;
  }
  const activeCount = (list) => list.filter((e) => !e.archived).length;
  return {
    byId: new Map(engines.map((e) => [e.id, e])),
    groups: [...groups.values()].sort((a, b) => activeCount(b.losslessPublic) - activeCount(a.losslessPublic) || b.engines.length - a.engines.length || a.model.localeCompare(b.model)),
    updated: data.runs.reduce((last, r) => (r.date > last ? r.date : last), ""),
  };
}

// Groups are sorted by lossless size first, so the first match is the most tested lossless one.
function nearest(board, model, tier, quantized = false, showPrivate = false) {
  const hasMode = (g) => category(g, { quantized, private: showPrivate }).some((e) => !e.archived);
  const pool = board.groups.filter(hasMode);
  const search = pool.length ? pool : board.groups;
  return search.find((g) => g.model === model && g.tier === tier)
    || search.find((g) => g.model === model)
    || search.find((g) => g.tier === tier)
    || search[0];
}

function ranked(engines, use) {
  const { field } = USES[use], value = (e) => USES[use].value(e) ?? -1;
  return [...engines].sort((a, b) => unsound(a, field) - unsound(b, field) || value(b) - value(a) || b.exact - a.exact);
}

/* Links. The leaderboard view reads its own, in board.mjs. */

const best = (engines) => ranked(engines, "everything")[0];

export function readLink(search, board) {
  const params = new URLSearchParams(search);
  const engine = (name) => board.byId.get(params.get(name)), asked = params.get("for");
  const wParam = (params.get("weights") || params.get("precision") || "").toLowerCase();
  const explicitQuant = wParam === "quantized";
  const explicitLossless = ["lossless", "unchanged", "native"].includes(wParam);
  const runEng = engine("run");
  const leftEng = engine("left");
  const quantized = explicitQuant || (!explicitLossless && Boolean(runEng && !runEng.weights.lossless));
  const pParam = (params.get("private") || "").toLowerCase();
  const showPrivate = ["1", "true"].includes(pParam)
    || (!["0", "false"].includes(pParam) && Boolean(runEng?.private || leftEng?.private));
  const { model, tier } = runEng || nearest(board, params.get("model"), Number(params.get("tier")?.slice(2)), quantized, showPrivate);
  return {
    model,
    tier,
    use: Object.hasOwn(USES, asked) ? asked : "everything",
    quantized,
    private: showPrivate,
    run: runEng?.id || null,
    left: leftEng?.id || null,
  };
}

export function writeLink({ model, tier, use, quantized, private: showPrivate, run, left }) {
  const params = new URLSearchParams({ model, tier: "tp" + tier });
  if (use !== "everything") params.set("for", use);
  if (quantized) params.set("weights", "quantized");
  if (showPrivate) params.set("private", "1");
  if (run) params.set("run", run);
  if (left) params.set("left", left);
  return "?" + params;
}

/* The races: replays built from measured waits, speeds and finish times. */

const LONGEST = 15; // seconds on screen before a race plays faster

function firstRace(use, left, rival) {
  const each = rival ? "Each" : "It", name = "One request", field = "code";
  const single = (wait, rate, tokens) => (e) => (e[rate] ? { total: (e[wait] || 0) + tokens / e[rate], streams: [{ arrive: 0, first: e[wait] || 0, rate: e[rate] }] } : null);
  if (use === "users") return { name: "Concurrent requests", tokens: 256, run: single("streamWait", "stream", 256), note: "One stream under concurrent load, writing 256 tokens of code." };
  const tokens = use === "documents" ? 100 : 400, writes = `writes ${tokens} tokens of code.`;
  if (use === "code") return { name, field, tokens, run: single(null, "code", tokens), note: `${each} ${writes}` };
  const missing = [left, rival].find((e) => e && (!has(e.wait32) || e.stars.read));
  if (missing) return { name, field, tokens, run: single(null, "code", tokens), note: `${each} ${writes} Prompt reading is left out because ${has(missing.wait32) ? `${missing.name} has no verified cold read` : `it was not measured for ${missing.name}`}.` };
  return { name, field, tokens, prompt: "32K", run: single("wait32", "code", tokens), note: `${each} reads a 32K-token prompt, then ${writes} Reading and writing speeds come from separate tests.` };
}

// Receipts give each request's first token and when the last request finished. One even pace joins them.
const FOUR = {
  name: "Four at once", field: "four", tokens: 400, prompt: "16K",
  note: "Four prompts of about 16K tokens arrive a second apart, each writing up to 400 tokens. Starts and finishes are measured, the pace between is averaged.",
  run({ fourRound: round }) {
    if (!round) return null;
    const starts = round.ttfts_s.map((wait, i) => i + wait), rate = 400 / (round.wall_s - Math.max(...starts));
    return { total: round.wall_s, streams: starts.map((first, i) => ({ arrive: i, first, rate })) };
  },
};

export const written = (race, { first, rate }, t) => Math.min(race.tokens, Math.floor(Math.max(0, t - first) * rate + 1e-6));

function raceTitle([x, y], left, rival) {
  if (!x || !y) return "Watch it run";
  const gap = Number(clock(y.total, y.total)) - Number(clock(x.total, x.total));
  if (Math.abs(gap) < 0.005) return "A dead heat";
  return `${(gap > 0 ? left : rival).name} finishes ${clock(Math.abs(gap), Math.max(x.total, y.total))} s sooner`;
}

function races(use, left, rival) {
  return [firstRace(use, left, rival), FOUR].map(({ run, note, field, ...race }) => {
    const weak = [left, rival].filter((e) => e && unsound(e, field));
    const runs = [left, rival].filter(Boolean).map(run);
    const speed = Math.max(1, Math.ceil(Math.max(0, ...runs.map((r) => r?.total || 0)) / LONGEST));
    return { ...race, runs, speed, title: rival && weak.length ? "No fair winner here" : raceTitle(runs, left, rival), note: `${[note, ...weak.map((e) => `${e.name}: ${e.stars[field]}`)].join(" ")} ${speed === 1 ? "Replayed in real time." : `Replayed at ${speed}× speed.`}` };
  });
}

/* The answer. */

function reasonFor(use, list, tier, quantized) {
  const [top, next] = list, { value, show, say } = USES[use];
  const modeLabel = quantized ? "quantized" : "lossless";
  if (!next) return `It’s the only ${modeLabel} engine tested for this model on ${sparks(tier)} so far, scoring ${one(top.index)} out of 100.`;
  if (use === "everything") {
    const near = list.filter((e) => e !== top && top.index - e.index < 1.05).length;
    return near
      ? `It scores ${one(top.index)} out of 100, but it’s close: ${near === 1 ? `${next.name} is` : `${near} others are`} within a point. Pick a use above to separate them.`
      : `It scores ${one(top.index)} out of 100, ${one(top.index - next.index)} points ahead of ${next.name}.`;
  }
  const { field } = USES[use], mine = value(top), theirs = unsound(next, field) && !unsound(top, field) ? null : value(next);
  if (!has(mine)) return "No engine has been measured on this yet, so this is the highest full score.";
  const percent = has(theirs) && theirs > 0 ? Math.round((mine / theirs - 1) * 100) : null;
  const lead = percent === null ? "the only engine with a full result on this"
    : show(mine) === show(theirs) || (use !== "answers" && use !== "computer_use" && percent < 1) ? `level with ${next.name}`
    : (use === "answers" || use === "computer_use") ? `ahead of ${next.name}` : `${percent}% faster than ${next.name}`;
  const place = 1 + list.filter((e) => e.index > top.index).length;
  const overall = place === 1 ? "" : ` On the full score it places ${place} of ${list.length} ${modeLabel} engines, behind ${best(list).name}.`;
  return `${say(top)}, ${lead}.${overall}`;
}

function weightsFor(state, top, quantized, losslessList, quantizedList) {
  const says = top.weights.says;
  const change = (next) => ({ ...state, run: null, left: null, ...next });
  if (!quantized) {
    const alt = quantizedList[0];
    if (!alt) return { says, offer: "Showing lossless engines (reference math, native weights, full-precision KV).", action: "", next: null };
    return {
      says,
      offer: `Showing lossless engines by default. ${quantizedList.length} quantized ${quantizedList.length === 1 ? "engine is" : "engines are"} also tested here (top: ${alt.name} at ${one(alt.index)}).`,
      action: "View quantized",
      next: change({ quantized: true }),
    };
  }
  const alt = losslessList[0];
  if (!alt) return { says, offer: "No lossless engine is tested for this model and tier yet.", action: "", next: null };
  return {
    says,
    offer: `Want lossless reference math with native weights and full-precision KV? ${alt.name} leads lossless at ${one(alt.index)}.`,
    action: `Switch to lossless`,
    next: change({ quantized: false }),
  };
}

export function cautionsFor(e) {
  const { lossy, incomplete } = e.badges, out = [];
  if (e.unavailable) out.push(e.unavailable + ". The tested build is unavailable for download. Its measurements and receipts remain on the board.");
  if (lossy) out.push(`Predictions drift: it finds a fixed text harder to predict than the reference, by ${signed(e.nll)} NLL.`);
  if (incomplete) {
    const gaps = [incomplete.short || incomplete.long_32k ? "prompt predictions" : "", incomplete.prefill ? "cold reading speed" : ""].filter(Boolean);
    out.push(`Incomplete: not every check of its ${gaps.join(" and ")} could be verified.`);
  }
  if (e.sink?.broken) out.push(`${e.sink.broken} of ${e.sink.replies} short replies broke off into noise. DeepSeek-V4.1 does this by itself, and some engines correct it.`);
  if (e.rewrite && e.rewrite.exact < e.rewrite.rounds) out.push(`${e.rewrite.rounds - e.rewrite.exact} of ${e.rewrite.rounds} files it returned with edits had mistakes, so its speed there may not be comparable.`);
  if (has(e.temperature)) out.push(`Its server uses a fixed temperature of ${one(e.temperature)}, where the tests ask for 0.`);
  return out;
}

export const warningsFor = (e) => [e.badges.lossy && "Predictions drift", e.badges.incomplete && "Incomplete", has(e.temperature) && `Temp ${one(e.temperature)}`].filter(Boolean);
export const badgeWords = (e) => warningsFor(e).join(", ");

export function view(board, state) {
  const { model, tier, use } = state, { value, show, max, head, label, field } = USES[use];
  const showPrivate = Boolean(state.private);
  const group = board.groups.find((g) => g.model === model && g.tier === tier) || nearest(board, model, tier, Boolean(state.quantized), showPrivate);
  const losslessList = ranked(category(group, { quantized: false, private: showPrivate }).filter((e) => !e.archived), use);
  const quantizedList = ranked(category(group, { quantized: true, private: showPrivate }).filter((e) => !e.archived), use);
  const wantQuant = Boolean(state.quantized);
  const primary = wantQuant ? quantizedList : losslessList;
  const fallback = wantQuant ? losslessList : quantizedList;
  const privateFallback = ranked(
    [...category(group, { quantized: wantQuant, private: true }), ...category(group, { quantized: !wantQuant, private: true })]
      .filter((e) => !e.archived),
    use,
  );
  const emptyCategory = primary.length === 0;
  const effectiveQuant = primary.length ? wantQuant : fallback.length ? !wantQuant : wantQuant;
  const list = primary.length ? primary : fallback.length ? fallback : privateFallback;
  const top = list[0];
  const chosen = (id) => { const e = list.find((x) => x.id === id) || board.byId.get(id); return e?.model === top.model && e.tier === top.tier ? e : null; };
  const left = chosen(state.left) || top, other = (e) => e && e.id !== left.id;
  const rival = [chosen(state.run), ...list, ...fallback].find(other) || null;
  const shown = list.map((e) => (has(value(e)) ? show(value(e)) : null));
  const numbers = shown.map((s, i) => (s === null || unsound(list[i], field) ? null : Number(s.replace(/[,%]/g, ""))));
  const finiteNums = numbers.filter((n) => n !== null);
  const most = max || (finiteNums.length ? Math.max(...finiteNums) : 1);
  const modeWord = effectiveQuant ? "quantized" : "lossless";
  return {
    emptyCategory,
    top,
    left,
    rival,
    reason: reasonFor(use, list, group.tier, effectiveQuant),
    weights: weightsFor(state, top, effectiveQuant, losslessList, quantizedList),
    cautions: [...cautionsFor(top), ...SPEEDS.filter((f) => top.stars[f]).map((f) => top.stars[f])],
    footnotes: [left, rival].filter(Boolean).flatMap((e) => FACTS.filter((f) => e.stars[f.field]).map((f) => `* ${e.name}: ${e.stars[f.field]}`)),
    races: races(use, left, rival),
    facts: FACTS.filter((f) => !f.only || f.only(left?.model ?? model)).map((f) => {
      const [a, b] = [left, rival].map((e) => (e ? f.value(e) : null));
      const [top_, rival_] = [a, b].map((v, i) => (has(v) ? starred([left, rival][i], f.field, f.show(v, [left, rival][i])) : "Not measured"));
      const fair = ![left, rival].some((e) => e && unsound(e, f.field));
      const alike = !f.alike || !has(a) || !has(b) || f.alike(left) === f.alike(rival);
      const gap = fair && alike && has(a) && has(b) && f.show(a, left) !== f.show(b, rival) ? (a - b) * f.better : 0;
      const share = (mine, theirs) => (gap && mine >= 0 && theirs >= 0 ? Math.min(1, f.better > 0 ? mine / theirs : theirs / mine) : 1);
      const shares = f.better && alike && has(a) && (has(b) || !rival) ? { top: share(a, b), rival: rival ? share(b, a) : 0 } : null;
      return { label: f.label, hint: f.hint, words: f.words, top: top_, rival: rival ? rival_ : "", shares, winner: gap > 0 ? "top" : gap < 0 ? "rival" : "" };
    }),
    title: list.length === 1 ? `The one ${modeWord} engine tested` : `${list.length} ${modeWord} engines, ranked for ${label}`,
    head,
    rows: list.map((engine, i) => ({
      engine, badges: badgeWords(engine), value: shown[i] === null ? "–" : starred(engine, field, shown[i]), share: numbers[i] === null || !most ? 0 : numbers[i] / most,
      place: numbers[i] === null || list.length === 1 ? "–" : 1 + numbers.filter((n) => n !== null && n > numbers[i]).length,
    })),
  };
}

export function menu(kind, board, state) {
  const quantized = Boolean(state.quantized);
  const showPrivate = Boolean(state.private);
  const active = (g) => category(g, { quantized, private: showPrivate }).filter((e) => !e.archived);
  const modeGroups = board.groups.filter((g) => active(g).length > 0);
  const option = (label, note, current, units, next) => ({ label, note, current, units, state: { ...state, run: null, left: null, ...next } });
  const tested = (g) => `${count(active(g).length, quantized ? "quantized engine" : "lossless engine")} tested`;
  if (kind === "use") return Object.entries(USES).map(([use, u]) => option(u.label[0].toUpperCase() + u.label.slice(1), u.note, use === state.use, 0, { use }));
  if (kind === "sparks") return [...new Set(modeGroups.map((g) => g.tier))].sort().map((tier) => {
    const g = modeGroups.find((x) => x.model === state.model && x.tier === tier) || nearest(board, null, tier, quantized, showPrivate);
    return option(sparks(tier), g.model === state.model ? `${tested(g)} with ${g.model}` : `${state.model} isn’t tested here. Shows ${g.model}`, tier === state.tier, tier, { tier, model: g.model });
  });
  if (kind === "left" || kind === "rival") {
    const { top, left, rival } = view(board, state), { value, show } = USES[state.use], mine = kind === "left" ? left : rival, theirs = kind === "left" ? rival : left;
    const entries = view(board, state).rows.map((r) => r.engine);
    return [...(entries.some((e) => e.id === mine.id) ? [] : [mine]), ...entries].map((e) => {
      const pair = [e, e.id === theirs?.id ? mine : theirs], [l, r] = kind === "left" ? pair : pair.reverse();
      return option(e.name, `${has(value(e)) ? starred(e, USES[state.use].field, show(value(e))) : "Not measured"} · ${e.weights.label}`, e.id === mine.id, 0, { left: l.id === top.id ? null : l.id, run: r?.id ?? null });
    });
  }
  const groups = [...new Set(modeGroups.map((g) => g.model))].map((model) => nearest(board, model, state.tier, quantized, showPrivate));
  const here = (g) => g.tier === state.tier;
  return groups.sort((a, b) => here(b) - here(a) || active(b).length - active(a).length)
    .map((g) => option(g.model, tested(g) + (here(g) ? "" : ` on ${sparks(g.tier)}`), g.model === state.model, here(g) ? 0 : g.tier, { model: g.model, tier: g.tier }));
}
