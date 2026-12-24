// Manual-tab entry glue: wires controls once and refreshes on the Datasets tab.
// Logic lives in paper_journal.js (candidates/journal) and paper_replay.js (replay).

// Manual tab: P1/P5 candidates from manual_screen -> chart + journal form.
// Candidates only; the operator confirms on the chart before journaling.

// var (not let): early callers from paper_replace.js must not hit TDZ before this script runs.
var _manualWired = false;
var _future15On = localStorage.getItem("pie_future15") === "1";
var _prePeekViews = null;
var _timelinePoll = null;

async function updateTimelineStatus() {
  const el = $("timeline-status");
  if (!el) return null;
  try {
    const s = await api("/api/paper/manual/timeline/status");
    if (s.generating) el.textContent = "full: generating…";
    else if (s.generated_to) el.textContent = `full: ready to ${s.generated_to}` + (s.full_stale ? " (stale)" : "");
    else el.textContent = "full: not generated";
    const btn = $("timeline-generate-full");
    if (btn) btn.disabled = !!s.generating;
    return s;
  } catch (e) { el.textContent = ""; return null; }
}

function _stopTimelinePoll() {
  if (_timelinePoll) { clearInterval(_timelinePoll); _timelinePoll = null; }
}

function _startTimelinePoll() {
  _stopTimelinePoll();
  _timelinePoll = setInterval(async () => {
    const s = await updateTimelineStatus();
    if (s && s.generating) return;
    _stopTimelinePoll();
    if (s && $("timeline-full") && $("timeline-full").checked
        && typeof _replay !== "undefined" && _replay.cursorDate) {
      loadPatternBoxes(_replay.cursorDate);
    }
  }, 3000);
}

