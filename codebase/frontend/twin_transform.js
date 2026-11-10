// PIE Sim Twin — transformation view: transition path, pressure and timeline.
(function () {
  "use strict";
  const A = window.APP;
  const $ = (id) => document.getElementById(id);
  const { state, C, esc, kpi, card, empty, detail, notice, bColor } = A;

  function transformationHTML(d) {
    const s = d.summary || {};
    const rows = s.rows || [];
    const start = s.city_start || {};
    const policy = s.policy || {};
    const last = rows[rows.length - 1] || {};
    const idx = Math.min(state.year, Math.max(0, rows.length - 1));
    const cfg = d.config || {};
    const horizon = (cfg.config && cfg.config.horizon_years) || rows.length - 1;
    const unempZero = rows.every((r) => !+r.unemployment_rate);
    return `<div class="kpis">
      ${kpi("Final multiple", `×${TW.compact(s.final_multiple)}`, `${rows.length} checkpoints`)}
      ${kpi("Adoption", TW.pct(s.final_adoption, 0), "futuristic capital share")}
      ${kpi("Population", TW.compact(last.population), `${TW.pct((s.final_population / (start.population || 1)) - 1)} vs start`)}
      ${kpi("Stranded assets", TW.compact(s.final_stranded_assets), "written-down legacy")}
      ${kpi("Transition debt", TW.compact(s.final_transition_debt), "capped finance stock")}
    </div>
    <div class="grid">
      ${card("City start state", "Vault when present, else the model city",
        `<div class="chips">
          <span class="chip">population ${TW.compact(start.population)}</span>
          <span class="chip">truth ${esc(start.population_truth || "—")}</span>
          <span class="chip">source ${esc(start.population_source || "—")}</span>
          <span class="chip">policy ${esc(policy.name || policy || "—")}</span>
          <span class="chip">${esc(horizon)} yr</span>
          <span class="chip">seed ${esc(d.meta && d.meta.seed)}</span>
          ${Object.entries(start.fields || {}).map(([k, v]) => `<span class="chip">${esc(k)} ${TW.compact(v)}</span>`).join("")}
        </div><div class="sub" style="margin-top:9px;color:var(--dim);font:10px var(--mono)">
          ${esc(start.note || "")} · cities are population-scaled model cities, not forecasts
        </div>`, "span-4",
        `<button class="btn small ${state.compare ? "primary" : ""}" data-act="compare">
          ${state.compare ? "Comparing" : "Compare paths"}</button>`)}
      ${card("Output path", "Multiple vs year · hover for values",
        `<div class="controls"><span class="seg">
          <button data-log="1" class="${state.adoptionLog ? "on" : ""}">log</button>
          <button data-log="0" class="${state.adoptionLog ? "" : "on"}">linear</button></span></div>
          <div class="chart" id="tr-mult"></div>`, "span-8")}
      ${card("Adoption & unemployment", unempZero ? "Unemployment stays 0 in this path" : "Capital transition vs displaced workers",
        `<div class="chart" id="tr-labour"></div>`, "span-6")}
      ${card("Transition pressure", "Debt and stranded assets",
        `<div class="chart" id="tr-pressure"></div>`, "span-6")}
      ${card("Timeline", "Scrub the path",
        `<div class="controls"><button class="btn small" data-act="play" id="play-btn">▶ play</button>
          <span class="chip" id="year-label">year ${idx}</span></div>
        <input type="range" id="year-range" min="0" max="${Math.max(0, rows.length - 1)}" value="${idx}" step="1">
        <div class="snapshot" id="snap"></div>`, "span-7")}
      ${card("Binder changes", "Where the binding constraint flips", binderChanges(rows), "span-5")}
    </div>`;
  }

  function binderChanges(rows) {
    const out = [];
    rows.forEach((r, i) => {
      if (i && r.binder !== rows[i - 1].binder) out.push(r);
    });
    if (!out.length) return empty("No binder changes", "One constraint binds throughout.");
    return `<div class="timeline">` + out.slice(0, 10).map((r) => `
      <div class="t-item"><span class="t-dot" style="background:${bColor(r.binder)}"></span>
        <div class="t-main"><strong>year ${TW.num(r.year, 0)}</strong> · ${esc(r.binder)}
        <div class="t-sub">×${TW.compact(r.multiple)} · adopt ${TW.pct(r.adoption, 0)}
        · unemp ${TW.pct(r.unemployment_rate)}</div></div></div>`).join("") + `</div>`;
  }

  function snapHTML(rows, idx) {
    const r = rows[Math.min(idx, rows.length - 1)] || {};
    return [
      ["year", TW.num(r.year, 0)], ["multiple", "×" + TW.compact(r.multiple)],
      ["population", TW.compact(r.population)], ["adoption", TW.pct(r.adoption)],
      ["unemployment", TW.pct(r.unemployment_rate)], ["stranded", TW.compact(r.stranded_assets)],
      ["debt", TW.compact(r.transition_debt)], ["binder", r.binder || "—"],
    ].map(([k, v]) => `<div><div class="sk">${esc(k)}</div><div class="sv">${esc(v)}</div></div>`).join("");
  }

  async function transformationCharts(token) {
    const d = state.detail, s = d.summary || {}, rows = s.rows || [];
    if (!rows.length || !$("tr-mult")) return;
    const idx = Math.min(state.year, rows.length - 1);
    $("snap").innerHTML = snapHTML(rows, idx);
    const xFmt = (v) => "yr " + Math.round(+v);
    if (state.compare) {
      const runs = state.runs.filter((r) => r.model === "transformation");
      try {
        const details = await Promise.all(runs.map((r) => detail(r.id)));
        if (state.renderSeq !== token || !$("tr-mult")) return;
        const colors = [C.mint, C.cyan, C.amber, C.pink, C.violet];
        TW.line($("tr-mult"), {
          series: details.map((x, i) => ({
            name: (x.summary.city || "model") + " · " + (x.summary.policy && x.summary.policy.name || "policy"),
            color: colors[i % colors.length],
            values: (x.summary.rows || []).map((r) => [r.year, r.multiple]),
          })), height: 300, logY: state.adoptionLog, xFormat: xFmt,
          yFormat: (v) => "×" + TW.compact(v),
        });
      } catch (e) { notice(`Compare unavailable: ${e.message}`, true); }
    } else {
      TW.line($("tr-mult"), {
        series: [{ name: "Multiple", color: C.cyan,
          values: rows.map((r) => [r.year, r.multiple]) }],
        height: 300, logY: state.adoptionLog, xFormat: xFmt,
        yFormat: (v) => "×" + TW.compact(v),
      });
    }
    TW.line($("tr-labour"), {
      series: [
        { name: "Adoption", color: C.mint, values: rows.map((r) => [r.year, r.adoption]) },
        { name: "Unemployment", color: C.amber, values: rows.map((r) => [r.year, r.unemployment_rate]) },
      ], height: 240, area: false, xFormat: xFmt, yFormat: (v) => TW.pct(v, 0),
      yMin: 0, yMax: 1,
    });
    TW.line($("tr-pressure"), {
      series: [
        { name: "Debt", color: C.pink, values: rows.map((r) => [r.year, r.transition_debt]) },
        { name: "Stranded", color: C.violet, values: rows.map((r) => [r.year, r.stranded_assets]) },
      ], height: 240, area: false, xFormat: xFmt, yFormat: (v) => TW.compact(v),
      yMin: 0,
    });
  }

  function setYear(v) {
    const rows = (state.detail && state.detail.summary && state.detail.summary.rows) || [];
    state.year = Math.max(0, Math.min(rows.length - 1, +v || 0));
    const label = $("year-label"), snap = $("snap");
    if (label) label.textContent = `year ${state.year}`;
    if (snap) snap.innerHTML = snapHTML(rows, state.year);
  }

  Object.assign(A, {
    transformationHTML, transformationCharts, setYear, snapHTML,
  });
})();
