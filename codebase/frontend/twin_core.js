// PIE Sim Twin — core: state, run registry, dispatch and events.
// Read-only: every number comes from /api/twin/*; nothing is recomputed here.
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const C = TW.C;
  const state = {
    runs: [], selectedId: null, detail: null, view: "overview",
    search: "", cache: new Map(), evidence: null, compare: false,
    adoptionLog: true, bottleneckLog: true, bottleneckParam: null,
    year: 0, playTimer: null, renderSeq: 0,
  };
  const BINDER = {
    materials: C.cyan, land: C.amber, energy: C.violet, capital: C.mint,
    finance: C.pink, demand: C.blue, labor: C.red, coordination: C.dim,
  };
  const MODEL_VIEW = {
    aggregate_bottleneck: "bottleneck",
    futuristic_adoption_sweep: "adoption",
    transformation: "transformation",
  };
  const MODEL_LABEL = {
    aggregate_bottleneck: "Bottleneck",
    futuristic_adoption_sweep: "Adoption",
    transformation: "Transformation",
  };
  const esc = TW.esc;
  const bColor = (n) => BINDER[n] || C.cyan;

  async function api(url) {
    const res = await fetch(url, { cache: "no-store" });
    let data = null;
    try { data = await res.json(); } catch (_) { /* keep null */ }
    if (!res.ok || !data || data.ok === false) {
      throw new Error((data && data.error) || `HTTP ${res.status}`);
    }
    return data;
  }

  async function apiSoft(url) {
    try {
      const res = await fetch(url, { cache: "no-store" });
      const data = await res.json().catch(() => null);
      return data || { ok: false, error: `HTTP ${res.status}` };
    } catch (e) { return { ok: false, error: e.message }; }
  }

  function notice(msg, bad) {
    const el = $("notice");
    el.hidden = false;
    el.textContent = msg;
    el.style.borderColor = bad === false ? "var(--line-2)" : "";
    el.style.color = bad === false ? "var(--muted)" : "";
    clearTimeout(notice.t);
    notice.t = setTimeout(() => { el.hidden = true; }, 6000);
  }

  function kpi(k, v, s) {
    return `<div class="kpi"><div class="k">${esc(k)}</div>
      <div class="v">${v}</div><div class="s">${esc(s || "")}</div></div>`;
  }

  function card(title, sub, body, cls, tools) {
    return `<div class="card ${cls || "span-6"}">
      <div class="card-head"><div><h2>${esc(title)}</h2>
      ${sub ? `<div class="sub">${esc(sub)}</div>` : ""}</div>
      <div class="tools">${tools || ""}</div></div>${body}</div>`;
  }

  function empty(title, sub) {
    return `<div class="empty"><b>${esc(title)}</b>${esc(sub || "")}</div>`;
  }

  async function loadRuns() {
    const data = await api("/api/twin/runs");
    const seen = new Set();
    state.runs = (data.items || []).filter((r) => {
      const key = `${r.model}|${r.title}|${r.subtitle}`;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  }

  async function detail(id) {
    if (state.cache.has(id)) return state.cache.get(id);
    const data = await api(`/api/twin/runs/${encodeURIComponent(id)}`);
    state.cache.set(id, data.run);
    return data.run;
  }

  function statChips(r) {
    const s = r.stats || {};
    const chips = [];
    if (r.model === "transformation") {
      chips.push(`×${TW.compact(s.multiple)}`, `adopt ${TW.pct(s.adoption, 0)}`,
        s.sustainable ? "sustainable" : "fragile");
    } else if (r.model === "futuristic_adoption_sweep") {
      chips.push(`max ×${TW.compact(s.multiple)}`, `${s.adoption} pts`,
        `${s.transitions} transitions`);
    } else {
      chips.push(`${TW.num(s.scenarios, 0)} scen`,
        `sust ${TW.pct(s.sustainable)}`, `dual ${TW.pct(s.dual_100x)}`);
    }
    return chips.map((c) => `<span>${esc(c)}</span>`).join("");
  }

  function renderRunList() {
    const q = state.search.trim().toLowerCase();
    const items = state.runs.filter((r) => !q ||
      `${r.id} ${r.title} ${r.subtitle} ${r.model}`.toLowerCase().includes(q));
    $("run-list").innerHTML = items.length ? items.map((r) => `
      <button class="run-item ${r.id === state.selectedId ? "active" : ""}" data-run="${esc(r.id)}">
        <span class="rt"><span class="dot ${r.claim === "HYPOTHESIS" ? "hyp" : ""}"></span>${esc(r.title)}</span>
        <span class="rs">${esc(r.subtitle)}</span>
        <span class="rstat">${statChips(r)}</span>
      </button>`).join("") :
      `<div class="empty" style="padding:18px"><b>No runs match</b>Try another filter.</div>`;
  }

  function navCount(view) {
    if (view === "overview") return state.runs.length;
    return state.runs.filter((r) => MODEL_VIEW[r.model] === view).length;
  }

  function renderNav() {
    document.querySelectorAll("#nav button[data-view]").forEach((b) => {
      b.classList.toggle("active", b.dataset.view === state.view);
      const c = b.querySelector(".count");
      if (c) c.textContent = b.dataset.view === "evidence" ? "·" :
        navCount(b.dataset.view);
    });
  }

  function defaultView(run) {
    return MODEL_VIEW[run && run.model] || "overview";
  }

  function writeHash() {
    const p = new URLSearchParams();
    if (state.selectedId) p.set("run", state.selectedId);
    p.set("view", state.view);
    history.replaceState(null, "", `#${p.toString()}`);
  }

  function readHash() {
    const p = new URLSearchParams(location.hash.slice(1));
    return { run: p.get("run"), view: p.get("view") };
  }

  async function selectRun(id, view) {
    try {
      const d = await detail(id);
      if (state.playTimer) { clearInterval(state.playTimer); state.playTimer = null; }
      state.selectedId = id;
      state.detail = d;
      state.view = view || defaultView(d.config);
      state.compare = false;
      state.year = 0;
      render();
      writeHash();
    } catch (e) {
      notice(`Run unavailable: ${e.message}`, true);
    }
  }

  function setView(view) {
    state.view = view;
    render();
    writeHash();
  }

  function runTitle(d) {
    const c = d.config || {}, s = d.summary || {};
    if (c.model === "transformation") {
      const city = s.city || c.city || "model";
      return `${String(city).charAt(0).toUpperCase() + String(city).slice(1)} transformation`;
    }
    if (c.model === "futuristic_adoption_sweep") return "Adoption sweep";
    return "Bottleneck sweep";
  }

  function render() {
    const renderSeq = ++state.renderSeq;
    if (state.playTimer && state.view !== "transformation") {
      clearInterval(state.playTimer);
      state.playTimer = null;
    }
    renderNav();
    renderRunList();
    const d = state.detail;
    const claim = d ? d.claim : null;
    const badge = $("claim-badge");
    badge.className = "badge" + (claim === "HYPOTHESIS" ? " hyp" :
      (claim ? "" : " muted"));
    badge.textContent = claim || "LIVE ARTIFACTS";
    const heads = {
      overview: ["SIM TWIN / OVERVIEW", "City systems at a glance",
        "Stored simulation artifacts, read-only. Select a run to inspect its curves."],
      adoption: ["SIM TWIN / ADOPTION", "Adoption sweep",
        "Output and growth across the adoption grid. Jumps are logged transitions, not forecasts."],
      transformation: ["SIM TWIN / TRANSFORMATION", "City transition path",
        "Legacy-to-futuristic capital, displaced workers, stranded assets and transition finance."],
      bottleneck: ["SIM TWIN / BOTTLENECK", "Constraint envelope",
        "5,000-scenario hypothesis sweep. Binders and dual-target shares come from the run summary."],
      evidence: ["SIM TWIN / EVIDENCE", "Calibration & findings",
        "Read-only anchors, leverage verdicts and kernel findings. Missing data stays missing."],
    };
    const h = heads[state.view] || heads.overview;
    $("eyebrow").textContent = h[0];
    $("page-title").textContent = ["overview", "evidence"].includes(state.view) ? h[1] :
      (d ? runTitle(d) : h[1]);
    $("page-sub").textContent = h[2];
    $("foot-run").textContent = d ? `run ${d.id}` : `${state.runs.length} stored runs`;
    $("view").innerHTML = state.view === "overview" ? APP.overviewHTML() :
      state.view === "evidence" ? APP.evidenceHTML() :
      !d ? empty("Select a run first", "Pick an artifact from the left rail.") :
      state.view === "adoption" ? APP.adoptionHTML(d) :
      state.view === "transformation" ? APP.transformationHTML(d) :
      APP.bottleneckHTML(d);
    bindView();
    if (state.view === "overview") APP.overviewCharts(renderSeq);
    if (state.view === "adoption" && d) APP.adoptionCharts(d);
    if (state.view === "transformation" && d) APP.transformationCharts(renderSeq);
    if (state.view === "bottleneck" && d) APP.bottleneckCharts(d);
    if (state.view === "evidence") APP.evidenceLoad(renderSeq);
  }

  function bindView() {
    $("view").querySelectorAll("[data-run]").forEach((el) => {
      el.addEventListener("click", () => selectRun(el.dataset.run));
    });
    $("view").querySelectorAll("[data-log]").forEach((el) => {
      el.addEventListener("click", () => {
        const on = el.dataset.log === "1";
        if (state.view === "bottleneck") state.bottleneckLog = on;
        else state.adoptionLog = on;
        render();
      });
    });
    const cmp = $("view").querySelector('[data-act="compare"]');
    if (cmp) cmp.addEventListener("click", () => {
      state.compare = !state.compare;
      render();
    });
    const play = $("view").querySelector('[data-act="play"]');
    if (play) play.addEventListener("click", togglePlay);
    const range = $("year-range");
    if (range) range.addEventListener("input", (e) => APP.setYear(e.target.value));
    const sel = $("bn-param");
    if (sel) sel.addEventListener("change", (e) => {
      state.bottleneckParam = e.target.value;
      APP.scatterBottleneck(state.detail);
    });
  }

  function togglePlay() {
    const btn = $("play-btn");
    if (state.playTimer) {
      clearInterval(state.playTimer);
      state.playTimer = null;
      if (btn) btn.textContent = "▶ play";
      return;
    }
    if (btn) btn.textContent = "❚❚ pause";
    const rows = (state.detail && state.detail.summary && state.detail.summary.rows) || [];
    state.playTimer = setInterval(() => {
      if (!rows.length) return;
      const next = (state.year + 1) % rows.length;
      const r = $("year-range");
      if (r) r.value = next;
      APP.setYear(next);
    }, 180);
  }

  const APP = {
    state, C, BINDER, MODEL_LABEL, esc, bColor, api, apiSoft, notice, kpi, card,
    empty, detail, runTitle, render, renderRunList, setView, selectRun,
  };
  window.APP = APP;

  function init() {
    $("refresh").addEventListener("click", async () => {
      state.cache.clear();
      state.evidence = null;
      try {
        await loadRuns();
        if (state.selectedId) state.detail = await detail(state.selectedId);
        render();
        notice("Artifacts refreshed", false);
      } catch (e) { notice(e.message, true); }
    });
    $("run-search").addEventListener("input", (e) => {
      state.search = e.target.value;
      renderRunList();
    });
    $("run-list").addEventListener("click", (e) => {
      const el = e.target.closest("[data-run]");
      if (el) selectRun(el.dataset.run);
    });
    $("nav").addEventListener("click", (e) => {
      const b = e.target.closest("button[data-view]");
      if (b) setView(b.dataset.view);
    });
    (async function boot() {
      try {
        await loadRuns();
        const h = readHash();
        if (h.run) {
          await selectRun(h.run, h.view || undefined);
        } else {
          state.view = h.view && ["overview", "evidence"].includes(h.view) ? h.view : "overview";
          render();
        }
      } catch (e) {
        notice(`Could not load runs: ${e.message}`, true);
        render();
      }
    })();
  }

  if (document.readyState === "complete") init();
  else window.addEventListener("load", init);
})();
