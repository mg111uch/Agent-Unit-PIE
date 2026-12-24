// Auto-replacement + pattern boxes (split from paper_replay.js). Classic script:
// reads replay state and calls renderReplay() at runtime; loaded before paper_replay.js.

// Replay stepper: session state, position/panel rendering, capital, auto-replacement,
// pattern boxes. Classic script: globals shared with paper_journal.js/paper_chart.js.

const _patternBoxCache = new Map();

async function fetchTimeline(dateStr) {
  const source = localStorage.getItem("pie_timeline_full") === "1" ? "full" : "lazy";
  const universe = ($("replay-n500") && $("replay-n500").checked) ? "n500" : "all";
  const cacheKey = `${source}|${universe}|${dateStr}`;
  if (_patternBoxCache.has(cacheKey)) return _patternBoxCache.get(cacheKey);
  const d = await api(`/api/paper/manual/timeline?date=${encodeURIComponent(dateStr)}&source=${source}&universe=${universe}`);
  const events = d.events || [];
  _patternBoxCache.set(cacheKey, events);
  return events;
}

const RECENT_PATTERN_SESSIONS = 4;
let _lastPatternEvents = [];
let _fwdWinners = {};
let _fwdMeta = 5;

async function loadPatternBoxes(dateStr) {
  if (!dateStr) return;
  _fwdWinners = {};   // lookahead is per-cursor; cleared on every move
  const idx = _replay.calendar.indexOf(dateStr);
  const days = [];
  for (let k = 0; k < RECENT_PATTERN_SESSIONS && idx - k >= 0; k++) {
    days.push(_replay.calendar[idx - k]);
  }
  // Rolling list: patterns formed in the last 4 sessions, newest occurrence
  // wins per (symbol, pattern, trigger date).
  const merged = new Map();
  let ok = 0;
  for (let k = 0; k < days.length; k++) {
    try {
      const events = await fetchTimeline(days[k]);
      ok += 1;
      for (const ev of events) {
        const key = `${ev.symbol}|${ev.pattern}|${ev.date}`;
        const prev = merged.get(key);
        if (!prev || k < prev.sessions_ago) merged.set(key, { ...ev, sessions_ago: k });
      }
    } catch (e) { /* keep the other days */ }
  }
  if (!ok) {
    for (const pat of ["P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9", "P10", "P11", "P12", "P13"]) {
      const el = document.querySelector(`[data-now="${pat}"]`);
      if (el) el.innerHTML = '<p class="empty">timeline unavailable</p>';
    }
    return;
  }
  _lastPatternEvents = [...merged.values()];
  renderPatternBoxes(_lastPatternEvents);
  loadForwardWinners();   // lookahead list refreshes on every step
}

function _patternStatus(pattern, text) {
  const el = document.querySelector(`[data-now="${patternToken(pattern)}"]`);
  if (el) el.insertAdjacentHTML("beforeend", `<p class="empty">${esc(text)}</p>`);
}

