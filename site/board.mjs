// SPDX-License-Identifier: AGPL-3.0-only
// The leaderboard view: every engine in one table per model and number of Sparks. No DOM here, so node can test it.
import { OFFICIAL, category as categoryRuns, cautionsFor, has, one, seconds, signed, slug, sparks, starred, unsound, warningsFor, whole } from "./picks.mjs?v=22";

// The keys are the sort names older links use. lower: smaller is better. mark: the table marks its best.
// part: the part of the score it counts towards, which sets its color. award: the badge its best engine wins. field: where the engine keeps it.
export const COLUMNS = [
  { key: "composite", about: "Full score: speed, accuracy and long context together", label: "SparkIndex", unit: "of 100", mark: true, value: (e) => e.exact, show: (e) => one(e.index) },
  { key: "quality", field: "tasks", part: "quality", about: "Agent tasks passed", label: "Tasks", unit: "passed", value: (e) => part(e.tasks, e.tasksOf), show: (e) => `${e.tasks}/${e.tasksOf}` },
  { key: "needles", field: "lookups", part: "fidelity", about: "Facts found in 16K to 128K of context", label: "Lookups", unit: "correct", value: (e) => part(e.lookups, e.lookupsOf), show: (e) => `${e.lookups}/${e.lookupsOf}` },
  { key: "fidelity_nll", field: "nll", part: "fidelity", about: "How much harder it finds a fixed text to predict than the reference does. Full marks at +0.015 or less", label: "NLL", unit: "vs reference", lower: true, value: (e) => e.nll, show: (e) => signed(e.nll) },
  { key: "c4_wall", field: "four", part: "c4", award: "Fastest 4 at once", icon: "four", about: "Time to finish four 16K prompts that arrive a second apart", label: "4 at once", unit: "seconds", lower: true, mark: true, value: (e) => e.four, show: (e) => seconds(e.four) },
  { key: "decode_code", field: "code", part: "decode", award: "Fastest code", icon: "code", about: "Writing code for one person", label: "Code", unit: "tok/s", mark: true, bar: true, value: (e) => e.code, show: (e) => one(e.code) },
  { key: "decode_prose", field: "prose", part: "decode", about: "Writing prose for one person", label: "Prose", unit: "tok/s", mark: true, bar: true, value: (e) => e.prose, show: (e) => one(e.prose) },
  { key: "decode_structured", field: "structured", part: "decode", about: "Writing structured output for one person", label: "Structured", unit: "tok/s", mark: true, bar: true, value: (e) => e.structured, show: (e) => one(e.structured) },
  { key: "prefill_32k", field: "read", part: "prefill", award: "Fastest reader", icon: "read", about: "Reading a new 32K-token prompt", label: "Reads 32K", unit: "tok/s", mark: true, bar: true, value: (e) => e.read, show: (e) => whole(e.read) },
  { key: "replay_32k", part: "prefill", about: "Wait for the first token when the same 32K prompt is sent again", label: "Replay", unit: "seconds", lower: true, mark: true, value: (e) => e.again, show: (e) => seconds(e.again) },
  { key: "c8_agg", part: "concurrency", award: "Fastest 8 at once", icon: "many", about: "Eight short requests together, combined", label: "8 at once", unit: "total tok/s", mark: true, bar: true, value: (e) => e.eight, show: (e) => one(e.eight) },
];
const PARTS = [["quality", "Agent tasks", 25], ["fidelity", "Lookups and predictions", 20], ["c4", "Four long requests", 20], ["prefill", "Reading prompts", 15], ["decode", "Writing", 12], ["concurrency", "Many requests", 8]];
export const PREVIEW_PARTS = [
  ["quality", "Correct tasks and output gates", 25], ["lookup", "Long-context retrieval", 10],
  ["prompt", "Prompt fidelity", 8], ["generation", "Decode fidelity", 12],
  ["features", "Feature coverage", 15], ["speed", "Serving performance", 30],
];
const MEDALS = ["", "gold", "silver", "bronze"];

const part = (n, of) => (of ? n / of : null);

/* Links. Every link shared from the original page keeps working, and opens here. */

