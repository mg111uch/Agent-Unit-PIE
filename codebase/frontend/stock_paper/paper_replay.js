// Replay stepper core: session state, panels/table, capital/book, play/keyboard.
// Replacement and pattern-box logic lives in paper_replace.js (runtime calls only).

// --- replay stepper -------------------------------------------------
// Steps the manual replay API's positions forward over the bar calendar
// without lookahead: every render slices each series at the cursor date.
const _replay = {
  positions: [], barsBySymbol: {}, cursorDate: null, calendar: [], selected: null, exits: {}, booked: {},
  replacedFor: new Set(), replacing: false, replaceQueue: [],
};

const _posViews = [];
const _posSyncRegistered = [false, false, false];

const REPLAY_BASE = 50000;

const REPLAY_SLEEVES = 3;


function _replayBadge(status) {
  const map = {
    OPEN: "badge cache", TARGET_HIT: "badge live", INVALIDATED: "badge neg",
    TIME_STOP: "badge dim", PENDING_ENTRY: "badge dim", BOOKED: "badge live",
  };
  return map[status] || "badge dim";
}

async function startReplay() {
  stopPlay();
  if (typeof loadReplayState === "function") {
    const saved = loadReplayState();
    if (saved && !saved.barsPending && typeof restoreReplay === "function") { restoreReplay(saved); return; }
  }
  $("replay-msg").textContent = "Loading replay…";
  try {
    const d = await api("/api/paper/manual/replay");
    _replay.positions = d.positions || [];
    const loaded = await Promise.all(_replay.positions.map(async (p) => {
      const s = await api(`/api/paper/datasets/bhav/series?symbol=${encodeURIComponent(p.symbol)}&days=0`);
      return [p.symbol, s.rows || []];
    }));
    _replay.barsBySymbol = Object.fromEntries(loaded);
    const dates = new Set();
    Object.values(_replay.barsBySymbol).forEach((rows) =>
      rows.forEach((r) => dates.add(String(r.date).slice(0, 10))));
    _replay.calendar = [...dates].sort();
    const entries = _replay.positions.map((p) => String(p.entry_date).slice(0, 10)).filter(Boolean).sort();
    // Optional: the starting book keeps only positions whose pattern is selected.
    // Read the checkbox DOM (what the operator sees), not localStorage, which can
    // be stale when the pattern cards were never wired.
    const boxes = [...document.querySelectorAll("[data-pattern]")];
    const selected = boxes.length
      ? new Set(boxes.filter((el) => el.checked).map((el) => patternToken(el.dataset.pattern)))
      : new Set(enabledPatterns());
    window._replaySelected = [...selected].sort();
    if ($("replay-flatstart") && $("replay-flatstart").checked) {
      _replay.positions = [];   // backtest starts flat; auto-enter fills from the timeline
    } else if ($("replay-respect-patterns") && $("replay-respect-patterns").checked) {
      _replay.positions = _replay.positions.filter(
        (p) => selected.has(patternToken(p.pattern)));
    }
    _replay.cursorDate = entries[0] || _replay.calendar[0] || null;
    _replay.selected = _replay.positions[0] || null;
    _replay.exits = {};
    _replay.booked = {};
    _replay.positions.forEach((p, i) => {
      p._slot = i;
      p._sleeve = REPLAY_BASE / REPLAY_SLEEVES;
    });
    _replay._initialPositions = JSON.parse(JSON.stringify(_replay.positions));
    _replay.replacedFor = new Set();
    _replay.replaceRetry = {};
    _replay._fwdKey = null;
    if ($("fwd-winners")) $("fwd-winners").textContent = "";
    _replay.replacing = false;
    _replay.replaceQueue = [];
    _replay._snapshots = {};
    _replay._gen = (_replay._gen || 0) + 1;
    _posViews.length = 0;
    $("replay-rationale").innerHTML = _replay.positions.length
      ? _replay.positions.map((p) =>
        `<p><strong>${esc(p.symbol)} · ${_patternShort(p.pattern)}</strong> — `
        + `${esc(p.rationale || "rationale not recorded")}</p>`).join("")
      : '<p class="empty">No positions in replay session.</p>';
    $("replay-msg").textContent = `${_replay.positions.length} positions`
      + (window._replaySelected ? ` · patterns ${_replaySelected.join("/")}` : "")
      + `${d.note ? " · " + d.note : ""}${d.asof ? " · asof " + d.asof : ""}`;
    ["replay-step-next", "replay-step-back", "replay-reset"].forEach((id) => {
      $(id).disabled = !_replay.calendar.length;
    });
    renderReplay();
    loadPatternBoxes(_replay.cursorDate);
  } catch (e) { $("replay-msg").textContent = `Error: ${e.message}`; }
}