function renderPatternBoxes(events) {
  const enabled = new Set(enabledPatterns());
  const byQuality = (a, b) => (Number(b.quality_score) || 0) - (Number(a.quality_score) || 0);
  function sectionLines(list, dim) {
    const seen = new Set();
    const buttons = [];
    for (const ev of list) {
      if (seen.has(ev.symbol)) continue;
      seen.add(ev.symbol);
      const idx = events.indexOf(ev);
      const tp = ev.target_pct == null ? "—" : `${num(ev.target_pct, 0)}%`;
      const q = ev.quality_score == null ? "—" : num(ev.quality_score, 0);
      buttons.push(`<button type="button" class="pat-sym${dim ? " dim" : ""}${window._activePatChip === ev.symbol ? " active" : ""}"`
        + ` data-sym-event="${idx}" title="${esc(ev.symbol)} · target ${esc(tp)} · quality ${esc(q)} · ${esc(ev.state)}`
        + ` · ${ev.sessions_ago ? ev.sessions_ago + "d ago" : "today"}">`
        + `${esc(ev.symbol)}<span class="pat-chip">${esc(tp)} · q${esc(q)}</span></button>`);
    }
    if (!buttons.length) return '<p class="empty">—</p>';
    return `<div class="pat-syms">${buttons.join("")}</div>`;
  }
  for (const pat of ["P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9", "P10", "P11", "P12", "P13"]) {
    const container = document.querySelector(`[data-now="${pat}"]`);
    if (!container) continue;
    container.style.display = enabled.has(pat) ? "" : "none";
    const evs = events.filter((e) => patternToken(e.pattern) === pat);
    const triggered = evs.filter((e) => e.state === "triggered").sort(byQuality);
    const triggeredSyms = new Set(triggered.map((e) => e.symbol));
    const forming = evs.filter((e) => e.state === "forming" && !triggeredSyms.has(e.symbol))
      .sort(byQuality);
    container.innerHTML =
      `<span class="badge pat-count">${triggeredSyms.size} triggered · `
      + `${new Set(forming.map((e) => e.symbol)).size} forming</span>`
      + ((_fwdWinners[pat] || []).length
        ? `<span class="badge pat-la" title="lookahead candidates">LA ${_fwdWinners[pat].length}</span>`
        : "")
      + `<div class="meta pat-head">forming now</div>${sectionLines(triggered, false)}`
      + `<div class="meta pat-head">Forming</div>${sectionLines(forming, true)}`
      + ((_fwdWinners[pat] || []).length
        ? `<div class="meta pat-head">lookahead +${esc(_fwdMeta)}% in 5d (research)</div>`
          + '<div class="pat-syms">' + _fwdWinners[pat].map((i) =>
            `<button type="button" class="pat-sym" data-fwd-sym="${esc(i.symbol)}">`
            + `${esc(i.symbol)} +${i.gain_pct}%</button>`).join("") + "</div>"
        : "");
    container.querySelectorAll("[data-fwd-sym]").forEach((btn) => {
      btn.onclick = () => showForwardChart(btn.dataset.fwdSym);
    });
    container.querySelectorAll("[data-sym-event]").forEach((btn) => {
      btn.onclick = () => {
        const ev = events[Number(btn.dataset.symEvent)];
        document.querySelectorAll(".pat-sym.active").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        window._activePatChip = ev.symbol;
        showManualChart(eventToCandidate(ev));
      };
    });
  }
  // Winners whose pattern has no card are collected in the Others card.
  const known = new Set(["P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9",
                        "P10", "P11", "P12", "P13"]);
  const others = Object.entries(_fwdWinners)
    .filter(([pat]) => !known.has(pat))
    .flatMap(([, list]) => list);
  const otherBox = document.querySelector('[data-now="OTHER"]');
  if (otherBox) {
    otherBox.innerHTML = others.length
      ? '<div class="pat-syms">' + others.map((i) =>
        `<button type="button" class="pat-sym" data-fwd-sym="${esc(i.symbol)}">`
        + `${esc(i.symbol)} +${i.gain_pct}% <span class="pat-chip">${esc(i.pattern)}</span></button>`)
        .join("") + "</div>"
      : '<p class="empty">—</p>';
    otherBox.querySelectorAll("[data-fwd-sym]").forEach((btn) => {
      btn.onclick = () => showForwardChart(btn.dataset.fwdSym);
    });
  }
}

function eventToCandidate(ev) {
  return {
    symbol: ev.symbol, pattern: ev.pattern, trigger_date: ev.date, close: ev.close,
    invalidation: ev.invalidation, target: ev.target, level: ev.level ?? null,
    base_high: ev.pattern === "P1" ? ev.invalidation : null,
    gap_ref: ev.pattern === "P5" ? ev.invalidation : null,
  };
}

