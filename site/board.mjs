// SPDX-License-Identifier: AGPL-3.0-only
// The leaderboard view: lossless by default, switch for quantized, no "all" mode. No DOM here, so node can test it.
import { category as categoryRuns, cautionsFor, has, one, pct, seconds, signed, slug, sparks, starred, unsound, warningsFor, whole } from "./picks.mjs?v=14";

// Capability groups in the same canonical order as protocol.json, run.py --group, and CARD.md.
export const COLUMN_GROUPS = [
  { id: "overall", label: "", about: "SparkIndex 3.0 composite score" },
  { id: "correctness", label: "Correctness", about: "Weight/math fidelity (prompt NLL) and batch-invariant determinism" },
  { id: "agents", label: "Agents", about: "End-to-end tool-calling agent tasks and high-res GUI computer use" },
  { id: "smoothness", label: "Smoothness", about: "Stream gaps under mixed traffic, 131K prefill tail stalls, and staggered C4" },
  { id: "concurrency", label: "Concurrency", about: "Single-stream decode, C8/C32/C64 bursts, and 64 multi-turn long sessions" },
  { id: "context", label: "Long context", about: "Cold prefill speed, 16K–1M 2-hop recall, and multi-session KV retention" },
  { id: "compliance", label: "API", about: "Verified OpenAI & agent API compliance" },
];