// Backward stepping must restore the exact prior UI state: a forward
// step can push an auto-replacement row (and its slot chart), set a
// `replacedFor` key, or extend the replace queue. Snapshot the mutable
// replay state before every forward advance and restore on the way
// back, keyed by calendar index.
function _replaySnapshot() {
  return {
    _cursorDate: _replay.cursorDate,
    positions: _replay.positions.map((p) => ({ ...p })),
    exits: { ..._replay.exits },
    booked: { ..._replay.booked },
    replacedFor: [..._replay.replacedFor],
    replaceRetry: { ..._replay.replaceRetry },
    replaceQueue: [..._replay.replaceQueue],
    fwdKey: _replay._fwdKey,
    fwdHtml: $("fwd-winners") ? $("fwd-winners").innerHTML : "",
    selected: _replay.selected ? { ..._replay.selected } : null,
  };
}

function _replayRestore(snap) {
  // Takes made at/after the restore cursor were pushed after the snapshot;
  // the snapshot predates them, so mark-based filtering is the safety net
  // for any push that landed after the snapshot was captured.
  const snapIdx = _replay.calendar.indexOf(snap._cursorDate);
  _replay.positions = snap.positions.filter((p) => {
    const at = (p._takenAtIdx ?? -1);
    return at < 0 || at <= snapIdx; // a take at date K is part of date K's book
  });
  _replay.exits = snap.exits;
  _replay.booked = snap.booked;
  _replay.replacedFor = new Set(snap.replacedFor);
  _replay.replaceRetry = snap.replaceRetry || {};
  _replay.replaceQueue = snap.replaceQueue;
  _replay._fwdKey = snap.fwdKey;
  if ($("fwd-winners")) $("fwd-winners").innerHTML = snap.fwdHtml || "";
  _replay.replacing = false;
  _replay._gen = (_replay._gen || 0) + 1; // invalidate in-flight async pushes
  _replay.selected = _replay.positions.find(
    (p) => snap.selected && p.symbol === snap.selected.symbol
      && String(p.entry_date) === String(snap.selected.entry_date)) || _replay.positions[0] || null;
  _posViews.length = 0;
}

// Fallback when no snapshot exists for the target index (stepping back
// past the start point or mid-jump): drop positions pushed after that
// date (stamped `_takenAtIdx`), bookings made after it, and replacement
// keys whose exit date is after it. Original session positions carry no
// stamp and are always kept.
function _replayReconstruct(targetIdx) {
  const targetDate = _replay.calendar[targetIdx];
  _replay.positions = _replay.positions.filter(
    (p) => p._takenAtIdx == null || p._takenAtIdx <= targetIdx);
  Object.keys(_replay.booked).forEach((sym) => {
    if (String(_replay.booked[sym].date).slice(0, 10) > targetDate) delete _replay.booked[sym];
  });
  _replay.replacedFor = new Set([..._replay.replacedFor].filter((k) => {
    const exitDate = String(k).split("|")[2] || "";
    return exitDate <= targetDate;
  }));
  _replay.replaceRetry = Object.fromEntries(
    Object.entries(_replay.replaceRetry || {}).filter(([k]) => {
      const exitDate = String(k).split("|")[2] || "";
      return exitDate <= targetDate;
    }));
  _replay.replacing = false;
  _replay.replaceQueue = [];
  _replay._fwdKey = null;
  if ($("fwd-winners")) $("fwd-winners").textContent = "";
  _replay._gen = (_replay._gen || 0) + 1;
  _posViews.length = 0;
}

function advanceReplay(step) {
  if (!_replay.calendar.length) return;
  const i = Math.max(0, _replay.calendar.indexOf(_replay.cursorDate));
  const next = Math.max(0, Math.min(_replay.calendar.length - 1, i + step));
  if (next === i) return;
  if (step > 0) {
    (_replay._snapshots ??= {})[i] = _replaySnapshot();
    // A new forward branch invalidates snapshots past the landing index.
    Object.keys(_replay._snapshots).forEach((k) => {
      if (Number(k) >= next) delete _replay._snapshots[k];
    });
  } else {
    const snap = (_replay._snapshots || {})[next];
    if (snap) _replayRestore(snap);
    else _replayReconstruct(next); // never visited that index: rebuild by stamps
  }
  _replay.cursorDate = _replay.calendar[next];
  renderReplay();
  loadPatternBoxes(_replay.cursorDate);
}

let _playTimer = null;

