// Chart rendering core: candles/subplots, weekly aggregation and the main-chart
// state. Pan/hover helpers live in paper_pan.js.


function _chartBars(rows) {
  return rows.filter((r) => Number.isFinite(Number(r.open)) && Number.isFinite(Number(r.close)));
}

function chartScale(rows) {
  const bars = _chartBars(rows);
  if (!bars.length) return { hi: null, lo: null };
  return {
    hi: Math.max(...bars.map((r) => Number(r.high ?? r.close))),
    lo: Math.min(...bars.map((r) => Number(r.low ?? r.close))),
  };
}

function _sma(values, window) {
  const out = new Array(values.length).fill(null);
  let sum = 0;
  for (let i = 0; i < values.length; i++) {
    sum += values[i];
    if (i >= window) sum -= values[i - window];
    if (i >= window - 1) out[i] = sum / window;
  }
  return out;
}

function _polyline(points, color, width = 1.4) {
  if (points.length < 2) return "";
  const pts = points.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  return `<polyline fill="none" stroke="${color}" stroke-width="${width}" vector-effect="non-scaling-stroke" points="${pts}"/>`;
}

function candleChart(rows, opts = {}) {
  const bars = _chartBars(rows);
  if (bars.length < 2) return '<p class="empty">Need at least 2 bars to chart.</p>';
  const W = 640, H = 404;
  const pTop = 18, pBot = 214, vTop = 226, vBot = 260, dTop = 272, dBot = 306,
    tTop = 318, tBot = 352, xLabelY = 392;
  const scale = opts.scale || {};
  const hasScale = Number.isFinite(Number(scale.hi)) && Number.isFinite(Number(scale.lo));
  let hi = hasScale ? Number(scale.hi) : Math.max(...bars.map((r) => Number(r.high ?? r.close)));
  let lo = hasScale ? Number(scale.lo) : Math.min(...bars.map((r) => Number(r.low ?? r.close)));
  const rawSpan = hi - lo;
  if (!hasScale && rawSpan > 0) {  // window scale with 6% padding
    hi += rawSpan * 0.06;
    lo -= rawSpan * 0.06;
  }
  const span = (hi - lo) || 1;
  const y = (v) => pBot - (Number(v) - lo) / span * (pBot - pTop);
  const step = W / bars.length;
  const bw = Math.max(1, Math.min(10, step * 0.62));
  const maxVol = Math.max(...bars.map((r) => Number(r.qty) || 0)) || 1;
  const maxTurn = Math.max(...bars.map((r) => Number(r.turnover_lacs) || 0)) || 1;

  const candleParts = bars.map((r, i) => {
    const x = (i + 0.5) * step;
    const o = Number(r.open), c = Number(r.close);
    const h = Number(r.high ?? c), l = Number(r.low ?? c);
    const color = c >= o ? "#3fae77" : "#d9616a";
    const bodyTop = Math.min(y(o), y(c));
    const bodyH = Math.max(1, Math.abs(y(o) - y(c)));
    const volH = (Number(r.qty) || 0) / maxVol * (vBot - vTop);
    const turnH = (Number(r.turnover_lacs) || 0) / maxTurn * (tBot - tTop);
    return `<line x1="${x.toFixed(1)}" y1="${y(Math.max(o, c, h)).toFixed(1)}" x2="${x.toFixed(1)}"`
      + ` y2="${y(Math.min(o, c, l)).toFixed(1)}" stroke="${color}" stroke-width="1"`
      + ` vector-effect="non-scaling-stroke"/>`
      + `<rect x="${(x - bw / 2).toFixed(1)}" y="${bodyTop.toFixed(1)}" width="${bw.toFixed(1)}"`
      + ` height="${bodyH.toFixed(1)}" fill="${color}"/>`
      + `<rect x="${(x - bw / 2).toFixed(1)}" y="${(vBot - volH).toFixed(1)}" width="${bw.toFixed(1)}"`
      + ` height="${volH.toFixed(1)}" fill="${color}" opacity="0.4"/>`
      + `<rect x="${(x - bw / 2).toFixed(1)}" y="${(tBot - turnH).toFixed(1)}" width="${bw.toFixed(1)}"`
      + ` height="${turnH.toFixed(1)}" fill="#7d8aa5" opacity="0.55"/>`;
  });
  const futureFrom = Number.isInteger(opts.futureFromIdx) ? opts.futureFromIdx : null;
  const splitAt = futureFrom == null ? candleParts.length
    : Math.max(0, Math.min(candleParts.length, futureFrom));
  const candles = candleParts.slice(0, splitAt).join("")
    + (splitAt < candleParts.length
      ? `<g opacity="0.35">${candleParts.slice(splitAt).join("")}</g>` : "");
  const cursorAt = Number.isInteger(opts.cursorIdx) ? opts.cursorIdx : null;
  let cursorMark = "";
  if (cursorAt != null && cursorAt >= 0 && cursorAt < bars.length) {
    const cx = (cursorAt + 0.5) * step;
    const anchor = cx < 50 ? "start" : cx > W - 50 ? "end" : "middle";
    cursorMark = `<line x1="${cx.toFixed(1)}" y1="${pTop}" x2="${cx.toFixed(1)}" y2="${pBot}"`
      + ` stroke="#7cc4ff" stroke-width="1" stroke-dasharray="3 3" vector-effect="non-scaling-stroke"/>`
      + `<text x="${cx.toFixed(1)}" y="${pTop - 4}" fill="#7cc4ff" font-size="9"`
      + ` text-anchor="${anchor}">${esc(String(bars[cursorAt].date).slice(0, 10))}</text>`;
  }
  const entry = opts.entryMarker;
  let entryMark = "";
  if (entry && Number.isInteger(entry.idx) && entry.idx >= 0 && entry.idx < bars.length) {
    const ex = (entry.idx + 0.5) * step;
    const yH = y(Number(bars[entry.idx].high ?? bars[entry.idx].close));
    const anchor = ex < 50 ? "start" : ex > W - 50 ? "end" : "middle";
    entryMark = `<polygon points="${(ex - 5).toFixed(1)},${(yH - 14).toFixed(1)}`
      + ` ${(ex + 5).toFixed(1)},${(yH - 14).toFixed(1)} ${ex.toFixed(1)},${(yH - 4).toFixed(1)}"`
      + ` fill="#e0a83c"/>`
      + `<text x="${ex.toFixed(1)}" y="${Math.max(10, yH - 18).toFixed(1)}" fill="#e0a83c"`
      + ` font-size="9" text-anchor="${anchor}">${esc(entry.label || "entry")}</text>`;
  }

  let grid = "";
  for (let g = 0; g < 5; g++) {
    const value = lo + span * g / 4;
    const gy = y(value);
    grid += `<line x1="0" y1="${gy.toFixed(1)}" x2="${W}" y2="${gy.toFixed(1)}" stroke="#1c212b"`
      + ` stroke-width="1" vector-effect="non-scaling-stroke"/>`
      + `<text x="${W - 4}" y="${(gy - 2).toFixed(1)}" fill="#6b7482" font-size="9" text-anchor="end">${num(value, 2)}</text>`;
  }

  const nTicks = Math.min(6, bars.length);
  let dateTicks = "";
  for (let k = 0; k < nTicks; k++) {
    const i = nTicks === 1 ? 0 : Math.round(k * (bars.length - 1) / (nTicks - 1));
    const x = (i + 0.5) * step;
    const anchor = x < 50 ? "start" : x > W - 50 ? "end" : "middle";
    dateTicks += `<text x="${x.toFixed(1)}" y="${xLabelY}" fill="#6b7482" font-size="9"`
      + ` text-anchor="${anchor}">${esc(String(bars[i].date).slice(0, 10))}</text>`;
  }

  const closes = bars.map((r) => Number(r.close));
  const maPoints = (arr) => arr.map((v, i) => (v == null ? null : [(i + 0.5) * step, y(v)])).filter(Boolean);
  const ma20 = _polyline(maPoints(_sma(closes, 20)), "#e0a83c");
  const ma50 = _polyline(maPoints(_sma(closes, 50)), "#4f8ff7");

  const xAt = (i) => (i + 0.5) * step;
  const pg = opts.patternGeom;
  let pattern = "";
  if (pg && Number.isInteger(pg.startIdx) && Number.isInteger(pg.endIdx)
      && pg.startIdx >= 0 && pg.endIdx >= 0 && pg.startIdx < bars.length && pg.endIdx < bars.length) {
    const top = Number(pg.top), bottom = Number(pg.bottom);
    if (Number.isFinite(top) && Number.isFinite(bottom)) {
      const x1 = Math.max(0, xAt(pg.startIdx) - bw / 2);
      const x2 = Math.min(W, xAt(pg.endIdx) + bw / 2);
      const yTop = y(top), yBot = y(bottom);
      const rectY = Math.min(yTop, yBot);
      const rectH = Math.abs(yBot - yTop);
      const markIdx = Number.isInteger(pg.markIdx) && pg.markIdx >= 0 && pg.markIdx < bars.length
        ? pg.markIdx : null;
      const label = String(pg.label || pg.kind || "pattern");
      const anchorEnd = x1 > W * 0.55;
      pattern = `<rect x="${x1.toFixed(1)}" y="${rectY.toFixed(1)}" width="${Math.max(0, x2 - x1).toFixed(1)}"`
        + ` height="${rectH.toFixed(1)}" fill="#e0a83c" fill-opacity="0.12" stroke="#e0a83c"`
        + ` stroke-dasharray="4 3" stroke-width="1"/>`
        + (markIdx != null
          ? `<line x1="${xAt(markIdx).toFixed(1)}" y1="${yTop.toFixed(1)}" x2="${xAt(markIdx).toFixed(1)}"`
            + ` y2="${pBot}" stroke="#e0a83c" stroke-width="1" stroke-dasharray="2 2" vector-effect="non-scaling-stroke"/>`
          : "")
        + `<text x="${anchorEnd ? W - 4 : (x1 + 4).toFixed(1)}" y="${Math.max(12, yTop - 6).toFixed(1)}"`
        + ` fill="#e0a83c" font-size="9" text-anchor="${anchorEnd ? "end" : "start"}">${esc(label)}</text>`;
    }
  }

  const segments = [];
  let current = [];
  bars.forEach((r, i) => {
    const dv = Number(r.deliv_per);
    const has = r.deliv_per != null && r.deliv_per !== "" && Number.isFinite(dv);
    if (has) current.push([(i + 0.5) * step, dBot - Math.max(0, Math.min(100, dv)) / 100 * (dBot - dTop)]);
    else if (current.length) { segments.push(current); current = []; }
  });
  if (current.length) segments.push(current);
  const delivery = segments.map((s) => _polyline(s, "#a78bfa", 1.2)).join("");

  const overlay = opts.overlay || {};
  let overlays = "";
  [["invalidation", "#d9616a"], ["target", "#3fae77"],
    ["base_high", "#8a94a6"], ["gap_ref", "#8a94a6"]].forEach(([name, color]) => {
    const value = Number(overlay[name]);
    if (!Number.isFinite(value) || value < lo || value > hi) return;
    const oy = y(value);
    overlays += `<line x1="0" y1="${oy.toFixed(1)}" x2="${W}" y2="${oy.toFixed(1)}" stroke="${color}"`
      + ` stroke-width="1" stroke-dasharray="4 3" vector-effect="non-scaling-stroke"/>`
      + `<text x="${W - 4}" y="${(oy - 2).toFixed(1)}" fill="${color}" font-size="9" text-anchor="end">`
      + `${esc(name)} ${num(value, 2)}</text>`;
  });

  return `<svg viewBox="0 0 ${W} ${H}" width="100%" preserveAspectRatio="xMidYMid meet"
    style="height:auto;background:#0b0e13;border:1px solid #222733;border-radius:6px;margin-bottom:10px">
    ${grid}
    <line x1="0" y1="${pBot}" x2="${W}" y2="${pBot}" stroke="#2a2f3a" vector-effect="non-scaling-stroke"/>
    <line x1="0" y1="${vBot}" x2="${W}" y2="${vBot}" stroke="#2a2f3a" vector-effect="non-scaling-stroke"/>
    <line x1="0" y1="${dBot}" x2="${W}" y2="${dBot}" stroke="#2a2f3a" vector-effect="non-scaling-stroke"/>
    <line x1="0" y1="${tBot}" x2="${W}" y2="${tBot}" stroke="#2a2f3a" vector-effect="non-scaling-stroke"/>
    <g class="chart-body">
    ${pattern}
    ${candles}
    ${cursorMark}
    ${entryMark}
    ${ma20}${ma50}${delivery}
    ${dateTicks}
    </g>
    ${overlays}
    <text x="4" y="${vTop - 4}" fill="#6b7482" font-size="9">volume</text>
    <text x="4" y="${dTop - 4}" fill="#6b7482" font-size="9">delivery %</text>
    <text x="4" y="${tTop - 4}" fill="#6b7482" font-size="9">turnover (lac)</text>
    <text x="${W - 4}" y="12" fill="#6b7482" font-size="9" text-anchor="end">MA20 <tspan fill="#e0a83c">━</tspan> MA50 <tspan fill="#4f8ff7">━</tspan></text>
    <line class="xh" x1="0" y1="${pTop}" x2="0" y2="${dBot}" stroke="#7cc4ff" stroke-width="1"
      stroke-dasharray="2 2" vector-effect="non-scaling-stroke" opacity="0"/>
    </svg>`;
}