// The keys are the sort names older links use. lower: smaller is better. mark: the table marks its best.
// part: the part of the score it counts towards, which sets its color. award: the badge its best engine wins. field: where the engine keeps it.
export const COLUMNS = [
  { key: "composite", group: "overall", about: "Full SparkIndex 3.0 score: quality, computer use, concurrency, long context, fidelity, energy and compliance", label: "SparkIndex", unit: "of 100", mark: true, value: (e) => e.exact, show: (e) => one(e.index) },
  // 1. Correctness & Fidelity
  { key: "fidelity_nll", group: "correctness", field: "nll", part: "fidelity", about: "How much harder it finds a fixed text to predict than the reference does. Full marks at +0.015 or less", label: "NLL", unit: "vs ref", lower: true, value: (e) => e.nll, show: (e) => signed(e.nll) },
  { key: "determinism", group: "correctness", part: "fidelity", award: "Batch-invariant", about: "Temp=0 exact match between solo c1 and busy batch", label: "Determinism", unit: "batch-inv", mark: true, value: (e) => e.detRate, show: (e) => pct(e.detRate) },
  // 2. Agents & Computer Use
  { key: "quality", group: "agents", field: "tasks", part: "quality", about: "Agent tasks passed", label: "Tasks", unit: "passed", value: (e) => part(e.tasks, e.tasksOf), show: (e) => `${e.tasks}/${e.tasksOf}` },
  { key: "computer_use", group: "agents", field: "computer_use", part: "computer_use", award: "Best computer use", about: "High-res UI grounding, multi-step GUI agent loops and concurrent vision", label: "Computer use", unit: "passed", mark: true, value: (e) => part(e.cuPassed, e.cuTotal), show: (e) => `${e.cuPassed}/${e.cuTotal}` },
  // 3. Pacing & Smoothness
  { key: "pacing_gap", group: "smoothness", part: "c4", award: "Smoothest stream", about: "p99 pause between two pieces of streamed text under mixed traffic. One piece can hold several tokens", label: "Stream gap", unit: "p99 ms", lower: true, mark: true, value: (e) => e.gapP99, show: (e) => one(e.gapP99) },
  { key: "prefill_stall", group: "smoothness", part: "c4", award: "Lowest stall", about: "Decode p99 stall during a cold 131K prefill", label: "Prefill stall", unit: "p99 s", lower: true, mark: true, value: (e) => e.stallP99, show: (e) => seconds(e.stallP99) },
  { key: "c4_wall", group: "smoothness", field: "four", part: "c4", award: "Fastest 4 at once", about: "Time to finish four 16K prompts that arrive a second apart", label: "4 at once", unit: "seconds", lower: true, mark: true, value: (e) => e.four, show: (e) => seconds(e.four) },
  // 4. Concurrency & Throughput
  { key: "decode_code", group: "concurrency", field: "code", part: "decode", award: "Fastest code", about: "Writing code for one person", label: "Code", unit: "tok/s", mark: true, bar: true, value: (e) => e.code, show: (e) => one(e.code) },
  { key: "c8_agg", group: "concurrency", part: "concurrency", award: "Fastest 8 at once", about: "Eight short requests together, combined", label: "8 at once", unit: "tok/s", mark: true, bar: true, value: (e) => e.eight, show: (e) => one(e.eight) },
  { key: "c32_agg", group: "concurrency", part: "concurrency", award: "Fastest 32 at once", about: "32 concurrent requests combined", label: "32 at once", unit: "tok/s", mark: true, bar: true, value: (e) => e.thirtyTwo, show: (e) => one(e.thirtyTwo) },
  { key: "c64_agg", group: "concurrency", part: "concurrency", award: "Fastest 64 at once", about: "64 concurrent requests combined", label: "64 at once", unit: "tok/s", mark: true, bar: true, value: (e) => e.sixtyFour, show: (e) => one(e.sixtyFour) },
  { key: "sessions_64", group: "concurrency", part: "concurrency", award: "Fastest 64 sessions", about: "64 concurrent multi-turn long-context sessions combined", label: "64 sessions", unit: "tok/s", mark: true, bar: true, value: (e) => e.sessions64, show: (e) => one(e.sessions64) },
  { key: "efficiency", group: "concurrency", part: "efficiency", award: "Most energy efficient", about: "Energy per output token, one request at a time and in bursts, less time slowed by heat. Needs system-wide power, which each Spark’s own sensor can give", label: "Energy", unit: "pts of 6", mark: true, value: (e) => e.energyPoints, show: (e) => one(e.energyPoints) },
  // 5. Long Context & KV Cache
  { key: "prefill_32k", group: "context", field: "read", part: "prefill", award: "Fastest reader", about: "Reading a new 32K-token prompt", label: "Reads 32K", unit: "tok/s", mark: true, bar: true, value: (e) => e.read, show: (e) => whole(e.read) },
  { key: "needles", group: "context", field: "lookups", part: "fidelity", about: "Facts found in 16K to 1M of context", label: "Lookups", unit: "correct", value: (e) => part(e.lookups, e.lookupsOf), show: (e) => `${e.lookups}/${e.lookupsOf}` },
  { key: "kv_retention", group: "context", part: "prefill", award: "Best KV retention", about: "Multi-session replay cache hit rate across >3M-token working set", label: "KV retain", unit: "hit %", mark: true, value: (e) => e.kvHitRate, show: (e) => pct(e.kvHitRate) },
  // 6. API & Feature Compliance
  { key: "compliance", group: "compliance", part: "compliance", about: "Verified API and model feature compliance checks", label: "Compliance", unit: "checks", mark: true, value: (e) => part(e.compliancePassed, e.complianceTotal), show: (e) => `${e.compliancePassed}/${e.complianceTotal}` },
];

const SORT_ALIASES = {
  decode_prose: "decode_code",
  decode_structured: "decode_code",
  replay_32k: "prefill_32k",
};

const PARTS = [
  ["quality", "Agent tasks & gates", 16],
  ["computer_use", "Computer use & vision", 12],
  ["fidelity", "Recall, NLL, determinism & sampling", 18],
  ["concurrency", "32/64 concurrent sessions", 12],
  ["c4", "C4, prefill stall & pacing smoothness", 12],
  ["prefill", "1M prefill & KV retention", 12],
  ["decode", "Single-stream decode", 4],
  ["efficiency", "Energy per output token", 6],
  ["compliance", "API & feature compliance", 8],
];
const MEDALS = ["", "gold", "silver", "bronze"];

