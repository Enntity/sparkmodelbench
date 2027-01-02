// SPDX-License-Identifier: AGPL-3.0-only
// Run: node --test test_site.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { FACTS, USES, clock, loadBoard, menu, qualification, readLink, view, writeLink, written } from "./site/picks.mjs";
import { COLUMNS, badgeGroups, boardView, decodeBadge, details, latest, opensBoard, readBoard, scoreLink, writeBoard } from "./site/board.mjs";

const data = JSON.parse(readFileSync(new URL("./site/data/leaderboard.json", import.meta.url)));
const board = loadBoard(data);
const open = (query) => readLink(query, board);

// A small board with known answers.
const run = (id, over = {}) => ({
  id, model_family: "M-1", model_display: "M-1", tp_tier: "tp1-128gb", is_current_best: true,
  build_access: "public", engine_display: id, precision_short: "FP8", precision: { target: "native", kv: "bf16" }, checkpoint_use: "modified", appliance: { model: "org/M-1" }, hardware_group: "1× DGX Spark", source_url: "https://example.com/" + id, date: "2026-01-02",
  composite: { total: 80, total_exact: 80, pillars: { quality: 20, fidelity: 20, c4: 15, prefill: 10, decode: 9, concurrency: 6 }, subscores: { task_checks: 16, task_speed: 0, decode_gates: 5, needles: 12, fidelity_short: 4, fidelity_32k: 4 } },
  metrics: { decode: { code: { tokens_s: 100 } }, prefill: { 8192: { cold_ttft_s: 1 }, 32768: { cold_ttft_s: 4, cold_tokens_s: 8000 } }, concurrency: {}, quality: { passed: 12, total: 12 } },
  badges: { native: false, lossy: null, incomplete: null }, ...over,
});
const scored = (id, total, code, over = {}) => {
  const r = run(id, over);
  r.composite = { ...r.composite, total, total_exact: total };
  r.metrics = { ...r.metrics, decode: { code: { tokens_s: code } } };
  return r;
};
const small = (...runs) => loadBoard({ runs });
const at = (b, over = {}) => view(b, { model: "M-1", tier: 1, use: "everything", official: false, run: null, left: null, ...over });

test("a bad or hostile link falls back to a real view", () => {
  for (const q of ["", "?model=nope&tier=tp9", "?for=constructor&run=__proto__&tier=tp1", "?tier=tp1&model=%3Cscript%3E", "?tier=tp4&model=Ling-3.2-air", "?%E0%A4%A"]) {
    const s = open(q);
    assert.ok(Object.hasOwn(USES, s.use));
    assert.ok(view(board, s).top || (s.qualified && view(board, s).emptyCategory), q);
  }
});

test("links round trip", () => {
  for (const { model, tier } of board.groups) for (const use of Object.keys(USES)) for (const official of [false, true]) {
    const { engines } = board.groups.find((g) => g.model === model && g.tier === tier);
    for (const [left, run] of [[null, null], [engines[0].id, null], [engines[0].id, engines.at(-1).id]]) {
      const state = { model, tier, use, official, run, left };
      assert.deepEqual(open(writeLink(state)), state);
    }
  }
});