async function takeInReplay(ev) {
  if (!ev) return;
  if (_replay.positions.some((p) => p.symbol === ev.symbol)) {
    _patternStatus(ev.pattern, `${ev.symbol} already in replay`);
    return;
  }
  const gen = _replay._gen || 0;
  try {
    let bars = _replay.barsBySymbol[ev.symbol];
    if (!bars) {
      const s = await api(`/api/paper/datasets/bhav/series?symbol=${encodeURIComponent(ev.symbol)}&days=0`);
      bars = s.rows || [];
      _replay.barsBySymbol[ev.symbol] = bars;
    }
    const entryBar = bars.find((b) => String(b.date).slice(0, 10) > String(_replay.cursorDate));
    if (!entryBar) {
      _patternStatus(ev.pattern, `no bar after cursor for ${ev.symbol}`);
      return;
    }
    if ((_replay._gen || 0) !== gen) return; // stepped back while fetching: drop
    _replay.positions.push({
      symbol: ev.symbol, pattern: ev.pattern, trigger_date: String(_replay.cursorDate),
      entry_date: String(entryBar.date).slice(0, 10), entry_price: Number(entryBar.open),
      invalidation: ev.invalidation, target: ev.target, pattern_geom: null,
      _takenAtIdx: _replay.calendar.indexOf(_replay.cursorDate),
    });
    _patternStatus(ev.pattern, `added ${ev.symbol} to replay`);
    renderReplay();
  } catch (e) { _patternStatus(ev.pattern, `take failed: ${e.message}`); }
}






async function findReplacement(item) {
  if (_replay.replacing) { _replay.replaceQueue.push(item); return; }
  _replay.replacing = true;
  try {
    await _replaceOnce(item);
  } catch (e) {
    _replayNote(`replacement failed: ${e.message}`);
  } finally {
    _replay.replacing = false;
    const next = _replay.replaceQueue.shift();
    if (next) findReplacement(next);
  }
}


async function _replaceOnce(item) {
  const { p, exitDate, exitPrice } = item;
  const fresh = !!item.fresh;
  const gen = _replay._gen || 0;
  const alloc = _replay._alloc ?? REPLAY_BASE / REPLAY_SLEEVES;
  if (!fresh && !Number.isFinite(exitPrice)) return;
  const sleeve = fresh ? alloc : Number(item.sleeve ?? alloc);
  // Server-side scan: ONE request evaluates the whole pool (Python filter
  // with profiles, stepwise floors 8/5/3/0) and appends verdicts to the
  // dump file server-side. The browser receives only winner + funnel.
  const res = await api("/api/paper/manual/scan-replace", { method: "POST", body: JSON.stringify({
    cursor_date: _replay.cursorDate,
    slot: p._slot ?? 0,
    slot_replaces: fresh ? "free-slot" : `${p.symbol}/${exitDate}`,
    enabled_patterns: enabledPatterns(),
    held: _replay.positions.map((x) => x.symbol), sleeve,
    universe: ($("replay-n500") && $("replay-n500").checked) ? "n500" : "all",
    gates: ($("replay-gates") && $("replay-gates").value) || "v3",
    candle_gate: ($("replay-candlegate") && $("replay-candlegate").checked) ? "bullish" : "",
  }) });
  if ((_replay._gen || 0) !== gen) return; // stepped back while scanning: drop
  const sf = res.funnel || {};
  const funnel = { replaces: `${p.symbol}/${exitDate}`, cursor: _replay.cursorDate,
    total: sf.total ?? 0, bandFail: sf.band_fail ?? 0, evaluated: sf.evaluated ?? 0,
    rejected: sf.rejected ?? 0, passSymbol: res.found ? res.symbol : null,
    passRank: res.found ? res.rank : null, passFloor: res.found ? res.floor : null,
    universe: sf.universe || "all", reasons: sf.reasons || {} };
  if (!res.found) { _renderScanFunnel(funnel); return; }
  const ev = { symbol: res.symbol, pattern: res.pattern, invalidation: res.invalidation,
    target: res.target, target_pct: res.target_pct, quality_score: res.quality_score };
  const entry = Number(res.entry);
  const floor = Number(res.floor);
  {
    const qtyNew = Number(res.qty) || 0;
    funnel.passSymbol = ev.symbol;
    funnel.passRank = res.rank;
    funnel.passFloor = floor;
    if (qtyNew < 1) {
      _replayNote(`Sleeve ₹${num(sleeve, 0)} too small for ${ev.symbol}`);
      _renderScanFunnel(funnel);
      return;
    }
    if ((_replay._activeSlots || []).length >= REPLAY_SLEEVES) {
      _replayNote("max positions reached");
      _renderScanFunnel(funnel);
      return;
    }
    if (!_replay.barsBySymbol[ev.symbol]) {
      const full = await api(`/api/paper/datasets/bhav/series?symbol=${encodeURIComponent(ev.symbol)}&days=0`);
      _replay.barsBySymbol[ev.symbol] = full.rows || [];
      if ((_replay._gen || 0) !== gen) return;
    }
    if (!res.position) { _renderScanFunnel(funnel); return; }
    _replay.positions.push({ ...res.position,
      _takenAtIdx: _replay.calendar.indexOf(_replay.cursorDate) });
    _replay.replaceRetry[item.key] = 1;   // slot consumed: no second retry
    renderReplay();
    // Replay/backtest trades are NOT written to the forward League journal
    // (data/manual_journal.csv). Export them via /api/paper/manual/replay-window.
    _renderScanFunnel(funnel);
    return;
  }
}