const part = (n, of) => (has(n) && of ? n / of : null);

/* Links. Every link shared from the original page keeps working, and opens here. */

const OLD_FILTERS = { lossy: "drift", yellow: "drift", red: "drift", incomplete: "incomplete", "fixed-temp": "temp" };

// The page opens on the leaderboard. Links to the pick name a tier such as tp4. The original page wrote tp4-512gb or left it out.
export function opensBoard(search) {
  const params = new URLSearchParams(search);
  return params.has("view") ? params.get("view") !== "pick" : !/^tp\d$/.test(params.get("tier"));
}

// A model's name or part of it. A variant such as LingSante, or a family such as Qwen, becomes a search.
function findModel(board, text) {
  const want = slug(text), models = board.groups.map((g) => g.model), only = (test) => { const hits = new Set(models.filter(test)); return hits.size === 1 ? [...hits][0] : null; };
  if (!want) return {};
  const model = only((m) => slug(m) === want) || only((m) => slug(m).startsWith(want)) || only((m) => slug(m).includes(want));
  if (model || models.some((m) => slug(m).includes(want))) return model ? { model } : { q: text };
  return { model: [...board.byId.values()].find((e) => e.variant !== e.model && slug(e.variant).includes(want))?.model, q: text };
}

export function readBoard(search, board) {
  const params = new URLSearchParams(search);
  const get = (...names) => names.map((n) => params.get(n)?.trim()).find(Boolean) || "";
  const id = get("run").toLowerCase(), run = id && [...board.byId.values()].find((e) => e.id.toLowerCase() === id);
  // The original page's run links named only the run, so they open its table. This view's own links say what to show.
  const alone = params.has("view") ? null : run, named = alone || findModel(board, get("model", "family")), model = named.model || null;
  const tier = alone ? alone.tier : Number(get("tier").match(/^tp=?(\d)/i)?.[1]) || null;
  const rawSort = get("sort");
  const mappedSort = SORT_ALIASES[rawSort] || rawSort;
  const column = COLUMNS.find((c) => c.key === mappedSort), sort = column || mappedSort === "engine" ? mappedSort : "composite";
  const filter = get("weights", "precision", "fidelity").toLowerCase();
  const explicitLossless = ["unchanged", "native", "lossless"].includes(filter);
  const explicitQuantized = filter === "quantized";
  // Default is Lossless (quantized: false) and public-only (private: false).
  // Direct links to a quantized or private run switch automatically unless explicitly overridden.
  const quantized = explicitQuantized || (!explicitLossless && Boolean(run && !run.weights.lossless));
  const privParam = get("private").toLowerCase();
  const showPrivate = ["1", "true"].includes(privParam)
    || (!["0", "false"].includes(privParam) && Boolean(run?.private));
  return {
    model,
    tier: board.groups.some((g) => g.tier === tier && (!model || g.model === model)) ? tier : null,
    sort,
    reverse: get("dir") === (lowFirst(sort) ? "desc" : "asc"),
    q: get("q", "search") || named.q || get("hardware") || (Object.hasOwn(OLD_FILTERS, filter) ? OLD_FILTERS[filter] : ""),
    quantized,
    private: showPrivate,
    older: Boolean(run?.archived) || ["1", "true", "all"].includes(get("history")),
    run: run?.id || null,
  };
}

const lowFirst = (sort) => sort === "engine" || COLUMNS.find((c) => c.key === sort).lower === true;

export function writeBoard({ model, tier, sort, reverse, q, quantized, private: showPrivate, older, run }) {
  const params = new URLSearchParams({ view: "leaderboard" });
  if (tier) params.set("tier", "tp" + tier);
  if (model) params.set("model", model);
  if (sort !== "composite" || reverse) params.set("sort", sort);
  if (reverse) params.set("dir", lowFirst(sort) ? "desc" : "asc");
  if (q) params.set("q", q);
  if (quantized) params.set("weights", "quantized");
  if (showPrivate) params.set("private", "1");
  if (older) params.set("history", "1");
  if (run) params.set("run", run);
  return "?" + params;
}