function aggregateWeekly(rows) {
  const groups = new Map();
  rows.forEach((r) => {
    const d = new Date(`${String(r.date).slice(0, 10)}T00:00:00Z`);
    if (isNaN(d)) return;
    const monday = new Date(d);
    monday.setUTCDate(d.getUTCDate() - ((d.getUTCDay() + 6) % 7));
    const key = monday.toISOString().slice(0, 10);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(r);
  });
  return [...groups.entries()].sort((a, b) => a[0].localeCompare(b[0])).map(([date, rs]) => {
    const dv = rs.map((r) => Number(r.deliv_per)).filter(Number.isFinite);
    return {
      date,
      open: Number(rs[0].open),
      high: Math.max(...rs.map((r) => Number(r.high ?? r.close))),
      low: Math.min(...rs.map((r) => Number(r.low ?? r.close))),
      close: Number(rs[rs.length - 1].close),
      qty: rs.reduce((s, r) => s + (Number(r.qty) || 0), 0),
      deliv_per: dv.length ? dv.reduce((a, b) => a + b, 0) / dv.length : null,
      turnover_lacs: rs.reduce((s, r) => s + (Number(r.turnover_lacs) || 0), 0),
    };
  });
}

let _mainRows = [];
let _mainView = { start: 0, count: 0 };
let _mainOpts = {};
let _mainAnchor = null;
let _mainDaily = [];
let _mainSymbol = null;
let _mainWeekly = false;
let _mainExhausted = false;
let _mainLoading = false;
let _mainGen = 0;
const MAIN_HISTORY_CAP = 2000;
const MAIN_PREFETCH_THRESHOLD = 30;