async function loadForwardWinners() {
  const el = $("fwd-winners");
  if (!el) return;
  if (!_replay.cursorDate) { el.textContent = "start replay first"; return; }
  if (!enabledPatterns().length) { el.textContent = "no patterns selected"; return; }
  const gen = _replay._gen || 0;
  const x = Number($("fwd-x") && $("fwd-x").value) || 5;
  const universe = ($("replay-n500") && $("replay-n500").checked) ? "n500" : "all";
  const loadKey = `${_replay.cursorDate}|${x}|${universe}`;
  if (_replay._fwdKey === loadKey) return;   // once per step/setting
  _replay._fwdKey = loadKey;
  el.textContent = `scanning ${universe} @${_replay.cursorDate} for +${x}% in 5 sessions…`;
  try {
    const d = await api("/api/paper/manual/forward-winners", { method: "POST", body: JSON.stringify({
      cursor_date: _replay.cursorDate, x_pct: x, sessions: 5, universe,
      enabled_patterns: enabledPatterns(),
      held: _replay.positions.map((p) => p.symbol) }) });
    if ((_replay._gen || 0) !== gen) return;   // stepped back while scanning
    const items = d.items || [];
    (_replay._fwdHistory ??= {})[_replay.cursorDate] = items;  // per-step LA record
    el.textContent = `LOOKAHEAD ${items.length} of ${d.total ?? 0} ${universe} candidates hit `
      + `+${x}% in 5 sessions`
      + (items.length ? "" : ` (pool ${d.pool ? d.pool.after_filters : "?"}/${d.pool ? d.pool.merged : "?"})`);
    _fwdMeta = x;
    _fwdWinners = d.by_pattern || {};   // grouped server-side
    if (_lastPatternEvents.length) renderPatternBoxes(_lastPatternEvents);
  } catch (e) {
    el.textContent = `forward list failed: ${e.message}`;
  }
}



function _downloadText(text, name, mime) {
  const blob = new Blob([text], { type: mime });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = name;
  link.click();
  URL.revokeObjectURL(link.href);
}