/* The tables */

function sorted(engines, { sort, reverse }) {
  const flip = (reverse ? -1 : 1) * (lowFirst(sort) ? 1 : -1);
  if (sort === "engine") return [...engines].sort((a, b) => flip * a.name.localeCompare(b.name, "en", { numeric: true }));
  const { value } = COLUMNS.find((c) => c.key === sort);
  return [...engines].sort((a, b) => has(value(b)) - has(value(a)) || (has(value(a)) && flip * (value(a) - value(b))) || b.exact - a.exact);
}

// Places, medals, badges and marks compare every ranked engine in the category, so a search never hands one to somebody else.
function toSection(group, engines, state) {
  const { model, tier } = group;
  const ranked = categoryRuns(group, state).filter((e) => !e.archived);
  const placeIn = (list, engine) => 1 + list.filter((e) => e.index > engine.index).length;
  const contested = ranked.length > 1;
  const best = COLUMNS.map((c) => {
    const all = ranked.filter((e) => !unsound(e, c.field)).map(c.value).filter(has);
    return all.length > 1 ? (c.lower ? Math.min : Math.max)(...all) : null;
  });
  const leads = (e, i) => !e.archived && !unsound(e, COLUMNS[i].field) && has(best[i]) && COLUMNS[i].value(e) === best[i];
  const awards = (e) => (e.archived ? [] : [
    e.tasksOf > 0 && e.tasks === e.tasksOf && { label: "Every task passed", about: `${e.tasks} of ${e.tasksOf} agent tasks`, part: "quality" },
    ...COLUMNS.map((c, i) => c.award && leads(e, i) && { label: c.award, about: `${c.about}. ${c.show(e)}, the best full result here`, part: c.part }),
  ].filter(Boolean));
  return {
    model, tier, state: { ...state, model, tier, run: null },
    rows: sorted(engines, state).map((engine) => {
      const place = engine.archived ? "–" : placeIn(ranked, engine);
      return {
        engine,
        place,
        medal: (contested && MEDALS[place]) || "",
        awards: awards(engine),
        warnings: warningsFor(engine),
        parts: partsOf(engine),
        overall: "",
        note: engine.variant === model ? "" : engine.variant,
        cells: COLUMNS.map((c, i) => {
          const value = c.value(engine);
          if (!has(value)) return { text: "–", best: false };
          return { text: starred(engine, c.field, c.show(engine)), star: engine.stars[c.field], best: Boolean(c.mark) && leads(engine, i), ...(c.bar && { share: Math.min(1, value / (best[i] ?? value)) }) };
        }),
      };
    }),
  };
}

