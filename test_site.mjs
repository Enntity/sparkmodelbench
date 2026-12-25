// SPDX-License-Identifier: AGPL-3.0-only
// Run: node --test test_site.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { FACTS, USES, clock, isLosslessRun, loadBoard, menu, readLink, view, writeLink, written } from "./site/picks.mjs";
import { COLUMNS, COLUMN_GROUPS, boardView, details, opensBoard, readBoard, writeBoard } from "./site/board.mjs";

const data = JSON.parse(readFileSync(new URL("./site/data/leaderboard.json", import.meta.url)));
const board = loadBoard(data);
const open = (query) => readLink(query, board);

// A small board with known answers (default helper is lossless unless overridden).
const run = (id, over = {}) => ({
  id, model_family: "M-1", model_display: "M-1", tp_tier: "tp1-128gb", is_current_best: true,
  build_access: "public", engine_display: id, precision_short: "Native BF16",
  precision: { target: "native", kv: "bf16" }, checkpoint_use: "as_shipped",
  appliance: { model: "org/M-1" }, hardware_group: "1× DGX Spark",
  source_url: "https://example.com/" + id, date: "2026-01-02",
  composite: {
    total: 80, total_exact: 80,
    pillars: { quality: 14, computer_use: 10, fidelity: 14, concurrency: 12, c4: 10, prefill: 8, decode: 5, compliance: 7 },
    subscores: { task_checks: 10, task_speed: 0, decode_gates: 3.5, needles: 7, fidelity_short: 2, fidelity_32k: 2, determinism: 4 },
  },
  metrics: {
    decode: { code: { tokens_s: 100 } },
    prefill: { 8192: { cold_ttft_s: 1 }, 32768: { cold_ttft_s: 4, cold_tokens_s: 8000 } },
    concurrency: {},
    quality: { passed: 12, total: 12 },
  },
  badges: { native: true, lossless: true, lossy: null, incomplete: null },
  ...over,
});
const quantRun = (id, over = {}) => run(id, {
  precision_short: "FP4 quant",
  precision: { target: "reduced", kv: "fp8" },
  checkpoint_use: "modified",
  badges: { native: false, lossless: false, lossy: null, incomplete: null },
  ...over,
});
const scored = (id, total, code, over = {}) => {
  const r = run(id, over);
  r.composite = { ...r.composite, total, total_exact: total };
  r.metrics = { ...r.metrics, decode: { code: { tokens_s: code } } };
  return r;
};
const small = (...runs) => loadBoard({ runs });
const at = (b, over = {}) => view(b, { model: "M-1", tier: 1, use: "everything", quantized: false, run: null, left: null, ...over });

test("a bad or hostile link falls back to a real view", () => {
  for (const q of ["", "?model=nope&tier=tp9", "?for=constructor&run=__proto__&tier=tp1", "?tier=tp1&model=%3Cscript%3E", "?tier=tp4&model=Ling-3.2-air", "?%E0%A4%A"]) {
    const s = open(q);
    assert.ok(Object.hasOwn(USES, s.use));
    assert.ok(view(board, s).top, q);
  }
});

test("links round trip across lossless (default) and quantized modes", () => {
  for (const { model, tier, lossless, quantized } of board.groups) {
    for (const isQuant of [false, true]) {
      const list = (isQuant ? quantized : lossless).filter((e) => !e.archived);
      if (!list.length) continue;
      for (const use of Object.keys(USES)) {
        for (const [left, runId] of [[null, null], [list[0].id, null], [list[0].id, list.at(-1).id]]) {
          const state = { model, tier, use, quantized: isQuant, private: false, run: runId, left };
          assert.deepEqual(open(writeLink(state)), state);
        }
      }
    }
  }
});

