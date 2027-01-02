// SPDX-License-Identifier: AGPL-3.0-only
import { USES, clock, loadBoard, menu, readLink, sparks, view, writeLink as pickLink, written } from "./picks.mjs?v=22";
import { COLUMNS, PREVIEW_PARTS, badgeGroups, boardView, decodeBadge, details, latest, opensBoard, readBoard, writeBoard as boardLink, scoreLink } from "./board.mjs?v=24";
import { panel, report } from "./preview.mjs?v=2";
import { drawWall } from "./wall.mjs?v=11";

const ROW_LIMIT = 8, FEED = 15, MODEL_TABS = 6, TICKS = 72;
const $ = (id) => document.getElementById(id);
const esc = (v) => String(v ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const still = matchMedia("(prefers-reduced-motion: reduce)");

let board, state, now, stableBoard, previewBoard;
const writeLink = (options) => scoreLink(pickLink(options), board === previewBoard);
const writeBoard = (options) => scoreLink(boardLink(options), board === previewBoard);
let reports = [];
let showAll = false, onBoard = false;
let shown = FEED; // entries in the feed
const last = { toBoard: "?", toPick: "?view=pick" }; // so switching views returns to where you were

/* The question */

// The four in the question, and the two engine names in the race.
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
const partsBar = (parts) => `<i class="parts" title="${parts.map((p) => `${p.label} ${p.points} of ${p.max}`).join("\n")}">${parts.map((p) => `<i style="width: ${p.share * p.max}%; --part: var(--${p.key})"></i>`).join("")}</i>`;

const medalOr = (medal, place) => (medal ? `<span class="medal" title="${medal[0].toUpperCase() + medal.slice(1)} medal">${icon("medal")}${place}</span>` : place);
function rowBadges(row) {
  const { shield, medals, positive, negative, neutral } = badgeGroups(row);
  const prize = (b) => `<svg aria-hidden="true" viewBox="0 0 22 27"><use href="#prize"/><use href="#badge-${b.icon}" x="4" y="4" width="14" height="14"/></svg>`;
  const group = (badges, kind, label) => badges.length ? `<span class="badges ${kind}" role="group" aria-label="${label}">
    ${badges.map((b) => `<button type="button" class="badge" data-icon="${b.icon}" aria-label="${esc(b.label)}" aria-description="${esc(b.about)}">${kind === "prizes" ? prize(b) : icon("badge-" + b.icon)}</button>`).join("")}</span>` : "";
  return {
    mark: group(shield, "weight-mark", "Weight provenance"),
    prizes: group(medals, "prizes", "Category awards"),
    chips: `<span class="chips">${group(positive, "positive", "Points earned")}${group(negative, "negative", "Points deducted")}${group(neutral, "neutral", "Run details and evidence")}</span>`,
  };
}

const engineName = (e) => `<strong${e.ours ? ' title="Made by Enntity"' : ""}>${esc(e.name).replaceAll("/", "/<wbr>")}</strong>`;

const units = (tier) => `<span class="units">${'<i class="unit"></i>'.repeat(tier)} ${sparks(tier)}</span>`;
const plural = (n, noun) => `${n} ${noun}${n === 1 ? "" : "s"}`;

function drawTable({ rows }) {
  const sort = COLUMNS.find((c) => c.key === state.sort) || COLUMNS[0];
  const head = (name, label, unit = "", about = "", part = "") => {
    const on = state.sort === name, down = on && (COLUMNS.find((c) => c.key === name)?.lower || name === "engine") === state.reverse;
    return `<th scope="col"${part && ` style="--part: var(--${part})"`}${on ? ` aria-sort="${down ? "descending" : "ascending"}"` : ""}><button type="button" title="${about}" data-key="sort ${name}" data-go="${esc(writeBoard({ ...state, sort: name, reverse: on && !state.reverse }))}">${label}<small>${unit}</small></button></th>`;
  };
  const body = rows.map((row) => {
    const { engine: e, place, overall, medal, note, parts, cells } = row, open = e.id === state.run;
    const { mark, prizes, chips } = rowBadges(row);
    const about = [note, e.alternatives && !e.archived ? plural(e.alternatives, "other run") : "", e.weights.official || e.weights.published ? "" : e.weights.label, e.clock, overall, e.base && `based on ${e.base}`].filter(Boolean).join(" · ");
    return `<tr class="row ${medal}${open ? " opened" : ""}"><td class="place">${medalOr(medal, place)}</td>
      <th scope="row"><span class="engine-title"><span class="engine-name">${mark}<button type="button" aria-expanded="${open}" data-key="${esc(e.id)}" data-go="${esc(writeBoard({ ...state, run: open ? null : e.id }))}">${engineName(e)}</button></span>${prizes}</span><small>${esc(about)}</small>${chips}</th>
      ${cells.map((c, i) => `<td class="${[c.best && "best", COLUMNS[i] === sort && "sorted", !i && "index"].filter(Boolean).join(" ")}" data-unit="${COLUMNS[i].unit}"${c.star ? ` title="${esc(c.star)}"` : ""}${COLUMNS[i].part ? ` style="--part: var(--${COLUMNS[i].part})"` : ""}><b>${c.text}</b>${i ? "" : partsBar(parts)}${c.share === undefined ? "" : `<i class="meter" style="--share: ${c.share * 100}%"></i>`}</td>`).join("")}</tr>${open ? drawDetails(e, cells) : ""}`;
  }).join("");
  return `<table class="board"><thead><tr><th scope="col">Place</th>${head("engine", "Engine")}${COLUMNS.map((c) => head(c.key, c.label, c.unit, c.about, c.part)).join("")}</tr></thead><tbody>${body}</tbody></table>
    ${/\*<\/b>/.test(body) ? '<p class="quiet legend">* Open the engine for the footnote.</p>' : ""}`;
}

const dayName = (date) => new Date(date).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });

function drawEntry(row, title) {
  const { mark, prizes, chips } = rowBadges(row);
  return `
    <li class="entry ${row.medal}"><span class="place">${medalOr(row.medal, row.place)}</span>
      <span class="engine-title"><span class="engine-name">${mark}<a class="entry-link" href="${esc(writeBoard(row.state))}">${engineName(row.engine)}</a></span>${prizes}</span>
      ${title}
      ${chips}
      <span class="index"><b>${COLUMNS[0].show(row.engine)}</b>${partsBar(row.parts)}</span></li>`;
}

function drawFeed(entries) {
  const some = entries.slice(0, shown), days = [...new Set(some.map((e) => e.engine.date))];
  return days.map((day) => `<h2>${dayName(day)}</h2><ul class="feed">${some.filter((e) => e.engine.date === day).map((row) => drawEntry(row,
    `<span class="where">${esc(row.model)}<small>${units(row.tier)} · ${row.of > 1 ? `#${row.place} of ${row.of}` : "only entry"} · ${row.update ? "updated" : "new"}</small></span>`)).join("")}</ul>`).join("")
    + (entries.length > shown ? '<button type="button" class="secondary" data-more>Show older results</button>' : "");
}

// Show the closest current quants when no current release qualifies for Official weights.
const drawClosest = (rows, tier) => `<p class="alert">${icon("alert")}No current release qualifies for Official weights on ${sparks(tier)}.</p>${rows.length ? `
    <h2>Closest: other quants, run as published</h2><ul class="feed">${rows.map((row) => drawEntry(row,
    `<span class="where"><small>${row.place === "–" ? "Another release represents this engine family" : `#${row.place} of ${row.of} among all engines`}</small></span>`)).join("")}</ul>` : ""}`;

function adjustment(e, newer) {
  const s = e.preview;
  if (!s) return "";
  const g = s.generation, t = s.telemetry;
  const lines = Object.entries(s.deductions).map(([feature, cost]) => {
    const reason = e.support.descriptions[feature];
    const label = feature === "context" ? `${e.context.toLocaleString("en-US")} tokens · ${reason}` : reason;
    return `<span>−${cost.toFixed(2)} ${esc(label)}</span>`;
  });
  const seconds = (values) => values.map((n) => n == null ? "–" : n.toFixed(2)).join(" / ");
  const pct = (n) => n == null ? "unavailable" : `${(100 * n).toFixed(1)}%`;
  const evidence = [
    `Prompt NLL measured · ${s.measured_prompt.join(" and ") || "neither test"}`,
    `Decode · ${g?.status || "no generation receipt"} · ${s.measured_decode}/2 loads scored`,
    ...Object.entries(g?.readiness || {}).map(([k, v]) =>
      `${k === "1" ? "Serial" : "Four clients"} · ${v.paired}/${v.expected} usable answer pairs${v.reasoning ? ` · ${v.reasoning} replies included reasoning` : ""}${v.overlap ? "" : " · missing overlap"}`),
    ...Object.entries(g?.readiness || {}).flatMap(([k, v]) =>
      (v.incomplete || []).map(issue => `${k === "1" ? "Serial" : "Four clients"} · Incomplete pair · ${issue}`)),
    g && `Generation probe · ${g.probe} · ${g.errors} request errors`,
    g?.pending_answers && "New shared answers awaiting review. Earlier evidence remains in effect.",
    g?.reference_file && "Three independent serial starts · Same verified answers for both candidate loads · Only final text scored",
    g?.reference && `Reference · ${g.reference}`,
    ...Object.entries(g?.profiles || {}).map(([k, v]) => g.reference_file
      ? `${k} at once · ${v.compared}/${v.expected} pairs${v.overlap ? "" : " · missing overlap"} · token and stop agreement ${pct(v.agreement)} · identical repeats ${pct(v.repeat)}`
      :
      `${k} at once · ${v.stable}/${v.expected} stable · ${v.compared} paired${v.overlap ? "" : " · missing overlap"} · prefix agreement ${pct(v.agreement)} · identical repeats ${pct(v.repeat)} · trace matches ordinary output ${pct(v.trace_parity)} · shared-token TV ${v.shared_tv ?? "–"} · ΔNLL ${v.delta_nll ?? "–"} (${v.paired_tokens} tokens)`),
    s.ttft.length ? `Median wait for first token by arrival (s) · ${seconds(s.ttft)}` : "Four-stream timing unavailable",
    `Four-stream points (out of 20 before scaling) · ${s.c4.wall.toFixed(2)} wall · ${s.c4.first.toFixed(2)} startup · ${s.c4.continuity.toFixed(2)} continuity · ${s.c4.completion.toFixed(2)} completion`,
    ...(s.timeline || []).map((r, i) => `Round ${i + 1} (s) · first event ${seconds(r.first)} · first visible ${seconds(r.visible)} · longest gaps ${seconds(r.gaps)}`),
    t && `Telemetry · ${t.scope} · ${t.count} local samples · ${t.devices.join(", ")} · peak SM MHz ${t.peak_mhz ?? "–"}`,
    ...Object.entries(g?.execution || {}).map(([k, v]) => `${k.replaceAll("_", " ")} · ${v}`),
  ];
  return `<p class="adjustment"><strong>2.3 ${e.raw.toFixed(1)} · 2.4 preview ${e.index.toFixed(1)}</strong>
    <br>Decode fidelity ${s.pillars.generation.toFixed(1)}/12 · ${s.measured_decode}/2 loads scored
    <br>${esc(decodeBadge(s).about)}
    ${newer ? `<br><a href="${esc(writeBoard({ ...state, older: true, q: "", run: newer.id }))}">View Protocol ${esc(newer.protocol)} run from ${esc(newer.date)}</a> · ${esc(newer.badge.label)}` : ""}
    ${lines.join("")}</p>
    <details class="evidence"><summary>Protocol ${esc(s.protocol)} · score evidence</summary>
    ${g?.reference_file ? `<p><a href="https://github.com/Enntity/sparkmodelbench/blob/main/leaderboard/references/${encodeURIComponent(g.reference_file)}" target="_blank" rel="noopener">Reference setup, answers and token traces</a> · SHA-256 ${esc(g.reference_sha256.slice(0, 12))}…<br>
      <a href="https://github.com/Enntity/sparkmodelbench/blob/main/leaderboard/runs/${encodeURIComponent(e.id)}/${encodeURIComponent(g.candidate_file)}" target="_blank" rel="noopener">Candidate replies and finish reasons</a></p>` : ""}
    ${evidence.filter(Boolean).map((line) => `<p>${esc(line)}</p>`).join("")}</details>`;
}

function drawDetails(e, cells) {
  const d = details(board, e), out = (href, label) => (href ? `<a href="${esc(href)}" target="_blank" rel="noopener">${label}</a>` : "");
  return `<tr class="details"><td colspan="${COLUMNS.length + 2}"><div>
    <dl class="figures">${COLUMNS.map((c, i) => `<div><dt>${c.label} <small>${c.unit}</small></dt><dd${cells[i].best ? ' class="best"' : ""}>${cells[i].text}</dd></div>`).join("")}</dl>
    <dl class="points">${d.points.map((p) => `<div style="--share: ${p.share * 100}%; --part: var(--${p.key})"><dt>${p.label} <small>of ${p.max}</small></dt><dd>${p.points}</dd></div>`).join("")}</dl>
    <div>
      ${adjustment(e, d.newerDecode)}
      ${[...d.setup, e.weights.says].map((s) => `<p>${esc(s)}</p>`).join("")}
      <div class="cautions">${d.cautions.map((c) => `<p>${esc(c)}</p>`).join("")}</div>
      ${e.qualification.gaps.length ? `<p class="quiet">Outside Qualified · Requires ${esc(e.qualification.gaps.join(", "))}</p>` : ""}
      <nav class="actions" aria-label="${esc(e.name)}"><a href="${esc(writeLink({ model: e.model, tier: e.tier, use: "everything", run: e.id }))}">Race it</a><button type="button" class="link" data-copy="${esc(writeBoard(state))}">Copy link</button>${out(e.source, "Get it")}${out(e.reference, "Run notes")}${out(e.receipts, "Receipts")}${out(e.card, "Scorecard")}</nav>
      ${reports.filter(r => r.run === e.id).map(report).join("")}
      <details><summary>Feature support · ${esc(e.support.summary)}</summary>
        ${e.support.details.map((line) => `<p>${esc(line)}</p>`).join("")}
        <p>Only features required by this model are listed. Unverified means we lack evidence.</p>
      </details>
      <details><summary>Notes from the run</summary>${d.notes.map((n) => `<p>${esc(n)}</p>`).join("")}</details>
      ${d.versions.length ? `<h3>Configurations and versions</h3><ul>${d.versions.map((v) => `<li>${v.id === e.id ? `<b>${esc(v.name)}</b>` : `<a href="${esc(writeBoard({ ...state, q: "", qualified: false, official: false, older: !v.current, run: v.id }))}">${esc(v.name)}</a>`} <span class="quiet">${v.score} on ${esc(v.date)}${v.current ? ", ranked overall" : ""}</span></li>`).join("")}</ul>` : ""}
    </div></div></td></tr>`;
}

function drawBoard() {
  hideBadge();
  const { tiers, models, older, counts, closest, sections: [section] } = boardView(board, state), { model, tier, official, q } = state;
  const tab = (t, count = "") => `<a data-key="${esc(t.label)}" href="${esc(writeBoard(t.state))}"${t.current ? ' aria-current="true"' : ""}>${esc(t.label)}${count}</a>`;
  const toggle = (label, count, on, to) => `<button type="button" data-key="${label}" aria-pressed="${on}" data-go="${esc(writeBoard(to))}">${label} <small>${count}</small></button>`;
  const option = (label, to, current) => `<option value="${esc(writeBoard(to))}"${current ? " selected" : ""}>${esc(label)}</option>`;
  const home = { label: "Latest", current: !model, state: { ...readBoard("", board), qualified: state.qualified, official } }, rest = models.slice(MODEL_TABS), other = rest.find((m) => m.current);
  $("models").innerHTML = [home, ...models.slice(0, MODEL_TABS)].map((t) => tab(t)).join("")
    + (rest.length ? `<details><summary${other ? ' aria-current="true"' : ""}>${esc(other?.label || "More")}</summary><div>${rest.map((t) => tab(t)).join("")}</div></details>` : "");
  $("modelSelect").innerHTML = [{ ...home, label: model ? "Latest results" : "Choose a model" }, ...models].map((m) => option(m.label, m.state, m.current)).join("");
  $("tiers").innerHTML = tiers.map((t) => tab(t, ` <small>${t.count}</small>`)).join("");
  const only = (key) => ({ ...state, qualified: key === "qualified", official: key === "official", run: null, older: false });
  $("category").innerHTML = toggle("Qualified", counts.qualified, !!state.qualified, only("qualified"))
    + toggle("All engines", counts.all, !official && !state.qualified, only("all"))
    + toggle("Official weights", counts.official, official, only("official"));
  $("criteria").hidden = !state.qualified;
  $("sortSelect").innerHTML = COLUMNS.map((c) => option(`Sort by ${c.label}`, { ...state, sort: c.key, reverse: false }, c.key === state.sort)).join("");
  for (const id of ["tiers", "race", "copyBoard", "sortSelect"]) $(id).hidden = !model;
  $("race").hidden = !section || !model;
  $("copyBoard").dataset.copy = writeBoard({ ...state, run: null });
  if (document.activeElement !== $("search")) $("search").value = q;

  const category = official ? "official weights" : "";
  const everything = `<a href="${esc(writeBoard({ ...only("all"), q: "" }))}">Show all engines</a>`;
  const nothing = `${counts?.official === 0 && official && !q ? drawClosest(closest, tier) : state.qualified && !q ? "<p>No current engine meets the feature and quality requirements here yet.</p>" : "<p>Nothing matches.</p>"}<p>${everything}</p>`;
  $("title").textContent = model || "Latest results";
  document.title = `${model || "Latest results"} · SparkModelBench`;
  if (model) {
    $("found").innerHTML = [units(tier), section && plural(section.rows.length, "engine")].filter(Boolean).join(" · ");
    $("race").href = writeLink({ model, tier, use: "everything", qualified: state.qualified, official });
    $("tables").innerHTML = (section ? drawTable(section) : nothing)
      + (older.count ? `<button type="button" class="secondary" data-key="older" data-go="${esc(writeBoard(older.state))}">${state.older ? "Hide" : "Show"} ${plural(older.count, "other run")}</button>` : "");
  } else {
    const entries = latest(board, state), narrowed = q || tier;
    $("found").innerHTML = [plural(entries.length, "engine"), narrowed ? tier && units(tier) : plural(new Set(entries.map((e) => e.model)).size, "model"), category, "newest test first"].filter(Boolean).join(" · ") + (narrowed ? ` <a href="${esc(writeBoard(home.state))}">Clear filters</a>` : "");
    $("tables").innerHTML = entries.length ? drawFeed(entries) : nothing;
  }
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
    const setup = `<small><b${r.engine.weights.official ? ' class="official"' : ""}>${esc(r.engine.weights.label)}</b> ${esc([r.badges, r.engine.setup].filter(Boolean).join(". "))}</small>`;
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
  const labels = { sparks: sparks(state.tier), model: state.model, weights: state.qualified ? "qualified engines" : state.official ? "official weights" : "all engines", use: USES[state.use].label };
  for (const p of document.querySelectorAll(".question .pick")) p.textContent = labels[p.dataset.menu];
  $("answer").textContent = !top.source ? `Top result · ${top.name}` : `Run ${top.name}.`;
  $("build").innerHTML = buildLabel(top);
  $("reason").textContent = now.reason;
  $("weights").textContent = `${now.weights.says} ${now.weights.offer}`;
  $("swap").textContent = now.weights.action;
  $("swap").hidden = !now.weights.next;
  $("cautions").innerHTML = adjustment(top) + now.cautions.map((c) => `<p>${esc(c)}</p>`).join("");
  $("get").hidden = !top.source;
  if (top.source) $("get").href = top.source;
  else $("get").removeAttribute("href");
  $("receipts").href = top.receipts;
  $("copy").dataset.copy = writeLink(state);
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
  const page = () => [onBoard, state.model, state.tier].join(), was = page();
  history.pushState(null, "", link);
  follow();
  if (page() !== was) showOpened() || scrollTo(0, 0);
}

function showOpened() {
  const row = document.querySelector("#board:not([hidden]) .opened");
  row?.scrollIntoView({ block: "center" });
  return Boolean(row);
}

function follow() {
  hideBadge();
  closeMenu();
  const preview = Boolean(previewBoard) && new URLSearchParams(location.search).get("score") === "2.4";
  board = preview ? previewBoard : stableBoard;
  $("scoreNote").hidden = !preview;
  $("previewParts").hidden = !preview;
  $("stableParts").hidden = preview;
  for (const id of ["stableScore", "previewScore"]) {
    const next = id === "previewScore";
    $(id).href = scoreLink(location.search, next);
    $(id).ariaCurrent = next === preview ? "page" : null;
  }
  onBoard = opensBoard(location.search);
  state = (onBoard ? readBoard : readLink)(location.search, board);
  last[onBoard ? "toBoard" : "toPick"] = onBoard ? writeBoard(state) : writeLink(state);
  for (const id in last) {
    $(id).href = scoreLink(last[id], preview);
    $(id).ariaCurrent = (id === "toBoard") === onBoard ? "page" : null;
  }
  $("board").hidden = !onBoard;
  $("pick").hidden = onBoard;
  if (onBoard) { stop(); drawBoard(); } else drawPick();
}

// Share one viewport-level tooltip across the table, feed and alternative builds.
let activeBadge;
function hideBadge() {
  $("badgeTip").hidden = true;
  activeBadge = null;
}

function showBadge(button) {
  const tip = $("badgeTip"), rect = button.getBoundingClientRect();
  activeBadge = button;
  tip.querySelector("strong").textContent = button.getAttribute("aria-label");
  tip.querySelector("span").textContent = button.getAttribute("aria-description");
  tip.hidden = false;
  const left = rect.left + (rect.width - tip.offsetWidth) / 2;
  tip.style.left = Math.max(8, Math.min(left, document.documentElement.clientWidth - tip.offsetWidth - 8)) + "px";
  tip.style.top = (rect.bottom + tip.offsetHeight + 14 <= innerHeight ? rect.bottom + 6 : rect.top - tip.offsetHeight - 6) + "px";
}

function listen() {
  const tables = $("tables");
  tables.addEventListener("pointerover", (e) => {
    const badge = e.target.closest(".badge");
    if (badge && e.pointerType === "mouse") showBadge(badge);
  });
  tables.addEventListener("pointerout", (e) => {
    if (e.pointerType === "mouse" && e.target.closest(".badge") === activeBadge) hideBadge();
  });
  tables.addEventListener("focusin", (e) => {
    if (e.target.matches(".badge:focus-visible")) showBadge(e.target);
  });
  tables.addEventListener("focusout", (e) => { if (e.target === activeBadge) hideBadge(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") hideBadge(); });
  addEventListener("scroll", hideBadge, { passive: true });
  addEventListener("resize", hideBadge);
  document.addEventListener("click", (e) => {
    const badge = e.target.closest(".badge");
    if (badge) {
      if (activeBadge === badge && e.pointerType === "touch") hideBadge();
      else showBadge(badge);
      return;
    }
    hideBadge();
    const pick = e.target.closest("[data-menu]");
    if (pick && pick !== opened()) openMenu(pick);
    else if (pick || !e.target.closest("#menu")) closeMenu();
    if (!e.target.closest("#models details")) document.querySelector("#models details")?.removeAttribute("open");

    // Links and buttons that lead to another view of the page. Opening one in a new tab is left to the browser.
    const to = e.target.closest("a, button") || e.target.closest(".row")?.querySelector("[data-go]"), link = to?.dataset.go || to?.getAttribute("href");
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
    if (!e.target.closest("[data-more]")) return;
    const next = document.querySelectorAll(".entry-link").length;
    shown += 2 * FEED;
    drawBoard();
    document.querySelectorAll(".entry-link")[next].focus({ preventScroll: true, focusVisible: !e.detail });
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
  document.addEventListener("click", async (e) => {
    const button = e.target.closest("[data-copy]");
    if (!button) return;
    const url = new URL(button.dataset.copy, location.href).href;
    try {
      await navigator.clipboard.writeText(url);
      button.textContent = "Copied";
      setTimeout(() => { button.textContent = "Copy link"; }, 1600);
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
  const response = await fetch("data/leaderboard.json?v=14", { cache: "no-cache" });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const data = await response.json();
  stableBoard = loadBoard(data);
  if (data.sparkindex_24 && data.sparkindex_24[data.runs[0]?.id]?.pillars) {
    $("previewParts").innerHTML = PREVIEW_PARTS.map(([key, label, max]) =>
      `<div style="--share:${max * 100 / 30}%; --part:var(--${key})"><dt>${label}</dt><dd>${max}</dd></div>`).join("");
    previewBoard = loadBoard(data, true);
    $("scoreVersion").hidden = false;
  }
  reports = data.previews || [];
  if (reports.length) {
    $("preview").innerHTML = panel(reports);
    $("preview").hidden = false;
    $("preview").open = location.hash === "#preview";
  }
  $("updated").textContent = `Results through ${new Date(stableBoard.updated).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" })}.`;
  listen();
  $("main").hidden = false;
  $("status").hidden = true;
  follow();
  showOpened();
} catch (error) {
  $("status").textContent = `The results didn’t load (${error.message}). Reload the page to try again.`;
}