function stopPlay() {
  if (_playTimer) { clearInterval(_playTimer); _playTimer = null; }
  const btn = $("replay-play");
  if (btn) btn.textContent = "▶ Play";
}

function startPlay() {
  if (_playTimer || !_replay.calendar.length) return;
  const speed = Math.max(100, Number($("replay-speed")?.value) || 500);
  $("replay-play").textContent = "⏸ Pause";
  _playTimer = setInterval(() => {
    const i = Math.max(0, _replay.calendar.indexOf(_replay.cursorDate));
    if (i >= _replay.calendar.length - 1) { stopPlay(); return; }
    advanceReplay(1);
  }, speed);
}

function togglePlay() { _playTimer ? stopPlay() : startPlay(); }

async function resetReplay() {
  if (!_replay.calendar.length) return;
  stopPlay();
  if (typeof clearReplayState === "function") clearReplayState();
  // Reload from the server so Reset re-applies the CURRENT pattern / universe
  // selection instead of restoring the book loaded at the first start.
  await startReplay();
  // Land one session before the first entry (session 120 for the stock fixture).
  const i = _replay.calendar.indexOf(_replay.cursorDate);
  if (i > 0) advanceReplay(-1);
}

const REPLAY_PANELS = 3;

function cursorIndexOf(fullBars) {
  const cursor = String(_replay.cursorDate || "").slice(0, 10);
  const exact = fullBars.findIndex((b) => String(b.date).slice(0, 10) === cursor);
  if (exact >= 0) return exact;
  let last = -1;
  fullBars.forEach((b, i) => { if (String(b.date).slice(0, 10) <= cursor) last = i; });
  return last >= 0 ? last : fullBars.length - 1;
}

function cursorAnchoredView(cursorIdx, count = 60) {
  return { start: Math.max(0, cursorIdx - count + 1), count };
}

function slotPos(i) { const s = _replay.positions.filter((x) => (x._slot ?? 0) === i); return s.length ? s[s.length - 1] : _replay.positions[i]; }

function renderPositionPanel(i) {
  const p = slotPos(i);
  const title = $(`pos-title-${i}`);
  const panel = $(`chart-pos-${i}`);
  if (!p) {
    title.textContent = `Position ${i + 1} — start replay`;
    panel.innerHTML = '<p class="empty">Start replay to load position chart</p>';
    return;
  }
  title.textContent = `${p.symbol} · ${_patternShort(p.pattern)} · entry `
    + `${String(p.entry_date).slice(0, 10)} @${num(p.entry_price, 2)}`;
  const fullBars = _replay.barsBySymbol[p.symbol] || [];
  const cursorIdx = cursorIndexOf(fullBars);
  const peek15 = typeof _future15On !== "undefined" && _future15On;
  const prev = _posViews[i];
  let view;
  if (peek15) {
    view = { start: Math.max(0, cursorIdx - 45), count: 61 };
  } else if (!prev) {
    view = cursorAnchoredView(cursorIdx);
  } else {
    // Follow the cursor only while the user was parked at it; a user-panned
    // window stays where it was.
    const following = prev.start + prev.count - 1 === prev.cursorIdx;
    view = {
      start: following ? Math.max(0, cursorIdx - prev.count + 1) : prev.start,
      count: prev.count,
    };
  }
  const sliced = sliceView(fullBars, view);
  _posViews[i] = { ...sliced.view, cursorIdx };
  const bars = sliced.rows;
  const rangeEl = $(`chart-range-pos${i}`);
  if (rangeEl) rangeEl.textContent = bars.length
    ? `range ${String(bars[0].date).slice(0, 10)} → ${String(bars[bars.length - 1].date).slice(0, 10)} · ${bars.length}/${fullBars.length} bars`
    : "";
  const entryFullIdx = fullBars.findIndex(
    (b) => String(b.date).slice(0, 10) === String(p.entry_date).slice(0, 10));
  const entrySliceIdx = entryFullIdx - sliced.view.start;
  const entryMarker = entrySliceIdx >= 0 && entrySliceIdx < bars.length
    ? { idx: entrySliceIdx, label: `entry ${String(p.entry_date).slice(0, 10)}` }
    : null;
  let patternGeom = null;
  const geom = p.pattern_geom;
  if (geom && typeof geom === "object") {
    const idx = (value) => bars.findIndex(
      (b) => String(b.date).slice(0, 10) === String(value).slice(0, 10));
    let startIdx = idx(geom.start_date);
    const endIdx = idx(geom.end_date);
    const markIdx = idx(geom.mark_date);
    if (startIdx < 0 && markIdx >= 0) startIdx = 0; // window starts mid-base
    if (startIdx >= 0 && endIdx >= 0 && markIdx >= 0) {
      patternGeom = {
        kind: geom.kind, startIdx, endIdx, markIdx,
        top: geom.top, bottom: geom.bottom, label: geom.label,
      };
    }
  }
  const cursorInSlice = cursorIdx - sliced.view.start;
  panel.innerHTML = candleChart(bars, {
    overlay: { invalidation: p.invalidation, target: p.target },
    futureFromIdx: cursorInSlice + 1,
    cursorIdx: cursorInSlice,
    ...(entryMarker ? { entryMarker } : {}),
    ...(patternGeom ? { patternGeom } : {}),
  });
  const svg = panel.querySelector("svg");
  if (!_posSyncRegistered[i] && typeof registerChartPanel === "function") {
    _posSyncRegistered[i] = true;
    registerChartPanel(`C${i + 2}`,
      () => { const pos = slotPos(i); return pos ? (_replay.barsBySymbol[pos.symbol] || []) : []; },
      () => _posViews[i] || { start: 0, count: 60 },
      (v) => { if (typeof _future15On !== "undefined" && _future15On) return; const pos = slotPos(i); const rows2 = pos ? (_replay.barsBySymbol[pos.symbol] || []) : [];
        _posViews[i] = { ...v, cursorIdx: cursorIndexOf(rows2) }; renderPositionPanel(i); });
  }
  attachChartHover(svg, bars, { ohlcEl: $(`pos-ohlc-${i}`), volEl: $(`pos-vol-${i}`) },
    { syncId: "charts", panelKey: `pos${i}` });
  attachChartPan(svg, () => ({ ..._posViews[i], total: fullBars.length }), (nv) => {
    if (nv == null) {
      const freshIdx = cursorIndexOf(_replay.barsBySymbol[p.symbol] || []);
      _posViews[i] = { ...cursorAnchoredView(freshIdx), cursorIdx: freshIdx };
    } else {
      _posViews[i] = { ..._posViews[i], start: nv.start, count: nv.count || _posViews[i].count };
      if (!(typeof _future15On !== "undefined" && _future15On)) broadcastView(`C${i + 2}`, fullBars, _posViews[i]);
    }
    renderPositionPanel(i);
  });
}