test("every view of the real board reads cleanly", () => {
  for (const { model, tier, lossless, quantized } of board.groups) {
    for (const isQuant of [false, true]) {
      const list = (isQuant ? quantized : lossless).filter((e) => !e.archived);
      if (!list.length) continue;
      for (const use of Object.keys(USES)) for (const rival of [null, list[0], list.at(-1)]) {
        const v = view(board, { model, tier, use, quantized: isQuant, run: rival && rival.id });
        const text = JSON.stringify([v.reason, v.weights.says, v.weights.offer, v.weights.action, v.cautions, v.races.map((r) => [r.name, r.title, r.note]), v.facts.map(({ shares, ...f }) => f),
          v.rows.map(({ engine, ...row }) => [engine.name, engine.setup, row])]);
        assert.doesNotMatch(text, /undefined|NaN|null|\[object|[−+]0\.000/, `${model}/${tier}/${use}/${isQuant}`);
        for (const { shares, winner } of v.facts) if (shares) {
          assert.ok(Object.values(shares).every((s) => s >= 0 && s <= 1));
          if (winner) assert.equal(shares[winner], 1);
        }
        const names = v.rows.map((r) => r.engine.name);
        assert.equal(new Set(names).size, names.length, `duplicate name in ${model}/${tier}`);
        if (v.rival) assert.notEqual(v.rival, v.top);
      }
    }
  }
});

test("receipts point at a folder that exists", () => {
  for (const e of board.byId.values()) {
    const slug = decodeURIComponent(e.receipts.split("/runs/")[1]);
    assert.ok(existsSync(new URL(`./leaderboard/runs/${slug}/result.json`, import.meta.url)), slug);
  }
});

test("only https engine links are used", () => {
  const v = at(small(run("A", { build_access: "public", source_url: "javascript:alert(1)" })));
  assert.equal(v.top.source, null);
});

test("the pick changes with the use, and says where it stands overall", () => {
  const b = small(scored("Good", 90, 50), scored("Quick", 70, 100));
  assert.equal(at(b).top.name, "Good");
  const v = at(b, { use: "code" });
  assert.equal(v.top.name, "Quick");
  assert.match(v.reason, /100% faster than Good/);
  assert.match(v.reason, /places 2 of 2 lossless engines, behind Good/);
});

test("correct answers ignore task speed", () => {
  const slow = scored("Right", 70, 50), fast = scored("Fast", 90, 90);
  fast.composite.subscores = { ...fast.composite.subscores, task_checks: 6, task_speed: 2.5 };
  assert.equal(at(small(slow, fast), { use: "answers" }).top.name, "Right");
});

test("a close race says so, ties share a place, and one engine has no place", () => {
  const close = at(small(scored("A", 90, 50), scored("B", 89.5, 50), scored("C", 89.5, 50), scored("D", 70, 50)));
  assert.match(close.reason, /2 others are within a point/);
  assert.deepEqual(close.rows.map((r) => r.place), [1, 2, 2, 4]);
  const solo = at(small(scored("A", 90, 50)));
  assert.match(solo.reason, /only lossless engine tested/);
  assert.equal(solo.rows[0].place, "–");
  assert.equal(solo.rival, null);
});

test("engines with no result for a use rank last without a place", () => {
  const v = at(small(scored("A", 90, null), scored("B", 80, 50)), { use: "code" });
  assert.deepEqual(v.rows.map((r) => [r.engine.name, r.place]), [["B", 1], ["A", "–"]]);
});

/* The races */

const four = (wall, ...ttfts) => ({ median_wall_s: wall, rounds: [{ round: "warmup", wall_s: 99, ttfts_s: [9, 9, 9, 9] }, { round: "1", wall_s: wall + 5, ttfts_s: [8, 8, 8, 8] }, { round: "2", wall_s: wall, ttfts_s: ttfts }, { round: "3", wall_s: wall - 1, ttfts_s: [7, 7, 7, 7] }] });
const loaded = (id, total, code, c4) => { const r = scored(id, total, code); r.metrics = { ...r.metrics, c4 }; return r; };

test("the first race reads a 32K prompt, then writes 400 tokens", () => {
  const [one] = at(small(scored("A", 90, 100), scored("B", 80, 50))).races;
  assert.deepEqual(one.runs.map((r) => r.total), [8, 12]);
  assert.match(one.note, /32K-token prompt, then writes 400 tokens/);
  assert.equal(one.title, "A finishes 4.0 s sooner");
  const [stream] = one.runs[0].streams;
  assert.deepEqual([0, 4, 6, 8, 99].map((t) => written(one, stream, t)), [0, 0, 200, 400, 400]);
});

test("the second race replays the median measured round of four staggered requests", () => {
  const race = at(small(loaded("A", 90, 100, four(20, 1, 2, 3, 7)), loaded("B", 80, 50, four(30, 1, 1, 1, 2)))).races[1];
  const [a] = race.runs;
  assert.equal(a.total, 20);
  assert.deepEqual(a.streams.map((s) => [s.arrive, s.first]), [[0, 1], [1, 3], [2, 5], [3, 10]]);
  assert.equal(written(race, a.streams[3], 20), 400);
  assert.equal(written(race, a.streams[3], 15), 200);
  assert.ok(a.streams.every((s) => s.first + race.tokens / s.rate <= a.total + 1e-9));
  assert.equal(race.title, "A finishes 10.0 s sooner");
});

test("an engine whose four requests lack start times is not replayed", () => {
  const race = at(small(loaded("A", 90, 100, four(20, 1, 2, null, 7)), loaded("B", 80, 50, four(30, 1, 1, 1, 2)), scored("C", 70, 50))).races[1];
  assert.equal(race.runs[0], null);
  assert.equal(race.title, "Watch it run");
});

test("long races play faster and say so, short ones run in real time", () => {
  const b = small(loaded("A", 90, 100, four(100, 1, 1, 1, 1)), loaded("B", 80, 100, four(14, 1, 1, 1, 1)));
  const [one, many] = at(b).races;
  assert.equal(one.speed, 1);
  assert.match(one.note, /real time/);
  assert.equal(many.speed, 7);
  assert.match(many.note, /7× speed/);
});

test("the replay leaves prompt reading out for both when one is unmeasured", () => {
  const a = scored("A", 90, 100), b = scored("B", 80, 100);
  b.metrics = { ...b.metrics, prefill: {} };
  const [one] = at(small(a, b)).races;
  assert.deepEqual(one.runs.map((r) => r.streams[0].first), [0, 0]);
  assert.match(one.note, /not measured for B/);
  assert.equal(one.title, "A dead heat");
});

test("any two engines can race while the answer stays the same", () => {
  const b = small(scored("A", 90, 50), scored("B", 80, 50), scored("C", 70, 50), scored("D", 60, 50));
  const v = at(b, { left: "C", run: "D" });
  assert.deepEqual([v.top.name, v.left.name, v.rival.name], ["A", "C", "D"]);
  assert.equal(v.facts.find((f) => f.label === "SparkIndex").top, "70.0");
  assert.deepEqual([at(b).left.name, at(b).rival.name], ["A", "B"]);
  assert.deepEqual([at(b, { left: "B" }).left.name, at(b, { left: "B" }).rival.name], ["B", "A"]);
  assert.deepEqual([at(b, { left: "C", run: "C" }).rival.name, at(b, { left: "nope" }).left.name], ["A", "A"]);
});

test("each side of the race has a menu, and choosing the other side's engine swaps them", () => {
  const b = small(scored("A", 90, 50), scored("B", 80, 50), scored("C", 70, 50));
  const state = { model: "M-1", tier: 1, use: "everything", quantized: false, run: null, left: null };
  const pick = (side, name, from = state) => { const v = view(b, menu(side, b, from).find((o) => o.label === name).state); return [v.left.name, v.rival.name]; };
  assert.deepEqual(menu("rival", b, state).map((o) => [o.label, o.current]), [["A", false], ["B", true], ["C", false]]);
  assert.match(menu("left", b, state)[0].note, /^90\.0 · Original weights, lossless/);
  assert.deepEqual(pick("rival", "C"), ["A", "C"]);
  assert.deepEqual(pick("left", "C"), ["C", "B"]);
  assert.deepEqual(pick("left", "B"), ["B", "A"]);
  assert.deepEqual(pick("rival", "A"), ["B", "A"]);
});

test("a lone lossless engine still has a quantized rival to race when one exists", () => {
  assert.equal(at(small(quantRun("Fast", { composite: { ...run("x").composite, total: 90, total_exact: 90 } }), scored("Exact", 80, 100))).rival.name, "Fast");
});

test("cautions explain the badges, temperature and missing evidence", () => {
  const v = at(small(run("A", {
    fixed_temperature: 1, badges: { native: true, lossless: true, lossy: "red", incomplete: { short: "unmeasured", prefill: { x: [8192] } } },
    metrics: { ...run("x").metrics, fidelity: { short_delta_nll: 0.07, long_32k_delta_nll: -0.01 } },
  })));
  const text = v.cautions.join(" ");
  assert.match(text, /Predictions drift.*\+0\.070/);
  assert.match(text, /Incomplete.*prompt predictions and cold reading speed/);
  assert.match(text, /temperature of 1\.0/);
});

test("clock policy and non-DGX hardware are visible on the row", () => {
  const v = at(small(run("A", { gpu_clock_capped: true, gpu_clock_limit_mhz: 2200, hardware_group: "1× HP ZGX Nano" })));
  assert.match(v.top.setup, /HP ZGX Nano/);
  assert.match(v.top.setup, /2,200 MHz cap/);
  assert.match(at(small(run("A", { gpu_clock_capped: false }))).top.setup, /uncapped GPU clock/i);
});

test("menus always land on a tested combination", () => {
  for (const isQuant of [false, true]) {
    for (const { model, tier, lossless, quantized } of board.groups) {
      const list = (isQuant ? quantized : lossless).filter((e) => !e.archived);
      if (!list.length) continue;
      for (const kind of ["sparks", "model", "use", "left", ...(list.length > 1 ? ["rival"] : [])]) {
        const options = menu(kind, board, { model, tier, use: "everything", quantized: isQuant, run: null, left: null });
        assert.equal(options.filter((o) => o.current).length, 1);
        for (const o of options) assert.ok(view(board, o.state).top);
      }
    }
  }
});

test("facts cover both directions of better", () => {
  assert.ok(FACTS.some((f) => f.better === 1) && FACTS.some((f) => f.better === -1));
  const a = scored("A", 90, 100), b = scored("B", 80, 50);
  b.metrics = { ...b.metrics, prefill: { 32768: { cold_ttft_s: 2 } } };
  const facts = Object.fromEntries(at(small(a, b)).facts.map((f) => [f.label, f.winner]));
  assert.equal(facts["Writes code"], "top");
  assert.equal(facts["Reads a 32K prompt"], "rival");
});

/* Strict Lossless vs Quantized classification */

test("strict lossless requires reference math (as_shipped), native target weights, and full/exact KV", () => {
  const label = (over) => at(small(run("A", over))).top.weights;
  assert.equal(label({}).lossless, true);
  assert.equal(label({}).label, "Original weights, lossless");
  // Provider-supplied quant served as_shipped is NOT lossless (has quantized weights)
  const providerQuant = label({
    precision: { target: "reduced", kv: "bf16" },
    checkpoint_use: "as_shipped",
    badges: { native: true, lossless: false, lossy: null, incomplete: null },
    appliance: { model: "nvidia/M-1-FP4-Local" },
  });
  assert.equal(providerQuant.lossless, false);
  assert.equal(providerQuant.label, "nvidia FP4-Local quant, unchanged");
  // In-memory quantization (modified) is NOT lossless
  const modified = label({
    precision: { target: "native", kv: "bf16" },
    checkpoint_use: "modified",
    badges: { native: false, lossless: false, lossy: null, incomplete: null },
  });
  assert.equal(modified.lossless, false);
  assert.equal(modified.label, "Altered weights or math");
  // Compressed KV cache is NOT lossless
  const fp8kv = label({
    precision: { target: "native", kv: "fp8" },
    checkpoint_use: "as_shipped",
    badges: { native: false, lossless: false, lossy: null, incomplete: null },
  });
  assert.equal(fp8kv.lossless, false);
  assert.equal(fp8kv.label, "Compressed KV cache: FP8");
});

test("every run on the real board matches strict lossless policy", () => {
  for (const r of data.runs) {
    const expected = r.checkpoint_use === "as_shipped" && r.precision.target === "native" && ["bf16", "fp16", "exact"].includes(r.precision.kv);
    assert.equal(r.badges.lossless, expected, r.id);
    assert.equal(isLosslessRun(r), expected, r.id);
    assert.equal(board.byId.get(r.id).weights.lossless, expected, r.id);
  }
});

/* The leaderboard view: Lossless by default, Quantized switch, no All */

const table = (query = "") => boardView(board, readBoard(query, board));
const defaults = readBoard("", board);
const ids = (section) => section.rows.map((r) => r.engine.id);

test("the bare page opens the Lossless leaderboard by default with no All mode", () => {
  assert.equal(opensBoard(""), true);
  assert.equal(defaults.quantized, false);
  const { sections } = table();
  assert.ok(sections.length > 0);
  // Every engine shown by default must be strictly lossless
  for (const { rows } of sections) {
    for (const { engine } of rows) {
      assert.equal(engine.weights.lossless, true, engine.id);
    }
    const scores = rows.map((r) => r.engine.exact);
    assert.deepEqual(scores, [...scores].sort((a, b) => b - a));
    assert.equal(rows[0].place, 1);
  }
  // DeepSeek-V4.1-Flash leads the default Lossless board (most lossless entries)
  assert.equal(sections[0].model, "DeepSeek-V4.1-Flash");
  // app.js renders only Lossless and Quantized buttons (no All engines)
  const appJs = readFileSync(new URL("./site/app.js", import.meta.url), "utf8");
  assert.match(appJs, /toggle\("Lossless"/);
  assert.match(appJs, /toggle\("Quantized"/);
  assert.doesNotMatch(appJs, /All engines/);
});

test("the Quantized switch shows only quantized engines and excludes lossless ones", () => {
  const state = readBoard("?view=leaderboard&weights=quantized", board);
  assert.equal(state.quantized, true);
  assert.equal(state.private, false);
  const { sections } = table("?view=leaderboard&weights=quantized");
  assert.ok(sections.length > 0);
  for (const { rows } of sections) {
    for (const { engine } of rows) {
      assert.equal(engine.weights.lossless, false, engine.id);
      assert.equal(engine.private, false, engine.id);
    }
  }
  // Union of lossless + quantized with private=1 and history=1 covers all 249 runs
  const losslessAll = table("?private=1&history=1").sections.flatMap(ids);
  const quantizedAll = table("?weights=quantized&private=1&history=1").sections.flatMap(ids);
  assert.equal(losslessAll.length + quantizedAll.length, data.runs.length);
  assert.equal(new Set([...losslessAll, ...quantizedAll]).size, data.runs.length);
});

test("private builds toggle defaults to off and reveals private/unreleased builds when enabled", () => {
  assert.equal(defaults.private, false);
  // Default quantized view hides Ocean's 14, BeastLlama c66a, and Vade preview
  const quantPublicIds = table("?weights=quantized&history=1").sections.flatMap(ids);
  for (const privId of [
    "deepseek-v41-flash-1214-oceans14-tp4-p3",
    "deepseek-v41-flash-1214-oceans14-tp4",
    "deepseek-v41-flash-1214-beastllama-c66a-tp2",
    "qwen4-35b-a3b-vade-v031-nvfp4-preview",
  ]) {
    assert.ok(!quantPublicIds.includes(privId), `${privId} should be hidden by default`);
  }
  // Enabling private=1 reveals them and reports accurate toggle count
  const quantWithPriv = table("?weights=quantized&private=1&history=1");
  const quantPrivIds = quantWithPriv.sections.flatMap(ids);
  assert.ok(quantPrivIds.includes("deepseek-v41-flash-1214-oceans14-tp4-p3"));
  assert.ok(quantPrivIds.includes("deepseek-v41-flash-1214-beastllama-c66a-tp2"));
  assert.ok(quantPrivIds.includes("qwen4-35b-a3b-vade-v031-nvfp4-preview"));
  assert.equal(table("?weights=quantized").privateBuilds.count, 3);
  // When a package has both a private build and a public build, hiding private promotes the public build
  const mixed = small(
    scored("PrivateTop", 95, 140, { package: "org/eng", build_access: "private", source_url: "" }),
    scored("PublicAlt", 88, 120, { package: "org/eng", is_current_best: false }),
  );
  assert.deepEqual(boardView(mixed, { ...defaults, private: false }).sections[0].rows.map((r) => [r.engine.id, r.place]), [["PublicAlt", 1]]);
  assert.deepEqual(boardView(mixed, { ...defaults, private: true }).sections[0].rows.map((r) => [r.engine.id, r.place]), [["PrivateTop", 1]]);
  // app.js renders the Private builds toggle
  const appJs = readFileSync(new URL("./site/app.js", import.meta.url), "utf8");
  assert.match(appJs, /Private builds/);
});

test("every ?run= link shows its own row, switching to quantized automatically when needed", () => {
  for (const r of data.runs) {
    const { sections } = table("?run=" + r.id.toUpperCase());
    assert.equal(sections.length, 1);
    assert.deepEqual([sections[0].model, sections[0].tier], [r.model_family, Number(r.tp_tier[2])]);
    assert.ok(ids(sections[0]).includes(r.id), r.id);
  }
});

test("leaderboard links round trip", () => {
  const firstLossless = data.runs.find((r) => r.badges.lossless && r.is_current_best);
  const firstQuant = data.runs.find((r) => !r.badges.lossless && r.is_current_best);
  for (const change of [
    {},
    { tier: 4 },
    { model: "DeepSeek-V4.1-Flash", tier: 4, sort: "c64_agg", reverse: true },
    { sort: "computer_use", q: "a b&c", quantized: true, private: true, older: true },
    { model: firstLossless.model_family, tier: Number(firstLossless.tp_tier[2]), run: firstLossless.id },
    { model: firstQuant.model_family, tier: Number(firstQuant.tp_tier[2]), quantized: true, private: firstQuant.build_access === "private", run: firstQuant.id },
  ]) {
    const state = { ...defaults, ...change };
    assert.ok(opensBoard(writeBoard(state)));
    assert.deepEqual(readBoard(writeBoard(state), board), state);
  }
});

test("tabs count what they open and always have one active tab", () => {
  for (const q of ["", "?tier=tp4-512gb", "?model=GLM-5.3-Flash", "?weights=quantized", "?weights=quantized&model=GLM-5.3-Flash", "?history=1"]) {
    const { tiers, models } = table(q);
    for (const tab of [...tiers, ...models]) {
      assert.equal(boardView(board, tab.state).sections.reduce((n, s) => n + s.rows.length, 0), tab.count, `${q} :: ${tab.label}`);
    }
    for (const tabs of [tiers, models]) assert.equal(tabs.filter((t) => t.current).length, 1, q);
  }
});

test("every row and its details read cleanly with 9 SparkIndex 3.0 pillars summing to 100", () => {
  for (const q of ["?history=1", "?weights=quantized&history=1"]) {
    for (const { rows } of table(q).sections) {
      for (const { engine, place, cells, note, awards, warnings, parts } of rows) {
        const d = details(board, engine);
        const text = JSON.stringify([place, cells.map((c) => c.text), note, awards, warnings, parts, d.points, d.setup, d.cautions, d.versions.map((v) => [v.date, v.name, v.score])]);
        assert.doesNotMatch(text, /undefined|NaN|null|\[object|[−+]0\.000/, engine.id);
        assert.ok(cells.every((c) => c.share === undefined || (c.share >= 0 && c.share <= 1)));
        assert.equal(d.points.length, 9);
        assert.equal(d.points.reduce((n, p) => n + p.max, 0), 100);
        assert.ok(Math.abs(d.points.reduce((n, p) => n + Number(p.points), 0) - engine.index) < 0.5, engine.id);
      }
    }
  }
});

test("new Protocol 5 columns (32/64 concurrent, 64 sessions, computer use, determinism, stall, KV retain, compliance) display and sort cleanly", () => {
  const a = run("Full-P5", {
    metrics: {
      ...run("x").metrics,
      concurrency: { 8: { aggregate_tokens_s: 280 }, 32: { aggregate_tokens_s: 520 }, 64: { aggregate_tokens_s: 740 } },
      sessions: { 32: { aggregate_tokens_s: 360, completion_rate: 1 }, 64: { aggregate_tokens_s: 510, completion_rate: 1 } },
      computer_use: { passed: 16, total: 18, pass_rate: 0.8889 },
      determinism: { prompts: 4, batch_invariant_rate: 1.0, batch_invariant: true },
      prefill_stall: { decode_p99_stall_s: 0.85, probe_ttft_p50_s: 1.2 },
      pacing: { gap_p99_ms: 42.5, goodput_rate: 0.98, fairness: 0.97 },
      kv_retention: { cache_hit_rate: 0.96, replay_speedup_median: 18 },
      compliance: { passed: 10, total: 10, pass_rate: 1.0 },
    },
  });
  const b = run("Partial-P5", {
    metrics: {
      ...run("x").metrics,
      concurrency: { 8: { aggregate_tokens_s: 260 }, 32: { aggregate_tokens_s: 400 }, 64: { aggregate_tokens_s: 420 } },
      sessions: { 32: { aggregate_tokens_s: 240, completion_rate: 1 }, 64: { aggregate_tokens_s: 260, completion_rate: 0.75 } },
      computer_use: { passed: 9, total: 18, pass_rate: 0.5 },
      determinism: { prompts: 4, batch_invariant_rate: 0.5, batch_invariant: false },
      prefill_stall: { decode_p99_stall_s: 3.4, probe_ttft_p50_s: 6.0 },
      pacing: { gap_p99_ms: 195.0, goodput_rate: 0.45, fairness: 0.72 },
      kv_retention: { cache_hit_rate: 0.25, replay_speedup_median: 1.4 },
      compliance: { passed: 6, total: 10, pass_rate: 0.6 },
    },
  });
  const sb = small(a, b);
  const { rows } = boardView(sb, { ...defaults, model: "M-1", tier: 1 }).sections[0];
  const cellText = (row, key) => row.cells[COLUMNS.findIndex((c) => c.key === key)].text;
  const fullRow = rows.find((r) => r.engine.id === "Full-P5");
  assert.equal(cellText(fullRow, "computer_use"), "16/18");
  assert.equal(cellText(fullRow, "determinism"), "100%");
  assert.equal(cellText(fullRow, "prefill_stall"), "0.85 s");
  assert.equal(cellText(fullRow, "pacing_gap"), "42.5");
  assert.equal(cellText(fullRow, "kv_retention"), "96%");
  assert.equal(cellText(fullRow, "c32_agg"), "520.0");
  assert.equal(cellText(fullRow, "c64_agg"), "740.0");
  assert.equal(cellText(fullRow, "sessions_64"), "510.0");
  assert.equal(cellText(fullRow, "compliance"), "10/10");
  assert.ok(fullRow.awards.some((x) => x.label === "Best computer use"));
  assert.ok(fullRow.awards.some((x) => x.label === "Fastest 64 at once"));
  assert.ok(fullRow.awards.some((x) => x.label === "Fastest 64 sessions"));
  assert.ok(fullRow.awards.some((x) => x.label === "Lowest stall"));
  assert.ok(fullRow.awards.some((x) => x.label === "Smoothest stream"));
  assert.ok(fullRow.awards.some((x) => x.label === "Best KV retention"));
});

test("search never changes an entry's place, and Lossless and Quantized rank independently", () => {
  const b = small(
    quantRun("QuantTop", { package: "org/pkg", composite: { ...run("x").composite, total: 95, total_exact: 95 } }),
    scored("LosslessPkg", 85, 100, { package: "org/pkg", is_current_best: false }),
    scored("LosslessOther", 80, 90, { package: "org/other" }),
  );
  const losslessRows = boardView(b, { ...defaults, quantized: false }).sections[0].rows;
  const quantRows = boardView(b, { ...defaults, quantized: true }).sections[0].rows;
  assert.deepEqual(losslessRows.map((r) => [r.engine.id, r.place]), [["LosslessPkg", 1], ["LosslessOther", 2]]);
  assert.deepEqual(quantRows.map((r) => [r.engine.id, r.place]), [["QuantTop", 1]]);
});

test("columns and comparison facts follow the canonical 6 capability groups", () => {
  const groupIds = COLUMN_GROUPS.map((g) => g.id);
  assert.deepEqual(groupIds, ["overall", "correctness", "agents", "smoothness", "concurrency", "context", "compliance"]);
  // Every column belongs to a known group and groups appear contiguously in canonical order.
  const colOrder = COLUMNS.map((c) => groupIds.indexOf(c.group));
  assert.ok(colOrder.every((i) => i >= 0));
  assert.deepEqual(colOrder, [...colOrder].sort((a, b) => a - b));
  // Every fact belongs to a known capability group (or trailing unscored "ops") in canonical order.
  const factGroups = [...groupIds, "ops"];
  const factOrder = FACTS.map((f) => factGroups.indexOf(f.group));
  assert.ok(factOrder.every((i) => i >= 0));
  assert.deepEqual(factOrder, [...factOrder].sort((a, b) => a - b));
  // app.js renders the grouped super-header row.
  const appJs = readFileSync(new URL("./site/app.js", import.meta.url), "utf8");
  assert.match(appJs, /COLUMN_GROUPS/);
  assert.match(appJs, /class="group-row"/);
});

test("cold/warm boot times and free-form extra features display cleanly, compare, and are searchable", () => {
  const a = scored("FastBoot", 85, 100, {
    boot_times: { cold_s: 110.5, warm_s: 28.0, note: "Cached TileLang + direct load" },
    extra_features: [
      "LoRA",
      "No-restart abliteration",
      { name: "Fine-tuning", note: "QLoRA trainer", url: "https://example.org/train" },
      { name: "BadLink", url: "javascript:alert(1)" },
    ],
  });
  const b = scored("SlowBoot", 80, 100, {
    boot_times: { cold_s: 420.0, warm_s: 95.0 },
    extra_features: ["OpenResponses"],
  });
  const sb = small(a, b);
  const v = at(sb);
  const byLabel = Object.fromEntries(v.facts.map((f) => [f.label, f]));
  assert.equal(byLabel["Cold boot"].top, "110.5 s");
  assert.equal(byLabel["Cold boot"].winner, "top");
  assert.equal(byLabel["Warm boot"].top, "28.0 s");
  assert.equal(byLabel["Warm boot"].winner, "top");
  assert.match(byLabel["Extra features"].top, /LoRA · No-restart abliteration · Fine-tuning/);

  const d = details(sb, sb.byId.get("FastBoot"));
  assert.ok(d.setup.some((s) => /Cold boot 110\.5 s · Warm boot 28\.0 s/.test(s)));
  assert.ok(d.notes.some((n) => /Cached TileLang/.test(n)));
  assert.equal(d.extraFeatures.find((f) => f.name === "Fine-tuning").url, "https://example.org/train");
  assert.equal(d.extraFeatures.find((f) => f.name === "BadLink").url, null);

  // Searching by free-form feature name filters straight to the supporting engine.
  const filtered = boardView(sb, { ...defaults, q: "abliteration" }).sections[0].rows.map((r) => r.engine.id);
  assert.deepEqual(filtered, ["FastBoot"]);
});

test("energy names its scope, and never compares GPU-only power with system-wide power", () => {
  const energy = (scope, decode, concurrency) => ({ energy: { scope, joules_per_1k_output_tokens: { concurrency, decode } } });
  const a = scored("Whole", 85, 100, energy("system", 4100.4, 610)), b = scored("Lean", 80, 100, energy("system", 3900, 700));
  const c = scored("Gpu", 79, 100, energy("gpu", 1365, 90)), none = scored("None", 78, 100);
  const facts = (...runs) => Object.fromEntries(at(small(...runs)).facts.filter((f) => f.label.startsWith("Energy")).map((f) => [f.label, f]));
  const same = facts(a, b), mixed = facts(a, c);
  assert.equal(same["Energy, one request at a time"].top, "4,100 J (whole system)");
  assert.equal(same["Energy, one request at a time"].winner, "rival");
  assert.equal(same["Energy, many requests at once"].winner, "top");
  assert.equal(mixed["Energy, one request at a time"].rival, "1,365 J (GPU only)");
  for (const f of Object.values(mixed)) assert.deepEqual([f.winner, f.shares], ["", null]);
  const wall = facts(a, scored("Wall", 80, 100, energy("wall", 4300, 700)))["Energy, one request at a time"];
  assert.deepEqual([wall.rival, wall.winner], ["4,300 J (at the wall)", "top"]);
  const board = small(a, c, none);
  const said = (id) => details(board, board.byId.get(id)).setup.filter((line) => line.startsWith("Energy"));
  assert.deepEqual(said("Gpu"), ["Energy per 1,000 output tokens (GPU only, not scored) · 1,365 J one request at a time · 90 J bursts of up to 64"]);
  assert.match(said("Whole")[0], /\(whole system\)/);
  assert.deepEqual(said("None"), []);
});

test("the BOS sink check shows for DeepSeek-V4.1 only, and warns only when replies broke", () => {
  const sink = (broken) => ({ model_family: "DeepSeek-V4.1-Flash", metrics: { ...run("x").metrics, bos_sink: { replies: 80, broken } } });
  const board = small(scored("Broken", 85, 100, sink(9)), scored("Fixed", 80, 100, sink(0)));
  const fact = at(board, { model: "DeepSeek-V4.1-Flash" }).facts.find((f) => f.label === "Short replies that break off");
  assert.deepEqual([fact.top, fact.rival, fact.winner, fact.shares], ["9/80", "0/80", "rival", { top: 0, rival: 1 }]);
  assert.ok(!at(small(run("A"))).facts.some((f) => f.label === "Short replies that break off"));
  const warned = (id) => details(board, board.byId.get(id)).cautions.some((c) => /9 of 80 short replies broke off/.test(c));
  assert.deepEqual([warned("Broken"), warned("Fixed")], [true, false]);
});

test("heat says how hot the run got and whether it was slowed", () => {
  const b = small(run("Cool", { heat: { max_gpu_c: 71, slowdown_s: 0 } }), run("Hot", { heat: { max_gpu_c: 88, slowdown_s: 12.4 } }), run("None"));
  const said = (id) => details(b, b.byId.get(id)).setup.filter((line) => line.startsWith("Hottest"));
  assert.deepEqual([said("Cool"), said("Hot"), said("None")], [["Hottest GPU 71 °C · never slowed by heat"], ["Hottest GPU 88 °C · slowed by heat for 12.4 s"], []]);
});

test("cold and warm rewrites show side by side, and wrong edits are called out", () => {
  const both = (warm, exact) => ({ metrics: { ...run("x").metrics, rewrite: { cold_tokens_s: 40, warm_tokens_s: warm, speedup: warm / 40, exact, rounds: 3 } } });
  const board = small(scored("Copies", 85, 100, both(130, 3)), scored("Plain", 80, 100, both(60, 2)), scored("Older", 70, 100));
  const facts = at(board).facts, fact = (label) => facts.find((f) => f.label === label);
  assert.deepEqual([fact("Writes a new file").top, fact("Writes a new file").rival, fact("Writes a new file").winner], ["40.0", "40.0", ""]);
  assert.deepEqual([fact("Returns a file with edits").top, fact("Returns a file with edits").rival, fact("Returns a file with edits").winner], ["130.0", "60.0", "top"]);
  const shown = (id) => details(board, board.byId.get(id));
  assert.ok(shown("Copies").setup.includes("Returns an edited file at 130.0 tok/s · 3.3× its speed on new text"));
  assert.ok(!shown("Older").setup.some((line) => line.startsWith("Returns")));
  const warned = (id) => shown(id).cautions.some((c) => c.startsWith("1 of 3 files it returned with edits had mistakes"));
  assert.deepEqual([warned("Copies"), warned("Plain")], [false, true]);
});

test("the energy column shows points, and nothing for a run without system-wide power", () => {
  const points = (efficiency, scope = "wall") => ({ energy: { scope, joules_per_1k_output_tokens: { decode: 1000 } }, composite: { ...run("x").composite, pillars: { ...run("x").composite.pillars, efficiency } } });
  const board = small(run("Read", points(1.5)), run("Unread"), run("GpuOnly", points(0, "gpu"))), column = COLUMNS.find((c) => c.key === "efficiency");
  assert.equal(column.show(board.byId.get("Read")), "1.5");
  for (const id of ["Unread", "GpuOnly"]) assert.equal(column.value(board.byId.get(id)), null);
  assert.equal(details(board, board.byId.get("Read")).points.find((p) => p.key === "efficiency").points, "1.5");
});

test("the published weights match the parts and the scoring list on the page", () => {
  const page = readFileSync(new URL("./site/index.html", import.meta.url), "utf8");
  const listed = Object.fromEntries([...page.matchAll(/--part: var\(--(\w+)\)"><dt>.*?<dd>(\d+)<\/dd>/g)].map((m) => [m[1], Number(m[2])]));
  const parts = Object.fromEntries(details(board, [...board.byId.values()][0]).points.map((p) => [p.key, p.max]));
  assert.deepEqual(listed, data.scoring_weights);
  assert.deepEqual(parts, data.scoring_weights);
});
