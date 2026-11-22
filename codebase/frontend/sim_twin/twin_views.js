// PIE Sim Twin — overview, adoption, bottleneck and evidence views.
(function () {
  "use strict";
  const A = window.APP;
  const $ = (id) => document.getElementById(id);
  const { state, C, esc, kpi, card, empty, detail, apiSoft, bColor } = A;

  // --- overview ---------------------------------------------------------
  function overviewHTML() {
    const runs = state.runs;
    const best = Math.max(0, ...runs.map((r) => +(r.stats && r.stats.multiple) || 0));
    const bottle = runs.find((r) => r.model === "aggregate_bottleneck");
    const trans = runs.filter((r) => r.model === "transformation").length;
    const adopt = runs.find((r) => r.model === "futuristic_adoption_sweep");
    return `<div class="kpis">
      ${kpi("Stored runs", TW.num(runs.length, 0), `${Object.keys(A.MODEL_LABEL).filter((m) => runs.some((r) => r.model === m)).length} model families`)}
      ${kpi("Best output multiple", `×${TW.compact(best)}`, "across stored paths")}
      ${kpi("Dual 100× share", TW.pct(bottle && bottle.stats.dual_100x), "latest bottleneck sweep")}
      ${kpi("Transition paths", TW.num(trans, 0), "cities / policies")}
      ${kpi("Adoption transitions", TW.num(adopt ? adopt.stats.transitions : 0, 0), "logged jumps in the sweep")}
    </div>
    <div class="grid">
      ${card("Transition paths", "Output multiple over 50 years",
        `<div class="chart" id="ov-paths">${empty("Loading paths", "Reading stored transformation runs…")}</div>`, "span-7")}
      ${card("Adoption curve", "Final multiple vs adoption",
        `<div class="chart" id="ov-adoption">${empty("Loading curve", "Reading the adoption sweep…")}</div>`, "span-5")}
      ${card("Model coverage", "Artifacts by family",
        `<div id="ov-models"></div>`, "span-4")}
      ${card("Recent artifacts", "Newest first",
        `<div class="table-wrap"><table><thead><tr><th>run</th><th>model</th>
        <th>signal</th><th>created</th></tr></thead><tbody>${runs.slice(0, 8).map((r) => `
          <tr data-run="${esc(r.id)}" style="cursor:pointer"><td><strong>${esc(r.title)}</strong>
          <div class="rs" style="font-size:10px;color:var(--dim)">${esc(r.subtitle)}</div></td>
          <td>${esc(A.MODEL_LABEL[r.model] || r.model)}</td>
          <td>${esc(signal(r))}</td><td>${TW.date(r.created).slice(0, 16)}</td></tr>`).join("")}
        </tbody></table></div>`, "span-8")}
    </div>`;
  }

  function signal(r) {
    const s = r.stats || {};
    if (r.model === "transformation") return `×${TW.compact(s.multiple)} · adopt ${TW.pct(s.adoption, 0)}`;
    if (r.model === "futuristic_adoption_sweep") return `max ×${TW.compact(s.multiple)} · ${s.transitions} transitions`;
    return `sust ${TW.pct(s.sustainable)} · dual ${TW.pct(s.dual_100x)}`;
  }

  async function overviewCharts(token) {
    TW.bars($("ov-models"), {
      items: Object.keys(A.MODEL_LABEL).map((m) => ({
        label: A.MODEL_LABEL[m],
        value: state.runs.filter((r) => r.model === m).length,
        color: m === "transformation" ? C.mint : m === "futuristic_adoption_sweep" ? C.cyan : C.amber,
      })).filter((x) => x.value),
      format: (v) => TW.num(v, 0),
    });
    const adoptionRun = state.runs.find((r) => r.model === "futuristic_adoption_sweep");
    if (adoptionRun) {
      try {
        const d = await detail(adoptionRun.id);
        if (state.renderSeq !== token || !$("ov-adoption")) return;
        const s = d.summary || {};
        TW.line($("ov-adoption"), {
          series: [{ name: "Multiple", color: C.cyan,
            values: (s.adoption || []).map((a, i) => [a, s.final_multiple[i]]) }],
          height: 230, logY: true,
          xFormat: (v) => "a " + (+v).toFixed(2),
          yFormat: (v) => "×" + TW.compact(v),
        });
      } catch (_) { /* keep empty state */ }
    }
    const trans = state.runs.filter((r) => r.model === "transformation").slice(0, 4);
    if (trans.length) {
      try {
        const rows = await Promise.all(trans.map((r) => detail(r.id)));
        if (state.renderSeq !== token || !$("ov-paths")) return;
        const colors = [C.mint, C.cyan, C.amber, C.pink];
        TW.line($("ov-paths"), {
          series: rows.map((d, i) => ({
            name: (d.summary.city || "model") + " · " + (d.summary.policy && d.summary.policy.name || "policy"),
            color: colors[i % colors.length],
            values: (d.summary.rows || []).map((r) => [r.year, r.multiple]),
          })),
          height: 250, logY: true,
          xFormat: (v) => "yr " + Math.round(+v),
          yFormat: (v) => "×" + TW.compact(v),
        });
      } catch (_) { /* keep empty state */ }
    }
  }

  // --- adoption ---------------------------------------------------------
  function adoptionHTML(d) {
    const s = d.summary || {};
    const a = s.adoption || [];
    const mult = s.final_multiple || [];
    const sust = s.sustainable || [];
    const trans = s.transitions || [];
    return `<div class="kpis">
      ${kpi("Best multiple", `×${TW.compact(Math.max(...mult))}`, "adoption 1.0")}
      ${kpi("Transitions", TW.num(trans.length, 0), "binder or growth jumps")}
      ${kpi("Sustainable", TW.pct(sust.filter(Boolean).length / (sust.length || 1)), "all points")}
      ${kpi("Grid", TW.num(a.length, 0), "adoption 0 → 1")}
    </div>
    <div class="grid">
      ${card("Output multiple vs adoption", "Log scale · hover for values",
        `<div class="controls">
          <span class="seg"><button data-log="1" class="${state.adoptionLog ? "on" : ""}">log</button>
          <button data-log="0" class="${state.adoptionLog ? "" : "on"}">linear</button></span>
          <span class="chip">dashed marks = logged transitions</span>
        </div><div class="chart" id="ad-mult"></div>`, "span-8")}
      ${card("Annualized growth", "Year-50 multiple, annualized",
        `<div class="chart" id="ad-growth"></div>`, "span-4")}
      ${card("Binder mix", "Dominant binder across the grid",
        `<div id="ad-strip"></div>`, "span-5")}
      ${card("Detected transitions", "Adjacent adoption levels", transitionList(trans), "span-7")}
    </div>`;
  }

  function transitionList(trans) {
    if (!trans.length) return empty("No transitions at this threshold", "The sweep is smooth across the grid.");
    return `<div class="timeline">` + trans.map((t) => `
      <div class="t-item"><span class="t-dot"></span><div class="t-main">
        <strong>${TW.num(t.from_adoption, 2)} → ${TW.num(t.to_adoption, 2)}</strong>
        <span class="chip" style="margin-left:6px">${esc((t.kinds || []).join(" · "))}</span>
        <div class="t-sub">${esc(t.binder_before)} → ${esc(t.binder_after)}
          · growth ${TW.pct(t.growth_before)} → ${TW.pct(t.growth_after)}
          (Δ ${TW.pct(t.growth_delta)})</div>
      </div></div>`).join("") + `</div>`;
  }

  function adoptionCharts(d) {
    const s = d.summary || {};
    const a = s.adoption || [];
    const mult = s.final_multiple || [];
    const growth = s.annual_growth || [];
    const markers = (s.transitions || []).map((t) => ({
      x: t.to_adoption, label: (t.kinds || []).join(", "), color: C.amber,
    }));
    TW.line($("ad-mult"), {
      series: [{ name: "Multiple", color: C.cyan,
        values: a.map((v, i) => [v, mult[i]]) }],
      height: 300, logY: state.adoptionLog, markers,
      xFormat: (v) => "adoption " + (+v).toFixed(2),
      yFormat: (v) => "×" + TW.compact(v),
    });
    TW.line($("ad-growth"), {
      series: [{ name: "Growth", color: C.mint,
        values: a.map((v, i) => [v, growth[i]]) }],
      height: 300, area: true,
      xFormat: (v) => (+v).toFixed(2),
      yFormat: (v) => TW.pct(v, 1),
    });
    TW.strip($("ad-strip"), {
      labels: s.dominant_binder || [],
      colors: Object.fromEntries(Object.keys(A.BINDER).map((k) => [k, A.BINDER[k]])),
    });
  }

  // --- bottleneck -------------------------------------------------------
  function bottleneckHTML(d) {
    const s = d.summary || {};
    const targets = (s.targets || []).slice().sort((a, b) => a - b);
    const rings = [
      ["sustainable", s.share_sustainable, C.mint],
      ...targets.flatMap((t) => [
        [`reach ${t}×`, s[`share_reach_${t}x`], C.cyan],
        [`dual ${t}×`, s[`share_dual_pass_${t}x`], C.amber],
      ]),
    ].filter((r) => r[1] !== undefined);
    return `<div class="kpis">
      ${kpi("Scenarios", TW.num(s.n, 0), `seed ${s.seed} · ${s.method}`)}
      ${kpi("Sustainable", TW.pct(s.share_sustainable), "population + fertility")}
      ${kpi("Dual 100×", TW.pct(s.share_dual_pass_100x), "reach AND sustainable")}
      ${kpi("Reach 1000×", TW.pct(s.share_reach_1000x), "output target only")}
    </div>
    <div class="grid">
      ${card("Target shares", "Share of sampled scenarios",
        `<div class="rings">${rings.map((r, i) => `<div id="ring-${i}"></div>`).join("")}</div>`, "span-5")}
      ${card("Binder frequency", "Across all simulated years",
        `<div id="bn-binders"></div>`, "span-7")}
      ${card("Dual-pass parameter envelope", "Min / median / max among dual-pass runs",
        `<div id="bn-envelope"></div>`, "span-6")}
      ${card("Scenario cloud", "One dot per sampled scenario (bounded sample)",
        `<div class="controls">
          <select id="bn-param"></select>
          <span class="seg"><button data-log="1" class="${state.bottleneckLog ? "on" : ""}">log y</button>
          <button data-log="0" class="${state.bottleneckLog ? "" : "on"}">linear</button></span>
          <span class="chip">click a run to reload</span>
        </div><div class="chart" id="bn-scatter"></div>`, "span-6")}
    </div>`;
  }

  function bottleneckCharts(d) {
    const s = d.summary || {};
    const targets = (s.targets || []).slice().sort((a, b) => a - b);
    const rings = [
      ["sustainable", s.share_sustainable, C.mint],
      ...targets.flatMap((t) => [
        [`reach ${t}×`, s[`share_reach_${t}x`], C.cyan],
        [`dual ${t}×`, s[`share_dual_pass_${t}x`], C.amber],
      ]),
    ].filter((r) => r[1] !== undefined);
    rings.forEach((r, i) => TW.ring($(`ring-${i}`), { label: r[0], value: r[1], color: r[2] }));
    const freq = Object.entries(s.binder_frequency || {}).map(([k, v]) => ({
      label: k, value: v, color: bColor(k),
    })).sort((a, b) => b.value - a.value);
    TW.bars($("bn-binders"), { items: freq, format: (v) => TW.num(v, 0) });
    TW.rangeBars($("bn-envelope"), s.dual_parameter_envelope || {}, { limit: 12 });
    const fields = d.sample_fields || [];
    const sel = $("bn-param");
    if (sel) {
      sel.innerHTML = fields.map((f) => `<option value="${esc(f)}">${esc(f)}</option>`).join("");
      if (!fields.includes(state.bottleneckParam)) state.bottleneckParam = fields[0] || null;
      if (state.bottleneckParam) sel.value = state.bottleneckParam;
      state.bottleneckParam = sel.value || null;
    }
    scatterBottleneck(d);
  }

  function scatterBottleneck(d) {
    const field = state.bottleneckParam;
    const points = (d.sample || []).map((r) => {
      const p = (r.params || {})[field];
      return {
        x: p, y: r.final_multiple, group: r.sustainable ? "sustainable" : "fragile",
        label: r.sustainable ? "sustainable" : "fragile",
        rows: [[field || "x", TW.compact(p)], ["multiple", "×" + TW.compact(r.final_multiple)],
          ["population", TW.compact(r.final_population)]],
      };
    }).filter((p) => Number.isFinite(+p.x) && Number.isFinite(+p.y));
    TW.scatter($("bn-scatter"), {
      points, height: 290, logY: state.bottleneckLog,
      colors: { sustainable: C.mint, fragile: C.amber },
      xLabel: field || "parameter", yLabel: "final multiple",
      xFormat: (v) => TW.compact(v), yFormat: (v) => "×" + TW.compact(v),
    });
  }

  // --- evidence ---------------------------------------------------------
  function evidenceHTML() {
    return `<div class="grid">
      ${card("Calibrated anchors", "Observed targets vs simulated values",
        `<div id="ev-calib">${empty("Loading", "Reading calibration report…")}</div>`, "span-12")}
      ${card("Policy levers", "Falsification and claim strength",
        `<div id="ev-levers">${empty("Loading", "Reading stability rows…")}</div>`, "span-12")}
      ${card("Kernel findings", "Latest active urban claims",
        `<div id="ev-findings">${empty("Loading", "Reading kernel findings…")}</div>`, "span-12")}
    </div>`;
  }

  async function evidenceLoad(token) {
    try {
      if (!state.evidence) {
        const [cal, find] = await Promise.all([
          apiSoft("/api/twin/calibration"), apiSoft("/api/twin/findings"),
        ]);
        state.evidence = { cal, find };
      }
      if (state.renderSeq !== token || !$("ev-calib")) return;
      renderEvidence(state.evidence);
    } catch (e) {
      if (state.renderSeq !== token) return;
      ["ev-calib", "ev-levers", "ev-findings"].forEach((id) => {
        const el = $(id);
        if (el) el.innerHTML = empty("Unavailable", e.message);
      });
    }
  }

  function renderEvidence(ev) {
    const calib = ev.cal, find = ev.find;
    if (!calib.ok) {
      $("ev-calib").innerHTML = empty("Calibration unavailable", calib.error || "");
    } else {
      const rows = [];
      Object.entries(calib.reports || {}).forEach(([city, rep]) => {
        (rep.anchors || []).forEach((a) => rows.push(`<tr><td><strong>${esc(city)}</strong></td>
          <td>${esc(a.anchor)}</td><td class="num">${TW.compact(a.target)}</td>
          <td class="num">${TW.compact(a.simulated)}</td>
          <td class="num ${a.relative_error != null && Math.abs(a.relative_error) > 0.5 ? "warn" : "good"}">
          ${a.relative_error == null ? "—" : TW.pct(a.relative_error)}</td>
          <td>${esc(a.status)}</td></tr>`));
      });
      const gaps = Object.entries(calib.reports || {}).map(([city, rep]) =>
        `<div class="chip"><strong>${esc(city)}</strong> missing: ${esc((rep.missing || []).join(", ") || "none")}
         · unmapped: ${esc((rep.unmapped || []).join(", ") || "none")}</div>`).join("");
      $("ev-calib").innerHTML = `<div class="table-wrap"><table><thead><tr><th>city</th>
        <th>anchor</th><th>target</th><th>simulated</th><th>rel err</th><th>status</th></tr></thead>
        <tbody>${rows.join("") || `<tr><td colspan="6">no anchors</td></tr>`}</tbody></table></div>
        <div class="chips" style="margin-top:9px">${gaps}</div>`;
    }
    const stability = calib.stability || {};
    const lev = [];
    Object.entries(stability).forEach(([city, run]) => {
      Object.entries(run.runs || {}).forEach(([mech, row]) => {
        const f = row.falsification || {};
        const stateTxt = row.passed === false ? "not attempted" : f.passed ? "passed" : (f.reason || "failed");
        lev.push(`<tr><td><strong>${esc(city)}</strong></td><td>${esc(mech)}</td>
          <td class="num">${esc((run.seeds || []).join(","))}</td><td class="num">${esc(row.n ?? "—")}</td>
          <td>${esc(stateTxt)}</td><td>${badge(row.claim_strength)}</td></tr>`);
      });
    });
    $("ev-levers").innerHTML = lev.length ? `<div class="table-wrap"><table><thead><tr>
      <th>city</th><th>lever</th><th>seeds</th><th>n</th><th>falsify</th><th>claim</th>
      </tr></thead><tbody>${lev.join("")}</tbody></table></div>` :
      empty("No lever rows", "The calibration report has no stability runs.");
    if (!find.ok) {
      $("ev-findings").innerHTML = empty("Findings unavailable", find.error || "");
    } else if (!(find.items || []).length) {
      $("ev-findings").innerHTML = empty("No active findings", "The kernel has no urban findings yet.");
    } else {
      $("ev-findings").innerHTML = `<div class="table-wrap"><table><thead><tr>
        <th>city</th><th>lever</th><th>outcome</th><th>Δ welfare</th><th>per scale</th><th>claim</th>
        </tr></thead><tbody>${find.items.map((f) => `<tr><td><strong>${esc(f.city || "")}</strong></td>
        <td>${esc(f.mechanism || f.name)}</td><td>${esc(f.outcome || "")}</td>
        <td class="num ${Number(f.delta) < 0 ? "bad" : "good"}">${TW.num(f.delta)}%</td>
        <td>${esc((f.by_scale || []).map((r) => `${r.agents}:${TW.pct(r.mean_relative)}`).join(" · "))}</td>
        <td>${badge(f.claim_strength)}</td></tr>`).join("")}</tbody></table></div>`;
    }
  }

  function badge(claim) {
    const c = claim || "HYPOTHESIS";
    const cls = c === "HYPOTHESIS" ? "hyp" : "muted";
    return `<span class="badge ${cls}" style="font-size:9px;padding:4px 6px">${esc(c)}</span>`;
  }

  Object.assign(A, {
    overviewHTML, overviewCharts, adoptionHTML, adoptionCharts,
    bottleneckHTML, bottleneckCharts, scatterBottleneck, evidenceHTML,
    evidenceLoad,
  });
})();