function renderPositionCharts() {
  for (let i = 0; i < REPLAY_PANELS; i++) renderPositionPanel(i);
}

async function renderReplay() {
  if (!_replay.calendar.length) return;
  const idx = Math.max(0, _replay.calendar.indexOf(_replay.cursorDate));
  $("replay-cursor").textContent =
    `Cursor: ${_replay.cursorDate} · session ${idx + 1} of ${_replay.calendar.length}`
    + ` · snapshots ${Object.keys(_replay._snapshots || {}).length}`;
  _replay._renderSeq = (_replay._renderSeq || 0) + 1;
  const seq = _replay._renderSeq;
  let vm;
  try {
    vm = await api("/api/paper/manual/replay/state", { method: "POST", body: JSON.stringify({
      cursor_date: _replay.cursorDate,
      positions: _replay.positions,
      booked: _replay.booked,
      calendar: _replay.calendar,
      replaced_for: [..._replay.replacedFor],
      replace_retry: _replay.replaceRetry }) });
  } catch (e) {
    $("replay-msg").textContent = `state error: ${e.message}`;
    return;
  }
  if (seq !== _replay._renderSeq) return;   // a newer render landed
  _replay._lastView = vm.rows || [];
  paintReplay(vm);
  applyReplayActions(vm.actions);
  renderPositionCharts();
  const atEnd = idx >= _replay.calendar.length - 1;
  const atStart = idx <= 0;
  $("replay-step-next").disabled = atEnd;
  $("replay-step-back").disabled = atStart;
  if (typeof saveReplayState === "function") saveReplayState();
}

function applyReplayActions(actions) {
  if (!actions || !_replay.positions.length && !(actions.free_slots || []).length) return;
  if (actions.replaced_for) _replay.replacedFor = new Set(actions.replaced_for);
  if (actions.replace_retry) _replay.replaceRetry = actions.replace_retry;
  const alloc = actions.alloc ?? REPLAY_BASE / REPLAY_SLEEVES;
  _replay._alloc = alloc;
  _replay._activeSlots = actions.active_slots || [];
  (actions.closed || []).forEach((a) => {
    const p = _replay.positions[a.index];
    if (!p) return;
    _replay.replacedFor.add(a.key);
    findReplacement({ p, exitDate: a.exit_date, exitPrice: a.exit_price,
      key: a.key, sleeve: a.sleeve });
  });
  (actions.free_slots || []).forEach((slot) => {
    findReplacement({
      p: { symbol: "", _slot: slot, _sleeve: alloc, entry_price: 0 },
      exitDate: _replay.cursorDate, exitPrice: NaN, fresh: true });
  });
}