async function extendMainHistory() {
  if (_mainLoading || _mainExhausted || !_mainSymbol) return;
  if (_mainDaily.length >= MAIN_HISTORY_CAP) { _mainExhausted = true; return; }
  _mainLoading = true;
  const hintEl = $("chart-range-main");
  const hintBase = hintEl ? hintEl.textContent : "";
  if (hintEl) hintEl.textContent = `${hintBase} · ⏳ loading history…`;
  const gen = _mainGen;
  const symbol = _mainSymbol;
  const daysParam = Math.min(MAIN_HISTORY_CAP, _mainDaily.length + 500);
  try {
    const d = await api(`/api/paper/datasets/bhav/series?symbol=${encodeURIComponent(symbol)}&days=${daysParam}`);
    if (gen !== _mainGen) return;
    const returned = d.rows || [];
    if (returned.length <= _mainDaily.length) { _mainExhausted = true; return; }
    _mainDaily = returned;
    const newRows = _mainWeekly ? aggregateWeekly(_mainDaily) : _mainDaily;
    const delta = newRows.length - _mainRows.length;
    _mainRows = newRows;
    _mainView = prependView(_mainView, delta, _mainRows.length);
    renderMainChart();
  } catch (e) {
    if (gen === _mainGen) {
      _mainExhausted = true; // no retry loop
      if (hintEl) hintEl.textContent = hintBase;
    }
  } finally {
    if (gen === _mainGen) {
      _mainLoading = false;
      maybeExtendMainHistory();
    }
  }
}

