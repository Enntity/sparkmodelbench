// SPDX-License-Identifier: AGPL-3.0-only
import { USES, clock, loadBoard, menu, readLink, sparks, view, writeLink, written } from "./picks.mjs?v=14";
import { COLUMNS, COLUMN_GROUPS, boardView, details, opensBoard, readBoard, writeBoard } from "./board.mjs?v=13";
import { drawWall } from "./wall.mjs?v=7";

const ROW_LIMIT = 8, TABLE_LIMIT = 5, TICKS = 72;
const $ = (id) => document.getElementById(id);
const esc = (v) => String(v ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const still = matchMedia("(prefers-reduced-motion: reduce)");

let board, state, now;
let showAll = false, onBoard = false;
const expanded = new Set(); // tables showing every row
const last = { toBoard: "?", toPick: "?view=pick" }; // so switching views returns to where you were

/* The question */

// The three in the question, and the two engine names in the race.
const picks = () => [...document.querySelectorAll("[data-menu]")];
const opened = () => picks().find((p) => p.getAttribute("aria-expanded") === "true");

function openMenu(pick) {
  closeMenu();
  const options = menu(pick.dataset.menu, board, state), box = $("menu");
  box.innerHTML = options.map((o, i) => `<button type="button" data-option="${i}"${o.current ? ' aria-current="true"' : ""}>
    <span>${esc(o.label)}<small>${esc(o.note)}</small></span>${'<i class="unit"></i>'.repeat(o.units)}</button>`).join("");
  box.hidden = false;
  const under = pick.closest(".question, h3").getBoundingClientRect(), page = $("main").getBoundingClientRect();
  box.style.top = `${under.bottom - page.top}px`;
  box.style.left = `${Math.min(under.left - page.left, page.width - box.offsetWidth)}px`;
  box.onclick = (e) => {
    const chosen = e.target.closest("[data-option]");
    if (!chosen) return;
    closeMenu();
    showAll = false;
    go(writeLink(options[chosen.dataset.option].state));
    document.querySelector(`[data-menu="${pick.dataset.menu}"]`).focus({ preventScroll: true });
  };
  pick.setAttribute("aria-expanded", "true");
  box.querySelector("[aria-current]").focus();
}

function closeMenu() {
  $("menu").hidden = true;
  opened()?.setAttribute("aria-expanded", "false");
}

function menuKeys(e) {
  if ($("menu").hidden) return;
  if (e.key === "Escape") {
    const pick = opened();
    closeMenu();
    pick.focus();
  }
  const step = { ArrowDown: 1, ArrowUp: -1 }[e.key];
  if (!step) return;
  e.preventDefault();
  const options = [...$("menu").children];
  options[(options.indexOf(document.activeElement) + step + options.length) % options.length].focus();
}

/* The race */

const CODE = `import asyncio
import random
from dataclasses import dataclass, field


@dataclass
class Job:
    name: str
    attempts: int = 0
    errors: list[str] = field(default_factory=list)


class RetryQueue:
    """Run jobs with bounded retries and jittered backoff."""

    def __init__(self, workers=4, max_attempts=5, base_delay=0.2):
        self.queue = asyncio.Queue()
        self.workers = workers
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.done, self.failed = [], []

    async def submit(self, job):
        await self.queue.put(job)

    def delay_for(self, attempt):
        ceiling = self.base_delay * 2 ** attempt
        return random.uniform(0, ceiling)

    async def _worker(self, handler):
        while True:
            job = await self.queue.get()
            try:
                await handler(job)
                self.done.append(job)
            except Exception as error:
                job.attempts += 1
                job.errors.append(str(error))
                if job.attempts >= self.max_attempts:
                    self.failed.append(job)
                else:
                    await asyncio.sleep(self.delay_for(job.attempts))
                    await self.queue.put(job)
            finally:
                self.queue.task_done()

    async def run(self, handler):
        tasks = [
            asyncio.create_task(self._worker(handler))
            for _ in range(self.workers)
        ]
        await self.queue.join()
        for task in tasks:
            task.cancel()
        return self.done, self.failed


async def main():
    jobs = RetryQueue(workers=8)
    for name in ("index", "embed", "publish"):
        await jobs.submit(Job(name))
    done, failed = await jobs.run(lambda job: asyncio.sleep(0.1))
    print(f"{len(done)} done, {len(failed)} failed")
`;
// Roughly token-sized pieces, enough for the longest replay.
const PIECES = CODE.match(/\s*[A-Za-z0-9]{1,5}|\s*[^\sA-Za-z0-9]{1,2}|\s+/g);

const PAUSE = 1600; // between the first race and the second

let frame, next, raced, heat = 0, moment = 0, inView = false, start = null;

function buildLabel(e) {
  const base = e.base ? `<span class="engine-base">Base · ${esc(e.base)}</span>` : "";
  const availability = e.unavailable ? `<span class="build-status">${esc(e.unavailable)}</span>` : "";
  const style = e.support.limited ? "build-status" : "engine-base";
  return `<span class="build-label">${base}${availability}<span class="${style}">${esc(e.support.summary)}</span></span>`;
}

function drawLanes() {
  const alone = now.rival === null;
  const lane = (e, side) => `<article class="lane ${side}">
    <h3>${alone ? esc(e.name) : `<button type="button" class="pick" data-menu="${side === "left" ? "left" : "rival"}" aria-haspopup="true" aria-expanded="false" title="Race a different engine">${esc(e.name)}</button>`}${buildLabel(e)}</h3>
    <div class="timer"><b></b><span class="quiet"></span></div>
    <div class="screen" aria-hidden="true"><pre></pre></div>
    <nav aria-label="${esc(e.name)}">${e.source ? `<a href="${esc(e.source)}" target="_blank" rel="noopener">Get it</a>` : ""}<a href="${esc(e.receipts)}" target="_blank" rel="noopener">Receipts</a></nav>
  </article>`;
  $("lanes").innerHTML = lane(now.left, "left") + (alone ? "" : lane(now.rival, "right"));
}

function doing(race, run, stream, t) {
  if (t >= run.total || written(race, stream, t) === race.tokens) return "finished";
  if (t >= stream.first) return "writing";
  return t < stream.arrive || !race.prompt ? "waiting" : `reading ${race.prompt} prompt`;
}

function drawMoment(t) {
  moment = t;
  const race = now.races[heat];
  drawWall($("wall"), race, t);
  [...$("lanes").children].forEach((lane, i) => {
    const run = race.runs[i], [time, said, screen] = ["b", ".timer span", "pre"].map((q) => lane.querySelector(q));
    if (!run) { time.textContent = "–"; said.textContent = "no timings recorded"; screen.textContent = ""; return; }
    const at = Math.min(t, run.total), [stream] = run.streams;
    time.textContent = `${clock(at, run.total)} s`;
    if (run.streams.length === 1) {
      said.textContent = doing(race, run, stream, t);
      screen.textContent = PIECES.slice(0, written(race, stream, t)).join("");
    } else {
      const done = run.streams.filter((s) => written(race, s, t) === race.tokens).length;
      said.textContent = t >= run.total ? "all four finished" : `${done} of 4 finished`;
      screen.textContent = run.streams.map((s, n) => `${n + 1} ${String(written(race, s, t)).padStart(4)} tokens ${doing(race, run, s, t).split(" ")[0]}`).join("\n");
    }
  });
}

// Plays one race, then the other if asked. It waits until the wall is on screen, so nobody misses the start.
function play(which, both) {
  cancelAnimationFrame(frame);
  clearTimeout(next);
  heat = which;
  const race = now.races[heat], end = Math.max(0, ...race.runs.map((r) => r?.total || 0));
  $("raceTitle").textContent = race.title;
  $("raceNote").textContent = race.note;
  $("heats").innerHTML = now.races.map((r, i) => `<button type="button" data-heat="${i}" aria-pressed="${i === heat}">${esc(r.name)}</button>`).join("");
  start = null;
  if (still.matches || !end) return drawMoment(end);
  drawMoment(0);
  start = () => {
    start = null;
    const began = performance.now();
    const tick = () => {
      const t = ((performance.now() - began) / 1000) * race.speed;
      drawMoment(Math.min(t, end));
      if (t < end) frame = requestAnimationFrame(tick);
      else if (both && heat === 0) next = setTimeout(() => play(1), PAUSE);
    };
    tick();
  };
  if (inView) start();
}

// Leaving the race stops it. Coming back starts it again.
function stop() {
  cancelAnimationFrame(frame);
  clearTimeout(next);
  start = raced = null;
}

/* The leaderboard view */

const icon = (name) => `<svg aria-hidden="true"><use href="#${name}"/></svg>`;
const chip = (kind, picture, label, about = "", part = "") => `<b class="chip ${kind}" title="${esc(about)}"${part && ` style="--part: var(--${part})"`}>${icon(picture)}${esc(label)}</b>`;
const partsBar = (parts) => `<i class="parts" title="${parts.map((p) => `${p.label} ${p.points} of ${p.max}`).join("\n")}">${parts.map((p) => `<i style="width: ${p.share * p.max}%; --part: var(--${p.key})"></i>`).join("")}</i>`;

function drawTable({ model, tier, state: own, rows }, alone) {
  const key = `${model}/${tier}`, sort = COLUMNS.find((c) => c.key === state.sort) || COLUMNS[0];
  if (rows.findIndex((r) => r.engine.id === state.run) >= TABLE_LIMIT) expanded.add(key);
  const every = alone || expanded.has(key), id = esc(key);
  const isGroupStart = (i) => i > 0 && COLUMNS[i].group !== COLUMNS[i - 1].group;
  const groupRow = `<tr class="group-row"><th colspan="2" class="blank" aria-hidden="true"></th>${COLUMN_GROUPS.map((g) => {
    const span = COLUMNS.filter((c) => c.group === g.id).length;
    return span ? `<th scope="colgroup" colspan="${span}" class="group-head${g.label ? " group-start" : " blank"}" title="${esc(g.about)}">${esc(g.label)}</th>` : "";
  }).join("")}</tr>`;
  const head = (name, label, unit = "", about = "", part = "", cls = "") => {
    const on = state.sort === name, down = on && (COLUMNS.find((c) => c.key === name)?.lower || name === "engine") === state.reverse;
    return `<th scope="col"${cls ? ` class="${cls}"` : ""}${part && ` style="--part: var(--${part})"`}${on ? ` aria-sort="${down ? "descending" : "ascending"}"` : ""}><button type="button" title="${about}" data-key="${id} ${name}" data-go="${esc(writeBoard({ ...state, sort: name, reverse: on && !state.reverse }))}">${label}<small>${unit}</small></button></th>`;
  };
  const body = (every ? rows : rows.slice(0, TABLE_LIMIT)).map(({ engine: e, place, overall, medal, note, awards, warnings, parts, cells }) => {
    const open = e.id === state.run;
    return `<tr class="row ${medal}${open ? " opened" : ""}"><td class="place">${medal ? `<span class="medal" title="${medal[0].toUpperCase() + medal.slice(1)} medal">${icon("medal")}${place}</span>` : place}</td>
      <th scope="row"><button type="button" aria-expanded="${open}" data-key="${esc(e.id)}" data-go="${esc(writeBoard({ ...state, run: open ? null : e.id }))}"><strong>${esc(e.name).replaceAll("/", "/<wbr>")}</strong>${note && ` <small>${esc(note)}</small>`}${buildLabel(e)}
        <span class="chips">${e.ours ? '<b class="chip">Made by Enntity</b>' : ""}${awards.map((a) => chip(a.part ? "award" : "award pure", "star", a.label, a.about, a.part)).join("")}${e.weights.lossless ? chip("", "check", e.weights.label) : ""}<small>${esc([e.weights.lossless ? "" : e.weights.label, e.clock, overall].filter(Boolean).join(" · "))}</small>${warnings.map((w) => chip("warn", "alert", w)).join("")}</span></button></th>
      ${cells.map((c, i) => `<td class="${[c.best && "best", COLUMNS[i] === sort && "sorted", !i && "index", isGroupStart(i) && "group-start"].filter(Boolean).join(" ")}" data-unit="${COLUMNS[i].unit}"${c.star ? ` title="${esc(c.star)}"` : ""}${COLUMNS[i].part ? ` style="--part: var(--${COLUMNS[i].part})"` : ""}><b>${c.text}</b>${i ? "" : partsBar(parts)}${c.share === undefined ? "" : `<i class="meter" style="--share: ${c.share * 100}%"></i>`}</td>`).join("")}</tr>${open ? drawDetails(e, cells) : ""}`;
  }).join("");
  return `<section>
    <div class="list-head"><h2><a data-key="${id}" href="${esc(writeBoard(own))}">${esc(model)}</a></h2><span class="quiet">${'<i class="unit"></i>'.repeat(tier)} ${sparks(tier)}, ${state.quantized ? "quantized engines" : "lossless engines"}</span>
      <a href="${esc(writeLink({ model, tier, use: "everything", quantized: state.quantized, private: state.private }))}">Compare and race</a></div>
    <div class="board-wrap"><table class="board"><thead>${groupRow}<tr><th scope="col">Place</th>${head("engine", "Engine")}${COLUMNS.map((c, i) => head(c.key, c.label, c.unit, c.about, c.part, isGroupStart(i) ? "group-start" : "")).join("")}</tr></thead><tbody>${body}</tbody></table></div>
    ${alone || rows.length <= TABLE_LIMIT ? "" : `<button type="button" class="secondary" data-key="${id} more" data-more="${id}" aria-expanded="${every}">${every ? `Show ${TABLE_LIMIT}` : `Show all ${rows.length}`}</button>`}
    ${/\*<\/b>/.test(body) ? '<p class="quiet legend">* Open the engine for the footnote.</p>' : ""}
  </section>`;
}

function drawDetails(e, cells) {
  const d = details(board, e), out = (href, label) => (href ? `<a href="${esc(href)}" target="_blank" rel="noopener">${label}</a>` : "");
  return `<tr class="details"><td colspan="${COLUMNS.length + 2}"><div>
    <dl class="figures">${COLUMNS.map((c, i) => `<div><dt>${c.label} <small>${c.unit}</small></dt><dd${cells[i].best ? ' class="best"' : ""}>${cells[i].text}</dd></div>`).join("")}</dl>
    <dl class="points">${d.points.map((p) => `<div style="--share: ${p.share * 100}%; --part: var(--${p.key})"><dt>${p.label} <small>of ${p.max}</small></dt><dd>${p.points}</dd></div>`).join("")}</dl>
    <div>
      ${[...d.setup, e.weights.says].map((s) => `<p>${esc(s)}</p>`).join("")}
      ${d.extraFeatures.length ? `<h3>Extra features</h3><div class="extra-features">${d.extraFeatures.map((f) => (f.url ? `<a class="chip" href="${esc(f.url)}" target="_blank" rel="noopener"${f.note ? ` title="${esc(f.note)}"` : ""}>${esc(f.name)}</a>` : `<span class="chip"${f.note ? ` title="${esc(f.note)}"` : ""}>${esc(f.name)}</span>`)).join("")}</div>` : ""}
      <div class="cautions">${d.cautions.map((c) => `<p>${esc(c)}</p>`).join("")}</div>
      <nav class="actions" aria-label="${esc(e.name)}"><a href="${esc(writeLink({ model: e.model, tier: e.tier, use: "everything", quantized: !e.weights.lossless, private: e.private, run: e.id }))}">Race it</a>${out(e.source, "Get it")}${out(e.reference, "Run notes")}${out(e.receipts, "Receipts")}${out(e.card, "Scorecard")}</nav>
      <details><summary>Feature support</summary>
        ${e.support.details.map((line) => `<p>${esc(line)}</p>`).join("")}
        <p>Only features required by this model are listed. Unverified means we lack evidence.</p>
      </details>
      <details><summary>Notes from the run</summary>${d.notes.map((n) => `<p>${esc(n)}</p>`).join("")}</details>
      ${d.versions.length ? `<h3>Versions tested</h3><ul>${d.versions.map((v) => `<li>${v.id === e.id ? `<b>${esc(v.name)}</b>` : `<a href="${esc(writeBoard({ ...state, quantized: v.quantized, private: state.private || v.private, older: !v.current, run: v.id }))}">${esc(v.name)}</a>`} <span class="quiet">${v.score} on ${esc(v.date)}${v.current ? ", current" : ""}</span></li>`).join("")}</ul>` : ""}
    </div></div></td></tr>`;
}

function drawBoard() {
  const { tiers, models, older, privateBuilds, sections } = boardView(board, state);
  const tab = (t) => `<a data-key="${esc(t.label)}" href="${esc(writeBoard(t.state))}"${t.current ? ' aria-current="true"' : ""}>${esc(t.label)} <small>${t.count}</small></a>`;
  const toggle = (label, on, to, key = label) => `<button type="button" data-key="${key}" aria-pressed="${on}" data-go="${esc(writeBoard(to))}">${label}</button>`;
  const option = (label, to, current) => `<option value="${esc(writeBoard(to))}"${current ? " selected" : ""}>${esc(label)}</option>`;
  const n = sections.reduce((sum, s) => sum + s.rows.length, 0);
  const description = state.quantized
    ? "Quantized checkpoints, in-memory quantization, or compressed KV cache."
    : "Reference math, native weights as shipped, and full-precision KV.";
  $("found").textContent = `${n} ${n === 1 ? "engine" : "engines"} · ${description}`;
  const mode = (quantized) => ({ ...state, quantized, model: null, tier: null, run: null, older: false });
  $("category").innerHTML = toggle("Lossless", !state.quantized, mode(false))
    + toggle("Quantized", state.quantized, mode(true));
  if (document.activeElement !== $("search")) $("search").value = state.q;
  $("tiers").innerHTML = tiers.map(tab).join("");
  $("models").innerHTML = models.map(tab).join("");
  $("modelSelect").innerHTML = models.map((m) => option(`${m.label} (${m.count})`, m.state, m.current)).join("");
  $("sortSelect").innerHTML = COLUMNS.map((c) => option(c.label, { ...state, sort: c.key, reverse: false }, c.key === state.sort)).join("");
  const privLabel = privateBuilds.count ? `Private builds (${privateBuilds.count})` : "Private builds";
  $("toggles").innerHTML = toggle(privLabel, state.private, privateBuilds.state, "Private builds")
    + (older.count ? toggle(`Older versions (${older.count})`, state.older, older.state, "Older versions") : "");
  $("tables").innerHTML = sections.map((s) => drawTable(s, sections.length === 1)).join("")
    || `<section><p>${state.q ? "Nothing matches." : `No ${state.quantized ? "quantized" : "lossless"} builds for this filter yet.`} <a href="${esc(writeBoard({ ...state, q: "", model: null, tier: null, quantized: !state.q && !state.quantized, run: null }))}">${state.q ? "Clear search" : state.quantized ? "Show lossless" : "Switch to quantized"}</a></p></section>`;
  document.title = `${state.model || (state.quantized ? "Quantized Leaderboard" : "Lossless Leaderboard")} · SparkModelBench`;
}

// Redrawing replaces every control. This keeps the one just used focused, and in the same place on screen.
function hold(control, byKey, change) {
  const { key } = control.dataset, { top } = control.getBoundingClientRect();
  change();
  const same = key && document.querySelector(`[data-key="${CSS.escape(key)}"]`);
  if (!same) return;
  same.focus({ preventScroll: true, focusVisible: byKey });
  scrollBy({ top: same.getBoundingClientRect().top - top, behavior: "instant" });
}

/* The pick view */

function drawRanking() {
  const rows = showAll ? now.rows : now.rows.slice(0, ROW_LIMIT), solo = now.rows.length === 1;
  const button = ({ engine: e }, more = "") => {
    const label = e === now.left ? `${e.name}, in the race` : `Race ${e.name} against ${now.left.name}`;
    return `<button type="button" data-run="${esc(e.id)}" aria-label="${esc(label)}"><strong>${esc(e.name)}</strong>${buildLabel(e)}${more}</button>`;
  };
  const role = (e) => (e === now.top ? (solo ? "Only entry" : "Top pick") : e === now.left || e === now.rival ? "Racing" : "Race it");
  $("ranking").innerHTML = `<thead><tr>${["Place", "Engine", now.head].map((h) => `<th scope="col">${esc(h)}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => {
    const cell = `<td><div class="score"><b>${esc(r.value)}</b><span class="bar"><i style="width:${r.share * 100}%"></i></span><span class="quiet">${role(r.engine)}</span></div></td>`;
    const setup = `<small><b${r.engine.weights.lossless ? ' class="unchanged"' : ""}>${esc(r.engine.weights.label)}</b> ${esc([r.badges, r.engine.setup].filter(Boolean).join(". "))}</small>`;
    return `<tr${r.engine === now.top ? ' class="top"' : ""}><td class="place">${r.place}</td><th scope="row">${button(r, setup)}</th>${cell}</tr>`;
  }).join("")}</tbody>`;
  $("full").href = writeBoard({ ...state, sort: "composite", run: null });
  $("more").hidden = now.rows.length <= ROW_LIMIT;
  $("more").textContent = showAll ? `Show the top ${ROW_LIMIT}` : `Show all ${now.rows.length}`;
  $("listHint").hidden = solo;
}

function drawPick() {
  now = view(board, state);
  if (now.emptyCategory) {
    history.replaceState(null, "", writeBoard({ ...state, sort: "composite", run: null }));
    follow();
    return;
  }
  const { top, left, rival } = now;
  const labels = { sparks: sparks(state.tier), model: state.model, use: USES[state.use].label };
  for (const p of document.querySelectorAll(".question .pick")) p.textContent = labels[p.dataset.menu];
  $("answer").textContent = !top.source ? `Top result · ${top.name}` : `Run ${top.name}.`;
  $("build").innerHTML = buildLabel(top);
  $("reason").textContent = now.reason;
  $("weights").textContent = `${now.weights.says} ${now.weights.offer}`;
  $("swap").textContent = now.weights.action;
  $("swap").hidden = !now.weights.next;
  $("cautions").innerHTML = now.cautions.map((c) => `<p>${esc(c)}</p>`).join("");
  $("get").hidden = !top.source;
  if (top.source) $("get").href = top.source;
  else $("get").removeAttribute("href");
  $("receipts").href = top.receipts;
  $("setup").textContent = top.setup;
  $("dial").innerHTML = `${Array.from({ length: TICKS }, (_, i) => `<i style="rotate: ${(i * 360) / TICKS}deg"${i / TICKS < top.index / 100 ? ' class="on"' : ""}></i>`).join("")}<p><b>${top.index.toFixed(1)}</b>SparkIndex</p>`;
  $("facts").innerHTML = now.facts.map((f) => {
    const cell = (who) => `<td class="${f.words ? "words" : f.winner === who ? "won" : f.winner ? "lost" : ""}">${esc(f[who])}${f.shares ? `<i class="meter" style="width: ${f.shares[who] * 100}%"></i>` : ""}</td>`;
    return `<tr><th scope="row">${esc(f.label)}<small>${esc(f.hint)}</small></th>${cell("top")}${cell("rival")}</tr>`;
  }).join("");
  $("footnotes").innerHTML = now.footnotes.map((f) => `<p>${esc(f)}</p>`).join("");
  $("listTitle").textContent = now.title;
  drawRanking();
  document.title = `${top.name} for ${state.model} · SparkModelBench`;

  const key = [state.use, left.id, rival?.id].join();
  if (key === raced) return;
  raced = key;
  drawLanes();
  play(0, true);
}

// The address holds all the state, so every view can be shared and Back always works.
function go(link) {
  const was = onBoard;
  history.pushState(null, "", link);
  follow();
  if (onBoard !== was) scrollTo(0, 0);
}

function follow() {
  closeMenu();
  onBoard = opensBoard(location.search);
  state = (onBoard ? readBoard : readLink)(location.search, board);
  last[onBoard ? "toBoard" : "toPick"] = onBoard ? writeBoard(state) : writeLink(state);
  for (const id in last) {
    $(id).href = last[id];
    $(id).ariaCurrent = (id === "toBoard") === onBoard ? "page" : null;
  }
  $("board").hidden = !onBoard;
  $("pick").hidden = onBoard;
  if (onBoard) { stop(); drawBoard(); } else drawPick();
}

function listen() {
  document.addEventListener("click", (e) => {
    const pick = e.target.closest("[data-menu]");
    if (pick && pick !== opened()) openMenu(pick);
    else if (pick || !e.target.closest("#menu")) closeMenu();

    // Links and buttons that lead to another view of the page. Opening one in a new tab is left to the browser.
    const to = e.target.closest("a, button") || e.target.closest(".row")?.querySelector("button"), link = to?.dataset.go || to?.getAttribute("href");
    if (!link?.startsWith("?") || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    hold(to, !e.detail, () => go(link));
  });
  $("search").addEventListener("input", () => {
    history.replaceState(null, "", writeBoard({ ...state, q: $("search").value.trim(), run: null }));
    follow();
  });
  for (const id of ["modelSelect", "sortSelect"]) $(id).addEventListener("change", (e) => go(e.target.value));
  $("tables").addEventListener("click", (e) => {
    const more = e.target.closest("[data-more]"), key = more?.dataset.more;
    if (!key) return;
    if (!expanded.delete(key)) expanded.add(key);
    hold(more, !e.detail, drawBoard);
  });
  $("main").addEventListener("keydown", menuKeys);
  $("main").addEventListener("focusout", (e) => { if (e.relatedTarget && !e.relatedTarget.closest("[data-menu], #menu")) closeMenu(); });
  $("again").addEventListener("click", () => play(heat));
  $("heats").addEventListener("click", (e) => {
    const chosen = e.target.closest("[data-heat]")?.dataset.heat;
    if (!chosen) return;
    play(Number(chosen));
    $("heats").children[chosen].focus();
  });
  new IntersectionObserver(([e]) => { inView = e.isIntersecting; if (inView) start?.(); }, { threshold: 0.4 }).observe($("wall"));
  new ResizeObserver(() => { if (!onBoard) drawMoment(moment); }).observe($("wall"));
  $("swap").addEventListener("click", () => { showAll = false; go(writeLink(now.weights.next)); });
  $("more").addEventListener("click", () => { showAll = !showAll; drawRanking(); });
  $("ranking").addEventListener("click", (e) => {
    const id = e.target.closest("[data-run]")?.dataset.run;
    if (!id) return;
    if (id !== now.left.id) go(writeLink({ ...state, run: id }));
    $("compare").scrollIntoView({ behavior: still.matches ? "auto" : "smooth" });
  });
  $("copy").addEventListener("click", async () => {
    const url = new URL(writeLink(state), location.href).href;
    try {
      await navigator.clipboard.writeText(url);
      $("copy").textContent = "Copied";
      setTimeout(() => { $("copy").textContent = "Copy link"; }, 1600);
    } catch (_) {
      prompt("Copy this link:", url);
    }
  });
  addEventListener("popstate", follow);
}

$("theme").addEventListener("click", () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  if (now) drawMoment(moment);
  try { localStorage.setItem("smb-theme", next); } catch (_) {}
});

try {
  const response = await fetch("data/leaderboard.json?v=11", { cache: "no-cache" });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  board = loadBoard(await response.json());
  $("updated").textContent = `Results through ${new Date(board.updated).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" })}.`;
  listen();
  $("main").hidden = false;
  $("status").hidden = true;
  follow();
  document.querySelector(".opened")?.scrollIntoView({ block: "center" });
} catch (error) {
  $("status").textContent = `The results didn’t load (${error.message}). Reload the page to try again.`;
}