export function scoreLink(search, preview) {
  const params = new URLSearchParams(search);
  if (preview) params.set("score", "2.4");
  else params.delete("score");
  return "?" + params;
}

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
  // A link that names only a run opens its leaderboard.
  const alone = params.has("view") && get("model", "family") ? null : run, named = alone || findModel(board, get("model", "family")), model = named.model || null;
  const asked = alone ? alone.tier : Number(get("tier").match(/^tp=?(\d)/i)?.[1]) || null;
  // One leaderboard at a time. Groups are sorted by size, so a model opens on its busiest number of Sparks.
  const tier = (board.groups.find((g) => g.tier === asked && (!model || g.model === model)) || (model && board.groups.find((g) => g.model === model)))?.tier || null;
  const column = COLUMNS.find((c) => c.key === get("sort")), sort = column || get("sort") === "engine" ? get("sort") : "composite";
  const filter = get("weights", "precision", "fidelity").toLowerCase();
  return {
    model, tier,
    sort, reverse: get("dir") === (lowFirst(sort) ? "desc" : "asc"),
    q: get("q", "search") || named.q || get("hardware") || (Object.hasOwn(OLD_FILTERS, filter) ? OLD_FILTERS[filter] : ""),
    official: OFFICIAL.includes(filter),
    ...((filter === "qualified" || (!run && !OFFICIAL.includes(filter) && filter !== "all" && !Object.hasOwn(OLD_FILTERS, filter))) && { qualified: true }),
    older: Boolean(run?.archived || (model && named.q)) || ["1", "true", "all"].includes(get("history")), run: run?.id || null,
  };
}

const lowFirst = (sort) => sort === "engine" || COLUMNS.find((c) => c.key === sort).lower === true;