export function boardView(board, state) {
  const { model, tier, q, older } = state;
  const category = board.groups.flatMap((g) => categoryRuns(g, state));
  const listed = category.filter((e) => older || !e.archived);
  const words = q.toLowerCase().split(/\s+/).filter(Boolean);
  const found = listed.filter((e) => words.every((w) => (w === "capped" ? e.words.includes("mhz cap") : e.words.includes(w))));
  const within = (engines, m, t) => engines.filter((e) => (!m || e.model === m) && (!t || e.tier === t));
  const tab = (label, m, t, current) => ({ label, current, count: within(found, m, t).length, state: { ...state, model: m, tier: t, run: null } });
  const tiers = [...new Set([...(tier ? [tier] : []), ...listed.map((e) => e.tier)])].sort();
  const size = (m) => within(listed, m, null).length;
  const models = [...new Set(listed.map((e) => e.model))].sort((a, b) => size(b) - size(a) || a.localeCompare(b));
  const shownModels = [...new Set([...(model ? [model] : []), ...models.filter((m) => m === model || within(listed, m, tier).length)])];
  const allWithPrivate = board.groups.flatMap((g) => categoryRuns(g, { ...state, private: true }));
  const privateCount = within(allWithPrivate.filter((e) => e.private && (older || !e.archived)), model, tier).length;
  return {
    // Choosing a tier the model isn't tested on shows every model there, rather than nothing.
    tiers: [tab("All", model, null, !tier), ...tiers.map((t) => tab(sparks(t), within(listed, model, t).length ? model : null, t, t === tier))],
    models: [tab("All models", null, tier, !model), ...shownModels.map((m) => tab(m, m, tier, m === model))],
    older: { count: within(category.filter((e) => e.archived), model, tier).length, state: { ...state, older: !older, run: null } },
    privateBuilds: { count: privateCount, state: { ...state, private: !state.private, run: null } },
    sections: models.flatMap((m) => tiers.map((t) => ({ group: board.groups.find((g) => g.model === m && g.tier === t), engines: within(within(found, model, tier), m, t) })))
      .filter(({ group, engines }) => group && engines.length).map(({ group, engines }) => toSection(group, engines, state)),
  };
}

const partsOf = (e) => PARTS.map(([key, label, max]) => ({ key, label, max, points: one(e.pillars[key] ?? 0), share: (e.pillars[key] ?? 0) / max }));

// What opens under a row.
const ENERGY_LANES = { decode: "one request at a time", concurrency: "bursts of up to 64", sessions: "32 and 64 long sessions", pacing: "mixed traffic", c4: "four long requests", quality: "agent tasks" };

export function details(board, e) {
  const versions = [...board.byId.values()].filter((x) => x.package === e.package && x.model === e.model && x.tier === e.tier);
  const bootLine = [
    has(e.coldBoot) ? `Cold boot ${seconds(e.coldBoot)}` : "",
    has(e.warmBoot) ? `Warm boot ${seconds(e.warmBoot)}` : "",
  ].filter(Boolean).join(" · ");
  const used = Object.keys(ENERGY_LANES).filter((lane) => has(e.energy[lane])).map((lane) => `${whole(e.energy[lane])} J ${ENERGY_LANES[lane]}`);
  const energyLine = used.length ? `Energy per 1,000 output tokens (${e.energyScope}${e.energyScope === "GPU only" ? ", not scored" : ""}) · ${used.join(" · ")}` : "";
  const rewriteLine = e.rewrite ? `Returns an edited file at ${one(e.rewrite.warm_tokens_s)} tok/s · ${one(e.rewrite.speedup)}× its speed on new text` : "";
  const heatLine = e.heat ? `Hottest GPU ${whole(e.heat.max_gpu_c)} °C · ${e.heat.slowdown_s ? `slowed by heat for ${seconds(e.heat.slowdown_s)}` : "never slowed by heat"}` : "";
  return {
    points: partsOf(e),
    setup: [e.full, e.base ? `Base engine · ${e.base}` : "", e.variant === e.model ? "" : e.variant, e.setup, e.context ? `${whole(e.context)} token context` : "", bootLine, rewriteLine, energyLine, heatLine].filter(Boolean),
    extraFeatures: e.extraFeatures,
    cautions: [...cautionsFor(e), ...COLUMNS.filter((c) => e.stars[c.field]).map((c) => `* ${e.stars[c.field]}`)],
    notes: [e.detail, e.bootNote ? `Boot: ${e.bootNote}` : "", e.notes].filter(Boolean),
    versions: versions.length > 1 ? versions.sort((a, b) => Boolean(a.archived) - Boolean(b.archived) || b.date.localeCompare(a.date)).map((v) => ({ id: v.id, date: v.date, name: v.full, score: one(v.index), current: !v.archived, quantized: !v.weights.lossless, private: v.private })) : [],
  };
}
