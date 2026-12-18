// SPDX-License-Identifier: AGPL-3.0-only
(() => {
  const PILLARS = [
    { key: "quality", label: "Quality & Gates", short: "Qual", max: 25, color: "#34d399" },
    { key: "fidelity", label: "Recall & NLL", short: "NLL", max: 20, color: "#2dd4bf" },
    { key: "c4", label: "Staggered C4", short: "C4", max: 20, color: "#00e5ff" },
    { key: "prefill", label: "Prefill & Replay", short: "Prefill", max: 15, color: "#a78bfa" },
    { key: "decode", label: "Decode", short: "Decode", max: 12, color: "#ff9f1c" },
    { key: "concurrency", label: "Concurrency", short: "Conc", max: 8, color: "#f472b6" },
  ];

  function formatTemperature(run) {
    const t = run.fixed_temperature;
    return Number.isInteger(t) ? t.toFixed(1) : String(t);
  }

  const badgeHelp = {
    sampling: ["Fixed temperature override", "The benchmark requested temperature 0. The server used a fixed sampling temperature instead. This can affect answers and generation speed. The run uses the same scoring rules as other entries.", "appliance"],
    native: ["Native", "This engine serves the provider’s version of the model at its supplied precision, with full or exactly preserved working memory (KV). The provider may already have compressed it. Green describes how the engine runs it. It makes no claim about answer quality."],
    lossy: ["Lossy", "The model found a fixed sample of text harder to predict than the historical reference. The label measures that difference. It cannot tell us whether the model file or the engine caused it, or how good a particular answer will be."],
    incomplete: ["Incomplete", "We could not verify every prompt prediction or reading-speed test. This label describes missing evidence. The other measured results still count."],
  };

  function badgeLabel(run) {
    const labels = [];
    if (run.fixed_temperature != null) labels.push("Temp " + formatTemperature(run));
    if (run.badges.native) labels.push("Native");
    if (run.badges.lossy) labels.push("Lossy (" + run.badges.lossy + ")");
    if (run.badges.incomplete) labels.push("Incomplete");
    return labels.join(" · ");
  }

  const ROW_LIMIT = 5;
  const compactScreen = window.matchMedia("(max-width: 760px)");
  const naturalOrder = new Intl.Collator("en", { numeric: true, sensitivity: "base" });

  const BASE_TITLE = "SparkModelBench · Enntity Labs Inference Leaderboard";
  const MEDALS = { 1: "Gold", 2: "Silver", 3: "Bronze" };
  const VALID_FIDELITIES = new Set(["all", "native", "lossy", "yellow", "red", "incomplete", "target", "kv", "unknown", "fixed-temp", "no-temp-override"]);
  const VALID_CHART_MODES = new Set(["composite", "decode", "prefill", "concurrency", "c4"]);
  const SORT_LABELS = {
    composite: "SparkIndex", engine: "Engine", quality: "Quality", needles: "Needles",
    fidelity_nll: "Prompt NLL", c4_wall: "Staggered C4", decode_code: "Code",
    decode_prose: "Prose", decode_structured: "Structured", prefill_32k: "Prefill 32K",
    replay_32k: "Replay 32K", c8_agg: "C8 aggregate",
  };
  const LOWER_IS_BETTER_SORTS = new Set(["replay_32k", "c4_wall", "engine", "fidelity_nll"]);

  const state = {
    data: null,
    standings: new Map(),
    tier: "all",
    model: "all",
    fidelity: "all",
    hardware: "all",
    search: "",
    sortKey: "composite",
    sortDir: "desc",
    showHistory: false,
    activeRunId: null,
    expandedSections: new Set(),
    openCharts: new Set(),
    chartModeByModel: new Map(),
    colorMap: new Map(),
  };

  function normSlug(str) {
    return String(str ?? "")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "");
  }

  function chartKey(tierId, modelFamily) {
    return `${tierId}::${modelFamily}`;
  }

  function groupRuns(runs) {
    const groups = new Map();
    for (const run of runs) {
      const key = chartKey(run.tp_tier, run.model_family);
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(run);
    }
    return groups;
  }

  // Rank current packages once, before any search, filter or display sort.
  function sparkIndexStandings(runs) {
    const groups = groupRuns(runs.filter(r => r.is_current_best !== false));
    const standings = new Map();
    for (const group of groups.values()) {
      group.sort((a, b) => b.composite.total - a.composite.total);
      let rank;
      group.forEach((run, i) => {
        // Equal published scores share a place, e.g. 1, 2, 2, 4.
        if (!i || run.composite.total !== group[i - 1].composite.total) rank = i + 1;
        standings.set(run.id, { rank, count: group.length });
      });
    }
    return standings;
  }

  function tiersForModel(modelFamily) {
    if (!state.data) return [];
    const ids = new Set();
    for (const r of state.data.runs) {
      if (r.model_family === modelFamily) ids.add(r.tp_tier);
    }
    return state.data.tiers.map((t) => t.id).filter((id) => ids.has(id));
  }

  function openChartsForModel(modelFamily, mode) {
    const tiers = state.tier !== "all" ? [state.tier] : tiersForModel(modelFamily);
    for (const tid of tiers) {
      const ck = chartKey(tid, modelFamily);
      state.openCharts.add(ck);
      if (mode) state.chartModeByModel.set(ck, mode);
    }
  }

  function resolveTier(raw) {
    if (!raw || !state.data) return "all";
    const s = normSlug(raw);
    if (!s || s === "all") return "all";
    for (const t of state.data.tiers) {
      if (t.id.toLowerCase() === raw.trim().toLowerCase() || normSlug(t.id) === s) return t.id;
    }
    const matches = state.data.tiers.filter(
      (t) => normSlug(t.id).includes(s) || normSlug(t.label).includes(s)
    );
    return matches.length === 1 ? matches[0].id : "all";
  }

  function resolveModelQuery(raw) {
    if (!raw || !state.data) return { model: "all", search: "" };
    const trimmed = raw.trim();
    const low = trimmed.toLowerCase();
    const slug = normSlug(trimmed);
    if (!slug || low === "all") return { model: "all", search: "" };

    const families = state.data.model_families || [];
    // 1. Exact or punctuation-insensitive match on model_family (e.g. Qwen3.8-27B / qwen38-27b)
    const exactFam = families.find((f) => f.toLowerCase() === low || normSlug(f) === slug);
    if (exactFam) return { model: exactFam, search: "" };

    // 2. Unique prefix match on model_family (e.g. ling -> Ling-3.2-air, not Inkling-2-Mini)
    const prefFams = families.filter((f) => f.toLowerCase().startsWith(low) || normSlug(f).startsWith(slug));
    if (prefFams.length === 1) return { model: prefFams[0], search: "" };

    // 3. Unique substring match on model_family (e.g. 27b, flash-next)
    const subFams = families.filter((f) => f.toLowerCase().includes(low) || normSlug(f).includes(slug));
    if (subFams.length === 1) return { model: subFams[0], search: "" };

    // 3. Exact or unique match on model_display (e.g. LingSante-3.2-air / lingsante)
    const displays = [...new Set(state.data.runs.map((r) => r.model_display))];
    const exactDisp = displays.find((d) => d.toLowerCase() === low || normSlug(d) === slug);
    const subDisps = exactDisp
      ? [exactDisp]
      : displays.filter((d) => d.toLowerCase().includes(low) || normSlug(d).includes(slug));
    if (subDisps.length === 1) {
      const sample = state.data.runs.find((r) => r.model_display === subDisps[0]);
      if (sample) {
        return {
          model: sample.model_family,
          search: sample.model_display !== sample.model_family ? sample.model_display : "",
        };
      }
    }

    // 4. Multi-family prefix/substring (e.g. ?model=qwen -> shows all Qwen models via search)
    if (subFams.length > 1) return { model: "all", search: trimmed };

    return { model: "all", search: trimmed };
  }

  function buildShareUrl(overrides = {}) {
    const tier = overrides.tier !== undefined ? overrides.tier : state.tier;
    const model = overrides.model !== undefined ? overrides.model : state.model;
    const fidelity = overrides.fidelity !== undefined ? overrides.fidelity : state.fidelity;
    const search = overrides.search !== undefined ? overrides.search : state.search;
    const sortKey = overrides.sortKey !== undefined ? overrides.sortKey : state.sortKey;
    const sortDir = overrides.sortDir !== undefined ? overrides.sortDir : state.sortDir;
    const showHistory = overrides.showHistory !== undefined ? overrides.showHistory : state.showHistory;
    const runId = overrides.runId !== undefined ? overrides.runId : state.activeRunId;
    const chartMode =
      overrides.chart !== undefined
        ? overrides.chart
        : model !== "all"
          ? (() => {
              const tids = tier && tier !== "all" ? [tier] : tiersForModel(model);
              const openKey = tids.map((tid) => chartKey(tid, model)).find((k) => state.openCharts.has(k));
              return openKey ? state.chartModeByModel.get(openKey) || "composite" : "0";
            })()
          : null;

    const params = new URLSearchParams();
    if (tier && tier !== "all") params.set("tier", tier);
    if (model && model !== "all") params.set("model", model);
    if (state.hardware !== "all") params.set("hardware", state.hardware);
    if (fidelity && fidelity !== "all") params.set("precision", fidelity);
    if (search && search.trim()) params.set("q", search.trim());
    if (sortKey && sortKey !== "composite") {
      params.set("sort", sortKey);
      const defaultDir = LOWER_IS_BETTER_SORTS.has(sortKey) ? "asc" : "desc";
      if (sortDir && sortDir !== defaultDir) params.set("dir", sortDir);
    } else if (sortDir === "asc") {
      params.set("sort", "composite");
      params.set("dir", "asc");
    }
    if (showHistory) params.set("history", "1");
    if (model !== "all") {
      for (const tid of tier === "all" ? tiersForModel(model) : [tier]) {
        if (state.expandedSections.has(chartKey(tid, model))) params.append("expanded", tid);
      }
    }
    if (chartMode && (chartMode !== "composite" || compactScreen.matches)) {
      params.set("chart", chartMode);
    }
    if (runId) params.set("run", runId);

    const qs = params.toString();
    const base = `${window.location.origin}${window.location.pathname}`;
    return qs ? `${base}?${qs}` : base;
  }

  function updateDocumentTitle() {
    if (state.activeRunId && state.data) {
      const r = state.data.runs.find((x) => x.id === state.activeRunId);
      if (r) {
        document.title = `${r.engine_display} · ${r.model_display} · SparkModelBench`;
        return;
      }
    }
    if (state.model !== "all") {
      document.title = `${state.model} · SparkModelBench`;
      return;
    }
    if (state.search.trim()) {
      document.title = `${state.search.trim()} · SparkModelBench`;
      return;
    }
    if (state.tier !== "all" && state.data) {
      const t = state.data.tiers.find((x) => x.id === state.tier);
      if (t) {
        document.title = `${t.label} · SparkModelBench`;
        return;
      }
    }
    document.title = BASE_TITLE;
  }

  function syncUrl(push = false) {
    updateDocumentTitle();
    try {
      const nextUrl = buildShareUrl();
      if (nextUrl === window.location.href) return;
      if (push) window.history.pushState(null, "", nextUrl);
      else window.history.replaceState(null, "", nextUrl);
    } catch (_) {
      // Ignore history restrictions on file:// origins
    }
  }

  function applyUrlParams() {
    const params = new URLSearchParams(window.location.search);
    state.tier = resolveTier(params.get("tier"));
    const hardware = params.get("hardware");
    state.hardware = hardwareOptions().includes(hardware) ? hardware : "all";
    state.model = "all";
    state.search = "";
    state.fidelity = "all";
    state.sortKey = "composite";
    state.sortDir = "desc";
    state.showHistory = false;
    state.activeRunId = null;
    state.openCharts.clear();
    state.chartModeByModel.clear();

    const rawModel = params.get("model") || params.get("family");
    if (rawModel) {
      const resolved = resolveModelQuery(rawModel);
      state.model = resolved.model;
      if (resolved.search) state.search = resolved.search;
    }

    const rawQuery = params.get("q") ?? params.get("search");
    if (rawQuery !== null && rawQuery.trim()) {
      state.search = rawQuery.trim();
    }

    const rawFid = (params.get("precision") || params.get("fidelity") || "").trim().toLowerCase();
    if (rawFid === "lossless") state.fidelity = "native";
    if (VALID_FIDELITIES.has(rawFid)) {
      state.fidelity = rawFid;
    }

    const rawHist = (params.get("history") || "").trim().toLowerCase();
    state.showHistory = rawHist === "1" || rawHist === "true" || rawHist === "all";

    const rawSort = (params.get("sort") || "").trim().toLowerCase();
    if (Object.hasOwn(SORT_LABELS, rawSort)) {
      state.sortKey = rawSort;
      state.sortDir = LOWER_IS_BETTER_SORTS.has(rawSort) ? "asc" : "desc";
    }
    const rawDir = (params.get("dir") || "").trim().toLowerCase();
    if (rawDir === "asc" || rawDir === "desc") {
      state.sortDir = rawDir;
    }

    // If a specific run is requested, ensure it isn't hidden by mismatched tier/model
    const rawRun = (params.get("run") || "").trim();
    const matchedRun = rawRun
      ? state.data.runs.find((r) => r.id.toLowerCase() === rawRun.toLowerCase())
      : null;
    if (matchedRun) {
      state.activeRunId = matchedRun.id;
      if (!rawModel) state.model = matchedRun.model_family;
      if (matchedRun.is_current_best === false) state.showHistory = true;
    }

    // Reconcile tier vs model so a direct ?model= link never lands on an empty screen
    if (state.model !== "all" && state.tier !== "all") {
      const hasInTier = state.data.runs.some(
        (r) => r.model_family === state.model && r.tp_tier === state.tier
      );
      if (!hasInTier) state.tier = "all";
    }

    // Chart visibility & mode from ?chart=
    const rawChart = (params.get("chart") ?? params.get("charts") ?? "").trim().toLowerCase();
    const chartDisabled = rawChart === "0" || rawChart === "false" || rawChart === "off" || rawChart === "none";
    if (state.model !== "all") {
      for (const tid of params.getAll("expanded")) {
        state.expandedSections.add(chartKey(tid, state.model));
      }
      if (!chartDisabled && (rawChart || !compactScreen.matches)) {
        openChartsForModel(state.model, VALID_CHART_MODES.has(rawChart) ? rawChart : null);
      }
    } else if (VALID_CHART_MODES.has(rawChart)) {
      for (const r of state.data.runs || []) {
        const ck = chartKey(r.tp_tier, r.model_family);
        state.openCharts.add(ck);
        state.chartModeByModel.set(ck, rawChart);
      }
    }

    updateDocumentTitle();
  }

  function hardwareName(run) {
    // TP already describes the system count. Offer each device once across tiers.
    return run.hardware_group.replace(/^\d+\s*[×x]\s*/i, "");
  }

  function gpuClock(run) {
    if (run.gpu_clock_capped === false) return "Uncapped";
    if (run.gpu_clock_limit_mhz) return `${fmtInt(run.gpu_clock_limit_mhz)} MHz cap`;
    return "";
  }

  function clockDetail(run) {
    const clock = gpuClock(run);
    return clock ? ` · ${clock}` : "";
  }

  function hardwareOptions() {
    return [...new Set(state.data.runs.map(hardwareName))].sort();
  }

  function visibleBaseRuns() {
    if (!state.data) return [];
    return state.data.runs.filter((run) =>
      (state.showHistory || run.is_current_best !== false) &&
      (state.hardware === "all" || hardwareName(run) === state.hardware)
    );
  }

  function packageHistoryFor(run) {
    if (!state.data || !run) return [];
    const pkg = run.package || run.id;
    return state.data.runs
      .filter(
        (x) =>
          (x.package || x.id) === pkg &&
          x.model_family === run.model_family &&
          x.tp_tier === run.tp_tier
      )
      .sort((a, b) => {
        if ((b.is_current_best !== false) !== (a.is_current_best !== false)) {
          return b.is_current_best !== false ? 1 : -1;
        }
        return (b.date || "").localeCompare(a.date || "") || (b.composite?.total || 0) - (a.composite?.total || 0);
      });
  }

  function syncToolbarControls() {
    renderTierTabs();
    renderModelTabs();
    const histBtn = $("historyToggle");
    if (histBtn && state.data) {
      const archived = state.data.runs.filter((r) => r.is_current_best === false).length;
      histBtn.hidden = archived === 0;
      histBtn.classList.toggle("active", state.showHistory);
      histBtn.setAttribute("aria-pressed", String(state.showHistory));
      const cnt = $("historyCount");
      if (cnt) cnt.textContent = state.showHistory ? `all ${state.data.runs.length}` : `+${archived}`;
    }
    $("hardwareFilter").value = state.hardware;
    const fidEl = $("fidelityFilter");
    if (fidEl) fidEl.value = state.fidelity;
    const searchEl = $("searchInput");
    if (searchEl) searchEl.value = state.search;
  }

  async function copyShareLink(url, btn) {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(url);
      } else {
        const ta = document.createElement("textarea");
        ta.value = url;
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        document.execCommand("copy");
        document.body.removeChild(ta);
      }
      if (btn) {
        const orig = btn.dataset.origLabel || btn.textContent;
        btn.dataset.origLabel = orig;
        btn.textContent = "Copied ✓";
        btn.classList.add("copied");
        clearTimeout(btn._copyTimer);
        btn._copyTimer = setTimeout(() => {
          btn.textContent = orig;
          btn.classList.remove("copied");
        }, 1600);
      }
    } catch (_) {
      window.prompt("Copy link:", url);
    }
  }

  const $ = (id) => document.getElementById(id);

  function fmt(v, digits = 2) {
    if (v === null || v === undefined || Number.isNaN(v)) return "—";
    return Number(v).toLocaleString("en-US", {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    });
  }

  function fmtInt(v) {
    if (v === null || v === undefined || Number.isNaN(v)) return "—";
    return Math.round(Number(v)).toLocaleString("en-US");
  }

  function fmtReplaySpeedup(speedup) {
    if (speedup == null) return "";
    return `${speedup >= 10 ? Math.round(speedup) : fmt(speedup, 1)}×`;
  }

  function fmtSigned(v, digits = 4) {
    if (v === null || v === undefined || Number.isNaN(v)) return "—";
    const n = Number(v);
    if (Math.abs(n) < Math.pow(10, -digits) / 2) return `0.${"0".repeat(digits)}`;
    return `${n > 0 ? "+" : "−"}${Math.abs(n).toFixed(digits)}`;
  }

  function fmtCtx(v) {
    if (!v) return "";
    if (v >= 1048576) return "1M ctx";
    return `${Math.round(v / 1024)}K ctx`;
  }

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  const repo = "https://github.com/Enntity/sparkmodelbench";
  function receiptUrl(run, file, section) {
    const line = run.receipt_lines[section];
    return `${repo}/blob/main/leaderboard/runs/${encodeURIComponent(run.id)}/${file}${line ? "#L" + line : ""}`;
  }

  function pill(run, kind, label, classes, tip = "", context = "") {
    const id = run ? ` data-run-id="${esc(run.id)}"` : "";
    const title = tip ? ` title="${esc(tip)}"` : "";
    const name = `Explain ${label}${context ? " · " + context : ""}${run ? " for " + run.engine_display : ""}`;
    const content = kind === "incomplete" ? '<span class="incomplete-icon" aria-hidden="true"></span>' : esc(label);
    return `<button type="button" class="${classes}" data-explain="${kind}"${id}${title}
      data-context="${esc(context)}" aria-haspopup="dialog" aria-label="${esc(name)}">${content}</button>`;
  }

  function runBadges(run) {
    const {native, lossy, incomplete} = run.badges;
    return [
      run.fixed_temperature != null ? pill(run, "sampling", "Temp " + formatTemperature(run), "fid-badge fid-sampling", "Server overrides temperature 0 · View sampling details") : "",
      native ? pill(run, "native", "Native", "fid-badge fid-native", "Provider precision preserved") : "",
      lossy ? pill(run, "lossy", "Lossy", "fid-badge fid-" + lossy, "Higher prompt NLL", lossy + " warning") : "",
      incomplete ? pill(run, "incomplete", "Incomplete", "fid-badge fid-incomplete", "Incomplete · Show missing evidence") : "",
    ].join(" ");
  }

  function rankHtml(run, standing) {
    if (!standing) return '<span title="Historical run · Unranked">—</span>';
    const { rank, count } = standing;
    const medal = MEDALS[rank];
    if (!medal) return String(rank);
    const tip = `${medal} medal · SparkIndex #${rank} of ${count} · Show score and receipt`;
    return pill(run, "score", rank, `rank-medal rank-${rank}`, tip, `${medal} medal · SparkIndex`);
  }

  function coverageFacts(run, facts, link) {
    const gaps = run.badges.incomplete;
    const f = run.metrics.fidelity;
    if (gaps.short || gaps.long_32k) {
      if (!f?.supported) {
        facts.push(f ? "Short and 32K NLL · The server did not provide the word probabilities needed to score the text."
                     : "Short and 32K NLL · No prompt prediction results were submitted.");
      } else {
        for (const [key, name] of [["short", "Short"], ["long_32k", "32K"]]) {
          if (!gaps[key]) continue;
          let why = gaps[key];
          if (key === "long_32k" && why === "unmeasured") {
            const cap = f.long_32k_note?.match(/prompt too long for prompt_logprobs \(max (\d+)\)/);
            if (cap) why = `The server only returns probabilities for up to ${fmtInt(Number(cap[1]))} tokens. This limit applies to scoring, not to recall.`;
            else if (f.long_32k_status === "skipped") why = "The long text was skipped. " + f.long_32k_note;
            else why = "The server returned no usable result for the long text.";
          }
          facts.push(`${name} NLL · ${why}`);
        }
      }
      if (run.errors?.fidelity) facts.push("NLL server report · " + run.errors.fidelity);
      const section = f ? "fidelity" : run.errors?.fidelity ? "errors" : "lanes";
      link(receiptUrl(run, "result.json", section), "NLL receipt");
      if (gaps.short === "no reference" || gaps.long_32k === "no reference") link(referenceUrl(run), "Reference list");
    }
    if (gaps.prefill) {
      for (const [reason, depths] of Object.entries(gaps.prefill)) {
        facts.push(`Prefill · ${depths.map(d => d / 1024 + "K").join(", ")} · ${reason}.`);
      }
      if (run.errors?.prefill) {
        facts.push("Server report · " + run.errors.prefill);
        link(receiptUrl(run, "result.json", "errors"), "Prefill error");
      }
      link(receiptUrl(run, "result.json", run.receipt_lines.prefill ? "prefill" : "lanes"), "Prefill receipt");
      facts.push("We time a first read and an immediate replay. Each first read must start from scratch. Tests that exceed the context window with eight output tokens reserved are excluded.");
    }
  }

  function referenceUrl(run) {
    const line = state.data.reference_lines[run.model_display];
    return repo + "/blob/main/leaderboard/nll_references.json" + (line ? "#L" + line : "");
  }

  const tagHelp = {
    quality: ["Task checks", "The tests check the work the model produced, such as whether its code passes tests. More passes are better. Together they count for up to 20 points.", "quality"],
    gates: ["Completion checks", "These checks ask whether the model finished the required output in the speed tests. They count for up to 5 points. Passing them alone says little about the correctness of an answer.", "decode"],
    cold: ["Cold start", "The server reported zero reused input tokens. It read the prompt from scratch, which makes the timing easier to compare.", "prefill"],
    unverified: ["Unverified cold start", "We could not confirm zero reuse of earlier work. The timing may include a head start.", "prefill"],
    needles: ["Finding facts in long text", "The model must follow two clues to return the right eight-digit number. More correct answers and testing more text lengths earn up to 12 points.", "needles"],
    nll: ["Prompt NLL", "NLL measures how surprising a fixed text was to the model. A minus sign means the model predicted that text better than the reference. The table shows the largest difference, keeping its sign. Scores fall only for increases above 0.015 or invalid values.", "fidelity"],
    score: ["SparkIndex", "Higher is better. Tasks, completion, recall and prompt scores contribute up to 45 points. Speed and responsiveness contribute up to 55. Compare runs of the same model on similar hardware.", "lanes"],
    history: ["Version history", "The default board shows the highest scoring run for each package in this group. History keeps the other measurements available. The label carries no penalty.", "lanes"],
    variant: ["Model variant", "This is the specific version of the model tested in this group. The name carries no score adjustment.", "appliance"],
    vendor: ["Engine publisher", "Enntity makes this engine and maintains the leaderboard. The same scoring and precision rules apply to every publisher.", "appliance"],
    c4: ["Four overlapping requests", "Four long requests start one second apart. We measure how quickly the server handles them and whether it keeps answering as more work arrives. Partial means the round missed a completion check.", "c4"],
    hardware: ["Hardware group", "TP tells you how many processors share the model. TP=1 uses one processor. TP=2 uses two. The memory class describes the group. Open a run to see its hardware and estimated memory range."],
    tasks: ["Task quality and completion", "Up to 20 points come from passing the task checks and 5 from completing the requested outputs in the speed tests."],
    recall: ["Recall and prompt NLL", "Finding facts in long text earns up to 12 points. Predicting the words of a fixed text earns up to 4 points each for short and long inputs."],
    prefill: ["Reading and reusing text", "We send the same prompt twice and compare the time to the first token. At 1.0×, both requests took about the same time to start answering. Timing alone cannot tell us whether caching was enabled."],
    decode: ["Writing speed", "This measures how quickly the model writes code, prose and structured text for one user. Higher is faster."],
    concurrency: ["Serving several people", "This measures how much text the server can produce in total for four or eight requests at once. Higher is faster."],
  };

  function showExplanation(button) {
    const {explain: kind, runId, context} = button.dataset;
    const run = runId && state.data.runs.find(r => r.id === runId);
    const label = button.textContent.trim();
    const isBadge = Object.hasOwn(badgeHelp, kind);
    const [title, description, section] = (isBadge ? badgeHelp : tagHelp)[kind] || [];
    const facts = [], links = [];
    const link = (url, name) => links.push(`<a href="${esc(url)}" rel="noopener" target="_blank">${esc(name)} ↗</a>`);
    const body = [description];
    if (kind === "lossy") {
      const limits = state.data?.badge_thresholds || {yellow_above: 0.015, red_above: 0.050};
      body.push(`Use the largest increase in negative log-likelihood (NLL) across the short and 32K texts. Yellow means above +${fmt(limits.yellow_above, 3)} through +${fmt(limits.red_above, 3)}. Red means above +${fmt(limits.red_above, 3)}. Lower NLL never triggers this warning.`);
    }
    if (run) {
      const {quality: q, needles: n, fidelity: f} = run.metrics;
      const sub = run.composite.subscores;
      if (kind === "sampling") {
        facts.push("Server temperature " + formatTemperature(run) + " · Requested 0");
        link(receiptUrl(run, "entry.json"), "Sampling disclosure");
      } else if (kind === "native") {
        facts.push(run.precision_detail, run.precision_note);
        link(receiptUrl(run, "entry.json", "checkpoint_use"), "Tag evidence");
        if (run.precision_source?.startsWith("https://")) link(run.precision_source, "Supporting source");
        else if (run.source_url?.startsWith("https://")) link(run.source_url, "Run source");
      } else if (kind === "incomplete") {
        coverageFacts(run, facts, link);
      } else if (kind === "lossy") {
        const worst = Math.max(f.short_delta_nll ?? -Infinity, f.long_32k_delta_nll ?? -Infinity);
        facts.push(`${run.badges.lossy === "red" ? "Red" : "Yellow"} warning · Largest increase ${fmtSigned(worst, 4)} nats per token`);
      } else if (kind === "score") {
        const standing = state.standings.get(run.id);
        const medal = standing && MEDALS[standing.rank];
        const place = standing ? `#${standing.rank} of ${standing.count}` : "Historical run · Unranked";
        facts.push(`${medal ? medal + " medal · " : ""}${place} · ${fmt(run.composite.total, 1)}/100`);
        facts.push(PILLARS.map(p => `${p.label} ${fmt(run.composite.pillars[p.key], 1)}/${p.max}`).join(" · "));
        body.push(`Gold, silver and bronze mark the top three SparkIndex places for ${run.model_family} (${run.tp_tier_label}). Only the best run from each package counts. Tied scores share a place. Sorting, filtering and showing history leave the ranks unchanged.`);
      } else {
        facts.push([context, label].filter(Boolean).join(" · "));
      }
      if (kind === "nll" || kind === "lossy") {
        for (const [name, key, points] of [["Short", "short", sub.fidelity_short], ["32K", "long_32k", sub.fidelity_32k]]) {
          const delta = f?.[key + "_delta_nll"];
          const value = delta == null ? (f?.[key + "_nll"] == null ? "unmeasured" : "no reference")
            : `${fmt(f[key + "_nll"], 4)} vs ${referenceInfo(run, key)} · Δ ${fmtSigned(delta, 4)}`;
          facts.push(`${name} · ${value} · ${nllPoints(run, key, points)}`);
        }
        if (f?.long_32k_delta_nll == null || f?.short_delta_nll == null) body.push("A missing comparison gets a fixed allowance of 1.8 out of 4. That tells us nothing about quality on that text.");
        link(referenceUrl(run), "Reference values");
      }
      if (kind === "quality" && q.has_footnote) facts.push(run.quality_note);
      if (kind === "quality" && q.has_footnote) link(receiptUrl(run, "quality_review.json"), "Reviewed checks");
      if (kind !== "incomplete") {
        const target = kind === "native" ? "appliance" : kind === "lossy" ? "fidelity" : section;
        link(receiptUrl(run, "result.json", target), "Run receipt");
      }
      if (kind === "history") {
        for (const other of packageHistoryFor(run)) {
          if (other.id !== run.id) link("?run=" + encodeURIComponent(other.id), `${other.engine_display} · ${other.date}${clockDetail(other)}`);
        }
      }
    }
    if (kind === "sampling") link(repo + "#sampling-overrides", "Sampling rules");
    else if (isBadge) link(repo + "#serving-precision", "Badge rules");
    else if (["quality", "gates", "needles", "nll", "tasks", "recall"].includes(kind)) link(repo + "#reading-quality-and-prompt-nll", "Scoring rules");
    else if (!run || kind === "score") link(repo + "#what-runs", "Benchmark tests");

    $("tagTitle").textContent = kind === "lossy" && run ? "Lossy · " + run.badges.lossy + " warning" : title;
    $("tagRun").textContent = run ? `${run.engine_display} · ${run.model_display} · ${run.date}` : "SparkModelBench";
    $("tagBody").innerHTML = body.map(t => `<p>${esc(t)}</p>`).join("") +
      (facts.length ? `<div class="tag-facts">${facts.filter(Boolean).map(t => `<p>${esc(t)}</p>`).join("")}</div>` : "") +
      `<div class="tag-links">${links.join("")}</div>`;
    $("tagDialog").showModal();
    $("tagDialog").scrollTop = 0;
  }

  function assignColors(runs) {
    state.colorMap.clear();
    const compPalette = ["#34d399", "#a78bfa", "#fb7185", "#2dd4bf", "#818cf8"];
    const byModel = new Map();
    for (const r of runs) {
      if (!byModel.has(r.model_family)) byModel.set(r.model_family, []);
      byModel.get(r.model_family).push(r);
    }
    for (const list of byModel.values()) {
      let idx = 0;
      for (const r of list) {
        if (r.engine_vendor === "Enntity" && !r.engine_display.includes("Strict")) {
          state.colorMap.set(r.id, r.model_display.includes("LingSante") ? "#fb923c" : "#ff9f1c");
        } else if (r.engine_vendor === "Enntity") {
          state.colorMap.set(r.id, "#00e5ff");
        } else {
          state.colorMap.set(r.id, compPalette[idx++ % compPalette.length]);
        }
      }
    }
  }

  function colorFor(run) {
    return state.colorMap.get(run.id) || "#00e5ff";
  }

  function getSortValue(run, key) {
    const m = run.metrics;
    switch (key) {
      case "composite":
        return run.composite?.total ?? null;
      case "engine":
        return `${run.engine_display} ${run.model_display}`.toLowerCase();
      case "quality":
        return m.quality.total ? m.quality.passed / m.quality.total : -1;
      case "needles":
        return m.needles?.total ? m.needles.passed / m.needles.total : -1;
      case "fidelity_nll": {
        const f = m.fidelity;
        if (!f || !f.supported) return null;
        const ds = f.short_delta_nll != null ? f.short_delta_nll : null;
        const dl = f.long_32k_delta_nll != null ? f.long_32k_delta_nll : null;
        if (ds != null && dl != null) return Math.max(ds, dl);
        return dl ?? ds;
      }
      case "c4_wall":
        return m.c4?.median_wall_s ?? null;
      case "decode_code":
        return m.decode.code?.tokens_s ?? null;
      case "decode_prose":
        return m.decode.prose?.tokens_s ?? null;
      case "decode_structured":
        return m.decode.structured?.tokens_s ?? null;
      case "prefill_32k":
        return m.prefill["32768"]?.cold_tokens_s ?? null;
      case "replay_32k":
        return m.prefill["32768"]?.replay_ttft_s ?? null;
      case "c8_agg":
        return m.concurrency["8"]?.aggregate_tokens_s ?? null;
      default:
        return null;
    }
  }

  function sortRuns(list) {
    const dir = state.sortDir === "asc" ? 1 : -1;
    return [...list].sort((a, b) => {
      const va = getSortValue(a, state.sortKey);
      const vb = getSortValue(b, state.sortKey);
      if (va === null && vb === null) return 0;
      if (va === null) return 1;
      if (vb === null) return -1;
      if (typeof va === "string") return va.localeCompare(vb) * dir;
      return (va - vb) * dir;
    });
  }

  function filteredRuns() {
    const q = state.search.trim().toLowerCase();
    return visibleBaseRuns().filter((r) => {
      if (state.tier !== "all" && r.tp_tier !== state.tier) return false;
      if (state.model !== "all" && r.model_family !== state.model) return false;
      const filter = state.fidelity;
      if (filter === "fixed-temp" || filter === "no-temp-override") {
        if ((r.fixed_temperature != null) !== (filter === "fixed-temp")) return false;
      } else if (filter === "yellow" || filter === "red") {
        if (r.badges.lossy !== filter) return false;
      } else if (filter !== "all" && !r.badges[filter] && !r.precision_flags.includes(filter)) return false;
      if (q === "capped" || q === "uncapped") {
        return r.gpu_clock_capped === (q === "capped");
      }
      if (q) {
        const hay = [
          r.model_family,
          r.model_display,
          r.engine_display,
          r.engine_vendor,
          r.precision_short,
          badgeLabel(r),
          r.precision_detail,
          r.precision.kv,
          r.hardware_short,
          gpuClock(r),
          gpuClock(r).replaceAll(",", ""),
          r.memory_range,
          r.appliance?.drafter || "",
        ]
          .join(" ")
          .toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }

  function renderTierTabs() {
    const tierTabs = $("tierTabs");
    if (!tierTabs || !state.data) return;
    const base = visibleBaseRuns();
    const tierCounts = { all: base.length };
    for (const r of base) {
      tierCounts[r.tp_tier] = (tierCounts[r.tp_tier] || 0) + 1;
    }

    const tierItems = [{ id: "all", label: "All Tiers" }, ...state.data.tiers];
    $("tierSelect").replaceChildren(...tierItems.map(t =>
      new Option(`${t.label.split(" · ")[0]} (${tierCounts[t.id] || 0})`, t.id, false, t.id === state.tier)));
    tierTabs.innerHTML = tierItems
      .map((t) => {
        const active = t.id === state.tier ? "tier-active" : "";
        return `<button class="tab-btn ${active}" data-tier="${esc(t.id)}" role="tab" aria-selected="${t.id === state.tier}">
          ${esc(t.label)} <span class="tab-count">${tierCounts[t.id] || 0}</span>
        </button>`;
      })
      .join("");
  }

  function initToolbar() {
    const tierTabs = $("tierTabs");
    const hardwareFilter = $("hardwareFilter");
    hardwareFilter.replaceChildren(new Option("All hardware", "all"),
      ...hardwareOptions().map(name => new Option(name, name)));
    hardwareFilter.onchange = () => {
      state.hardware = hardwareFilter.value;
      syncToolbarControls();
      syncUrl(true);
      render();
    };

    function selectTier(tier) {
      state.tier = tier;
      if (tier !== "all" && !tiersForModel(state.model).includes(tier)) state.model = "all";
      syncToolbarControls();
      syncUrl(true);
      render();
    }
    tierTabs.addEventListener("click", (e) => {
      const btn = e.target.closest(".tab-btn");
      if (btn) selectTier(btn.dataset.tier);
    });
    $("tierSelect").onchange = e => selectTier(e.target.value);
    $("modelSelect").onchange = e => selectModel(e.target.value);
    $("sortSelect").replaceChildren(...Object.entries(SORT_LABELS).map(([key, label]) =>
      new Option("Sort by " + label, key)));
    $("sortSelect").onchange = e => setSort(e.target.value);
    $("sortDirection").onclick = () => setSort(state.sortKey);

    const histBtn = $("historyToggle");
    if (histBtn) {
      histBtn.addEventListener("click", () => {
        state.showHistory = !state.showHistory;
        syncToolbarControls();
        syncUrl(true);
        render();
      });
    }

    syncToolbarControls();

    $("fidelityFilter").value = state.fidelity;
    $("fidelityFilter").addEventListener("change", (e) => {
      state.fidelity = e.target.value;
      syncUrl(true);
      render();
    });

    $("searchInput").value = state.search;
    $("searchInput").addEventListener("input", (e) => {
      state.search = e.target.value;
      syncUrl(false);
      render();
    });
  }

  function renderModelTabs() {
    const modelTabs = $("modelTabs");
    const scoped = visibleBaseRuns().filter((r) => state.tier === "all" || r.tp_tier === state.tier);
    const counts = { all: scoped.length };
    for (const r of scoped) {
      counts[r.model_family] = (counts[r.model_family] || 0) + 1;
    }
    const items = ["all", ...state.data.model_families.filter(m => counts[m] || m === state.model)];
    $("modelSelect").replaceChildren(...items.map(m =>
      new Option(`${m === "all" ? "All Models" : m} (${counts[m] || 0})`, m, false, m === state.model)));
    modelTabs.innerHTML = items
      .map((m) => {
        const label = m === "all" ? "All Models" : m;
        const active = m === state.model ? "active" : "";
        return `<button class="tab-btn ${active}" data-model="${esc(m)}" role="tab" aria-selected="${m === state.model}">
          ${esc(label)} <span class="tab-count">${counts[m] || 0}</span>
        </button>`;
      })
      .join("");

    modelTabs.onclick = (e) => {
      const btn = e.target.closest(".tab-btn");
      if (btn) selectModel(btn.dataset.model);
    };
  }

  function selectModel(model) {
    state.model = model;
    if (model !== "all" && !compactScreen.matches) openChartsForModel(model, null);
    renderModelTabs();
    syncUrl(true);
    render();
  }

  function setSort(key) {
    if (state.sortKey === key) {
      state.sortDir = state.sortDir === "desc" ? "asc" : "desc";
    } else {
      state.sortKey = key;
      state.sortDir = LOWER_IS_BETTER_SORTS.has(key) ? "asc" : "desc";
    }
    syncUrl(false);
    render();
  }

  function renderPillarStack(pillars, cls = "mini-stack") {
    return `<div class="${cls}" title="${PILLARS.map((p) => `${p.label}: ${fmt(pillars[p.key], 1)}/${p.max}`).join(" · ")}">
      ${PILLARS.map((p) => `<div class="pillar-seg" style="width:${Math.max(0, pillars[p.key] || 0)}%;background:${p.color}"></div>`).join("")}
    </div>`;
  }

  function renderRingSvg(score, strokeColor, size = 72) {
    const r = 27;
    const circ = 2 * Math.PI * r;
    const pct = Math.max(0, Math.min(1, score / 100));
    const offset = circ * (1 - pct);
    return `<div class="ring-wrap" style="width:${size}px;height:${size}px">
      <svg viewBox="0 0 64 64" width="${size}" height="${size}">
        <circle cx="32" cy="32" r="${r}" fill="none" stroke="var(--border)" stroke-width="5" />
        <circle cx="32" cy="32" r="${r}" fill="none" stroke="${strokeColor}" stroke-width="5"
          stroke-linecap="round" stroke-dasharray="${circ.toFixed(1)}" stroke-dashoffset="${offset.toFixed(1)}"
          transform="rotate(-90 32 32)" />
      </svg>
      <div class="ring-val">${fmt(score, 1)}<span>INDEX</span></div>
    </div>`;
  }

  function thHtml(key, label, unit, num = true) {
    const isAct = state.sortKey === key;
    const cls = ["sortable", num ? "num" : "", isAct ? `active ${state.sortDir}` : ""].filter(Boolean).join(" ");
    const unitHtml = unit ? `<br><span class="th-unit">${unit}</span>` : "";
    return `<th class="${cls}" data-sort="${key}">${label}${unitHtml} <span class="sort-ind"></span></th>`;
  }

  function renderModelCard(tier, modelFamily, runs, visibleRuns) {
    const tierId = tier.id;
    const ck = chartKey(tierId, modelFamily);
    const chartOpen = state.openCharts.has(ck);
    const chartMode = state.chartModeByModel.get(ck) || "composite";
    const expanded = state.expandedSections.has(ck);
    const tableId = "runs-" + encodeURIComponent(ck);
    const less = state.sortKey === "composite" && state.sortDir === "desc" ? "top" : "first";
    const toggleText = expanded ? `Show ${less} ${ROW_LIMIT}` : `Show all ${runs.length}`;

    const maxCode = Math.max(...runs.map((r) => r.metrics.decode.code?.tokens_s || 0), 1);
    const maxProse = Math.max(...runs.map((r) => r.metrics.decode.prose?.tokens_s || 0), 1);
    const maxStruct = Math.max(...runs.map((r) => r.metrics.decode.structured?.tokens_s || 0), 1);
    const maxP32 = Math.max(...runs.map((r) => r.metrics.prefill["32768"]?.cold_tokens_s || 0), 1);
    const maxC8 = Math.max(...runs.map((r) => r.metrics.concurrency["8"]?.aggregate_tokens_s || 0), 1);
    const bestRep32 = Math.min(...runs.map((r) => r.metrics.prefill["32768"]?.replay_ttft_s ?? Infinity));
    const bestC4 = Math.min(...runs.map((r) => r.metrics.c4?.median_wall_s ?? Infinity));
    const showBest = runs.length > 1;

    const rowsHtml = visibleRuns
      .map((r) => {
        const standing = state.standings.get(r.id);
        const m = r.metrics;
        const c = colorFor(r);
        const q = m.quality;
        const qCls = q.passed === q.total && q.total > 0 ? "badge-pass" : q.passed > 0 ? "badge-partial" : "badge-fail";
        const qLabel = `${q.passed}/${q.total}${q.has_footnote ? "*" : ""}`;

        const gatesOk = m.gates_passed === m.gates_total;
        const gateHtml = pill(r, "gates", `${m.gates_passed}/${m.gates_total} gates`, `badge ${gatesOk ? "badge-neutral" : "badge-partial"}`);
        const coldHtml = m.cold_cache_verified ? pill(r, "cold", "Cold ✓", "badge-verified-sm") : "";

        const score = r.composite.total;
        const sub = r.composite.subscores || {};
        const code = m.decode.code?.tokens_s ?? null;
        const prose = m.decode.prose?.tokens_s ?? null;
        const struct = m.decode.structured?.tokens_s ?? null;
        const p32 = m.prefill["32768"]?.cold_tokens_s ?? null;
        const rep32 = m.prefill["32768"]?.replay_ttft_s ?? null;
        const repSpd = fmtReplaySpeedup(sub.replay_speedup);
        const c4 = m.c4?.median_wall_s ?? null;
        const c4AlwaysThink = Boolean(sub.c4_always_thinking);
        const c4Inc = m.c4 && (c4AlwaysThink ? (m.c4.token_completion_rate ?? 1) < 1 : !m.c4.all_complete);
        const c8 = m.concurrency["8"]?.aggregate_tokens_s ?? null;

        const ndl = m.needles;
        let ndlHtml = `<span class="metric-main">—</span>`;
        if (ndl && ndl.total) {
          const ndlCls = ndl.passed === ndl.total ? "badge-pass" : ndl.passed / ndl.total >= 0.85 ? "badge-partial" : "badge-fail";
          const skipTag = ndl.depths_run < ndl.depths_total ? `<div class="metric-sub">${ndl.depths_run}/${ndl.depths_total} depths</div>` : `<div class="metric-sub">16K–128K</div>`;
          ndlHtml = pill(r, "needles", `${ndl.passed}/${ndl.total}`, `badge ${ndlCls}`) + skipTag;
        }

        const fid = m.fidelity;
        let fidHtml = pill(r, "nll", "No NLL", "badge badge-neutral");
        if (fid?.supported) {
          const delta = getSortValue(r, "fidelity_nll");
          const sign = delta == null ? "No ref" : fmtSigned(delta, 4);
          const tip = `Short NLL ${fmt(fid.short_nll, 4)} (Δ ${fmtSigned(fid.short_delta_nll, 4)}) · 32K ${fid.long_32k_status === "verified" ? fmt(fid.long_32k_nll, 4) + " (Δ " + fmtSigned(fid.long_32k_delta_nll, 4) + ")" : fid.long_32k_status}. Largest signed Δ shown.`;
          const coverage = fid.long_32k_status === "verified" ? "short + 32K" : "short only";
          fidHtml = pill(r, "nll", sign, "badge badge-neutral", tip) + `<div class="metric-sub">${coverage}</div>`;
        }

        const variantTag = r.model_display !== modelFamily ? pill(r, "variant", r.model_display, "badge badge-neutral") : "";
        const isArchived = r.is_current_best === false;
        const histTag = isArchived
          ? pill(r, "history", "historical", "badge badge-archived")
          : r.history_count > 0
            ? pill(r, "history", `+${r.history_count} prev`, "badge badge-history")
            : "";

        const bar = (val, max) =>
          val !== null
            ? `<div class="mini-bar"><div class="mini-bar-fill" style="width:${Math.max(4, (val / max) * 100)}%;background:${c}"></div></div>`
            : "";

        return `<tr data-id="${esc(r.id)}" class="${isArchived ? "row-archived" : ""}">
          <td class="col-rank">${rankHtml(r, standing)}</td>
          <td>
            <div class="model-cell">
              <div class="model-line">
                <span class="dot-color" style="background:${c}"></span>
                <span class="engine-name">${esc(r.engine_display)}</span>
                ${variantTag}
                ${runBadges(r)}
                ${r.engine_vendor === "Enntity" ? pill(r, "vendor", "Enntity", "badge badge-enntity") : ""}
              </div>
              <div class="model-sub">
                <span class="run-precision"><span class="hardware-name">${esc(hardwareName(r))}</span>${gpuClock(r) ? ` · <span class="gpu-clock">${esc(gpuClock(r))}</span>` : ""} · ${esc(r.precision_short)}${r.context_limit ? ` · <span>${fmtCtx(r.context_limit)}</span>` : ""}</span>
                ${gateHtml}
                ${coldHtml}
                ${histTag}
              </div>
            </div>
          </td>
          <td class="num" data-label="SparkIndex">
            <div class="metric-cell">
              ${pill(r, "score", fmt(score, 1), `score-pill ${standing?.rank === 1 && standing.count > 1 ? "top-score" : ""}`)}
              ${renderPillarStack(r.composite.pillars)}
            </div>
          </td>
          <td class="num" data-label="Quality">
            ${pill(r, "quality", qLabel, `badge ${qCls}`)}
            ${q.total_wall_s ? `<div class="metric-sub">${fmt(q.total_wall_s, 1)}s</div>` : ""}
          </td>
          <td class="num" data-label="Needles">${ndlHtml}</td>
          <td class="num" data-label="Δ NLL">${fidHtml}</td>
          <td class="num" data-label="C4">
            <span class="metric-main ${showBest && c4 === bestC4 ? "metric-best" : ""}">${c4 !== null ? `${fmt(c4, 2)}s${c4Inc ? "*" : ""}` : "—"}</span>
            ${m.c4?.max_gap_s != null ? `<div class="metric-sub">gap ${fmt(m.c4.max_gap_s, 2)}s</div>` : c4AlwaysThink && c4 !== null ? `<div class="metric-sub">thinking</div>` : ""}
          </td>
          <td class="num rate" data-label="Code/s">
            <div class="metric-cell">
              <span class="metric-main ${showBest && code === maxCode ? "metric-best" : ""}">${fmt(code, 1)}</span>
              ${bar(code, maxCode)}
            </div>
          </td>
          <td class="num rate" data-label="Prose/s">
            <div class="metric-cell">
              <span class="metric-main ${showBest && prose === maxProse ? "metric-best" : ""}">${fmt(prose, 1)}</span>
              ${bar(prose, maxProse)}
            </div>
          </td>
          <td class="num rate" data-label="Struct/s">
            <div class="metric-cell">
              <span class="metric-main ${showBest && struct === maxStruct ? "metric-best" : ""}">${fmt(struct, 1)}</span>
              ${bar(struct, maxStruct)}
            </div>
          </td>
          <td class="num rate" data-label="Prefill/s">
            <div class="metric-cell">
              <span class="metric-main ${showBest && p32 === maxP32 ? "metric-best" : ""}">${p32 !== null ? fmtInt(p32) : r.errors?.prefill ? "404*" : "—"}</span>
              ${bar(p32, maxP32)}
            </div>
          </td>
          <td class="num replay" data-label="Replay 32K">
            <span class="metric-main ${showBest && rep32 === bestRep32 ? "metric-best" : ""}">${rep32 !== null ? `${fmt(rep32, 2)}s` : "—"}</span>
            ${rep32 !== null && repSpd ? `<div class="metric-sub">${repSpd}</div>` : ""}
          </td>
          <td class="num rate" data-label="C8/s">
            <div class="metric-cell">
              <span class="metric-main ${showBest && c8 === maxC8 ? "metric-best" : ""}">${fmt(c8, 1)}</span>
              ${bar(c8, maxC8)}
            </div>
          </td>
        </tr>`;
      })
      .join("");

    const chartPanel = chartOpen
      ? `<div class="model-chart-panel" data-chart-model="${esc(ck)}">
          <div class="chart-bar-head">
            <span class="chart-caption" data-chart-caption="${esc(ck)}"></span>
            <div class="segmented" data-chart-tabs="${esc(ck)}">
              ${[
                ["composite", "SparkIndex"],
                ["decode", "Decode"],
                ["prefill", "Cold Prefill"],
                ["concurrency", "Concurrency"],
                ["c4", "Staggered C4"],
              ]
                .map(
                  ([k, lbl]) =>
                    `<button class="seg-btn ${chartMode === k ? "active" : ""}" data-mode="${k}">${lbl}</button>`
                )
                .join("")}
            </div>
          </div>
          <div class="chart-svg-slot" data-chart-svg="${esc(ck)}"></div>
          <div class="chart-legend" data-chart-legend="${esc(ck)}"></div>
        </div>`
      : "";

    return `<section class="model-card hud-card">
      <div class="model-card-header">
        <div class="model-card-title-wrap">
          <h3 class="model-card-title">${esc(modelFamily)}</h3>
          ${pill(null, "hardware", tier.label, `tp-pill ${tierId.startsWith("tp1-") ? "tp1" : ""}`)}
        </div>
        <div class="model-card-actions">
          ${runs.length > ROW_LIMIT ? `<button class="chart-toggle-btn row-toggle" type="button"
            data-toggle-rows="${esc(ck)}" aria-expanded="${expanded}" aria-controls="${tableId}"
            aria-label="${toggleText} runs for ${esc(modelFamily)} · ${esc(tier.label)}">${toggleText}<span aria-hidden="true">${expanded ? "▴" : "▾"}</span></button>` : ""}
          <button class="chart-toggle-btn share-link-btn" data-copy-model="${esc(modelFamily)}" data-copy-tier="${esc(tierId)}" type="button" title="Copy direct link to ${esc(modelFamily)}">
            Link ↗
          </button>
          <button class="chart-toggle-btn ${chartOpen ? "open" : ""}" data-toggle-chart="${esc(ck)}" data-toggle-model="${esc(modelFamily)}" type="button">
            ${chartOpen ? "Hide Charts ▴" : "Charts ▾"}
          </button>
        </div>
      </div>
      ${chartPanel}
      <div class="table-scroll">
        <table class="leaderboard-table" id="${tableId}" aria-label="${esc(modelFamily)} · ${esc(tier.label)}">
          <thead>
            <tr>
              <th class="col-rank" aria-label="SparkIndex rank" title="SparkIndex rank within this model and hardware tier">#</th>
              ${thHtml("engine", "Engine &amp; Precision", "", false)}
              ${thHtml("composite", "SparkIndex", "/ 100")}
              ${thHtml("quality", "Quality", "12 tasks")}
              ${thHtml("needles", "Needles", "2-hop")}
              ${thHtml("fidelity_nll", "Prompt NLL", "max Δ")}
              ${thHtml("c4_wall", "Stag. C4", "wall (s)")}
              ${thHtml("decode_code", "Code", "tok/s")}
              ${thHtml("decode_prose", "Prose", "tok/s")}
              ${thHtml("decode_structured", "Struct", "tok/s")}
              ${thHtml("prefill_32k", "Prefill 32K", "tok/s")}
              ${thHtml("replay_32k", "Replay 32K", "TTFT (s)")}
              ${thHtml("c8_agg", "C8 Agg", "tok/s")}
            </tr>
          </thead>
          <tbody>${rowsHtml}</tbody>
        </table>
      </div>
    </section>`;
  }

  function render() {
    const root = $("leaderboardRoot");
    $("sortSelect").value = state.sortKey;
    const ascending = state.sortDir === "asc";
    $("sortDirection").textContent = ascending ? "↑" : "↓";
    $("sortDirection").setAttribute("aria-label", ascending ? "Sort descending" : "Sort ascending");
    const runs = filteredRuns();
    if (!runs.length) {
      root.innerHTML = `<div class="hud-card empty-state">No benchmark runs match your current filters.</div>`;
      return;
    }

    const groups = groupRuns(runs);
    const charts = new Map();
    const families = [];
    for (const model of state.data.model_families) {
      const cards = [];
      for (const tier of state.data.tiers) {
        const ck = chartKey(tier.id, model);
        if (!groups.has(ck)) continue;
        const sorted = sortRuns(groups.get(ck));
        if (state.activeRunId && sorted.findIndex(r => r.id === state.activeRunId) >= ROW_LIMIT) {
          state.expandedSections.add(ck);
        }
        // Keep charts and rows in sync, but measure best values over the full section.
        const visible = state.expandedSections.has(ck) ? sorted : sorted.slice(0, ROW_LIMIT);
        cards.push(renderModelCard(tier, model, sorted, visible));
        if (state.openCharts.has(ck)) charts.set(ck, visible);
      }
      if (cards.length) families.push(`<div class="model-group">${cards.join("")}</div>`);
    }
    root.innerHTML = families.join("");

    root.querySelectorAll("[data-toggle-rows]").forEach(btn => {
      btn.addEventListener("click", () => {
        const key = btn.dataset.toggleRows;
        if (state.expandedSections.has(key)) state.expandedSections.delete(key);
        else state.expandedSections.add(key);
        syncUrl(false);
        render();
        root.querySelector(`[data-toggle-rows="${CSS.escape(key)}"]`).focus({ preventScroll: true });
      });
    });

    // Bind row clicks -> drawer
    root.querySelectorAll("tr[data-id]").forEach((tr) => {
      tr.addEventListener("click", (e) => {
        if (e.target.closest("[data-explain]")) return;
        const run = state.data.runs.find((x) => x.id === tr.dataset.id);
        if (run) openDrawer(run);
      });
    });

    // Bind column header sort
    root.querySelectorAll("th.sortable").forEach((th) => {
      th.addEventListener("click", () => setSort(th.dataset.sort));
    });

    // Bind copy-link buttons on model cards
    root.querySelectorAll("[data-copy-model]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const mf = btn.dataset.copyModel;
        const tid = btn.dataset.copyTier;
        const ck = chartKey(tid, mf);
        const shareTier = tiersForModel(mf).length > 1 ? tid : "all";
        const url = buildShareUrl({ tier: shareTier, model: mf, search: "", runId: null, chart: state.chartModeByModel.get(ck) || "composite" });
        copyShareLink(url, btn);
      });
    });

    // Bind chart toggles
    root.querySelectorAll("[data-toggle-chart]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const ck = btn.dataset.toggleChart;
        const mf = btn.dataset.toggleModel;
        if (state.openCharts.has(ck)) state.openCharts.delete(ck);
        else state.openCharts.add(ck);
        if (state.model === mf) syncUrl(false);
        render();
      });
    });

    // Render any open per-model charts
    for (const [ck, visible] of charts) {
      const tabWrap = root.querySelector(`[data-chart-tabs="${CSS.escape(ck)}"]`);
      tabWrap.addEventListener("click", (e) => {
        const b = e.target.closest(".seg-btn");
        if (!b) return;
        state.chartModeByModel.set(ck, b.dataset.mode);
        if (state.model !== "all") syncUrl(false);
        render();
      });
      drawModelChart(ck, visible);
    }
  }

  /* ---------------- Per-Model SVG Charts ---------------- */

  function showTooltip(e, html) {
    const tip = $("tooltip");
    tip.innerHTML = html;
    tip.hidden = false;
    const pad = 14;
    const x = Math.min(window.innerWidth - tip.offsetWidth - pad, e.clientX + pad);
    const y = Math.min(window.innerHeight - tip.offsetHeight - pad, e.clientY + pad);
    tip.style.left = `${Math.max(pad, x)}px`;
    tip.style.top = `${Math.max(pad, y)}px`;
  }

  function hideTooltip() {
    $("tooltip").hidden = true;
  }

  function bindTooltips(container) {
    container.querySelectorAll(".chart-hit").forEach((el) => {
      el.style.cursor = "pointer";
      el.addEventListener("mousemove", (e) => showTooltip(e, el.dataset.tip));
      el.addEventListener("mouseleave", hideTooltip);
    });
  }

  function drawModelChart(ck, runs) {
    const slot = document.querySelector(`[data-chart-svg="${CSS.escape(ck)}"]`);
    const legend = document.querySelector(`[data-chart-legend="${CSS.escape(ck)}"]`);
    const caption = document.querySelector(`[data-chart-caption="${CSS.escape(ck)}"]`);
    if (!slot) return;

    const mode = state.chartModeByModel.get(ck) || "composite";
    if (mode === "composite") {
      caption.textContent = "SparkIndex 6-pillar breakdown (0–100 · 45% quality/recall/NLL + 55% per-model serving)";
      renderCompositeChart(slot, legend, runs);
    } else if (mode === "decode") {
      caption.textContent = "Median single-stream decode throughput (tok/s, higher is better)";
      renderDecodeChart(slot, legend, runs);
    } else if (mode === "prefill") {
      caption.textContent = "Cold prefill throughput across 8K–256K prompt depths (tok/s, higher is better)";
      renderLineChart(slot, legend, runs, {
        xKeys: ["8192", "32768", "65536", "131072", "262144"],
        xLabels: ["8K", "32K", "64K", "128K", "256K"],
        getVal: (r, k) => r.metrics.prefill[k]?.cold_tokens_s ?? null,
        unit: "tok/s",
        formatY: (v) => (v >= 1000 ? `${(v / 1000).toFixed(1)}K` : String(Math.round(v))),
      });
    } else if (mode === "concurrency") {
      caption.textContent = "RigMark concurrency aggregate throughput across C1–C8 (tok/s, higher is better)";
      renderLineChart(slot, legend, runs, {
        xKeys: ["1", "2", "4", "8"],
        xLabels: ["C1", "C2", "C4", "C8"],
        getVal: (r, k) => r.metrics.concurrency[k]?.aggregate_tokens_s ?? null,
        unit: "tok/s",
        formatY: (v) => String(Math.round(v)),
      });
    } else {
      caption.textContent = "Staggered C4 (4×16K cold arrivals, 1s apart) median wall time (seconds, lower is better)";
      renderC4Chart(slot, legend, runs);
    }
  }

  function shortEngineLabel(r) {
    const base = r.model_display !== r.model_family ? `${r.engine_display} (${r.model_display})` : r.engine_display;
    return base.length > 30 ? base.slice(0, 29) + "…" : base;
  }

  function nllPoints(run, key, points) {
    const missing = run.metrics.fidelity?.[key + "_delta_nll"] == null;
    return fmt(points, 1) + "/4" + (missing ? " (allowance)" : "");
  }

  function referenceInfo(run, key) {
    const reference = state.data.fidelity_anchors[run.model_display] || {};
    const ids = reference[key + "_runs"] || [];
    if (!ids.length) return "No reference";
    const note = ids.length === 1 && ids[0] === run.id ? "self only" : ids.includes(run.id) ? "includes this run" : "other runs";
    return `${fmt(reference[key + "_nll"], 4)} (${ids.length}, ${note})`;
  }

  function renderCompositeChart(container, legend, runs) {
    const sorted = [...runs].sort((a, b) => (b.composite?.total || 0) - (a.composite?.total || 0));
    const rowH = 34;
    const padL = 220;
    const padR = 76;
    const padT = 10;
    const padB = 24;
    const W = 920;
    const H = padT + sorted.length * rowH + padB;
    const plotW = W - padL - padR;

    let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="max-width:100%;display:block">`;
    for (let v = 0; v <= 100; v += 20) {
      const x = padL + (v / 100) * plotW;
      svg += `<line x1="${x}" y1="${padT}" x2="${x}" y2="${H - padB}" stroke="var(--border)" stroke-dasharray="${v === 0 ? "" : "3,4"}" />`;
      svg += `<text x="${x}" y="${H - 6}" text-anchor="middle" fill="var(--text-dim)" font-size="10.5" font-family="var(--font-mono)">${v}</text>`;
    }

    sorted.forEach((r, idx) => {
      const y0 = padT + idx * rowH;
      svg += `<text x="${padL - 12}" y="${y0 + 20}" text-anchor="end" fill="var(--text)" font-size="12" font-weight="600">${esc(shortEngineLabel(r))}</text>`;

      let cursorX = padL;
      const sub = r.composite.subscores || {};
      PILLARS.forEach((p) => {
        const val = r.composite.pillars[p.key] || 0;
        if (val <= 0) return;
        const segW = (val / 100) * plotW;
        let detail = "";
        if (p.key === "fidelity") {
          detail = `<br><span style='color:var(--text-muted)'>Needles ${fmt(sub.needles, 1)}/12 · Short ${nllPoints(r, "short", sub.fidelity_short)} · 32K ${nllPoints(r, "long_32k", sub.fidelity_32k)}</span>`;
        } else if (p.key === "prefill") {
          const spd = fmtReplaySpeedup(sub.replay_speedup);
          detail = `<br><span style='color:var(--text-muted)'>Cold ${fmt(sub.cold_prefill, 1)}/9${sub.cold_prefill_unverified ? " (unver)" : ""} · Replay ${fmt(sub.replay, 1)}/6${spd ? ` (${spd})` : ""}</span>`;
        } else if (p.key === "c4") {
          detail = sub.c4_always_thinking
            ? `<br><span style='color:var(--text-muted)'>Wall ${fmt(sub.c4_wall, 1)}/17 · Complete ${fmt(sub.c4_complete, 1)}/3</span>`
            : `<br><span style='color:var(--text-muted)'>Wall ${fmt(sub.c4_wall, 1)}/14 · Gap ${fmt(sub.c4_gap, 1)}/3 · Complete ${fmt(sub.c4_complete, 1)}/3</span>`;
        }
        const tip = `<strong>${esc(r.engine_display)}</strong>${esc(clockDetail(r))}${badgeLabel(r) ? " · " + esc(badgeLabel(r)) : ""}<br>${p.label}: <span class='mono'>${fmt(val, 1)} / ${p.max}</span>${detail}<br>Total SparkIndex: <span class='mono'>${fmt(r.composite.total, 1)}</span>`;
        svg += `<rect class="chart-hit" data-tip="${esc(tip)}" x="${cursorX.toFixed(1)}" y="${y0 + 7}" width="${Math.max(1.5, segW - 1.5).toFixed(1)}" height="16" rx="3" fill="${p.color}" opacity="0.92" />`;
        cursorX += segW;
      });

      svg += `<text x="${cursorX + 8}" y="${y0 + 19}" fill="var(--text)" font-size="11.5" font-weight="700" font-family="var(--font-mono)">${fmt(r.composite.total, 1)}</text>`;
    });

    svg += `</svg>`;
    container.innerHTML = svg;
    legend.innerHTML = PILLARS.map(
      (p) => `<span class="legend-item"><span class="legend-dot" style="background:${p.color}"></span>${p.label} (${p.max})</span>`
    ).join("");
    bindTooltips(container);
  }

  function renderDecodeChart(container, legend, runs) {
    const rowH = 40;
    const padL = 220;
    const padR = 60;
    const padT = 10;
    const padB = 24;
    const W = 920;
    const H = padT + runs.length * rowH + padB;
    const plotW = W - padL - padR;

    const maxV = Math.max(
      ...runs.flatMap((r) => [
        r.metrics.decode.code?.tokens_s || 0,
        r.metrics.decode.prose?.tokens_s || 0,
        r.metrics.decode.structured?.tokens_s || 0,
      ]),
      10
    );
    const niceMax = Math.ceil(maxV / 20) * 20;

    const workloads = [
      { key: "structured", label: "Structured", color: "#00e5ff" },
      { key: "code", label: "Code", color: "#ff9f1c" },
      { key: "prose", label: "Prose", color: "#a78bfa" },
    ];

    let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="max-width:100%;display:block">`;
    for (let i = 0; i <= 5; i++) {
      const val = (niceMax / 5) * i;
      const x = padL + (val / niceMax) * plotW;
      svg += `<line x1="${x}" y1="${padT}" x2="${x}" y2="${H - padB}" stroke="var(--border)" stroke-dasharray="${i === 0 ? "" : "3,4"}" />`;
      svg += `<text x="${x}" y="${H - 6}" text-anchor="middle" fill="var(--text-dim)" font-size="10.5" font-family="var(--font-mono)">${Math.round(val)}</text>`;
    }

    runs.forEach((r, idx) => {
      const y0 = padT + idx * rowH;
      svg += `<text x="${padL - 12}" y="${y0 + 21}" text-anchor="end" fill="var(--text)" font-size="12" font-weight="600">${esc(shortEngineLabel(r))}</text>`;
      workloads.forEach((wl, wi) => {
        const val = r.metrics.decode[wl.key]?.tokens_s;
        if (val == null) return;
        const barY = y0 + 4 + wi * 10;
        const barW = Math.max(2, (val / niceMax) * plotW);
        svg += `<rect class="chart-hit" data-tip="${esc(`<strong>${esc(r.engine_display)}</strong>${esc(clockDetail(r))}<br>${wl.label}: <span class='mono'>${fmt(val, 2)} tok/s</span>`)}" x="${padL}" y="${barY}" width="${barW}" height="8" rx="3" fill="${wl.color}" opacity="0.92" />`;
        if (wi === 1) {
          svg += `<text x="${padL + barW + 6}" y="${barY + 7}" fill="var(--text-muted)" font-size="10" font-family="var(--font-mono)">${fmt(val, 1)}</text>`;
        }
      });
    });

    svg += `</svg>`;
    container.innerHTML = svg;
    legend.innerHTML = workloads
      .map((w) => `<span class="legend-item"><span class="legend-dot" style="background:${w.color}"></span>${w.label} tok/s</span>`)
      .join("");
    bindTooltips(container);
  }

  function renderLineChart(container, legend, runs, cfg) {
    const W = 920;
    const H = 250;
    const padL = 62;
    const padR = 28;
    const padT = 16;
    const padB = 30;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;

    const allVals = runs.flatMap((r) => cfg.xKeys.map((k) => cfg.getVal(r, k))).filter((v) => v !== null);
    const maxV = Math.max(...allVals, 10);
    const niceMax = maxV > 1000 ? Math.ceil(maxV / 1000) * 1000 : Math.ceil(maxV / 50) * 50;

    const xAt = (i) => padL + (i / Math.max(1, cfg.xKeys.length - 1)) * plotW;
    const yAt = (v) => padT + plotH - (v / niceMax) * plotH;

    let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="max-width:100%;display:block">`;
    for (let i = 0; i <= 4; i++) {
      const val = (niceMax / 4) * i;
      const y = yAt(val);
      svg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="var(--border)" stroke-dasharray="${i === 0 ? "" : "3,4"}" />`;
      svg += `<text x="${padL - 8}" y="${y + 4}" text-anchor="end" fill="var(--text-dim)" font-size="10.5" font-family="var(--font-mono)">${cfg.formatY(val)}</text>`;
    }

    cfg.xLabels.forEach((lbl, i) => {
      const x = xAt(i);
      svg += `<line x1="${x}" y1="${padT}" x2="${x}" y2="${padT + plotH}" stroke="var(--border)" opacity="0.4" />`;
      svg += `<text x="${x}" y="${H - 8}" text-anchor="middle" fill="var(--text-muted)" font-size="11.5" font-family="var(--font-mono)">${lbl}</text>`;
    });

    runs.forEach((r) => {
      const pts = [];
      cfg.xKeys.forEach((k, i) => {
        const v = cfg.getVal(r, k);
        if (v !== null) pts.push({ label: cfg.xLabels[i], v, x: xAt(i), y: yAt(v) });
      });
      if (!pts.length) return;
      const c = colorFor(r);
      const d = pts.map((p, idx) => `${idx === 0 ? "M" : "L"}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
      svg += `<path d="${d}" fill="none" stroke="${c}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" opacity="0.92" />`;
      pts.forEach((p) => {
        const tip = `<strong>${esc(r.engine_display)}</strong>${esc(clockDetail(r))}${badgeLabel(r) ? " · " + esc(badgeLabel(r)) : ""}<br>${p.label}: <span class='mono'>${fmt(p.v, 1)} ${cfg.unit}</span>`;
        svg += `<circle class="chart-hit" data-tip="${esc(tip)}" cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="4.2" fill="${c}" stroke="var(--bg-elevated-solid)" stroke-width="2" />`;
      });
    });

    svg += `</svg>`;
    container.innerHTML = svg;
    legend.innerHTML = runs
      .map((r) => `<span class="legend-item"><span class="legend-dot" style="background:${colorFor(r)}"></span>${esc(shortEngineLabel(r))}</span>`)
      .join("");
    bindTooltips(container);
  }

  function renderC4Chart(container, legend, runs) {
    const valid = runs.filter((r) => r.metrics.c4?.median_wall_s != null);
    const sorted = [...valid].sort((a, b) => a.metrics.c4.median_wall_s - b.metrics.c4.median_wall_s);
    const rowH = 34;
    const padL = 220;
    const padR = 135;
    const padT = 10;
    const padB = 24;
    const W = 920;
    const H = padT + sorted.length * rowH + padB;
    const plotW = W - padL - padR;

    const maxV = Math.max(...sorted.map((r) => r.metrics.c4.median_wall_s), 10);
    const niceMax = Math.ceil(maxV / 10) * 10;

    let svg = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="max-width:100%;display:block">`;
    for (let i = 0; i <= 4; i++) {
      const val = (niceMax / 4) * i;
      const x = padL + (val / niceMax) * plotW;
      svg += `<line x1="${x}" y1="${padT}" x2="${x}" y2="${H - padB}" stroke="var(--border)" stroke-dasharray="${i === 0 ? "" : "3,4"}" />`;
      svg += `<text x="${x}" y="${H - 6}" text-anchor="middle" fill="var(--text-dim)" font-size="10.5" font-family="var(--font-mono)">${Math.round(val)}s</text>`;
    }

    sorted.forEach((r, idx) => {
      const y0 = padT + idx * rowH;
      const wall = r.metrics.c4.median_wall_s;
      const gap = r.metrics.c4.max_gap_s;
      const inc = !r.metrics.c4.all_complete;
      const c = colorFor(r);
      const barW = Math.max(4, (wall / niceMax) * plotW);

      const tip = `<strong>${esc(r.engine_display)}</strong>${esc(clockDetail(r))}<br>Median wall: <span class='mono'>${fmt(wall, 2)} s</span><br>Max visible gap: <span class='mono'>${fmt(gap, 2)} s</span>${inc ? "<br><em>Incomplete visible stream</em>" : ""}`;
      svg += `<text x="${padL - 12}" y="${y0 + 19}" text-anchor="end" fill="var(--text)" font-size="12" font-weight="600">${esc(shortEngineLabel(r))}</text>`;
      svg += `<rect class="chart-hit" data-tip="${esc(tip)}" x="${padL}" y="${y0 + 6}" width="${barW}" height="18" rx="4" fill="${c}" opacity="${inc ? "0.55" : "0.9"}" />`;
      svg += `<text x="${padL + barW + 8}" y="${y0 + 19}" fill="var(--text-muted)" font-size="11" font-family="var(--font-mono)">${fmt(wall, 2)}s${inc ? "*" : ""} <tspan fill="var(--text-dim)">(gap ${fmt(gap, 2)}s)</tspan></text>`;
    });

    svg += `</svg>`;
    container.innerHTML = svg;
    legend.innerHTML = `<span class="legend-item">Lower is better · 4×16K cold arrivals staggered 1s apart</span>`;
    bindTooltips(container);
  }

  /* ---------------- Detail Drawer ---------------- */

  function openDrawer(r, updateUrl = true) {
    const m = r.metrics;
    const app = r.appliance || {};
    state.activeRunId = r.id;
    $("drawerEyebrow").textContent = `${r.tp_tier_label} · ${r.model_family} · ${r.date} · SUITE ${r.suite}`;
    $("drawerTitle").textContent = `${r.engine_display} — ${r.model_display}`;
    $("drawerSub").textContent = `${r.hardware_short}${clockDetail(r)} · ${r.memory_range} · effort=${r.effort}`;

    const sections = [];

    const sub = r.composite.subscores || {};
    const repSpd = fmtReplaySpeedup(sub.replay_speedup);
    const c4SubTxt = sub.c4_always_thinking
      ? `C4: ${fmt(sub.c4_wall, 1)}/17 wall + ${fmt(sub.c4_complete, 1)}/3 tok`
      : `C4: ${fmt(sub.c4_wall, 1)}/14 wall + ${fmt(sub.c4_gap, 1)}/3 gap + ${fmt(sub.c4_complete, 1)}/3 comp`;
    const prefSubTxt = `Prefill: ${fmt(sub.cold_prefill, 1)}/9 cold${sub.cold_prefill_unverified ? " (unver)" : ""} + ${fmt(sub.replay, 1)}/6 replay${repSpd ? ` (${repSpd})` : ""}`;
    const fidSubTxt = `${fmt(sub.needles, 1)}/12 needles + ${nllPoints(r, "short", sub.fidelity_short)} short + ${nllPoints(r, "long_32k", sub.fidelity_32k)} 32K`;

    sections.push(`<div class="drawer-score-card">
      ${renderRingSvg(r.composite.total, colorFor(r), 74)}
      <div style="display:flex;flex-direction:column;gap:9px">
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
          ${runBadges(r)}
          ${m.cold_cache_verified ? pill(r, "cold", "Cold Cache ✓", "badge-verified-sm") : ""}
        </div>
        <div class="pillar-list">
          ${PILLARS.map(
            (p) => `<div class="pillar-mini" title="${esc(p.label)}">
            <div class="pillar-mini-k">${p.short || p.label.split(" ")[0]}</div>
            <div class="pillar-mini-v" style="color:${p.color}">${fmt(r.composite.pillars[p.key], 1)}<span style="font-size:0.64rem;color:var(--text-dim)">/${p.max}</span></div>
          </div>`
          ).join("")}
        </div>
        <div class="subscore-strip">
          <span>${esc(fidSubTxt)}</span>
          <span>${esc(c4SubTxt)}</span>
          <span>${esc(prefSubTxt)}</span>
        </div>
      </div>
    </div>`);

    {
      const source = r.precision_source?.startsWith("https://")
        ? ` <a href="${esc(r.precision_source)}" target="_blank" rel="noopener">Precision evidence</a>` : "";
      sections.push(`<div class="note-box"><strong>Serving precision</strong> · ${esc(r.precision_detail)}
        ${r.precision_note ? "<div>" + esc(r.precision_note) + "</div>" : ""}
        <a href="${receiptUrl(r, "entry.json", "precision")}" target="_blank" rel="noopener">Reviewed configuration</a>${source}</div>`);
    }

    if (r.notes || r.quality_note) {
      sections.push(`<div class="note-box">
        ${r.notes ? `<div>${esc(r.notes)}</div>` : ""}
        ${r.quality_note ? `<div style="margin-top:6px"><strong>Quality disclosure</strong> · ${esc(r.quality_note)}</div>` : ""}
      </div>`);
    }

    if (r.is_current_best === false && r.superseded_by) {
      const best = state.data.runs.find((x) => x.id === r.superseded_by);
      if (best) {
        sections.push(`<div class="superseded-banner">
          <span><strong>Historical measurement</strong> — superseded on the main list by <strong>${esc(best.engine_display)}</strong> (${fmt(best.composite?.total, 1)}).</span>
          <button class="btn btn-ghost" data-open-run="${esc(best.id)}" type="button">View current best →</button>
        </div>`);
      }
    }

    const links = [
      `<button id="drawerCopyLink" class="btn btn-ghost share-link-btn" type="button">Copy Run Link ↗</button>`,
    ];
    if (r.card_url) links.push(`<a class="btn btn-ghost" href="${esc(r.card_url)}" target="_blank" rel="noopener">View Scorecard (CARD.md) ↗</a>`);
    if (r.source_url) links.push(`<a class="btn btn-ghost" href="${esc(r.source_url)}" target="_blank" rel="noopener">Source Repo &amp; Receipts ↗</a>`);
    links.push(`<a class="btn btn-ghost" href="${receiptUrl(r, "result.json")}" target="_blank" rel="noopener">Raw result.json ↗</a>`);
    sections.push(`<div class="drawer-links">${links.join("")}</div>`);

    const pkgRuns = packageHistoryFor(r);
    if (pkgRuns.length > 1) {
      sections.push(`<div class="drawer-section">
        <h3>Package Version History (${pkgRuns.length} recorded measurements)</h3>
        <table class="sub-table">
          <thead><tr><th>Date</th><th>Version</th><th class="num">SparkIndex</th><th class="num">Quality</th><th class="num">Code</th><th class="num">C8 Agg</th><th>Status</th></tr></thead>
          <tbody>
            ${pkgRuns
              .map((pr) => {
                const isThis = pr.id === r.id;
                const isBest = pr.is_current_best !== false;
                const stBadge = isBest
                  ? pill(pr, "history", isThis ? "Current · Viewing" : "Current best", "badge badge-pass")
                  : pill(pr, "history", isThis ? "Viewing" : "Historical", `badge ${isThis ? "badge-history" : "badge-archived"}`);
                return `<tr class="history-row-clickable ${isThis ? "history-row-current" : ""}" data-open-run="${esc(pr.id)}">
                  <td class="mono">${esc(pr.date)}</td>
                  <td>${esc(pr.engine_display)} ${runBadges(pr)}
                    ${gpuClock(pr) ? `<div class="metric-sub">${esc(pr.hardware_short)} · ${esc(gpuClock(pr))}</div>` : ""}
                  </td>
                  <td class="num mono">${fmt(pr.composite?.total, 1)}</td>
                  <td class="num">${pr.metrics.quality.passed}/${pr.metrics.quality.total}</td>
                  <td class="num">${fmt(pr.metrics.decode.code?.tokens_s, 1)}</td>
                  <td class="num">${fmt(pr.metrics.concurrency["8"]?.aggregate_tokens_s, 1)}</td>
                  <td>${stBadge}</td>
                </tr>`;
              })
              .join("")}
          </tbody>
        </table>
      </div>`);
    }

    if (m.quality.tasks.length) {
      sections.push(`<div class="drawer-section">
        ${m.quality.has_footnote ? `<p>Raw artefacts ${m.quality.raw_passed}/${m.quality.total} · <a href="${receiptUrl(r, "quality_review.json")}">Reviewed checks</a></p>` : ""}
        <h3>RigMark Quality (${m.quality.passed}/${m.quality.total}${m.quality.has_footnote ? "*" : ""} passed · ${fmt(m.quality.total_wall_s, 1)} s total)</h3>
        <table class="sub-table">
          <thead><tr><th>Task</th><th>Passed</th><th>Finished</th><th class="num">Seconds</th><th class="num">Output tokens</th></tr></thead>
          <tbody>
            ${m.quality.tasks
              .map(
                (t) => `<tr>
              <td class="mono">${esc(t.task)}</td>
              <td>${pill(r, "quality", (t.passed ? "Pass" : "Fail") + (t.raw_passed !== t.passed ? "*" : ""), `badge ${t.passed ? "badge-pass" : "badge-fail"}`, "", t.task)}</td>
              <td>${t.finished ? "Yes" : esc(t.failure || "No")}</td>
              <td class="num">${fmt(t.wall_s, 2)}</td>
              <td class="num">${fmtInt(t.tokens)}</td>
            </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>`);
    }

    if (m.needles && m.needles.depths) {
      const nKeys = Object.keys(m.needles.depths).sort((a, b) => Number(a) - Number(b));
      sections.push(`<div class="drawer-section">
        <h3>Long-Context 2-Hop Needles (${m.needles.passed}/${m.needles.total} passed · ${fmt(m.needles.wall_s, 1)} s)</h3>
        <table class="sub-table">
          <thead><tr><th class="num">Target Depth</th><th class="num">Prompt Tokens</th><th>Passed</th><th class="num">Seconds</th></tr></thead>
          <tbody>
            ${nKeys
              .map((k) => {
                const d = m.needles.depths[k];
                if (d.skip) {
                  return `<tr><td class="num">${fmtInt(k)}</td><td colspan="3" style="color:var(--text-dim)">Skipped: ${esc(d.skip)}</td></tr>`;
                }
                const cls = d.passed === d.total ? "badge-pass" : d.passed > 0 ? "badge-partial" : "badge-fail";
                return `<tr>
                  <td class="num">${fmtInt(k)}</td>
                  <td class="num">${fmtInt(d.prompt_tokens_median)}</td>
                  <td>${pill(r, "needles", `${d.passed}/${d.total}`, `badge ${cls}`, "", fmtInt(k) + " tokens")}</td>
                  <td class="num">${fmt(d.wall_s, 1)}</td>
                </tr>`;
              })
              .join("")}
          </tbody>
        </table>
      </div>`);
    }

    if (!m.fidelity) {
      sections.push('<div class="note-box">Prompt NLL was not reported. Both buckets receive the 1.8-point allowance.</div>');
    }
    if (m.fidelity) {
      const f = m.fidelity;
      if (f.supported) {
        const lRow = f.long_32k_status === "verified"
          ? `<tr>
              <td>Long 32K (codebase)</td>
              <td class="num">${fmtInt(f.long_32k_tokens)}</td>
              <td class="num">${fmt(f.long_32k_nll, 4)}</td>
              <td class="num">${fmt(f.long_32k_ppl, 3)}</td>
              <td class="num">${fmtSigned(f.long_32k_delta_nll, 4)}</td>
              <td>${pill(r, "nll", f.long_32k_non_finite ? `${f.long_32k_non_finite} nonfinite` : "Measured", "badge badge-neutral", "", "32K")}</td>
            </tr>`
          : `<tr>
              <td>Long 32K (codebase)</td>
              <td colspan="4" style="color:var(--text-dim)">${esc(f.long_32k_note || f.long_32k_status)}</td>
              <td>${pill(r, "nll", f.long_32k_status, "badge badge-partial", "", "32K")}</td>
            </tr>`;
        sections.push(`<div class="drawer-section">
          <h3>Prompt NLL (API: <code>${esc(f.api_mode)}</code> · corpus <code>${esc(f.corpus_sha256)}</code>)</h3>
          <p>Historical references · short ${referenceInfo(r, "short")} · 32K ${referenceInfo(r, "long_32k")}. A lower NLL earns no extra points. Prompt scoring may use different kernels from generation.</p>
          <table class="sub-table">
            <thead><tr><th>Bucket</th><th class="num">Scored Tokens</th><th class="num">Mean NLL</th><th class="num">PPL</th><th class="num">ΔNLL vs Ref</th><th>Status</th></tr></thead>
            <tbody>
              <tr>
                <td>Short mixed (46 chunks)</td>
                <td class="num">${fmtInt(f.short_tokens)}</td>
                <td class="num">${fmt(f.short_nll, 4)}</td>
                <td class="num">${fmt(f.short_ppl, 3)}</td>
                <td class="num">${fmtSigned(f.short_delta_nll, 4)}</td>
                <td>${pill(r, "nll", f.short_non_finite ? `${f.short_non_finite} nonfinite` : "Measured", "badge badge-neutral", "", "Short")}</td>
              </tr>
              ${lRow}
            </tbody>
          </table>
        </div>`);
      } else {
        sections.push(`<div class="drawer-section">
          <h3>Prompt NLL</h3>
          <div class="note-box">Prompt logprobs unavailable on this endpoint (1.8 points per missing bucket): <code>${esc(f.reason || "unsupported")}</code></div>
        </div>`);
      }
    }

    const decRows = ["code", "prose", "structured"].filter((k) => m.decode[k]);
    if (decRows.length) {
      sections.push(`<div class="drawer-section">
        <h3>RigMark Decode (median of 5 samples)</h3>
        <table class="sub-table">
          <thead><tr><th>Workload</th><th class="num">Tok/s</th><th class="num">Last output (s)</th><th class="num">Median tokens</th><th class="num">Gates</th></tr></thead>
          <tbody>
            ${decRows
              .map((k) => {
                const d = m.decode[k];
                return `<tr>
                  <td>${k}</td>
                  <td class="num">${fmt(d.tokens_s, 2)}</td>
                  <td class="num">${fmt(d.last_s, 2)}</td>
                  <td class="num">${fmtInt(d.output_tokens)}</td>
                  <td class="num">${d.gate_passed}/${d.gate_total}</td>
                </tr>`;
              })
              .join("")}
          </tbody>
        </table>
      </div>`);
    }

    const pfKeys = Object.keys(m.prefill).sort((a, b) => Number(a) - Number(b));
    if (pfKeys.length) {
      sections.push(`<div class="drawer-section">
        <h3>RigMark Prefill (Cold vs Immediate Replay)</h3>
        <table class="sub-table">
          <thead><tr><th class="num">Prompt</th><th class="num">Cold TTFT (s)</th><th class="num">Cold tok/s</th><th class="num">Replay TTFT (s)</th><th class="num">Replay tok/s</th><th>Cold cache</th></tr></thead>
          <tbody>
            ${pfKeys
              .map((k) => {
                const p = m.prefill[k];
                if (p.skip) {
                  return `<tr><td class="num">${fmtInt(k)}</td><td colspan="5" style="color:var(--text-dim)">Skipped: ${esc(p.skip)}</td></tr>`;
                }
                return `<tr>
                  <td class="num">${fmtInt(k)}</td>
                  <td class="num">${fmt(p.cold_ttft_s, 2)}</td>
                  <td class="num">${fmt(p.cold_tokens_s, 1)}</td>
                  <td class="num">${fmt(p.replay_ttft_s, 3)}</td>
                  <td class="num">${fmtInt(p.replay_tokens_s)}</td>
                  <td>${p.cold_cache_verified ? pill(r, "cold", "0 cached ✓", "badge-verified-sm", "", fmtInt(k) + " tokens") : pill(r, "unverified", "unverified", "badge badge-partial", "", fmtInt(k) + " tokens")}</td>
                </tr>`;
              })
              .join("")}
          </tbody>
        </table>
      </div>`);
    } else if (r.errors?.prefill) {
      sections.push(`<div class="drawer-section">
        <h3>RigMark Prefill</h3>
        <div class="note-box">Harness error on prefill lane: <code>${esc(r.errors.prefill)}</code></div>
      </div>`);
    }

    if (m.c4?.rounds?.length) {
      sections.push(`<div class="drawer-section">
        <h3>Staggered C4 (4×16K arrivals, 1s apart · median ${fmt(m.c4.median_wall_s, 2)} s)</h3>
        <table class="sub-table">
          <thead><tr><th>Round</th><th class="num">Wall (s)</th><th>Stream TTFTs (s)</th><th class="num">Max gap (s)</th><th>Complete</th></tr></thead>
          <tbody>
            ${m.c4.rounds
              .map(
                (rd) => `<tr>
              <td class="mono">${esc(rd.round)}</td>
              <td class="num">${fmt(rd.wall_s, 2)}</td>
              <td class="mono">${rd.ttfts_s.map((t) => fmt(t, 2)).join(", ")}</td>
              <td class="num">${fmt(rd.max_gap_s, 2)}</td>
              <td>${pill(r, "c4", rd.complete ? "4/4" : "Partial", `badge ${rd.complete ? "badge-pass" : "badge-partial"}`, "", rd.round)}</td>
            </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>`);
    }

    const concKeys = Object.keys(m.concurrency).sort((a, b) => Number(a) - Number(b));
    if (concKeys.length) {
      sections.push(`<div class="drawer-section">
        <h3>RigMark Concurrency (short code, 256 out, median of 3 rounds)</h3>
        <table class="sub-table">
          <thead><tr><th class="num">Requests</th><th class="num">Aggregate tok/s</th><th class="num">Per-stream tok/s</th><th class="num">Per-stream TTFT (s)</th></tr></thead>
          <tbody>
            ${concKeys
              .map((k) => {
                const c = m.concurrency[k];
                return `<tr>
                  <td class="num">C${esc(k)}</td>
                  <td class="num">${fmt(c.aggregate_tokens_s, 2)}</td>
                  <td class="num">${fmt(c.stream_tokens_s, 2)}</td>
                  <td class="num">${fmt(c.stream_ttft_s, 2)}</td>
                </tr>`;
              })
              .join("")}
          </tbody>
        </table>
      </div>`);
    }

    const metaFields = [
      ["Hardware", app.hardware],
      ["GPU clock", gpuClock(r)],
      ["Topology", app.topology],
      ["Model Checkpoint", app.model],
      ["Model Revision", app.model_revision],
      ["Context Limit", app.context_limit ? fmtInt(app.context_limit) : null],
      ["Target KV", r.precision.kv.toUpperCase()],
      ["Original KV declaration", app.kv_cache_dtype],
      ["Serving Engine", app.serving_engine, true],
      ["Serving Image", app.serving_image, true],
      ["Quantisation", app.quantisation, true],
      ["Drafter / Speculation", app.drafter, true],
      ["Scheduler / Profile", app.scheduler, true],
    ].filter(([, v]) => v);

    sections.push(`<div class="drawer-section">
      <h3>Hardware &amp; Serving Stack Disclosure</h3>
      <div class="meta-grid">
        ${metaFields
          .map(
            ([k, v, full]) => `<div class="meta-item ${full ? "full" : ""}">
          <div class="meta-k">${esc(k)}</div>
          <div class="meta-v">${esc(v)}</div>
        </div>`
          )
          .join("")}
      </div>
    </div>`);

    $("drawerBody").innerHTML = sections.join("");
    $("drawerBody").querySelectorAll("[data-open-run]").forEach((el) => {
      el.addEventListener("click", (e) => {
        if (e.target.closest("[data-explain]")) return;
        const nextRun = state.data.runs.find((x) => x.id === el.dataset.openRun);
        if (nextRun && nextRun.id !== r.id) openDrawer(nextRun, true);
      });
    });
    const copyBtn = $("drawerCopyLink");
    if (copyBtn) {
      copyBtn.addEventListener("click", () => {
        const url = buildShareUrl({ tier: "all", model: r.model_family, search: "", runId: r.id });
        copyShareLink(url, copyBtn);
      });
    }
    $("drawerBackdrop").hidden = false;
    $("detailDrawer").classList.add("open");
    $("detailDrawer").setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
    if (updateUrl) syncUrl(true);
    else updateDocumentTitle();
  }

  function closeDrawer(updateUrl = true) {
    const hadRun = Boolean(state.activeRunId);
    state.activeRunId = null;
    $("detailDrawer").classList.remove("open");
    $("detailDrawer").setAttribute("aria-hidden", "true");
    $("drawerBackdrop").hidden = true;
    document.body.style.overflow = "";
    if (updateUrl && hadRun) syncUrl(true);
    else updateDocumentTitle();
  }

  function openAboutModal(scrollToSubmit = false) {
    $("modalBackdrop").hidden = false;
    $("aboutModal").hidden = false;
    document.body.style.overflow = "hidden";
    if (scrollToSubmit) {
      $("modalSubmitSection").scrollIntoView({ behavior: "smooth" });
    }
  }

  function closeAboutModal() {
    $("aboutModal").hidden = true;
    $("modalBackdrop").hidden = true;
    document.body.style.overflow = "";
  }

  function initTheme() {
    const saved = localStorage.getItem("smb-theme");
    if (saved === "light" || saved === "dark") {
      document.documentElement.dataset.theme = saved;
    }
    $("themeToggle").addEventListener("click", () => {
      const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      localStorage.setItem("smb-theme", next);
    });
  }

  async function boot() {
    initTheme();
    $("drawerClose").addEventListener("click", () => closeDrawer(true));
    $("drawerBackdrop").addEventListener("click", () => closeDrawer(true));
    $("openAboutBtn").addEventListener("click", () => openAboutModal(false));
    $("footerAboutBtn").addEventListener("click", () => openAboutModal(false));
    $("openSubmitBtn").addEventListener("click", () => openAboutModal(true));
    $("modalClose").addEventListener("click", closeAboutModal);
    $("modalBackdrop").addEventListener("click", closeAboutModal);
    const brandLink = document.querySelector(".brand");
    if (brandLink) {
      brandLink.addEventListener("click", (e) => {
        if (!state.data) return;
        e.preventDefault();
        state.tier = "all";
        state.model = "all";
        state.fidelity = "all";
        state.hardware = "all";
        state.search = "";
        state.sortKey = "composite";
        state.sortDir = "desc";
        state.showHistory = false;
        state.expandedSections.clear();
        state.openCharts.clear();
        state.chartModeByModel.clear();
        closeDrawer(false);
        syncToolbarControls();
        syncUrl(true);
        render();
      });
    }
    document.addEventListener("click", (e) => {
      const button = e.target.closest("button[data-explain]");
      if (button) showExplanation(button);
    });
    $("tagClose").addEventListener("click", () => $("tagDialog").close());
    $("tagDialog").addEventListener("click", (e) => {
      if (e.target === $("tagDialog")) $("tagDialog").close();
    });
    document.addEventListener("keydown", (e) => {
      if ($("tagDialog").open) return;
      if (e.key === "Escape") {
        closeDrawer(true);
        closeAboutModal();
      }
    });

    try {
      const res = await fetch("data/leaderboard.json?v=8.1", { cache: "no-cache" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      state.data = await res.json();
      state.data.model_families.sort(naturalOrder.compare);
      state.data.tiers.sort((a, b) => naturalOrder.compare(a.id, b.id));
      state.standings = sparkIndexStandings(state.data.runs);
      assignColors(state.data.runs);
      applyUrlParams();
      initToolbar();
      render();
      if (state.activeRunId) {
        const target = state.data.runs.find((x) => x.id === state.activeRunId);
        if (target) openDrawer(target, false);
      }
      window.addEventListener("popstate", () => {
        applyUrlParams();
        syncToolbarControls();
        render();
        if (state.activeRunId) {
          const target = state.data.runs.find((x) => x.id === state.activeRunId);
          if (target) openDrawer(target, false);
        } else {
          closeDrawer(false);
        }
      });
    } catch (err) {
      $("leaderboardRoot").innerHTML = `<div class="hud-card empty-state" style="color:var(--red)">Failed to load leaderboard data: ${esc(err.message)}</div>`;
    }
  }

  boot();
})();