function paintReplay(vm) {
  const rows = (vm.rows || []).map((r, i) => {
    const p = _replay.positions[i];
    const pnl = r.gross == null ? "—"
      : `${num(r.gross, 2)}% (${num(r.net, 2)}%)${r.status === "OPEN" ? " now" : ""}`;
    const pct = Number(r.pct_target) || 0;
    const pctColor = pct >= 100 ? "#3fae77" : r.status === "INVALIDATED" ? "#d9616a" : "#e0a83c";
    const nowText = r.now_date
      ? `${esc(String(r.now_date).slice(0, 10))} ${num(r.now_price, 2)}` : "—";
    return `<tr class="cand-row${_replay.selected === p ? " active" : ""}" data-replay-i="${i}">
      <td class="mono">${esc(r.symbol)}</td><td>${_patternShort(r.pattern)}</td>
      <td class="mono">${esc(String(r.entry_date).slice(0, 10))}@${num(r.entry_price, 2)}</td>
      <td class="mono">${nowText}</td>
      <td class="mono" title="trading sessions held">${r.days == null ? "—" : r.days}</td>
      <td class="mono ${r.gross != null && r.gross >= 0 ? "pos" : "neg"}">${pnl}</td>
      <td class="mono">${num(r.dist_inv, 2)}</td>
      <td class="mono">${num(r.dist_target, 2)}</td>
      <td><div style="display:inline-block;width:64px;height:8px;background:#222733;border-radius:4px;overflow:hidden;vertical-align:middle"><div style="width:${pct.toFixed(1)}%;height:100%;background:${pctColor}"></div></div> ${pct.toFixed(0)}%</td>
      <td><span class="${_replayBadge(r.status)}">${esc(r.status)}</span></td>
      <td class="mono">${r.qty || "—"}</td>
      <td class="mono">${r.qty ? num(r.value_now, 0) : "—"}</td>
      <td class="mono">${r.qty ? num(r.charges, 0) : "—"}</td>
      <td><button type="button" data-book="${esc(r.symbol)}" title="books at cursor close, replay only" ${r.can_book ? "" : "disabled"}>Book</button></td></tr>`;
  }).join("");
  $("replay-capital").textContent =
    `Base ₹${num(REPLAY_BASE, 0)} · Sleeve ₹${num(REPLAY_BASE / REPLAY_SLEEVES, 0)} ×${REPLAY_SLEEVES}`
    + ` · Charges ₹${num(vm.charges_total, 0)} · Current capital ₹${num(vm.capital_now, 0)} (at ${_replay.cursorDate})`;
  if ($("replay-outcomes")) {
    const o = vm.outcomes || {};
    $("replay-outcomes").textContent =
      `Target hits: ${o.TARGET_HIT || 0} · SL hits: ${o.INVALIDATED || 0}`
      + ` · Time exits: ${o.TIME_STOP || 0} · Booked: ${o.BOOKED || 0}`
      + ` · Open: ${o.OPEN || 0} · Pending: ${o.PENDING_ENTRY || 0}`;
  }
  $("replay-table").innerHTML = `<div class="scroll"><table><thead><tr>
    <th>Symbol</th><th>Pattern</th><th>Entry</th><th>Now</th><th>Days</th><th>PnL% gross (net)</th>
    <th>Dist invalid%</th><th>Dist target%</th><th>→Target</th><th>Status</th>
    <th>Qty</th><th>Value now</th><th>Charges</th><th>Book</th></tr></thead>
    <tbody>${rows}</tbody></table></div>`;
  $("replay-table").querySelectorAll("tr[data-replay-i]").forEach((tr) => {
    tr.onclick = () => {
      _replay.selected = _replay.positions[Number(tr.dataset.replayI)];
      renderReplay();
    };
  });
  $("replay-table").querySelectorAll("button[data-book]").forEach((btn) => {
    btn.onclick = (ev) => {
      ev.stopPropagation();
      const i = Number(btn.closest("tr").dataset.replayI);
      const p = _replay.positions[i];
      const view = (_replay._lastView || [])[i];
      if (!p || _replay.booked[p.symbol] || !view || !view.can_book
          || view.now_price == null) return;
      _replay.booked[p.symbol] = { date: _replay.cursorDate, price: view.now_price };
      renderReplay();
    };
  });
}