async function exportTrades(format = "json") {
  const el = $("exp-out");
  const from = Number($("exp-from") && $("exp-from").value) || 120;
  const to = Number($("exp-to") && $("exp-to").value) || 140;
  el.textContent = `building ${format} for sessions ${from}-${to}…`;
  try {
    const d = await api("/api/paper/manual/replay/export", { method: "POST", body: JSON.stringify({
      format, from_session: from, to_session: to, calendar: _replay.calendar,
      positions: _replay.positions, booked: _replay.booked,
      fwd_history: _replay._fwdHistory || {}, patterns: enabledPatterns(),
      universe: ($("replay-n500") && $("replay-n500").checked) ? "n500" : "all",
      include_ohlcv: !!($("exp-ohlcv") && $("exp-ohlcv").checked),
      x_pct: Number($("fwd-x") && $("fwd-x").value) || 5 }) });
    const ext = format === "hde" ? "yaml" : format;
    _downloadText(d.text, `trades_${from}_${to}.${ext}`,
      format === "hde" ? "application/yaml"
        : format === "json" ? "application/json" : "text/plain");
    el.textContent = `downloaded trades_${from}_${to}.${ext} · ${d.n_trades} trades · `
      + `${d.window ? `${d.window.start}→${d.window.end}` : ""}`;
  } catch (e) {
    el.textContent = `${format} export failed: ${e.message}`;
  }
}

async function showForwardChart(symbol) {  if (!symbol) return;
  try {
    const d = await api(`/api/paper/datasets/bhav/series?symbol=${encodeURIComponent(symbol)}&days=0`);
    if (typeof showMainChart === "function") {
      showMainChart(d.rows || [], { symbol, initialCount: 120,
                                    anchorDate: _replay.cursorDate });
    } else {
      $("chart").innerHTML = candleChart(d.rows || [], {});
    }
    $("chart-title").textContent = `${symbol} · lookahead candidate`;
  } catch (e) {
    $("fwd-winners").textContent = `chart load failed: ${e.message}`;
  }
}


function _renderScanFunnel(info) {
  const el = $("replay-funnel");
  if (!el) return;
  const top = Object.entries(info.reasons || {}).sort((a, b) => b[1] - a[1]).slice(0, 3)
    .map(([k, v]) => `${k}×${v}`).join(", ");
  const pass = info.passSymbol
    ? `PASS ${info.passSymbol} (rank ${info.passRank})` : "no PASS — slot stays empty";
  el.textContent = `scan ${info.replaces} @${info.cursor} [${info.universe || "all"}]: ${info.total} candidates → `
    + `${info.bandFail} band-fail → ${info.evaluated} evaluated → ${info.rejected} reject · ${pass}`
    + (info.passSymbol && info.passFloor != null ? ` · floor ≥${info.passFloor}%` : "")
    + (!info.passSymbol ? " · floors 8/5/3/0% exhausted" : "")
    + (top ? ` · top: ${top}` : "");
}

function _replayNote(text) {
  const el = $("replay-msg");
  if (el) el.textContent = `${el.textContent ? el.textContent + " · " : ""}${text}`;
}

// manual.js loads last; typeof passes via hoisting but the body must not hit TDZ
// (paper_manual.js declares _manualWired with var, so an early call is safe).
if (typeof ensureManualWired === "function") ensureManualWired();

window.jumpPosChart = function (i, mode, dateStr) {
  const slotPositions = _replay.positions.filter((x) => (x._slot ?? 0) === i);
  const p = slotPositions.length ? slotPositions[slotPositions.length - 1] : _replay.positions[i];
  if (!p) return;
  const fullBars = _replay.barsBySymbol[p.symbol] || [];
  if (!fullBars.length) return;
  const cur = _posViews[i];
  const view = chartJumpView(fullBars.length, cur ? cur.count : 60, mode,
    dateIndexOf(fullBars, dateStr));
  _posViews[i] = { ...view, cursorIdx: cursorIndexOf(fullBars) };
  renderPositionPanel(i);
};

["C2", "C3", "C4"].forEach((key, i) => {
  const panel = document.querySelector(`[data-chart-key="${key}"]`);
  if (panel) panel.addEventListener("pointerdown", () => window.selectChartPanel(key));
});