export function writeBoard({ model, tier, sort, reverse, q, official, qualified, older, run }) {
  const params = new URLSearchParams({ view: "leaderboard" });
  if (tier) params.set("tier", "tp" + tier);
  if (model) params.set("model", model);
  if (sort !== "composite" || reverse) params.set("sort", sort);
  if (reverse) params.set("dir", lowFirst(sort) ? "desc" : "asc");
  if (q) params.set("q", q);
  if (official || !qualified || run) params.set("weights", official ? "official" : qualified ? "qualified" : "all");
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
  const { model, tier, engines: everyone } = group;
  const ranked = categoryRuns(group, state).filter((e) => !e.archived), placeIn = (list, engine) => 1 + list.filter((e) => e.index > engine.index).length;
  const contested = ranked.length > 1, official = ranked.filter((e) => e.weights.official);
  const best = COLUMNS.map((c) => { const all = ranked.filter((e) => !unsound(e, c.field)).map(c.value).filter(has); return all.length > 1 ? (c.lower ? Math.min : Math.max)(...all) : null; });
  const leads = (e, i) => !e.archived && !unsound(e, COLUMNS[i].field) && has(best[i]) && COLUMNS[i].value(e) === best[i];
  const awards = (e) => (e.archived ? [] : [
    official.length < ranked.length && e.weights.official && e.exact === Math.max(...official.map((x) => x.exact)) && { icon: "crown", label: "Best official", about: "Highest score here on the model maker’s own weights, unmodified" },
    e.tasksOf > 0 && e.tasks === e.tasksOf && { icon: "tasks", label: "Every task passed", about: `${e.tasks} of ${e.tasksOf} agent tasks`, part: "quality" },
    ...COLUMNS.map((c, i) => c.award && leads(e, i) && { icon: c.icon, label: c.award, about: `${c.about}. ${c.show(e)}${c.unit === "seconds" ? "" : " " + c.unit}, the best full result here`, part: c.part }),
  ].filter(Boolean));
  return {
    model, tier, state: { ...state, model, tier, run: null },
    rows: sorted(engines, state).map((engine) => {
      const place = engine.archived ? "–" : placeIn(ranked, engine), among = placeIn(everyone, engine);
      return {
        engine, place, of: ranked.length, medal: (contested && MEDALS[place]) || "", awards: awards(engine), warnings: warningsFor(engine), parts: partsOf(engine),
        overall: engine.archived || !everyone.some((e) => e.id === engine.id) || among === place ? "" : `#${among} overall`, note: engine.variant === model ? "" : engine.variant,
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
  const { model, tier, q, older, official } = state;
  const category = board.groups.flatMap((g) => categoryRuns(g, state)), listed = category.filter((e) => older || !e.archived), words = q.toLowerCase().split(/\s+/);
  const found = listed.filter((e) => words.every((w) => (w === "capped" ? e.words.includes("mhz cap") : e.words.includes(w))));
  const within = (engines, m, t) => engines.filter((e) => (!m || e.model === m) && (!t || e.tier === t));
  const tab = (label, count, m, t, current) => ({ label, current, count, state: { ...state, model: m, tier: t, q: "", run: null } });
  const tiers = [...new Set(board.groups.map((g) => g.tier))].sort(), size = (m, t) => within(listed, m, t).length;
  const at = (m, t) => board.groups.find((g) => g.model === m && g.tier === t), here = at(model, tier);
  // The menu lists every tested model and hardware size, in one order, whatever the category holds.
  const tested = (m, t) => within(board.groups.flatMap((g) => g.engines), m, t).length;
  const busiest = (m) => tiers.reduce((most, t) => (tested(m, t) > tested(m, most) ? t : most));
  const models = [...new Set(board.groups.map((g) => g.model))].sort((a, b) => tested(b) - tested(a) || a.localeCompare(b));
  return {
    tiers: model ? tiers.filter((t) => t === tier || at(model, t)).map((t) => tab(sparks(t), size(model, t), model, t, t === tier)) : [],
    models: models.map((m) => tab(m, size(m), m, at(m, tier) ? tier : busiest(m), m === model)),
    counts: Object.fromEntries(["qualified", "all", "official"].map((key) =>
      [key, within(board.groups.flatMap((g) => g[key]), model, tier).filter((e) => !e.archived).length])),
    closest: official && here && !here.official.some((e) => !e.archived) ? toSection(here, here.published, { ...state, qualified: false, official: false, sort: "composite", reverse: false }).rows.map((r) => {
      const ranked = here.engines.some((e) => e.id === r.engine.id);
      return { ...r, ...(ranked ? {} : { place: "–", medal: "" }), state: { ...state, qualified: false, official: false, q: "", older: !ranked, run: r.engine.id } };
    }) : [],
    older: { count: within(category.filter((e) => e.archived), model, tier).length, state: { ...state, older: !older, run: null } },
    sections: models.flatMap((m) => tiers.map((t) => ({ group: at(m, t), engines: within(within(found, model, tier), m, t) })))
      .filter(({ engines }) => engines.length).map(({ group, engines }) => toSection(group, engines, state)),
  };
}

// Every ranked engine, newest first, with its standing on its own leaderboard.
export function latest(board, state) {
  const entries = boardView(board, { ...state, sort: "composite", reverse: false, older: false }).sections.flatMap(({ model, tier, state: own, rows }) => rows.map((row) => ({
    ...row, model, tier, state: { ...own, q: "", run: row.engine.id }, update: versionsOf(board, row.engine).some((v) => v.date < row.engine.date),
  })));
  return entries.sort((a, b) => b.engine.date.localeCompare(a.engine.date) || a.place - b.place || b.of - a.of);
}

const versionsOf = (board, e) => [...board.byId.values()].filter((x) => x.familyKey === e.familyKey && x.model === e.model && x.tier === e.tier);

// The comparison belongs to one run, even when two releases share a display name.
export function decodeBadge(score) {
  if (!score) return null;
  const g = score.generation;
  const badge = (label, about) => ({ label, about });
  if (!g) return badge(`P${score.protocol} · No decode receipt`, "This run has no generation receipt for decode fidelity. Decode speed is measured separately.");
  if (score.measured_decode > 0) return badge(`Decode scored ${score.measured_decode}/2`, "Serial and four-client comparisons score independently. A measured zero still counts.");
  if (g.status === "no usable load") return badge("Decode · Incomplete capture", "Neither load had all eight usable reply pairs and the required client overlap.");
  if (g.status === "awaiting reference") return badge("Decode · Needs reference", "At least one load has usable reply pairs. An independent reference is still needed.");
  if (g.status !== "reviewed") return badge("Decode · Pending review", "The comparison needs maintainer review before it can earn points.");
  const eligible = Object.entries(g.profiles).filter(([width]) => {
    const r = g.readiness[width];
    return r.overlap && r.paired === r.expected;
  });
  if (eligible.length && eligible.every(([, p]) => p.stable < p.expected)) {
    const counts = eligible.map(([width, p]) => `${width === "1" ? "Serial" : "Four clients"} ${p.stable}/${p.expected}`).join(", ");
    return badge(eligible.some(([, p]) => p.stable) ? "Decode · Unstable reference" : "Decode · No stable reference",
      `Stable reference traces — ${counts}. Each load needs all eight. The engine's agreement is unknown.`);
  }
  return badge("Decode · Incomplete comparison", "No load met all reply, reference and client overlap requirements.");
}

// A category win carries no bonus. Only the active score can award or deduct points.
export function badgeGroups({ engine: e, awards, warnings }) {
  const medals = [], positive = [], negative = [], neutral = [];
  const score = e.preview;
  for (const award of awards) {
    if (award.icon !== "tasks") medals.push(award);
    else {
      const points = score ? score.pillars.quality - e.gatePoints : e.taskPoints;
      (points > 0 ? positive : neutral).push({ ...award, about: `${award.about} · +${one(points)} points for task checks` });
    }
  }
  const shield = e.weights.official ? [{ icon: "shield", label: e.weights.label, about: e.weights.says }] : [];
  if (e.weights.published) neutral.push({ icon: "package", label: e.weights.label, about: e.weights.says });

  // Coverage is independent of which features affect the active score.
  const { missing, limitKeys, limited, complete, summary, descriptions } = e.support;
  const featureIcon = missing ? "features-missing" : limited ? "features-limited"
    : complete ? "features-full" : "features-unverified";
  const costs = Object.entries(score?.deductions ?? {}).filter(([, cost]) => cost > 0);
  if (costs.length) {
    const deductions = costs.map(([key, cost]) => `−${cost.toFixed(2)} ${descriptions[key] ?? key}`);
    const otherLimits = limitKeys.filter((key) => !score.deductions[key]).map((key) => descriptions[key]);
    negative.push({ icon: featureIcon, label: "Feature deductions", about: [...deductions, ...otherLimits].join(" · ") });
  } else if (complete) {
    const points = score?.pillars.features;
    (points > 0 ? positive : neutral).push({ icon: featureIcon, label: summary,
      about: (points > 0 ? `+${one(points)} points. ` : "") + "All features required for this model were demonstrated." });
  } else {
    neutral.push({ icon: featureIcon, label: missing ? "Missing features" : limited ? "Feature limits" : "Features unverified",
      about: limited ? summary : "Feature support has not been verified for this run." });
  }
  if (e.qualification?.noReference && !score?.measured_decode) neutral.push({ icon: "decode", label: "Decode unverified",
    about: "No shared answer key yet. The default applies the other quality checks." });
  const decode = e.qualification?.noReference && !score?.measured_decode ? null : decodeBadge(score);
  if (decode) {
    const points = score.pillars.generation;
    const gaps = Object.entries(score.generation?.readiness ?? {}).flatMap(([width, load]) =>
      (load.incomplete ?? []).map((reason) => (width === "1" ? "Serial" : "Four clients") + " · " + reason));
    const detail = score.measured_decode === 1 && gaps.length ? gaps[0] : decode.about;
    const about = `Decode fidelity ${points > 0 ? "+" : ""}${one(points)}/12. ${detail}`;
    (points > 0 ? positive : neutral).push({ icon: "decode", label: decode.label, about });
  }
  if (e.unavailable) neutral.push({ icon: "lock", label: e.unavailable, about: "The tested build is unavailable for download." });
  neutral.push(...warnings);
  return { shield, medals, positive, negative, neutral };
}

const partsOf = (e) => (e.preview ? PREVIEW_PARTS : PARTS).map(([key, label, max]) => {
  const value = (e.preview?.pillars ?? e.pillars)[key];
  return { key, label, max, points: one(value), share: value / max };
});

// What opens under a row.
export function details(board, e) {
  const versions = versionsOf(board, e);
  const newer = e.preview && !e.preview.generation && e.package && versions
    .filter((v) => v.package === e.package && v.full === e.full && v.date > e.date && v.preview?.generation)
    .sort((a, b) => b.date.localeCompare(a.date))[0];
  return {
    newerDecode: newer && { id: newer.id, protocol: newer.preview.protocol, date: newer.date, badge: decodeBadge(newer.preview) },
    points: partsOf(e),
    setup: [e.full, e.base ? `Base engine · ${e.base}` : "", e.variant === e.model ? "" : e.variant, e.setup, e.context ? `${whole(e.context)} token context` : ""].filter(Boolean),
    cautions: [...cautionsFor(e), ...COLUMNS.filter((c) => e.stars[c.field]).map((c) => `* ${e.stars[c.field]}`)],
    notes: [e.detail, e.notes].filter(Boolean),
    versions: versions.length > 1 ? versions.sort((a, b) => Boolean(a.archived) - Boolean(b.archived) || b.date.localeCompare(a.date)).map((v) => ({ id: v.id, date: v.date, name: v.full, score: one(v.index), current: !v.archived })) : [],
  };
}
