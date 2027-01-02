// SPDX-License-Identifier: AGPL-3.0-only
// Turns leaderboard.json into answers. No DOM here, so node can test it.

export const REPO = "https://github.com/Enntity/sparkmodelbench";

export const has = (v) => v !== null && v !== undefined;
const fixed = (digits) => (v) => v.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
export const one = fixed(1);
export const whole = fixed(0);
export const seconds = (v) => (v < 0.005 ? "<0.01" : fixed(v < 1 ? 2 : 1)(v)) + " s";
export const signed = (v) => (Math.abs(v) < 0.0005 ? "" : v > 0 ? "+" : "−") + Math.abs(v).toFixed(3);
export const slug = (v) => String(v ?? "").toLowerCase().replace(/[^a-z0-9]+/g, "");
const count = (n, noun) => `${n} ${noun}${n === 1 ? "" : "s"}`;
export const sparks = (n) => count(n, "Spark");
// Older links called this category unchanged, native or lossless.
export const OFFICIAL = ["official", "unchanged", "native", "lossless"];
// Replay times. Two decimals under ten seconds, so a close race still shows a gap.
export const clock = (v, total) => v.toFixed(total < 10 ? 2 : 1);

// What someone wants the engine for. Each use ranks by one published measurement.
export const USES = {
  everything: { label: "everything", note: "SparkIndex: speed, accuracy and long context together", head: "SparkIndex, out of 100", value: (e) => e.index, show: one, max: 100 },
  code: { field: "code", label: "writing code", note: "Fastest at streaming code", head: "Code, tokens per second", value: (e) => e.code, show: one, say: (e) => `Writes code at ${whole(e.code)} tokens a second` },
  documents: { field: "read", label: "long documents", note: "Fastest at reading a 32K-token prompt", head: "32K prompt, tokens read per second", value: (e) => e.read, show: whole, say: (e) => `Reads a 32K-token prompt in ${seconds(e.wait32)}` },
  users: { label: "many users at once", note: "Most output across eight requests together", head: "8 requests, total tokens per second", value: (e) => e.eight, show: one, say: (e) => `Serves eight requests at ${whole(e.eight)} tokens a second combined` },
  answers: { label: "correct answers", note: "Best at tasks, long-context recall and prompt predictions", head: "Correctness and recall points, out of 41", value: (e) => e.correct, show: one, max: 41, say: (e) => `Earns ${one(e.correct)} of 41 correctness and recall points` },
};

// better: 1 when higher wins, -1 when lower wins, 0 when neither does.
export const FACTS = [
  { label: "Weights", hint: "as released, or altered", value: (e) => e.weights.label, show: String, better: 0, words: true },
  { label: "SparkIndex", hint: "full score, out of 100", value: (e) => e.index, show: one, better: 1 },
  { label: "Writes code", hint: "tokens per second", field: "code", value: (e) => e.code, show: one, better: 1 },
  { label: "Writes prose", hint: "tokens per second", field: "prose", value: (e) => e.prose, show: one, better: 1 },
  { label: "Reads a 32K prompt", hint: "cold prefill", field: "read", value: (e) => e.wait32, show: seconds, better: -1 },
  { label: "Reads it again", hint: "cached replay", value: (e) => e.again, show: seconds, better: -1 },
  { label: "Eight requests at once", hint: "total tokens per second", value: (e) => e.eight, show: one, better: 1 },
  { label: "Four long requests", hint: "time to finish all four", field: "four", value: (e) => e.four, show: seconds, better: -1 },
  { label: "Agent tasks passed", hint: "out of 12", field: "tasks", value: (e) => e.tasks, show: String, better: 1 },
  { label: "Long-context lookups", hint: "share correct", field: "lookups", value: (e) => (e.lookupsOf ? e.lookups / e.lookupsOf : null), show: (v, e) => `${e.lookups}/${e.lookupsOf}`, better: 1 },
  { label: "Prompt NLL vs reference", hint: "full marks at +0.015 or less", field: "nll", value: (e) => e.nll, show: signed, better: 0 },
];