function maybeExtendMainHistory() {
  if (_mainLoading || _mainExhausted || !_mainSymbol) return;
  if (_mainView.start >= MAIN_PREFETCH_THRESHOLD) return;
  if (_mainDaily.length >= MAIN_HISTORY_CAP) { _mainExhausted = true; return; }
  extendMainHistory();
}

function renderMainChart() {
  const sliced = sliceView(_mainRows, _mainView);
  _mainView = sliced.view;
  const rangeEl = $("chart-range-main");
  if (rangeEl) {
    rangeEl.textContent = sliced.rows.length
      ? `range ${String(sliced.rows[0].date).slice(0, 10)} → ${String(sliced.rows[sliced.rows.length - 1].date).slice(0, 10)} · ${sliced.rows.length}/${_mainRows.length} bars`
      : "";
  }
  $("chart").innerHTML = candleChart(sliced.rows, _mainAnchor ? {
    ..._mainOpts,
    cursorIdx: dateIndexOf(sliced.rows, _mainAnchor),
  } : _mainOpts);
  const svg = $("chart").querySelector("svg");
  attachChartHover(svg, sliced.rows, { ohlcEl: $("chart-ohlc"), volEl: $("chart-vol") },
    { syncId: "charts", panelKey: "main" });
  attachChartPan(svg, () => ({ ..._mainView, total: _mainRows.length }), (nv) => {
    if (nv == null) {
      _mainView = chartViewDefault(_mainRows.length);
    } else {
      _mainView = { ..._mainView, start: nv.start, count: nv.count || _mainView.count };
      broadcastView("C1", _mainRows, _mainView);
    }
    renderMainChart();
  });
  maybeExtendMainHistory();
}