function ensureManualWired() {
  if (_manualWired) return;
  _manualWired = true;
  $("cand-min8").onchange = renderManualCandidates;
  $("manual-refresh").onclick = loadManual;
  $("cand-run").onclick = runScreen;
  $("cand-sync-cursor").onclick = () => {
    if (typeof _replay !== "undefined" && _replay.cursorDate) {
      $("cand-asof").value = _replay.cursorDate;
      runScreen();
    } else {
      $("manual-note").textContent = "no replay cursor — start a replay first";
    }
  };
  $("cand-export").onclick = () => {
    if (!_manualCands.length) { $("manual-note").textContent = "nothing to export"; return; }
    const cols = ["symbol", "pattern", "trigger_date", "close", "target_pct",
      "quality_score", "invalidation", "target"];
    const cell = (v) => {
      const s = v == null ? "" : String(v);
      return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
    };
    const csv = [cols.join(","),
      ..._manualCands.map((r) => cols.map((k) => cell(r[k])).join(","))].join("\n");
    const blob = new Blob([csv], { type: "text/csv" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "manual_candidates.csv";
    link.click();
    URL.revokeObjectURL(link.href);
  };
  $("f-close").onsubmit = closeJournalTrade;
  $("f-journal").onsubmit = submitJournal;
  $("f-journal").addEventListener("input", updateRiskHint);
  $("journal-filter").oninput = (e) => { _journalFilter = e.target.value; renderJournal(); };
  // lookahead list refreshes automatically on each replay step
  $("exp-run").onclick = () => exportTrades("json");
  $("exp-toon").onclick = () => exportTrades("toon");
  $("exp-hde").onclick = () => exportTrades("hde");
  // Collapsible pattern cards P1-P13: toggle at the card's top-right corner.
  const COLLAPSE_KEY = "pie_pattern_collapsed";
  let collapsedMap = {};
  try { collapsedMap = JSON.parse(localStorage.getItem(COLLAPSE_KEY) || "{}") || {}; }
  catch (err) { collapsedMap = {}; }
  document.querySelectorAll("#patterns-list > article.card").forEach((card) => {
    if (card.querySelector(".pat-collapse")) return;
    const title = card.querySelector("h2");
    if (title) title.textContent = title.textContent.replace(/^P\d+\s*·\s*/, "");
    const key = (card.querySelector(".card-id")?.textContent || "").trim()
      || (title?.textContent || "").trim();
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "pat-collapse";
    const apply = (on, persist) => {
      card.classList.toggle("collapsed", on);
      btn.textContent = on ? "▸" : "▾";
      btn.title = on ? "Expand" : "Collapse";
      if (!persist) return;
      collapsedMap[key] = on;
      try { localStorage.setItem(COLLAPSE_KEY, JSON.stringify(collapsedMap)); }
      catch (err) { /* ignore */ }
    };
    btn.onclick = (e) => {
      e.stopPropagation();
      apply(!card.classList.contains("collapsed"), true);
    };
    card.appendChild(btn);
    apply(!!collapsedMap[key], false);
  });
  const fwdX = $("fwd-x");
  if (fwdX) {   // remember the X% threshold across reloads
    const savedX = localStorage.getItem("pie_fwd_x");
    if (savedX != null && savedX !== "") fwdX.value = savedX;
    fwdX.onchange = () => {
      try { localStorage.setItem("pie_fwd_x", fwdX.value); } catch (err) { /* ignore */ }
    };
  }
  const gateSel = $("replay-gates");
  if (gateSel) {   // remember the gate set across reloads
    const savedGates = localStorage.getItem("pie_replay_gates");
    if (savedGates) gateSel.value = savedGates;
    gateSel.onchange = () => {
      try { localStorage.setItem("pie_replay_gates", gateSel.value); } catch (err) { /* ignore */ }
    };
  }
  [["replay-step-size", "pie_replay_step"],
   ["replay-step-back-size", "pie_replay_step_back"]].forEach(([id, key]) => {
    const el = $(id);
    if (!el) return;
    const saved = localStorage.getItem(key);
    if (saved != null && [...el.options].some((o) => o.value === saved)) el.value = saved;
    el.onchange = () => {
      try { localStorage.setItem(key, el.value); } catch (err) { /* ignore */ }
    };
  });
  if ($("fwd-winners")) {
    // Delegated: the panel HTML is restored from replay snapshots, which
    // drops per-button listeners; the container survives.
    $("fwd-winners").onclick = (e) => {
      const btn = e.target.closest("[data-fwd-sym]");
      if (btn) showForwardChart(btn.dataset.fwdSym);
    };
  }
  $("replay-start").onclick = startReplay;
  $("replay-step-next").onclick = () => {
    stopPlay();
    const v = $("replay-step-size")?.value;
    if (v === "last") { advanceReplay(_replay.calendar.length); return; }
    advanceReplay(Number(v) || 1);
  };
  $("replay-step-back").onclick = () => {
    stopPlay();
    const v = $("replay-step-back-size")?.value;
    if (v === "first") { advanceReplay(-_replay.calendar.length); return; }
    advanceReplay(-(Number(v) || 1));
  };
  $("replay-play").onclick = togglePlay;
  $("replay-speed").onchange = () => { if (_playTimer) { stopPlay(); startPlay(); } };
  $("replay-reset").onclick = resetReplay;
  $("chart-future15").checked = _future15On;
  $("chart-future15").onchange = (e) => {
    _future15On = e.target.checked;
    try { localStorage.setItem("pie_future15", _future15On ? "1" : "0"); } catch (err) { /* ignore */ }
    if (_future15On) {
      _prePeekViews = (typeof _posViews !== "undefined")
        ? _posViews.map((v) => (v ? { ...v } : v)) : null;
    } else if (_prePeekViews && typeof _posViews !== "undefined") {
      _posViews.length = 0;
      _prePeekViews.forEach((v, i) => { if (v) _posViews[i] = { ...v }; });
      _prePeekViews = null;
    }
    if (typeof renderPositionCharts === "function") renderPositionCharts();
  };
  if ($("timeline-full")) {
    $("timeline-full").checked = localStorage.getItem("pie_timeline_full") === "1";
    $("timeline-full").onchange = (e) => {
      try { localStorage.setItem("pie_timeline_full", e.target.checked ? "1" : "0"); } catch (err) { /* ignore */ }
      updateTimelineStatus();
      if (typeof _replay !== "undefined" && _replay.cursorDate) loadPatternBoxes(_replay.cursorDate);
    };
  }
  if ($("timeline-generate-full")) $("timeline-generate-full").onclick = async () => {
    try { await api("/api/paper/manual/timeline/generate-full", { method: "POST" }); } catch (e) { /* ignore */ }
    await updateTimelineStatus();
    _startTimelinePoll();
  };
  updateTimelineStatus();
  const jumpToDate = (dateStr) => {
    if (!dateStr || typeof _replay === "undefined" || !_replay.calendar.length) return;
    let idx = -1;
    _replay.calendar.forEach((d, i) => { if (d <= dateStr) idx = i; });
    if (idx < 0) idx = 0;
    const cur = Math.max(0, _replay.calendar.indexOf(_replay.cursorDate));
    if (idx === cur) return;
    stopPlay();
    advanceReplay(idx - cur);
  };
  $("replay-jump-go").onclick = () => jumpToDate($("replay-jump-date")?.value);
  $("replay-jump-date")?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") { e.preventDefault(); jumpToDate(e.target.value); }
  });
  $("replay-verdicts-open").onclick = async () => {
    try {
      const res = await fetch("/api/paper/manual/filter-dump/file", {
        headers: { Authorization: `Bearer ${localStorage.getItem("pie_jwt") || ""}` },
      });
      if (!res.ok) { _replayNote(`dump: HTTP ${res.status}`); return; }
      const blob = await res.blob();
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "filter_verdicts_dump.md";
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (e) { _replayNote(`dump open failed: ${e.message}`); }
  };
  document.addEventListener("keydown", (e) => {
    if (e.target && e.target.matches && e.target.matches("input,select,textarea")) return;
    if (e.key === "ArrowRight") {
      e.preventDefault(); stopPlay(); advanceReplay(e.shiftKey ? 5 : 1);
    } else if (e.key === "ArrowLeft") {
      e.preventDefault(); stopPlay(); advanceReplay(e.shiftKey ? -5 : -1);
    } else if (e.code === "Space" && !(e.target && e.target.tagName === "BUTTON")) {
      e.preventDefault(); togglePlay();
    }
  });
  $("manual-cands").onclick = (e) => {
    const btn = e.target.closest("[data-label]");
    if (btn) {
      e.stopPropagation();
      labelCandidate(_manualCands[Number(btn.dataset.i)], btn.dataset.label);
      return;
    }
    const tr = e.target.closest("tr[data-i]");
    if (tr) showManualChart(_manualCands[Number(tr.dataset.i)]);
  };
  document.querySelectorAll("[data-pattern]").forEach((el) => {
    el.checked = enabledPatterns().includes(el.dataset.pattern);
    el.onchange = () => {
      const on = [...document.querySelectorAll("[data-pattern]")]
        .filter((x) => x.checked).map((x) => x.dataset.pattern);
      localStorage.setItem(PATTERN_KEY, JSON.stringify(on));
      renderManualCandidates();
    };
  });
}

const _datasetsTabButton = document.querySelector('[data-tab="datasets"]');
if (_datasetsTabButton) _datasetsTabButton.addEventListener("click", () => {
  loadManual();
  loadJournal();
});

async function loadFilterAnalytics() {
  const el = $("filter-analytics");
  if (!el) return;
  try {
    const d = await api("/api/paper/manual/filter-analytics");
    const top = Object.entries(d.reasons || {}).slice(0, 3)
      .map(([k, v]) => `${k} ${v}`).join(" · ");
    const rates = Object.entries(d.by_pattern || {})
      .map(([p, b]) => `${p} ${(100 * (b.pass_rate || 0)).toFixed(1)}%`).join(" · ");
    el.textContent = `filter census: ${d.pass} PASS / ${d.total_triggered} triggered`
      + ` (${(100 * (d.pass_rate || 0)).toFixed(2)}%)`
      + ` · top rejects: ${top || "—"}`
      + ` · by pattern: ${rates || "—"}`;
  } catch (e) { el.textContent = ""; }
}

// All classic scripts have run by DOMContentLoaded; wire once (idempotent).
document.addEventListener("DOMContentLoaded", () => {
  ensureManualWired();
  if (typeof startReplay === "function" && typeof _replay !== "undefined" && !_replay.calendar.length) startReplay();
  loadFilterAnalytics();
});