test("every view of the real board reads cleanly", () => {
  for (const { model, tier, engines } of board.groups) for (const use of Object.keys(USES)) for (const official of [false, true]) for (const rival of [null, ...engines]) {
    const v = view(board, { model, tier, use, official, run: rival && rival.id });
    const text = JSON.stringify([v.reason, v.weights.says, v.weights.offer, v.weights.action, v.cautions, v.races.map((r) => [r.name, r.title, r.note]), v.facts.map(({ shares, ...f }) => f),
      v.rows.map(({ engine, ...row }) => [engine.name, engine.setup, row])]);
    assert.doesNotMatch(text, /undefined|NaN|null|\[object|[−+]0\.000/, `${model}/${tier}/${use}`);
    for (const { shares, winner } of v.facts) if (shares) {
      assert.ok(Object.values(shares).every((s) => s >= 0 && s <= 1));
      if (winner) assert.equal(shares[winner], 1);
    }
    const names = v.rows.map((r) => r.engine.name);
    assert.equal(new Set(names).size, names.length, `duplicate name in ${model}/${tier}`);
    if (v.rival) assert.notEqual(v.rival, v.top);
  }
});

test("the overall pick is the board's highest SparkIndex", () => {
  for (const { model, tier } of board.groups) {
    const best = Math.max(...data.runs.filter((r) => r.is_current_best && r.model_family === model && Number(r.tp_tier[2]) === tier).map((r) => r.composite.total_exact));
    assert.equal(view(board, { model, tier, use: "everything", run: null }).top.exact, best);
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
  assert.match(v.reason, /places 2 of 2, behind Good/);
});

test("correct answers ignore task speed", () => {
  const slow = scored("Right", 70, 50), fast = scored("Fast", 90, 90);
  fast.composite.subscores = { ...fast.composite.subscores, task_checks: 12, task_speed: 4 };
  assert.equal(at(small(slow, fast), { use: "answers" }).top.name, "Right");
});

test("a close race says so, ties share a place, and one engine has no place", () => {
  const close = at(small(scored("A", 90, 50), scored("B", 89.5, 50), scored("C", 89.5, 50), scored("D", 70, 50)));
  assert.match(close.reason, /2 others are within a point/);
  assert.deepEqual(close.rows.map((r) => r.place), [1, 2, 2, 4]);
  const solo = at(small(scored("A", 90, 50)));
  assert.match(solo.reason, /only engine tested/);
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

test("every race headline agrees with its timers, and every replay finishes on time", () => {
  for (const { model, tier, engines } of board.groups) for (const use of Object.keys(USES)) for (const e of engines) {
    for (const race of view(board, { model, tier, use, run: e.id }).races) {
      for (const r of race.runs.filter(Boolean)) {
        assert.ok(r.streams.every((s) => s.first >= s.arrive && s.rate > 0 && written(race, s, r.total) === race.tokens), `${e.id} ${race.name}`);
        assert.ok(r.total / race.speed <= 15);
      }
      const said = /finishes ([\d.]+) s sooner/.exec(race.title);
      if (!said) continue;
      const [x, y] = race.runs.map((r) => Number(clock(r.total, r.total)));
      assert.ok(Math.abs(Math.abs(x - y) - Number(said[1])) <= 0.051, race.title);
    }
  }
});

/* Choosing who races */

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
  const state = { model: "M-1", tier: 1, use: "everything", official: false, run: null, left: null };
  const pick = (side, name, from = state) => { const v = view(b, menu(side, b, from).find((o) => o.label === name).state); return [v.left.name, v.rival.name]; };
  assert.deepEqual(menu("rival", b, state).map((o) => [o.label, o.current]), [["A", false], ["B", true], ["C", false]]);
  assert.match(menu("left", b, state)[0].note, /^90\.0 · Modified weights/);
  assert.deepEqual(pick("rival", "C"), ["A", "C"]);
  assert.deepEqual(pick("left", "C"), ["C", "B"]);
  assert.deepEqual(pick("left", "B"), ["B", "A"]);
  assert.deepEqual(pick("rival", "A"), ["B", "A"]);
});

test("a lone engine on official weights still has someone to race", () => {
  assert.equal(at(small(scored("Fast", 90, 100), scored("Exact", 80, 100, exact)), { official: true }).rival.name, "Fast");
});

test("cautions explain the badges, temperature and missing evidence", () => {
  const v = at(small(run("A", {
    fixed_temperature: 1, badges: { native: false, lossy: "red", incomplete: { short: "unmeasured", prefill: { x: [8192] } } },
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
  for (const { model, tier } of board.groups) for (const official of [false, true]) for (const kind of ["sparks", "model", "weights", "use", "left", ...(board.groups.find((g) => g.model === model && g.tier === tier).engines.length > 1 ? ["rival"] : [])]) {
    if (official && !board.groups.find((g) => g.model === model && g.tier === tier).official.some((e) => !e.archived)) continue;
    const options = menu(kind, board, { model, tier, use: "everything", official, run: null, left: null });
    assert.equal(options.filter((o) => o.current).length, 1);
    for (const o of options) {
      const result = view(board, o.state);
      if (result.emptyCategory) assert.ok(o.state.qualified || o.state.official);
      else assert.ok(result.top, o.label);
    }
  }
});

test("the picker retains the requested category even on an empty board", () => {
  const state = { model: "DeepSeek-V4.1-Flash", tier: 2, use: "code", official: true, run: null, left: null };
  assert.deepEqual(menu("weights", board, state).map((o) => [o.label, o.current, o.state.official]), [["Qualified", false, false], ["All engines", false, false], ["Official weights", true, true]]);
  const models = Object.fromEntries(menu("model", board, state).map((o) => [o.label, o]));
  assert.deepEqual([models["Inkling-2-Mini"].state.official, models["GLM-5.3-Flash"].state.official], [true, true]);
  assert.match(models["GLM-5.3-Flash"].note, /none on official weights/);
  assert.equal(models["Inkling-2-Mini"].note, `${view(board, models["Inkling-2-Mini"].state).rows.length} engines on official weights`);
  assert.match(menu("weights", board, models["GLM-5.3-Flash"].state)[2].note, /No current entries/);
});

test("facts cover both directions of better", () => {
  assert.ok(FACTS.some((f) => f.better === 1) && FACTS.some((f) => f.better === -1));
  const a = scored("A", 90, 100), b = scored("B", 80, 50);
  b.metrics = { ...b.metrics, prefill: { 32768: { cold_ttft_s: 2 } } };
  const facts = Object.fromEntries(at(small(a, b)).facts.map((f) => [f.label, f.winner]));
  assert.equal(facts["Writes code"], "top");
  assert.equal(facts["Reads a 32K prompt"], "rival");
});

/* Official weights */

const exact = { capabilities: { status: "complete" }, badges: { native: true, official: true, lossy: null, incomplete: null }, checkpoint_use: "as_shipped" };
const quant = (model) => ({ ...exact, badges: { ...exact.badges, official: false }, precision: { target: "reduced", kv: "bf16" }, appliance: { model } });
const label = (over) => at(small(run("A", over))).top.weights.label;

test("one plain label says whose weights an engine runs, and whether it modifies them", () => {
  assert.equal(label(exact), "Official weights");
  assert.equal(label(quant("nvidia/M-1-FP4-Local")), "NVIDIA FP4-Local quant");
  assert.equal(label(quant("unsloth/M-1-GGUF (UD-Q4_K_XL MTP)")), "unsloth UD-Q4_K_XL quant");
  assert.equal(label(quant("bartowski/M-1-GGUF (M-1-Q4_K_M, text)")), "bartowski Q4_K_M quant");
  assert.equal(label(quant("a local folder")), "Unidentified checkpoint");
  assert.equal(label({ checkpoint_use: "as_shipped", precision: { target: "native", kv: "fp8" } }), "Compressed KV cache: FP8");
  assert.equal(label({}), "Modified weights or math");
  assert.equal(label({ checkpoint_use: "unknown" }), "Weights not verified");
});

test("official weights on the real board come from the model’s maker, and every other quant names its publisher", () => {
  for (const r of data.runs) {
    const { weights } = board.byId.get(r.id);
    assert.equal(weights.official, r.badges.official, r.id);
    if (r.badges.official) assert.ok(r.badges.native, r.id);
    else if (r.badges.native && r.precision.target === "reduced") assert.match(weights.label, /^[\w.-]+ [\w.-]+ quant$/, r.id);
  }
  const labels = (word) => new Set(data.runs.filter((r) => r.appliance.model.startsWith(word)).map((r) => board.byId.get(r.id).weights.official));
  assert.deepEqual([...labels("openbmb/")], [true], "a maker’s own quant is official");
  assert.deepEqual([...labels("nvidia/Qwen")].includes(true), false, "a big publisher is still not the maker");
  assert.deepEqual([...labels("Nemotron Super VL")], [false], "an unidentified release is not official");
});

test("a modified pick offers the best engine on official weights and what it costs", () => {
  const b = small(scored("Fast", 90, 100), scored("Exact", 88.5, 75, exact), scored("Slower", 80, 60, exact));
  const { weights } = at(b);
  assert.match(weights.says, /modifies/);
  assert.match(weights.offer, /scores 88\.5, 1\.5 points lower, and writes code 25% slower/);
  assert.equal(weights.action, "Run Exact instead");
  assert.deepEqual(weights.next, { model: "M-1", tier: 1, use: "everything", official: true, run: "Fast", left: null });
  const chosen = at(b, weights.next);
  assert.deepEqual([chosen.top.name, chosen.rival.name], ["Exact", "Fast"]);
  assert.deepEqual(chosen.rows.map((r) => r.engine.name), ["Exact", "Slower"]);
  assert.match(chosen.title, /2 engines on official weights/);
  assert.equal(chosen.weights.next.official, false);
});

test("a mode stays in the name, because it changes what you run", () => {
  assert.equal(at(small(run("Engine 1.0 (Strict)"))).top.name, "Engine 1.0 (Strict)");
  assert.equal(at(small(run("Engine 1.0 (Native Rust, sm_121)"))).top.name, "Engine 1.0");
});

test("the cost follows the use", () => {
  const b = small(scored("Fast", 90, 100), scored("Exact", 95, 75, exact));
  assert.match(at(b, { use: "code" }).weights.offer, /writes code at 75 tokens a second, 25% slower/);
  const unmeasured = small(scored("Fast", 90, 100), scored("Exact", 95, null, exact));
  assert.match(at(unmeasured, { use: "code" }).weights.offer, /hasn’t been measured on this/);
});

test("a pick on official weights needs no second answer", () => {
  const { weights } = at(small(scored("Exact", 90, 100, exact), scored("Other", 80, 100)));
  assert.match(weights.says, /official weights/);
  assert.equal(weights.next, null);
});

test("with no official weights the page says so and keeps the normal ranking", () => {
  const v = at(small(scored("A", 90, 100), scored("B", 80, 100)), { official: true });
  assert.match(v.weights.offer, /No current release here qualifies for Official weights/);
  assert.equal(v.weights.next, null);
  assert.equal(v.rows.length, 2);
});

test("the only engine on official weights is not called the only engine", () => {
  const v = at(small(scored("Fast", 90, 100), scored("Exact", 80, 100, exact)), { official: true });
  assert.match(v.reason, /only engine running the official weights/);
});

/* The leaderboard view */

// Legacy coverage exercises the unrestricted standings explicitly.
function unrestricted(query) {
  const params = new URLSearchParams(query);
  if (!params.has("weights")) params.set("weights", "all");
  return readBoard(params.toString(), board);
}
const table = (query = "") => boardView(board, unrestricted(query));
const all = readBoard("?weights=all", board), current = data.runs.filter((r) => r.is_current_best);
const ids = (section) => section.rows.map((r) => r.engine.id);

test("the bare page and links shared from the old page open the leaderboard, pick links open the pick", () => {
  for (const q of ["", "?utm_source=x", "?model=Qwen3.8-Flash-Next", "?tier=tp2-256gb&model=GLM-5.3-Flash", "?run=" + data.runs[0].id, "?sort=c8_agg", "?q=vllm", "?history=1", "?hardware=DGX+Spark", "?view=leaderboard", "?view=leaderboard&tier=tp4"]) assert.equal(opensBoard(q), true, q);
  for (const q of ["?view=pick", "?model=GLM-5.3-Flash&tier=tp2", "?model=GLM-5.3-Flash&tier=tp2&run=x&left=y&weights=official"]) assert.equal(opensBoard(q), false, q);
  for (const { model, tier } of board.groups) assert.equal(opensBoard(writeLink({ ...open(""), model, tier })), false);
});

test("old links keep their model, tier, order, search and versions", () => {
  const read = (q) => readBoard(q, board);
  assert.equal(read("?model=qwen38-27b").model, "Qwen3.8-27B");
  assert.equal(read("?family=ling").model, "Ling-3.2-air");
  assert.deepEqual([read("?tier=tp2-256gb&model=GLM-5.3-Flash").model, read("?tier=tp2-256gb&model=GLM-5.3-Flash").tier], ["GLM-5.3-Flash", 2]);
  assert.equal(read("?tier=tp4-512gb&model=Ling-3.2-air").tier, 1, "a tier the model isn't tested on opens one it is");
  assert.deepEqual([read("?tier=tp4-512gb").model, read("?tier=tp4-512gb").tier], [null, 4]);
  assert.deepEqual([read("?sort=c4_wall").sort, read("?sort=c4_wall").reverse, read("?sort=c4_wall&dir=desc").reverse, read("?sort=decode_code&dir=asc").reverse], ["c4_wall", false, true, true]);
  assert.equal(read("?sort=constructor").sort, "composite");
  assert.equal(read("?history=1").older, true);
  for (const q of ["?fidelity=native", "?precision=lossless", "?weights=unchanged", "?weights=official"]) assert.equal(read(q).official, true, q);
  assert.equal(read("?fidelity=red").q, "drift");
  assert.deepEqual([read("?model=lingsante").model, read("?model=lingsante").q], ["Ling-3.2-air", "lingsante"]);
  assert.ok(table("?model=lingsante").sections[0].rows.every((r) => r.engine.variant.startsWith("LingSante")));
  assert.deepEqual([read("?model=qwen").model, read("?model=qwen").q], [null, "qwen"]);
});

test("every ?run= link shows its own row, archived runs included", () => {
  for (const r of data.runs) {
    const { sections } = table("?run=" + r.id.toUpperCase());
    assert.equal(sections.length, 1);
    assert.deepEqual([sections[0].model, sections[0].tier], [r.model_family, Number(r.tp_tier[2])]);
    assert.ok(ids(sections[0]).includes(r.id), r.id);
  }
});

test("a model always opens one leaderboard, on its busiest number of Sparks", () => {
  for (const { model } of board.groups) {
    const { sections, tiers } = table("?model=" + encodeURIComponent(model));
    assert.equal(sections.length, 1, model);
    assert.equal(sections[0].rows.length, Math.max(...tiers.map((t) => t.count)), model);
  }
});

test("a link that names only a run opens its leaderboard, whichever version of the page made it", () => {
  const { id, model_family } = current[0];
  for (const q of ["?run=" + id, "?view=leaderboard&run=" + id]) assert.deepEqual([readBoard(q, board).model, readBoard(q, board).run], [model_family, id]);
});

test("leaderboard links round trip", () => {
  for (const change of [{}, { tier: 4 }, { model: "GLM-5.3-Flash", tier: 2, sort: "decode_code", reverse: true }, { sort: "replay_32k", q: "a b&c", official: true, older: true }, { model: board.byId.get(data.runs[0].id).model, tier: board.byId.get(data.runs[0].id).tier, run: data.runs[0].id }]) {
    const state = { ...all, ...change };
    assert.ok(opensBoard(writeBoard(state)));
    assert.deepEqual(readBoard(writeBoard(state), board), state);
  }
});

test("the whole leaderboard shows each current entry once, best score first", () => {
  const { sections } = table();
  assert.deepEqual(sections.flatMap(ids).sort(), current.map((r) => r.id).sort());
  for (const { rows } of sections) {
    const scores = rows.map((r) => r.engine.exact);
    assert.deepEqual(scores, [...scores].sort((a, b) => b - a));
    assert.equal(rows[0].place, 1);
  }
});

test("the most tested models come first", () => {
  const { models, sections } = table(), counts = models.map((m) => m.count);
  assert.deepEqual(counts, [...counts].sort((a, b) => b - a));
  assert.deepEqual([...new Set(sections.map((s) => s.model))], models.map((m) => m.label));
});

test("a wait too short to show is not rounded to nothing", () => {
  const { rows } = boardView(small(run("A", { metrics: { ...run("x").metrics, prefill: { 32768: { replay_ttft_s: 0.004 } } } })), all).sections[0];
  assert.equal(rows[0].cells[COLUMNS.findIndex((c) => c.key === "replay_32k")].text, "<0.01 s");
});

test("a column sorts its best first, reverses, and keeps places and missing results put", () => {
  const b = small(scored("A", 90, 50), scored("B", 80, 100), scored("C", 70, null), scored("D", 80, 70));
  const show = (over) => boardView(b, { ...all, ...over }).sections[0].rows.map((r) => [r.engine.name, r.place]);
  assert.deepEqual(show({}), [["A", 1], ["B", 2], ["D", 2], ["C", 4]]);
  assert.deepEqual(show({ sort: "decode_code" }), [["B", 2], ["D", 2], ["A", 1], ["C", 4]]);
  assert.deepEqual(show({ sort: "decode_code", reverse: true }), [["A", 1], ["D", 2], ["B", 2], ["C", 4]]);
  assert.deepEqual(show({ sort: "engine" }).map(([n]) => n), ["A", "B", "C", "D"]);
  for (const c of COLUMNS) {
    const values = table("?view=leaderboard&model=Qwen4&sort=" + c.key).sections[0].rows.map((r) => c.value(r.engine)).filter((v) => v !== null && v !== undefined);
    assert.deepEqual(values, [...values].sort((x, y) => (c.lower ? x - y : y - x)), c.key);
  }
});

test("the best speed among the engines ranked together is marked, whatever the search", () => {
  const cell = (rows, name) => rows.find((r) => r.engine.name === name).cells[COLUMNS.findIndex((c) => c.key === "decode_code")];
  const { rows } = boardView(small(scored("A", 90, 50), scored("B", 80, 100)), all).sections[0];
  assert.deepEqual([cell(rows, "A").best, cell(rows, "A").share, cell(rows, "B").best, cell(rows, "B").share], [false, 0.5, true, 1]);
  assert.equal(cell(boardView(small(scored("A", 90, 50)), all).sections[0].rows, "A").best, false);
  const old = boardView(small(scored("A", 90, 50), scored("B", 80, 100), scored("C", 70, 200, { is_current_best: false })), { ...all, older: true }).sections[0].rows;
  assert.deepEqual([cell(old, "B").best, cell(old, "C (archived)").best, cell(old, "C (archived)").share], [true, false, 1]);
  const pair = small(scored("A", 90, 50, exact), scored("B", 80, 100), scored("C", 70, 40, exact));
  assert.equal(cell(boardView(pair, { ...all, q: "A" }).sections[0].rows, "A").best, false);
  assert.deepEqual(boardView(pair, { ...all, official: true }).sections[0].rows.map((r) => [r.engine.name, cell([r], r.engine.name).best, cell([r], r.engine.name).share]), [["A", true, 1], ["C", false, 0.8]]);
});

const prizes = (b, over = {}) => Object.fromEntries(boardView(b, { ...all, ...over }).sections[0].rows.map((r) => [r.engine.name, [r.medal, ...r.awards.map((a) => a.label)]]));

test("medals go to the top three by SparkIndex, ties share one, and an engine with no rival gets none", () => {
  const b = small(scored("A", 90, 1), scored("B", 80, 1), scored("C", 80, 1), scored("D", 70, 1), scored("E", 95, 1, { is_current_best: false }));
  const medals = (over) => Object.fromEntries(Object.entries(prizes(b, over)).map(([name, [medal]]) => [name, medal]));
  assert.deepEqual(medals(), { A: "gold", B: "silver", C: "silver", D: "" });
  assert.deepEqual(medals({ sort: "decode_code", reverse: true, older: true }), { A: "gold", B: "silver", C: "silver", D: "", "E (archived)": "" });
  assert.equal(boardView(small(scored("A", 90, 1), scored("B", 80, 1), scored("C", 70, 1)), all).sections[0].rows[2].medal, "bronze");
  assert.deepEqual(prizes(small(scored("A", 90, 50))).A[0], "");
});

test("award badges name the engine that leads its category, and a search never hands them to another", () => {
  const tasks = (passed) => ({ passed, total: 12 }), over = (r, metrics) => ({ ...r, metrics: { ...r.metrics, ...metrics } });
  const a = over(scored("A", 90, 50), { quality: tasks(12), c4: { ...four(20, 1, 1, 1, 1), all_complete: true } });
  const b = over(scored("B", 80, 100, exact), { quality: tasks(11), c4: { ...four(30, 1, 1, 1, 1), all_complete: true } });
  const c = over(scored("C", 70, 40, exact), { quality: tasks(11), prefill: {} });
  assert.deepEqual(prizes(small(a, b, c)), { A: ["gold", "Every task passed", "Fastest 4 at once", "Fastest reader"], B: ["silver", "Best official", "Fastest code", "Fastest reader"], C: ["bronze"] });
  assert.deepEqual(prizes(small(a, b, c), { q: "b" }), { B: ["silver", "Best official", "Fastest code", "Fastest reader"] });
  assert.deepEqual(prizes(small(a, b, c), { official: true }), { B: ["gold", "Fastest code"], C: ["silver"] }, "Official weights is its own contest");
  const cut = over(a, { c4: { ...four(20, 1, 1, 1, 1), all_complete: false } });
  assert.ok(Object.values(prizes(small(cut, b, c))).every((won) => !won.includes("Fastest 4 at once")), "replies that were cut short win nothing");
  const d = over(scored("D", 60, 60), {}), wild = over(scored("Wild", 95, 0), { decode: { code: { tokens_s: 900, gate_passed: 1, gate_total: 5 } }, prefill: { 32768: { cold_ttft_s: 1, cold_tokens_s: 99999, cold_cache_verified: false } } });
  const won = prizes(small(wild, b, c, d));
  assert.deepEqual(won.Wild, ["gold", "Every task passed"], "unfinished code and unverified cold reads win nothing");
  assert.ok(won.B.includes("Fastest code") && won.B.includes("Fastest reader"), "the best sound result wins instead");
  assert.deepEqual(prizes(small(b, c)).B, ["gold", "Fastest code"], "no badge without somebody to beat");
});

/* Numbers that need a footnote */

const gated = (id, total, code, passed) => { const r = scored(id, total, code); r.metrics.decode.code = { tokens_s: code, gate_passed: passed, gate_total: 5 }; return r; };

test("the fastest code only counts if the replies finished", () => {
  const v = at(small(gated("Wild", 70, 900, 1), gated("Sound", 80, 100, 5), gated("Slow", 90, 50, 5)), { use: "code" });
  assert.deepEqual(v.rows.map((r) => [r.engine.name, r.place, r.value]), [["Sound", 1, "100.0"], ["Slow", 2, "50.0"], ["Wild", "–", "900.0*"]]);
  assert.ok(v.rows.every((r) => r.share <= 1));
  const raced = at(small(gated("Wild", 70, 900, 1), gated("Sound", 80, 100, 5)), { use: "code" });
  assert.equal(raced.top.name, "Sound");
  assert.match(raced.reason, /only engine with a full result on this/);
  assert.equal(raced.facts.find((f) => f.label === "Writes code").winner, "", "an unfinished result beats nobody");
  assert.doesNotMatch(raced.races[0].title, /sooner/);
  assert.match(raced.races[0].note, /Wild: Only 1 of 5 code replies finished/);
  assert.match(raced.footnotes.join(), /Wild: Only 1 of 5 code replies finished/);
  assert.match(at(small(gated("Wild", 70, 900, 1))).cautions.join(), /Only 1 of 5 code replies finished/);
});

test("a cold read that could not be verified is starred, left out of the race and never the pick", () => {
  const r = scored("Warm", 90, 100), ok = scored("Cold", 80, 100);
  r.metrics = { ...r.metrics, prefill: { 32768: { cold_ttft_s: 0.1, cold_tokens_s: 300000, cold_cache_verified: false } } };
  assert.equal(at(small(r, ok), { use: "documents" }).top.name, "Cold");
  assert.match(at(small(r, ok)).races[0].note, /Prompt reading is left out because Warm has no verified cold read/);
});

test("nothing starred on the real board is a badge winner or the pick for its use", () => {
  const fields = { code: "code", documents: "read" };
  for (const { model, tier, engines } of board.groups) for (const use in fields) {
    const v = view(board, { model, tier, use, official: false, run: null, left: null });
    if (engines.some((e) => e[fields[use]] && !e.stars[fields[use]])) assert.equal(v.top.stars[fields[use]], undefined, `${model}/${tier}/${use}`);
  }
  for (const { rows } of table().sections) for (const { engine, awards } of rows) for (const c of COLUMNS) if (engine.stars[c.field] && c.award) assert.ok(!awards.some((a) => a.label === c.award), engine.id);
});

test("every caveat the old page showed beside a number is starred and explained", () => {
  for (const r of data.runs) {
    const { metrics: { quality, needles, fidelity, c4 } } = r, e = board.byId.get(r.id), said = details(board, e).cautions.join("\n");
    const caveats = { tasks: quality.has_footnote, lookups: needles?.total && needles.depths_run < needles.depths_total, nll: fidelity?.supported && fidelity.long_32k_status !== "verified" && e.nll !== null, four: c4?.all_complete === false };
    for (const [field, on] of Object.entries(caveats)) assert.equal(Boolean(e.stars[field]), Boolean(on), `${r.id} ${field}`);
    for (const star of Object.values(e.stars)) assert.ok(said.includes(star), r.id);
    if (quality.has_footnote) assert.ok(said.includes(r.quality_note), r.id);
  }
  for (const { rows } of table("?history=1").sections) for (const { engine, cells } of rows) COLUMNS.forEach((c, i) => assert.equal(cells[i].text.endsWith("*"), Boolean(engine.stars[c.field]), `${engine.id} ${c.key}`));
});

test("every row says how its GPU clock was set, when the run disclosed it", () => {
  for (const r of data.runs) assert.equal(board.byId.get(r.id).clock, r.gpu_clock_limit_mhz ? `${r.gpu_clock_limit_mhz.toLocaleString("en-US")} MHz cap` : r.gpu_clock_capped === false ? "uncapped GPU clock" : "", r.id);
  assert.match(readFileSync(new URL("./site/app.js", import.meta.url), "utf8"), /e\.clock/);
});

test("Enntity's own engines say so", () => {
  for (const r of data.runs) assert.equal(/Made by Enntity/.test(board.byId.get(r.id).setup), r.engine_vendor === "Enntity", r.id);
});

test("search needs every word and looks at engines, models, weights and setup", () => {
  const b = small(run("Quick Engine", { gpu_clock_limit_mhz: 2200 }), run("Slow Engine", { hardware_group: "1× HP ZGX Nano", ...exact }));
  const found = (q) => boardView(b, { ...all, q }).sections.flatMap((s) => s.rows.map((r) => r.engine.name));
  assert.deepEqual(found("quick"), ["Quick Engine"]);
  assert.deepEqual(found("ENGINE m-1").length, 2);
  assert.deepEqual(found("zgx official"), ["Slow Engine"]);
  assert.deepEqual(found("2200 mhz"), ["Quick Engine"]);
  assert.deepEqual(found("quick zgx"), []);
  const clocks = small(run("A", { gpu_clock_limit_mhz: 2200 }), run("B", { gpu_clock_capped: false }), run("C"));
  for (const [q, names] of [["capped", ["A"]], ["uncapped", ["B"]]]) assert.deepEqual(boardView(clocks, { ...all, q }).sections.flatMap((s) => s.rows.map((r) => r.engine.name)), names);
  assert.deepEqual(boardView(b, { ...all, official: true }).sections[0].rows.map((r) => r.engine.name), ["Slow Engine"]);
});

test("a search never changes an entry's place, and no category changes its score", () => {
  const rows = (q) => table(q).sections.flatMap((s) => s.rows), everyone = new Map(rows("").map((r) => [r.engine.id, r]));
  for (const r of rows("?view=leaderboard&q=2200")) assert.deepEqual([r.place, r.medal, r.awards], [everyone.get(r.engine.id).place, everyone.get(r.engine.id).medal, everyone.get(r.engine.id).awards]);
  for (const r of rows("?view=leaderboard&weights=official").filter((x) => everyone.has(x.engine.id))) assert.deepEqual([r.cells[0].text, r.overall], [everyone.get(r.engine.id).cells[0].text, everyone.get(r.engine.id).place === r.place ? "" : `#${everyone.get(r.engine.id).place} overall`]);
});

test("the Official weights category ranks only official weights, each table from first place", () => {
  const { sections, models, older } = table("?view=leaderboard&weights=official"), eligible = data.runs.filter((r) => r.badges.official);
  const packages = new Map();
  for (const r of eligible) {
    if (!r.is_latest_release) continue;
    const key = JSON.stringify([r.engine_family, r.ranking_mode, r.model_family, r.tp_tier]), old = packages.get(key);
    if (!old || r.composite.total_exact > old.composite.total_exact ||
      (r.composite.total_exact === old.composite.total_exact && r.date + r.id > old.date + old.id)) packages.set(key, r);
  }
  const entries = [...packages.values()];
  assert.deepEqual(sections.flatMap(ids).sort(), entries.map((r) => r.id).sort());
  for (const { rows } of sections) {
    assert.deepEqual(rows.map((r) => r.place), rows.map((r) => 1 + rows.filter((x) => x.engine.index > r.engine.index).length));
    assert.equal(rows[0].medal, rows.length > 1 ? "gold" : "");
    assert.ok(rows.every((r) => r.awards.every((a) => a.label !== "Best official")));
  }
  assert.equal(models.reduce((n, m) => n + m.count, 0), entries.length);
  assert.equal(older.count, eligible.length - entries.length);
});

test("older versions join unranked and name what replaced them", () => {
  const rows = table("?history=1").sections.flatMap((s) => s.rows);
  assert.equal(rows.length, data.runs.length);
  for (const { engine, place } of rows) assert.equal(place === "–", engine.archived);
  assert.equal(table().older.count, data.runs.length - current.length);
});

test("tabs count what they open, and only official weights can be missing", () => {
  for (const q of ["", "?tier=tp4-512gb", "?model=GLM-5.3-Flash", "?model=GLM-5.3-Flash&history=1", "?model=Ling-3.2-air&weights=official"]) {
    const { tiers, models } = table(q), chosen = readBoard(q, board).model;
    for (const tab of tiers) assert.equal(boardView(board, tab.state).sections[0]?.rows.length || 0, tab.count, tab.label);
    for (const tab of models) {
      const v = boardView(board, tab.state);
      assert.equal(v.sections.length, tab.state.official && !v.counts.official ? 0 : 1, tab.label);
    }
    for (const tabs of [tiers, models]) assert.equal(tabs.filter((t) => t.current).length, chosen ? 1 : 0);
  }
});

const feed = (q = "") => latest(board, unrestricted(q));

test("the feed lists every ranked engine once, newest first, with the place its leaderboard gives it", () => {
  const entries = feed(), dates = entries.map((e) => e.engine.date);
  assert.deepEqual(entries.map((e) => e.engine.id).sort(), current.map((r) => r.id).sort());
  assert.deepEqual(dates, [...dates].sort().reverse());
  for (const { engine, model, tier, place, of, medal, state } of entries) {
    const { rows } = boardView(board, state).sections[0], row = rows.find((r) => r.engine.id === engine.id);
    assert.deepEqual([model, tier, place, of, medal], [engine.model, engine.tier, row.place, rows.length, row.medal], engine.id);
    assert.equal(state.run, engine.id);
  }
});

test("the feed says whether an entry replaced an earlier version", () => {
  const b = small(run("Same", { package: "p", date: "2026-12-20" }), run("Older", { package: "p", date: "2026-12-10", is_current_best: false }), run("Alone", { package: "q", date: "2026-12-21" }));
  assert.deepEqual(latest(b, readBoard("?weights=all", b)).map((e) => [e.engine.name, e.update]), [["Alone", false], ["Same", true]]);
});

test("the feed narrows by search, Sparks and category, and ignores table order", () => {
  assert.ok(feed("?tier=tp4").length && feed("?tier=tp4").every((e) => e.tier === 4));
  assert.ok(feed("?weights=official").length && feed("?weights=official").every((e) => e.engine.weights.official));
  assert.ok(feed("?q=sparkseek").length && feed("?q=sparkseek").every((e) => e.engine.words.includes("sparkseek")));
  assert.deepEqual(feed("?sort=decode_code&history=1").map((e) => e.engine.id), feed().map((e) => e.engine.id));
});

test("every row and its details read cleanly", () => {
  for (const { rows } of table("?history=1").sections) for (const { engine, place, cells, note, awards, warnings, parts } of rows) {
    const d = details(board, engine);
    const text = JSON.stringify([place, cells.map((c) => c.text), note, awards, warnings, parts, d.points, d.setup, d.cautions, d.versions.map((v) => [v.date, v.name, v.score])]);
    assert.doesNotMatch(text, /undefined|NaN|null|\[object|[−+]0\.000/, engine.id);
    assert.ok(cells.every((c) => c.share === undefined || (c.share >= 0 && c.share <= 1)));
    assert.equal(d.points.reduce((n, p) => n + p.max, 0), 100);
    assert.ok(Math.abs(d.points.reduce((n, p) => n + Number(p.points), 0) - engine.index) < 0.4, engine.id);
    if (d.versions.length) assert.ok(d.versions.some((v) => v.id === engine.id));
  }
});


test("upstream attribution survives abbreviated names, search and unavailable downloads", () => {
  for (const [slug, label] of [["deepseek-v41-flash-1214-oceans14-tp4-p3", "Private build"],
    ["deepseek-v41-flash-1214-oceans14-tp4", "Private build"],
    ["deepseek-v41-flash-1214-beastllama-c66a-tp2", "Private build"],
    ["qwen4-35b-a3b-vade-v031-nvfp4-preview", "Unreleased build"]]) {
    const e = board.byId.get(slug);
    assert.equal(e.unavailable, label);
    assert.equal(e.source, null);
    assert.ok(e.receipts.endsWith(slug));
    if (slug.includes("oceans14")) {
      assert.equal(e.base, "christopherowen/spark-ds41f 1221");
      assert.match(e.words, /christopherowen/);
    }
  }
  assert.ok([...board.byId.values()].some((e) => e.base === "Enntity/atlas" && e.ours));
});

test("a supplied URL never overrides missing access or becomes a download for a reference", () => {
  for (const access of ["private", "unreleased", "unavailable", "reference", undefined]) {
    const e = small(run("X", { build_access: access })).byId.get("X");
    assert.equal(e.source, null);
    assert.equal(!!e.reference, access === "reference");
  }
  assert.equal(at(small(run("X", { base_engine: "Atlas" }))).top.source, "https://example.com/X");
});

test("Official weights is independent of feature support and keeps limitations visible", () => {
  const plain = run("Text only", { ...exact, capabilities: { status: "limited", features: { vision: "disabled" } } });
  const unknown = run("No evidence", { ...exact, capabilities: undefined });
  const b = small(plain, unknown);
  assert.equal(boardView(b, { ...all, official: true }).sections[0].rows.length, 2);
  assert.equal(at(b, { official: true }).emptyCategory, false);
  assert.equal(b.byId.get(plain.id).support.summary, "Vision disabled");
  assert.equal(b.byId.get(unknown.id).support.summary, "Features unverified");
  assert.match(b.byId.get(plain.id).weights.label, /Official/);
});

test("old full-feature links respect the new default", () => {
  assert.deepEqual(readBoard("?features=full", board), readBoard("", board));
  const link = "?model=DeepSeek-V4.1-Flash&tier=tp2";
  assert.deepEqual(readLink(link + "&features=full", board), readLink(link, board));
  assert.ok(current.some((r) => board.byId.get(r.id).support.summary === "Full features"));
});

test("a board without official weights offers other quants run as published, best first and without a new place", () => {
  const b = small(scored("Fast", 90, 100), scored("Mild", 70, 100, quant("nvidia/M-1-NVFP4")), scored("Best", 80, 100, quant("unsloth/M-1-GGUF (Q4)")));
  const v = boardView(b, { ...all, model: "M-1", tier: 1, official: true });
  assert.deepEqual([v.sections.length, v.counts], [0, { all: 3, official: 0, qualified: 0 }]);
  assert.deepEqual(v.closest.map((r) => [r.engine.name, r.place, r.of]), [["Best", 2, 3], ["Mild", 3, 3]]);
  assert.deepEqual([v.closest[0].state.official, v.closest[0].state.run], [false, "Best"]);
  assert.deepEqual(boardView(b, { ...all, model: "M-1", tier: 1 }).closest, []);
  const family = { engine_family: "same", package: "org/engine" }, beaten = small(scored("Turbo", 90, 1, family), scored("Plain", 60, 1, { ...quant("nvidia/M-1-NVFP4"), ...family, is_current_best: false }));
  assert.deepEqual(boardView(beaten, { ...all, model: "M-1", tier: 1, official: true }).closest.map((r) => [r.engine.name, r.place, r.medal, r.state.older]), [["Plain", "–", "", true]]);
  assert.deepEqual(boardView(small(scored("A", 90, 1, exact), scored("B", 80, 1, quant("x/M-1-Q4"))), { ...all, model: "M-1", tier: 1, official: true }).closest, []);
});

test("switching to Official weights keeps every model and hardware size in the menu", () => {
  for (const model of [null, "GLM-5.3-Flash", "DeepSeek-V4.1-Flash"]) {
    const [every, official] = [false, true].map((official) => boardView(board, { ...all, model, tier: model && 2, official }));
    assert.deepEqual(official.models.map((m) => m.label), every.models.map((m) => m.label));
    assert.deepEqual(official.tiers.map((t) => t.label), every.tiers.map((t) => t.label));
    for (const m of official.models) assert.ok(board.groups.some((g) => g.model === m.state.model && g.tier === m.state.tier), m.label);
  }
});

test("Official weights independently chooses one eligible run across packages in the same family", () => {
  const alt = { engine_family: "same", package: "org/engine", is_current_best: false };
  const b = small(scored("Stripped", 95, 120, { engine_family: "same", package: "org/engine@turbo" }),
    scored("Full", 91, 110, { ...alt, capabilities: { status: "complete" } }),
    scored("Stock", 84, 100, { ...alt, ...exact, capabilities: { status: "limited" } }),
    scored("Older", 70, 90, { ...alt, ...exact }));
  for (const [query, id] of [["&weights=all", "Stripped"], ["&weights=official", "Stock"]]) {
    const state = readBoard("?view=leaderboard" + query, b);
    const rows = boardView(b, state).sections[0].rows;
    assert.deepEqual(rows.map((r) => [r.engine.id, r.place]), [[id, 1]]);
    const pick = readLink("?model=M-1&tier=tp1" + query, b);
    assert.equal(view(b, pick).top.id, id);
    assert.deepEqual(readLink(writeLink(pick), b), pick);
    assert.deepEqual(readBoard(writeBoard(state), b), state);
  }
  assert.equal(details(b, b.byId.get("Stripped")).versions.length, 4);
  assert.equal(b.byId.get("Stock").archived, true);
  assert.equal(boardView(b, { ...all, official: true, older: true }).sections[0].rows[1].place, "–");
  // Superseded older official-weights releases cannot outrank a newer release of the same package.
  const newer = small(
    scored("OldHigh", 92, 100, { ...exact, engine_family: "same", package: "org/strict", date: "2026-12-24", is_current_best: false, is_latest_release: false }),
    scored("NewLow", 86, 100, { ...exact, engine_family: "same", package: "org/strict", date: "2026-12-30", is_current_best: true, is_latest_release: true }),
  );
  assert.deepEqual(boardView(newer, readBoard("?view=leaderboard&weights=official", newer)).sections[0].rows.map((r) => r.engine.id), ["NewLow"]);
});

test("a superseded release cannot return through a category or the picker", () => {
  const pkg = { engine_family: "same", package: "org/engine" };
  const previous = scored("Previous", 99, 110, { ...pkg, ...exact, is_current_best: false, is_latest_release: false });
  const current = scored("Current", 78, 90, { ...pkg, is_latest_release: true });
  const only = small(previous, current);
  assert.equal(at(only, { official: true }).emptyCategory, true);
  assert.equal(boardView(only, { ...all, official: true }).sections.length, 0);
  const other = scored("Other", 70, 60, { ...exact, engine_family: "same", package: "org/other", is_current_best: false, is_latest_release: true });
  const b = small(previous, current, other);
  assert.equal(at(b, { official: true }).top.id, "Other");
  const rows = boardView(b, { ...all, official: true, older: true }).sections[0].rows;
  assert.deepEqual(Object.fromEntries(rows.map((r) => [r.engine.id, r.place])), { Other: 1, Previous: "–" });
  assert.equal(rows.find((r) => r.engine.id === "Previous").medal, "");
});

import { panel } from "./site/preview.mjs";
test("Protocol 5 reports cannot change winners or inject server markup", () => {
  const reports = [{id: "example", build: "A < B", note: "<script>", measurements: [
    {name:"short", lane:"pacing", summary:{rate_rps:1.5, measured_requests:10, completed_requests:1, answer_requests:0, goodput_rate:0.1}},
    {name:"control", lane:"prefill_stall", summary:{decode_streams:4, control:true, probes_sent:3, probes_answered:0}},
    {name:"batch", lane:"determinism", error:"<iframe>"},
  ]}];
  const html = panel(reports);
  assert.match(html, /1\/10/);
  assert.match(html, /0\/10/);
  assert.match(html, /None/);
  assert.match(html, /&lt;iframe&gt;/);
  assert.doesNotMatch(html, /<script>|<iframe>/);
  assert.deepEqual(loadBoard({...data, previews:reports}), loadBoard({...data, previews:[]}));
});

test("SparkIndex preview links preserve both views, filters, history and selected runs", () => {
  for (const link of ["?view=leaderboard&tier=tp2&history=1&run=a&weights=official", "?model=M&tier=tp1&for=code"]) {
    const preview = scoreLink(link, true);
    assert.equal(new URLSearchParams(preview).get("score"), "2.4");
    assert.equal(scoreLink(preview, true), preview);
    assert.equal(scoreLink(preview, false), link);
    assert.equal(opensBoard(preview), opensBoard(link));
  }
});

test("SparkIndex 2.4 uses its own representatives in the board, feed and picks", () => {
  const runs = [run("a", { engine_family: "one" }), run("b", { engine_family: "one", is_current_best: false })];
  const pillars = { quality: 25, lookup: 10, prompt: 8, generation: 0, features: 15, speed: 22 };
  const fixture = { runs, sparkindex_24: {
    a: { pillars, total: 79.3, total_exact: 79.3333, deductions: { vision: 0.666667 }, is_current_best: false },
    b: { pillars, total: 80, total_exact: 80, deductions: {}, is_current_best: true },
  } };
  const stable = loadBoard(fixture), preview = loadBoard(fixture, true);
  const state = readBoard("?model=M-1&weights=all", preview);
  assert.equal(boardView(preview, state).sections[0].rows[0].engine.id, "b");
  assert.equal(latest(preview, state)[0].engine.id, "b");
  assert.equal(view(preview, readLink("?weights=all", preview)).top.id, "b");
  assert.equal(preview.byId.get("a").raw, 80);
  assert.equal(preview.byId.get("a").index, 79.3);
  assert.equal(stable.byId.get("a").index, 80);
  assert.equal(stable.groups[0].engines[0].id, "a");
  assert.equal(readBoard("?run=a", preview).older, true);
});

test("feature badges distinguish missing, limited, verified and unknown support independently of points", () => {
  const badges = (status, features, preview) => {
    const engine = small(run("a", { capabilities: { status, features } })).byId.get("a");
    engine.preview = preview;
    return badgeGroups({ engine, awards: [], warnings: [] });
  };
  assert.equal(badges("complete", { text: "verified" }).neutral[0].icon, "features-full");
  assert.equal(badges("unverified", { text: "verified", vision: "reported" }).neutral[0].icon, "features-unverified");
  assert.equal(badges("limited", { context: "limited" }).neutral[0].icon, "features-limited");
  for (const video of ["disabled", "unsupported"]) {
    const features = { context: "limited", video };
    const badge = badges("limited", features).neutral[0];
    assert.equal(badge.icon, "features-missing");
    assert.ok(badge.about.includes(`Video ${video}`));
    const preview = { protocol: 5, pillars: { generation: 0 }, deductions: { context: 3 } };
    const deduction = badges("limited", features, preview).negative[0];
    assert.equal(deduction.icon, badge.icon);
    assert.ok(deduction.about.includes(`Video · ${video}`));
  }
});

test("medals and disclosures are separate from actual points in the active score", () => {
  const support = (status, features) => small(run("a", { capabilities: { status, features } })).byId.get("a").support;
  const engine = { weights: { official: true }, support: support("limited", { context: "limited" }), taskPoints: 16, gatePoints: 5 };
  const row = { engine, warnings: [{ icon: "drift" }], awards: [{ icon: "code" }, { icon: "tasks" }] };
  const icons = (group) => badgeGroups(row)[group].map((b) => b.icon);
  assert.deepEqual(icons("medals"), ["code"]);
  assert.deepEqual(icons("positive"), ["tasks"]);
  assert.match(badgeGroups(row).positive[0].about, /\+16\.0/);
  assert.deepEqual(icons("negative"), []);
  assert.deepEqual(icons("shield"), ["shield"]);
  assert.deepEqual(icons("neutral"), ["features-limited", "drift"]);
  engine.preview = { protocol: 5, pillars: { quality: 25, generation: 0, features: 12 }, deductions: { context: 3 } };
  assert.match(badgeGroups(row).positive[0].about, /\+20\.0/);
  assert.deepEqual(icons("negative"), ["features-limited"]);
  assert.match(badgeGroups(row).negative[0].about, /−3\.00 Context · limited/);
  assert.match(badgeGroups(row).neutral.find((b) => b.icon === "decode").label, /No decode receipt/);
  Object.assign(engine.preview, { measured_decode: 1, deductions: {}, pillars: { quality: 25, features: 15, generation: 6 },
    generation: { status: "reviewed", readiness: { 4: { incomplete: ["ordered lookup (token limit)"] } } } });
  assert.deepEqual(icons("negative"), []);
  const gap = badgeGroups(row).positive.find((b) => b.icon === "decode");
  assert.match(gap.about, /\+6\.0\/12.*Four clients.*ordered lookup/);
  engine.support = support("complete", { context: "verified" });
  engine.preview.measured_decode = 2;
  engine.preview.generation.readiness = {};
  assert.deepEqual(icons("positive"), ["tasks", "features-full", "decode"]);
  engine.preview.pillars.generation = 0;
  assert.deepEqual(icons("neutral"), ["decode", "drift"]);
  assert.equal(badgeGroups(row).neutral[0].label, "Decode scored 2/2");
});

test("all feed badges have artwork and accessible copy in both scoring views", () => {
  const html = readFileSync(new URL("./site/index.html", import.meta.url), "utf8");
  for (const preview of [false, true]) {
    const b = loadBoard(data, preview);
    for (const row of latest(b, readBoard("?weights=all", b))) {
      const groups = badgeGroups(row);
      assert.deepEqual(groups.shield.map((b) => b.icon), row.engine.weights.official ? ["shield"] : []);
      assert.ok(!groups.neutral.some((b) => b.icon === "shield"));
      assert.equal(groups.negative.length, Number(Object.values(row.engine.preview?.deductions ?? {}).some((v) => v > 0)));
      assert.ok(groups.medals.every((a) => /^(Best|Fastest)/.test(a.label)));
      assert.ok(groups.positive.every((a) => /\+\d/.test(a.about)));
      const badges = Object.values(groups).flat();
      assert.equal(badges.filter((a) => a.icon === "decode").length, Number(!!row.engine.preview || row.engine.qualification.noReference));
      for (const { icon, label, about } of badges) {
        assert.ok(html.includes(`id="badge-${icon}"`), icon);
        assert.ok(label && about && !(label + about).includes("undefined"), row.engine.id);
      }
    }
  }
});

test("decode badges distinguish evidence gaps and a scored zero", () => {
  assert.equal(decodeBadge(undefined), null);
  assert.equal(decodeBadge({protocol: 5}).label, "P5 · No decode receipt");
  const label = (status) => decodeBadge({ generation: { status } }).label;
  assert.match(label("no usable load"), /Incomplete capture/);
  assert.match(label("awaiting reference"), /Needs reference/);
  assert.match(label("awaiting review"), /Pending review/);
  const reply = { paired: 8, expected: 8, overlap: true };
  const profile = { stable: 0, expected: 8, overlap: true, agreement: null };
  const generation = { status: "reviewed", readiness: { 1: reply, 4: reply },
    profiles: { 1: { ...profile }, 4: { ...profile } } };
  assert.match(decodeBadge({ generation }).label, /No stable reference/);
  generation.profiles[1].stable = 4;
  generation.profiles[4].stable = 1;
  assert.match(decodeBadge({ generation }).about, /Serial 4\/8, Four clients 1\/8/);
  generation.profiles[4] = { ...profile, stable: 8, overlap: false };
  assert.match(decodeBadge({ generation }).label, /Incomplete comparison/);
  for (const count of [1, 2]) {
    generation.profiles[count === 1 ? 1 : 4] = { ...profile, stable: 8, agreement: 0 };
    assert.equal(decodeBadge({ generation, measured_decode: count }).label, `Decode scored ${count}/2`);
  }
});

test("an older result links to the same release's separate capture without borrowing its evidence", () => {
  const release = { package: "org/engine", engine_display: "Engine 1.0" };
  const runs = [run("old", release), run("new", { ...release, date: "2026-01-03", is_current_best: false })];
  const pillars = { quality: 25, lookup: 10, prompt: 8, generation: 0, features: 15, speed: 22 };
  const score = { total: 80, total_exact: 80, pillars, measured_decode: 0 };
  const fixture = { runs, sparkindex_24: {
    old: { ...score, protocol: 2, is_current_best: true },
    new: { ...score, protocol: 6, is_current_best: false, generation: { status: "reviewed",
      readiness: { 1: { paired: 8, expected: 8, overlap: true } }, profiles: { 1: { stable: 4, expected: 8 } } } },
  } };
  const preview = loadBoard(fixture, true), stable = loadBoard(fixture);
  const older = preview.byId.get("old"), newer = preview.byId.get("new");
  assert.equal(decodeBadge(older.preview).label, "P2 · No decode receipt");
  assert.equal(details(preview, older).newerDecode.id, newer.id);
  assert.equal(details(preview, older).newerDecode.badge.label, "Decode · Unstable reference");
  assert.ok(!details(preview, newer).newerDecode);
  assert.ok(!details(stable, stable.byId.get("old")).newerDecode);
  assert.ok(!details(preview, { ...older, package: "different" }).newerDecode);
  assert.ok(!details(preview, { ...older, full: "different" }).newerDecode);
});

test("revised preview shows six independent components, reconciled for every row", () => {
  const preview = loadBoard(data, true);
  for (const e of preview.byId.values()) {
    const parts = details(preview, e).points;
    assert.deepEqual(parts.map((p) => p.max), [25, 10, 8, 12, 15, 30]);
    assert.ok(parts.every((p) => p.share >= 0 && p.share <= 1));
    assert.ok(Math.abs(parts.reduce((sum, p) => sum + p.share * p.max, 0) - e.exact) < 0.001);
    if (!e.preview.measured_decode) assert.equal(e.preview.pillars.generation, 0);
    assert.equal(e.raw, board.byId.get(e.id).index);
  }
});

test("Qualified gates are inclusive, evidence-based and independent of score", () => {
  const r = run("Eligible", { capabilities: { status: "complete" } });
  const passing = { passed: 9, total: 10 };
  const lane = { gate_passed: 9, gate_total: 10 };
  r.metrics = { quality: passing, needles: { ...passing, depths_run: 4, depths_total: 4 },
    decode: { code: lane, prose: lane, structured: lane },
    fidelity: { supported: true, long_32k_status: "verified", short_delta_nll: .015, long_32k_delta_nll: .015 } };
  const score = { measured_decode: 2, generation: { probe: "answers-v3", status: "reviewed", profiles: { 1: { agreement: .9 }, 4: { agreement: .9 } } } };
  const gaps = () => qualification(r, score, ["M-1"]).gaps;
  assert.deepEqual(gaps(), []);
  for (const [obj, key, fail] of [[r.capabilities, "status", "unverified"], [r.metrics.quality, "passed", 8],
    [r.metrics.needles, "passed", 8], [r.metrics.needles, "depths_run", 3], [lane, "gate_passed", 8],
    [r.metrics.fidelity, "short_delta_nll", null], [r.metrics.fidelity, "long_32k_delta_nll", .0151],
    [score.generation, "status", "pending"], [score, "measured_decode", 1],
    [score.generation.profiles[1], "agreement", .899], [score.generation.profiles[4], "agreement", null]]) {
    const saved = obj[key]; obj[key] = fail;
    assert.equal(gaps().length, 1, key);
    obj[key] = saved;
  }
  assert.deepEqual(qualification(r, null, []), { gaps: [], noReference: true });
  assert.deepEqual(qualification(r, null, ["M-1"]).gaps, ["reviewed decode fidelity"]);
});

test("the leaderboard and picker default to All engines and preserve explicit category links", () => {
  for (const preview of [false, true]) {
    const b = loadBoard(data, preview);
    for (const [read, write] of [[readBoard, writeBoard], [readLink, writeLink]]) {
      assert.deepEqual(read("", b), read("?weights=all", b));
      for (const category of ["all", "qualified", "official"]) {
        const state = read("?weights=" + category, b);
        const link = scoreLink(write(state), preview);
        assert.equal(new URLSearchParams(link).get("weights"), category);
        assert.deepEqual(read(link, b), state);
      }
    }
    assert.equal(latest(b, readBoard("", b)).length, b.groups.flatMap((g) => g.engines).length);
  }
});

test("Qualified feed, picker, category links and empty boards agree on both scores", () => {
  for (const preview of [false, true]) {
    const b = loadBoard(data, preview), state = readBoard("?weights=qualified", b), feed = latest(b, state);
    assert.ok(state.qualified && feed.length && feed.length < current.length);
    assert.equal(boardView(b, state).counts.qualified, feed.length);
    assert.ok(view(b, readLink("?weights=qualified", b)).top.qualification.gaps.length === 0);
    for (const { model, tier, qualified } of b.groups) {
      const route = readBoard("?view=leaderboard&weights=qualified&model=" + encodeURIComponent(model) + "&tier=tp" + tier, b);
      const table = boardView(b, route), choice = view(b, { ...route, use: "everything" });
      const ids = qualified.filter((e) => !e.archived).map((e) => e.id);
      assert.deepEqual(table.sections.flatMap((s) => s.rows.map((r) => r.engine.id)), ids);
      assert.deepEqual(choice.rows.map((r) => r.engine.id), ids);
      if (!ids.length) assert.ok(choice.emptyCategory && !choice.top);
    }
    for (const { engine: e, state: link } of feed) {
      assert.ok(e.isLatest && e.support.complete && !e.qualification.gaps.length);
      assert.equal(readBoard(writeBoard(link), b).qualified, true);
      assert.equal(e.exact, b.byId.get(e.id).exact);
    }
  }
});