window.setMainRange = function (count) {
  if (!_mainRows || !_mainRows.length) return;
  const total = _mainRows.length;
  const value = Number(count);
  const c = value === 0 ? total : Math.min(Math.max(1, value || DEFAULT_COUNT), total);
  _mainView = { start: Math.max(0, total - c), count: c };
  renderMainChart();
};

// Daily input rows plus {symbol, weekly, overlay}: the single funnel for the main chart.
function showMainChart(rows, opts = {}) {
  _mainDaily = Array.isArray(rows) ? rows : [];
  _mainOpts = opts || {};
  if (opts.symbol != null) _mainSymbol = opts.symbol;
  _mainWeekly = !!opts.weekly;
  _mainRows = _mainWeekly ? aggregateWeekly(_mainDaily) : _mainDaily;
  const requested = Number(opts.initialCount);
  const count = Math.max(0, Math.min(
    Number.isFinite(requested) ? requested : DEFAULT_COUNT, _mainRows.length));
  // anchorDate keeps a loaded series on the replay cursor session (and draws
  // the cursor mark there) instead of jumping to the latest bars.
  _mainAnchor = opts.anchorDate ? String(opts.anchorDate).slice(0, 10) : null;
  if (_mainAnchor) {
    const ai = dateIndexOf(_mainRows, _mainAnchor);
    _mainView = ai < 0
      ? { start: Math.max(0, _mainRows.length - count), count }
      : { start: Math.max(0, Math.min(_mainRows.length - count,
                                     ai - Math.floor(count / 2))), count };
  } else {
    _mainView = { start: Math.max(0, _mainRows.length - count), count };
  }
  _mainExhausted = false;
  _mainLoading = false;
  _mainGen += 1;
  renderMainChart();
}

function showMainDaily(dailyRows, opts = {}) {
  showMainChart(dailyRows, opts);
}

window.jumpMainChart = function (mode, dateStr) {
  if (!_mainRows.length) return;
  _mainView = chartJumpView(_mainRows.length, _mainView.count || DEFAULT_COUNT,
    mode, dateIndexOf(_mainRows, dateStr));
  renderMainChart();
};

const _c1Panel = document.querySelector('[data-chart-key="C1"]');
if (_c1Panel) _c1Panel.addEventListener("pointerdown", () => window.selectChartPanel("C1"));

let _c1Registered = false;
function _registerMainChartSync() {
  if (_c1Registered || typeof registerChartPanel !== "function") return;
  _c1Registered = true;
  registerChartPanel("C1", () => _mainRows, () => _mainView, (v) => {
    _mainView = { start: v.start, count: v.count };
    renderMainChart();
  });
}
_registerMainChartSync();