function clockPolicy(run) {
  if (run.gpu_clock_limit_mhz) return `${whole(run.gpu_clock_limit_mhz)} MHz cap`;
  return run.gpu_clock_capped === false ? "uncapped GPU clock" : "";
}

// The receipt names the exact checkpoint: "unsloth/Model-GGUF (UD-Q4_K_XL)" is the unsloth UD-Q4_K_XL quant.
function quantName(run) {
  const [, org, repo, file] = /^([\w.-]+)\/([\w.-]+)(?: \(([\w.-]+))?/.exec(run.appliance.model) || [];
  if (!org) return null;
  const model = [run.model_display, run.model_family].find((m) => (file || repo).toLowerCase().startsWith(m.toLowerCase() + "-"));
  return `${org === "nvidia" ? "NVIDIA" : org} ${(file || repo).slice(model ? model.length + 1 : 0)}`;
}

// Whose weights are these, and does the engine run them as released? The label names a quant's publisher and never rates it.
function servedWeights(run) {
  const { kv } = run.precision, is = (label, says, more) => ({ official: false, published: false, label, says, ...more });
  if (run.badges.official) return is("Official weights", "It runs the model maker’s official weights, unmodified.", { official: true });
  if (run.badges.native) {
    const name = quantName(run);
    return name && run.precision.target === "reduced" ? is(`${name} quant`, `It runs the ${name} quant as published. The model’s maker didn’t make this quant.`, { published: true })
      : is("Unidentified checkpoint", "It runs its checkpoint unmodified, but we can’t identify the release.");
  }
  if (run.checkpoint_use === "modified") return is("Modified weights or math", "It modifies the weights or how they’re computed.");
  if (run.checkpoint_use === "as_shipped" && kv !== "unknown") {
    const format = kv === "other-reduced" ? "" : kv.toUpperCase();
    return is(`Compressed KV cache${format && `: ${format}`}`, `It keeps the weights but compresses its KV cache${format && ` to ${format}`}.`);
  }
  return is("Weights not verified", "We couldn’t verify which weights it runs or how.");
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

const names = { text: "Text", chat: "Multi-turn chat", tools: "Tool calling", reasoning: "Reasoning",
  context: "Context", vision: "Vision", video: "Video", audio: "Audio", structured: "Structured output" };

function support(run) {
  const { status, features = {}, context } = run.capabilities || {};
  const complete = status === "complete";
  const limits = Object.entries(features).filter(([, v]) => ["disabled", "unsupported", "limited"].includes(v));
  const summary = complete ? "Full features" : limits.length
    ? limits.map(([k, v]) => `${names[k]} ${v}`).join(" · ") : "Features unverified";
  const descriptions = Object.fromEntries(Object.entries(features).map(([key, value]) => {
    const size = key === "context" && context ? ` (native ${whole(context)})` : "";
    return [key, `${names[key]}${size} · ${value === "reported" ? "reported, unverified" : value}`];
  }));
  const missing = limits.some(([, state]) => state === "disabled" || state === "unsupported");
  return { complete, summary, descriptions, details: Object.values(descriptions), missing,
    limited: limits.length > 0, limitKeys: limits.map(([key]) => key) };
}

function toEngine(run) {
  const { decode, prefill, concurrency, c4, quality, needles, fidelity } = run.metrics;
  const s = run.composite.subscores;
  const deltas = [fidelity?.short_delta_nll, fidelity?.long_32k_delta_nll].filter(has);
  const receipts = `${REPO}/tree/main/leaderboard/runs/${encodeURIComponent(run.id)}`;
  const https = (url) => (url?.startsWith("https://") ? url : null);
  const device = run.hardware_group.replace(/^\d+\s*[×x]\s*/i, "");
  const clock = clockPolicy(run);
  // A base repository or a run receipt cannot substitute for a missing build.
  const access = run.build_access;
  const source = ["public", "legacy"].includes(access) ? https(run.source_url) : null;
  const unavailable = access === "private" ? "Private build" : access === "unreleased" ? "Unreleased build"
    : !source && access !== "reference" ? "Build unavailable" : "";
  const engine = {
    id: run.id, model: run.model_family, tier: Number(run.tp_tier.match(/^tp(\d+)/)[1]),
    full: run.engine_display, variant: run.model_display, archived: run.is_current_best === false,
    isLatest: run.is_latest_release !== false,
    setup: [run.precision_short, device === "DGX Spark" ? "" : device, clock, run.engine_vendor === "Enntity" ? "Made by Enntity" : ""].filter(Boolean).join(" · "),
    support: support(run), base: run.base_engine || "", unavailable, source, receipts, card: https(run.card_url),
    reference: access === "reference" ? https(run.source_url) : null,
    familyKey: JSON.stringify([run.engine_family || run.package || run.id, run.ranking_mode || "default"]),
    alternatives: run.history_count || 0,
    date: run.date, package: run.package, detail: run.precision_detail, context: run.context_limit, notes: run.notes, pillars: run.composite.pillars,
    index: run.composite.total, exact: run.composite.total_exact,
    // Task speed is left out: this ranks being right, not being quick.
    taskPoints: s.task_checks, gatePoints: s.decode_gates,
    correct: s.task_checks + s.decode_gates + s.needles + s.fidelity_short + s.fidelity_32k,
    code: decode?.code?.tokens_s, prose: decode?.prose?.tokens_s, structured: decode?.structured?.tokens_s,
    wait32: prefill?.["32768"]?.cold_ttft_s,
    read: prefill?.["32768"]?.cold_tokens_s, again: prefill?.["32768"]?.replay_ttft_s,
    eight: concurrency?.["8"]?.aggregate_tokens_s, stream: concurrency?.["8"]?.stream_tokens_s, streamWait: concurrency?.["8"]?.stream_ttft_s,
    four: c4?.median_wall_s, fourRound: fourRound(c4), tasks: quality?.passed, tasksOf: quality?.total, lookups: needles?.passed, lookupsOf: needles?.total,
    clock, ours: run.engine_vendor === "Enntity", stars: starsFor(run),
    nll: deltas.length ? Math.max(...deltas) : null,
    weights: servedWeights(run), badges: run.badges, temperature: run.fixed_temperature,
  };
  engine.words = [engine.full, engine.support.summary, ...engine.support.details, engine.base, engine.unavailable, run.engine_vendor, engine.model, engine.variant, engine.setup, device, run.gpu_clock_limit_mhz, engine.detail, run.appliance.drafter, engine.weights.label, badgeWords(engine)].join(" ").toLowerCase();
  return engine;
}

// Short names keep a one-word mode such as (Strict), because it changes what you run. Then falling back to the full name, then the model variant, until each is unique.
function nameEngines(engines) {
  const options = [(e) => /^[^(·[]+ \([A-Z][a-z]+\)/.exec(e.full)?.[0] || e.full.split(/ \(| · | \[/)[0], (e) => e.full, (e) => `${e.full}, ${e.variant}`, (e) => `${e.full}, ${e.id}`];
  for (const e of engines) e.name = options.map((f) => f(e)).find((name, i) => engines.filter((x) => options[i](x) === name).length === 1);
}

// Keep superseded releases visible in history without reviving them when
// the current release no longer qualifies for a weights category.
function categoryRuns(runs) {
  const seen = new Set();
  const rows = [...runs].sort((a, b) => b.exact - a.exact || b.date.localeCompare(a.date) || (a.id < b.id ? 1 : a.id > b.id ? -1 : 0))
    .map((e) => {
      const key = e.familyKey, archived = !e.isLatest || seen.has(key);
      if (!archived) seen.add(key);
      return { ...e, archived, name: archived ? `${e.full} (archived)` : e.full };
    });
  nameEngines(rows.filter((e) => !e.archived));
  return rows;
}

// A category only selects candidates. It never recalculates SparkIndex.
export function qualification(run, score, banks) {
  const { quality, needles, decode, fidelity } = run.metrics;
  const gaps = [];
  const enough = (passed, total) => total > 0 && passed >= 0.9 * total;
  if (run.capabilities?.status !== "complete") gaps.push("full feature support");
  if (!enough(quality?.passed, quality?.total)) gaps.push("task accuracy");
  if (!enough(needles?.passed, needles?.total) || !needles?.depths_total || needles.depths_run !== needles.depths_total) gaps.push("retrieval");
  const gates = ["code", "prose", "structured"].map((k) => decode?.[k]);
  if (!gates.every((g) => g?.gate_total > 0) ||
      !enough(gates.reduce((n, g) => n + g.gate_passed, 0), gates.reduce((n, g) => n + g.gate_total, 0))) gaps.push("completion");
  if (!fidelity?.supported || fidelity.long_32k_status !== "verified" || fidelity.non_finite ||
      ![fidelity.short_delta_nll, fidelity.long_32k_delta_nll].every((n) => Number.isFinite(n) && n <= 0.015)) gaps.push("prompt fidelity");
  const reference = banks?.includes(run.model_family), gen = score?.generation;
  if (reference !== false && !(score?.measured_decode === 2 && gen?.status === "reviewed" &&
      gen.probe === "answers-v3" && ["1", "4"].every((w) => gen.profiles?.[w]?.agreement >= 0.9))) gaps.push("reviewed decode fidelity");
  return { gaps, noReference: reference === false };
}

export function category(group, state) {
  return state.official ? group.official : state.qualified ? group.qualified : group.all;
}

// The compiler selects representatives independently for each scoring version.
export function loadBoard(data, preview = false) {
  const engines = data.runs.map((run) => {
    const e = toEngine(run);
    e.qualification = qualification(run, data.sparkindex_24?.[run.id], data.answer_reference_models);
    if (!preview) return e;
    const score = data.sparkindex_24[run.id];
    return { ...e, raw: e.index, preview: score, index: score.total,
      exact: score.total_exact, archived: !score.is_current_best };
  });
  const groups = new Map();
  for (const e of engines) {
    if (e.archived) { e.name = `${e.full} (archived)`; continue; }
    const key = `${e.model}/${e.tier}`;
    if (!groups.has(key)) groups.set(key, { model: e.model, tier: e.tier, engines: [] });
    groups.get(key).engines.push(e);
  }
  for (const g of groups.values()) {
    nameEngines(g.engines);
    const runs = engines.filter((e) => e.model === g.model && e.tier === g.tier);
    g.all = runs;
    g.qualified = categoryRuns(runs.filter((e) => !e.qualification.gaps.length));
    g.official = categoryRuns(runs.filter((e) => e.weights.official));
    g.published = categoryRuns(runs.filter((e) => e.weights.published)).filter((e) => !e.archived);
  }
  return {
    byId: new Map(engines.map((e) => [e.id, e])),
    groups: [...groups.values()].sort((a, b) => b.engines.length - a.engines.length || a.model.localeCompare(b.model)),
    updated: data.runs.reduce((last, r) => (r.date > last ? r.date : last), ""),
  };
}

// Groups are sorted by size, so the first match is the most tested one.
function nearest(board, model, tier) {
  const { groups } = board;
  return groups.find((g) => g.model === model && g.tier === tier) || groups.find((g) => g.model === model) || groups.find((g) => g.tier === tier) || groups[0];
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
  const filter = params.get("weights");
  const qualified = filter === "qualified" || (!OFFICIAL.includes(filter) && filter !== "all" && !engine("run") && !engine("left"));
  const eligible = board.groups.filter((g) => g.qualified.some((e) => !e.archived));
  const source = qualified && eligible.length && !params.has("model") && !params.has("tier")
    ? { groups: eligible.slice().sort((a, b) => b.qualified.filter((e) => !e.archived).length - a.qualified.filter((e) => !e.archived).length) } : board;
  const { model, tier } = engine("run") || nearest(source, params.get("model"), Number(params.get("tier")?.slice(2)));
  return { model, tier, ...(qualified && { qualified }), use: Object.hasOwn(USES, asked) ? asked : "everything", official: OFFICIAL.includes(params.get("weights")), run: engine("run")?.id || null, left: engine("left")?.id || null };
}

export function writeLink({ model, tier, use, official, qualified, run, left }) {
  const params = new URLSearchParams({ model, tier: "tp" + tier });
  if (use !== "everything") params.set("for", use);
  params.set("weights", official ? "official" : qualified ? "qualified" : "all");
  if (run) params.set("run", run);
  if (left) params.set("left", left);
  return "?" + params;
}

/* The races: replays built from measured waits, speeds and finish times. */

const LONGEST = 15; // seconds on screen before a race plays faster

function firstRace(use, left, rival) {
  const each = rival ? "Each" : "It", name = "One request", field = "code";
  const single = (wait, rate, tokens) => (e) => (e[rate] ? { total: (e[wait] || 0) + tokens / e[rate], streams: [{ arrive: 0, first: e[wait] || 0, rate: e[rate] }] } : null);
  if (use === "users") return { name: "Eight short requests", tokens: 256, run: single("streamWait", "stream", 256), note: "One of eight requests sent together, writing 256 tokens of code." };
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

function reasonFor(use, list, tier, official, qualified) {
  const [top, next] = list, { value, show, say } = USES[use];
  if (!next) return `It’s the only engine ${qualified ? "meeting the default requirements" : official ? "running the official weights" : "tested for this model"} on ${sparks(tier)} so far, scoring ${one(top.index)} out of 100.`;
  if (use === "everything") {
    const near = list.filter((e) => e !== top && top.index - e.index < 1.05).length;
    return near
      ? `It scores ${one(top.index)} out of 100, but it’s close: ${near === 1 ? `${next.name} is` : `${near} others are`} within a point. Pick a use above to separate them.`
      : `It scores ${one(top.index)} out of 100, ${one(top.index - next.index)} points ahead of ${next.name}.`;
  }
  const { field } = USES[use], mine = value(top), theirs = unsound(next, field) && !unsound(top, field) ? null : value(next);
  if (!has(mine)) return "No engine has been measured on this yet, so this is the highest full score.";
  const percent = has(theirs) ? Math.round((mine / theirs - 1) * 100) : null;
  const lead = percent === null ? "the only engine with a full result on this"
    : show(mine) === show(theirs) || (use !== "answers" && percent < 1) ? `level with ${next.name}`
    : use === "answers" ? `ahead of ${next.name}` : `${percent}% faster than ${next.name}`;
  const place = 1 + list.filter((e) => e.index > top.index).length;
  const overall = place === 1 ? "" : ` On the full score it places ${place} of ${list.length}${official ? " engines on official weights" : ""}, behind ${best(list).name}.`;
  return `${say(top)}, ${lead}.${overall}`;
}

// What the engine on official weights gives up against the overall pick, in terms of the chosen use.
function costOf(use, top, alt) {
  const slower = (a, b) => {
    const percent = Math.round((1 - b / a) * 100);
    return percent >= 1 ? `${percent}% slower` : percent <= -1 ? `${-percent}% faster` : "at the same speed";
  };
  const points = (a, b) => { const gap = Number(one(a)) - Number(one(b)); return gap > 0 ? `${one(gap)} points lower` : "level with the pick above"; };
  if (use === "everything") {
    const code = has(top.code) && has(alt.code) && !unsound(top, "code") && !unsound(alt, "code") ? `, and writes code ${slower(top.code, alt.code)}` : "";
    return `${alt.name} scores ${one(alt.index)}, ${points(top.index, alt.index)}${code}.`;
  }
  const { value, say } = USES[use], [a, b] = [top, alt].map(value);
  if (!has(b)) return `${alt.name} hasn’t been measured on this, but scores ${one(alt.index)} out of 100.`;
  const said = say(alt);
  return `${alt.name} ${said[0].toLowerCase()}${said.slice(1)}, ${use === "answers" ? points(a, b) : slower(a, b)}.`;
}

function weightsFor(state, everyone, top, official, exact) {
  const says = top.weights.says, change = (next) => ({ ...state, run: null, left: null, ...next });
  if (official) {
    const overall = everyone[0];
    return { says, offer: overall.id === top.id ? "It’s the top pick either way." : `With any weights, ${overall.name} comes first.`, action: "Use any weights", next: change({ official: false }) };
  }
  if (top.weights.official) return { says, offer: "", action: "", next: null };
  const alt = exact[0];
  if (!alt) return { says, offer: "No current release here qualifies for Official weights.", action: "", next: null };
  return { says, offer: `Want the official weights? ${costOf(state.use, top, alt)} ${alt.support.summary}.`, action: `Run ${alt.name} instead`, next: change({ official: true, run: top.id }) };
}

export function cautionsFor(e) {
  const { lossy, incomplete } = e.badges, out = [];
  if (e.unavailable) out.push(e.unavailable + ". The tested build is unavailable for download. Its measurements and receipts remain on the board.");
  if (lossy) out.push(`Predictions drift: it finds a fixed text harder to predict than the reference, by ${signed(e.nll)} NLL.`);
  if (incomplete) {
    const gaps = [incomplete.short || incomplete.long_32k ? "prompt predictions" : "", incomplete.prefill ? "cold reading speed" : ""].filter(Boolean);
    out.push(`Incomplete: not every check of its ${gaps.join(" and ")} could be verified.`);
  }
  if (has(e.temperature)) out.push(`Its server uses a fixed temperature of ${one(e.temperature)}, where the tests ask for 0.`);
  return out;
}

export const warningsFor = (e) => [
  e.badges.lossy && { icon: "drift", label: "Predictions drift", about: "The engine finds the test text harder to predict than the reference." },
  e.badges.incomplete && { icon: "incomplete", label: "Incomplete", about: "Some prompt prediction or cold reading checks could not be verified." },
  has(e.temperature) && { icon: "temperature", label: `Temp ${one(e.temperature)}`, about: "The server used a fixed temperature when the benchmark requested zero." },
].filter(Boolean);
export const badgeWords = (e) => warningsFor(e).map((w) => w.label).join(", ");

export function view(board, state) {
  const { model, tier, use } = state, { value, show, max, head, label, field } = USES[use];
  const group = nearest(board, model, tier);
  const everyone = ranked(group.engines, use), exact = ranked(group.official.filter((e) => !e.archived), use);
  const official = state.official && exact.length > 0, qualified = state.qualified && !state.official;
  const list = qualified ? ranked(group.qualified.filter((e) => !e.archived), use) : official ? exact : everyone;
  if (!list.length) return { emptyCategory: true, rows: [] };
  const top = list[0];
  const chosen = (id) => { const e = list.find((x) => x.id === id) || (!qualified && board.byId.get(id)); return e?.model === top.model && e.tier === top.tier ? e : null; };
  const left = chosen(state.left) || top, other = (e) => e && e.id !== left.id;
  const rival = [chosen(state.run), ...list, ...(qualified ? [] : everyone)].find(other) || null;
  const shown = list.map((e) => (has(value(e)) ? show(value(e)) : null));
  const numbers = shown.map((s, i) => (s === null || unsound(list[i], field) ? null : Number(s.replace(/,/g, ""))));
  const most = max || Math.max(...numbers);
  return {
    emptyCategory: state.official && !official, top, left, rival, reason: reasonFor(use, list, tier, official, qualified), weights: weightsFor(state, everyone, top, official, exact), cautions: [...cautionsFor(top), ...SPEEDS.filter((f) => top.stars[f]).map((f) => top.stars[f])],
    footnotes: [left, rival].filter(Boolean).flatMap((e) => FACTS.filter((f) => e.stars[f.field]).map((f) => `* ${e.name}: ${e.stars[f.field]}`)),
    races: races(use, left, rival),
    facts: FACTS.map((f) => {
      const [a, b] = [left, rival].map((e) => (e ? f.value(e) : null));
      const [top_, rival_] = [a, b].map((v, i) => (has(v) ? starred([left, rival][i], f.field, f.show(v, [left, rival][i])) : "Not measured"));
      const fair = ![left, rival].some((e) => e && unsound(e, f.field));
      const gap = fair && has(a) && has(b) && f.show(a, left) !== f.show(b, rival) ? (a - b) * f.better : 0;
      const share = (mine, theirs) => (gap && mine >= 0 && theirs >= 0 ? Math.min(1, f.better > 0 ? mine / theirs : theirs / mine) : 1);
      const shares = f.better && has(a) && (has(b) || !rival) ? { top: share(a, b), rival: rival ? share(b, a) : 0 } : null;
      return { label: f.label, hint: f.hint, words: f.words, top: top_, rival: rival ? rival_ : "", shares, winner: gap > 0 ? "top" : gap < 0 ? "rival" : "" };
    }),
    title: qualified ? `Qualified engines for ${label}` : list.length === 1 ? `The one ${official ? "engine on official weights" : "engine tested"}` : `${official ? `${list.length} engines on official weights` : `All ${list.length} engines`}, ranked for ${label}`, head,
    rows: list.map((engine, i) => ({
      engine, badges: badgeWords(engine), value: shown[i] === null ? "–" : starred(engine, field, shown[i]), share: numbers[i] === null ? 0 : numbers[i] / most,
      place: numbers[i] === null || list.length === 1 ? "–" : 1 + numbers.filter((n) => n !== null && n > numbers[i]).length,
    })),
  };
}

export function menu(kind, board, state) {
  const option = (label, note, current, units, next) => ({ label, note, current, units, state: { ...state, run: null, left: null, ...next } });
  const all = (g, where = "") => `${count(g.engines.length, "engine")} tested${where}`, some = (g) => g.official.filter((e) => !e.archived).length;
  const tested = (g, where) => state.qualified ? `${g.qualified.filter((e) => !e.archived).length} qualified${where || ""}` : (!state.official ? all(g, where) : some(g) ? `${count(some(g), "engine")} on official weights${where || ""}` : `${all(g, where)}, none on official weights`);
  // Keep the selected category even when it has no entries.
  const move = (g) => ({ model: g.model, tier: g.tier, official: state.official });
  if (kind === "weights") {
    const g = nearest(board, state.model, state.tier);
    return [
      option("Qualified", "Full features and verified quality checks", Boolean(state.qualified), 0, { qualified: true, official: false }),
      option("All engines", `Includes quants and modified builds. ${all(g)}`, !state.official && !state.qualified, 0, { qualified: false, official: false }),
      option("Official weights", `The model maker’s own release, unmodified. ${some(g) ? `${count(some(g), "engine")} tested` : "No current entries. See alternatives on the board"}`, state.official, 0, { qualified: false, official: true }),
    ];
  }
  if (kind === "use") return Object.entries(USES).map(([use, u]) => option(u.label[0].toUpperCase() + u.label.slice(1), u.note, use === state.use, 0, { use }));
  if (kind === "sparks") return [...new Set(board.groups.map((g) => g.tier))].sort().map((tier) => {
    const g = board.groups.find((x) => x.model === state.model && x.tier === tier) || nearest(board, null, tier);
    return option(sparks(tier), g.model === state.model ? tested(g, ` with ${g.model}`) : `${state.model} isn’t tested here. Shows ${g.model}`, tier === state.tier, tier, move(g));
  });
  if (kind === "left" || kind === "rival") {
    const { top, left, rival } = view(board, state), { value, show } = USES[state.use], mine = kind === "left" ? left : rival, theirs = kind === "left" ? rival : left;
    const entries = view(board, state).rows.map((r) => r.engine);
    return [...(entries.some((e) => e.id === mine.id) ? [] : [mine]), ...entries].map((e) => {
      const pair = [e, e.id === theirs?.id ? mine : theirs], [l, r] = kind === "left" ? pair : pair.reverse();
      return option(e.name, `${has(value(e)) ? starred(e, USES[state.use].field, show(value(e))) : "Not measured"} · ${e.weights.label}`, e.id === mine.id, 0, { left: l.id === top.id ? null : l.id, run: r?.id ?? null });
    });
  }
  const groups = [...new Set(board.groups.map((g) => g.model))].map((model) => nearest(board, model, state.tier));
  const here = (g) => g.tier === state.tier;
  return groups.sort((a, b) => here(b) - here(a) || b.engines.length - a.engines.length)
    .map((g) => option(g.model, tested(g, here(g) ? "" : ` on ${sparks(g.tier)}`), g.model === state.model, here(g) ? 0 : g.tier, move(g)));
}
