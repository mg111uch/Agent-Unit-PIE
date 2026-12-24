// Chart pan/zoom + hover core (split from paper_chart.js). Classic script:
// globals shared with paper_chart.js; calls happen at runtime after all load.

const DEFAULT_COUNT = 120;

const MIN_COUNT = 10;

function chartViewDefault(total, wantCount) {
  const n = Math.max(0, Number(total) || 0);
  const want = Math.max(1, Number(wantCount) || DEFAULT_COUNT);
  return { start: Math.max(0, n - want), count: Math.min(want, n) };
}

function sliceView(rows, view) {
  const total = rows.length;
  if (!total) return { rows: [], view: { start: 0, count: 0 } };
  const wanted = Number(view && view.count) || DEFAULT_COUNT;
  const count = Math.max(Math.min(MIN_COUNT, total), Math.min(wanted, total));
  const start = Math.max(0, Math.min(Number(view && view.start) || 0, total - count));
  return { rows: rows.slice(start, start + count), view: { start, count } };
}

function barInfoLines(r, prevClose) {
  const o = Number(r.open), h = Number(r.high ?? r.close), l = Number(r.low ?? r.close), c = Number(r.close);
  const prev = Number(prevClose);
  const chg = Number.isFinite(prev) && prev ? ((c - prev) / prev) * 100 : null;
  const chgStr = chg == null ? "" : ` ${chg >= 0 ? "+" : ""}${chg.toFixed(2)}%`;
  const deliv = r.deliv_per == null || r.deliv_per === "" ? "—" : `${num(r.deliv_per, 1)}%`;
  return {
    ohlc: `${String(r.date).slice(0, 10)} O ${num(o, 2)} H ${num(h, 2)} L ${num(l, 2)} C ${num(c, 2)}${chgStr}`,
    vol: `qty ${num(r.qty, 0)} deliv ${deliv} turnover ${num(r.turnover_lacs, 1)} lac`,
  };
}

function _viewBoxDx(svg, x0, x1, dxPx) {
  try {
    if (typeof DOMPoint === "function" && svg.getScreenCTM) {
      const ctm = svg.getScreenCTM();
      if (ctm) {
        const inv = ctm.inverse();
        const p1 = new DOMPoint(x1, 0).matrixTransform(inv);
        const p0 = new DOMPoint(x0, 0).matrixTransform(inv);
        const dx = p1.x - p0.x;
        if (Number.isFinite(dx)) return dx;
      }
    }
  } catch { /* fall through to rect-based estimate */ }
  const width = svg.getBoundingClientRect ? svg.getBoundingClientRect().width : 0;
  return width ? dxPx * (640 / width) : dxPx;
}

function attachChartPan(svg, getView, onPan) {
  if (!svg) return;
  svg.style.cursor = "grab";
  svg.style.touchAction = "none";
  let dragStartX = 0;
  let movedPx = 0;
  let movedVbDx = 0;
  // Pan preview moves ONLY the chart body group (candles/subplots/pattern/
  // date labels); the svg box, background, grid, band labels and overlay
  // lines stay fixed — like stock-chart apps (M fix 2026-12-20).
  const clearPreview = () => {
    const b = svg.querySelector ? svg.querySelector(".chart-body") : null;
    if (b) b.removeAttribute("transform");
    svg.style.transform = "";
  };
  svg.addEventListener("pointerdown", (ev) => {
    if (ev.button !== undefined && ev.button !== 0) return;
    svg.__panning = true;
    dragStartX = ev.clientX;
    movedPx = 0;
    movedVbDx = 0;
    svg.style.cursor = "grabbing";
    clearPreview();
    if (ev.preventDefault) ev.preventDefault();
    try { svg.setPointerCapture(ev.pointerId); } catch { /* unsupported */ }
  });
  svg.addEventListener("pointermove", (ev) => {
    if (!svg.__panning) return;
    movedPx = ev.clientX - dragStartX;
    // Live preview only: no re-render, no onPan, so pointer capture survives
    // the drag. The body group moves in viewBox units (CTM-exact).
    movedVbDx = _viewBoxDx(svg, dragStartX, ev.clientX, movedPx);
    // Clamp preview to the available pan range so release never snaps back
    // (position panels near replay start have only a few bars of range).
    const pv = getView() || {};
    const pcnt = Math.max(1, Number(pv.count) || 1);
    const pstep = 640 / pcnt;
    const pstart = Number(pv.start) || 0;
    const ptotal = Number(pv.total);
    const maxRight = pstart * pstep;
    const maxLeft = Number.isFinite(ptotal)
      ? -Math.max(0, ptotal - pcnt - pstart) * pstep : -Infinity;
    movedVbDx = Math.max(maxLeft, Math.min(maxRight, movedVbDx));
    const body = svg.querySelector ? svg.querySelector(".chart-body") : null;
    if (body) body.setAttribute("transform", `translate(${movedVbDx.toFixed(1)} 0)`);
    else svg.style.transform = `translateX(${movedVbDx}px)`;
  });
  const end = (ev, cancelled) => {
    if (!svg.__panning) return;
    svg.__panning = false;
    svg.style.cursor = "grab";
    const dx = movedVbDx;
    clearPreview();
    try { svg.releasePointerCapture(ev.pointerId); } catch { /* unsupported */ }
    if (cancelled) return;
    const view = getView() || {};
    const count = Math.max(1, Number(view.count) || 1);
    const step = 640 / count;
    const shift = Math.round(-dx / step);
    if (!shift) return;
    const rawStart = (Number(view.start) || 0) + shift;
    const total = Number(view.total);
    const start = Number.isFinite(total)
      ? Math.max(0, Math.min(total - count, rawStart))
      : rawStart;
    onPan({ start, count });
  };
  svg.addEventListener("pointerup", (ev) => end(ev, false));
  svg.addEventListener("pointercancel", (ev) => end(ev, true));
  svg.addEventListener("dblclick", () => onPan(null));
  svg.addEventListener("wheel", (ev) => {
    if (ev.preventDefault) ev.preventDefault();
    const view = getView() || {};
    const current = Math.max(1, Number(view.count) || 1);
    const total = Number(view.total);
    const upper = Number.isFinite(total) && total > 0 ? total : current;
    const factor = ev.deltaY < 0 ? 0.85 : 1.18;
    const newCount = Math.max(10, Math.min(upper, Math.round(current * factor)));
    if (newCount === current) return;
    const rect = svg.getBoundingClientRect ? svg.getBoundingClientRect() : { width: 0 };
    const frac = rect.width
      ? Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width)) : 0.5;
    const anchorIdx = (Number(view.start) || 0) + frac * current;
    const maxStart = Math.max(0, (Number.isFinite(total) ? total : current) - newCount);
    const newStart = Math.max(0, Math.min(maxStart, Math.round(anchorIdx - frac * newCount)));
    onPan({ start: newStart, count: newCount });
  }, { passive: false });
}

const _hoverSync = new Map();

function attachChartHover(svg, rows, readout, opts = {}) {
  if (!svg || !readout) return;
  const bars = _chartBars(rows);
  if (bars.length < 2) return;
  const elementMode = !!readout.nodeType;
  const ohlcEl = elementMode ? readout : readout.ohlcEl;
  const volEl = elementMode ? null : readout.volEl;
  const write = (i) => {
    const info = barInfoLines(bars[i], i > 0 ? bars[i - 1].close : null);
    if (elementMode) {
      readout.textContent = `${info.ohlc} · ${info.vol}`;
      return;
    }
    if (ohlcEl) ohlcEl.textContent = info.ohlc;
    if (volEl) volEl.textContent = info.vol;
  };
  write(bars.length - 1);
  const line = svg.querySelector("line.xh");
  const syncId = opts.syncId;
  const panelKey = opts.panelKey || syncId;
  const xFor = (entryBars, j) => (j + 0.5) * (640 / entryBars.length);
  if (syncId) _hoverSync.set(`${syncId}|${panelKey}`, { svg, bars, write, line });
  svg.addEventListener("mousemove", (ev) => {
    if (svg.__panning) return;
    const rect = svg.getBoundingClientRect();
    if (!rect.width) return;
    const ratio = Math.max(0, Math.min(1, (ev.clientX - rect.left) / rect.width));
    const i = Math.max(0, Math.min(bars.length - 1, Math.round(ratio * bars.length - 0.5)));
    if (line) {
      line.setAttribute("x1", xFor(bars, i));
      line.setAttribute("x2", xFor(bars, i));
      line.setAttribute("opacity", "0.8");
    }
    write(i);
    if (!syncId) return;
    const dateStr = String(bars[i].date).slice(0, 10);
    for (const [key, other] of _hoverSync) {
      if (key === `${syncId}|${panelKey}` || !key.startsWith(`${syncId}|`)) continue;
      const j = other.bars.findIndex((b) => String(b.date).slice(0, 10) === dateStr);
      if (j >= 0) {
        if (other.line) {
          other.line.setAttribute("x1", xFor(other.bars, j));
          other.line.setAttribute("x2", xFor(other.bars, j));
          other.line.setAttribute("opacity", "1");
        }
        other.write(j);
      } else if (other.line) {
        other.line.setAttribute("opacity", "0");
      }
    }
  });
  svg.addEventListener("mouseleave", () => {
    if (line) line.setAttribute("opacity", "0");
    if (!syncId) return;
    for (const [key, other] of _hoverSync) {
      if (key.startsWith(`${syncId}|`) && other.line) other.line.setAttribute("opacity", "0");
    }
  });
}

function prependView(view, delta, total) {
  const n = Math.max(0, Number(total) || 0);
  if (!n) return { start: 0, count: 0 };
  const wanted = Number(view && view.count) || DEFAULT_COUNT;
  const count = Math.max(Math.min(MIN_COUNT, n), Math.min(wanted, n));
  const start = Math.max(0, Math.min((Number(view && view.start) || 0) + (Number(delta) || 0), n - count));
  return { start, count };
}

// --- chart selection + pure jump helpers (common toolbar) -------------
window._activeChartKey = "C1";

window.selectChartPanel = function (key) {
  window._activeChartKey = key;
  document.querySelectorAll("[data-chart-key]").forEach((panel) => {
    panel.classList.toggle("selected", panel.dataset.chartKey === key);
  });
  const label = document.getElementById("chart-active-label");
  if (label) label.textContent = "chart: " + key;
};

function dateIndexOf(rows, dateStr) {
  const target = String(dateStr || "").slice(0, 10);
  if (!target || !rows || !rows.length) return rows ? rows.length - 1 : 0;
  let idx = -1;
  rows.forEach((bar, i) => {
    if (String(bar.date).slice(0, 10) <= target) idx = i;
  });
  return Math.max(0, idx);
}

function chartJumpView(total, count, mode, dateIdx) {
  const n = Math.max(0, Number(total) | 0);
  if (!n) return { start: 0, count: 0 };
  const c = Math.max(1, Math.min(Number(count) || DEFAULT_COUNT, n));
  const maxStart = n - c;
  if (mode === "start") return { start: 0, count: c };
  if (mode === "end") return { start: maxStart, count: c };
  const idx = Math.max(0, Math.min(Number(dateIdx) || 0, n - 1));
  return { start: Math.max(0, Math.min(idx - Math.floor(c / 2), maxStart)), count: c };
}

// --- pan/zoom sync across the four D4 panels --------------------------
const _viewSync = { on: false, applying: false };
const _chartRegistry = new Map();

function registerChartPanel(key, getRows, getView, setView) {
  _chartRegistry.set(key, { getRows, getView, setView });
}

function broadcastView(sourceKey, rows, view) {
  if (!_viewSync.on || _viewSync.applying) return;
  if (!rows || !rows.length || !view) return;
  const centreIdx = Math.max(0, Math.min(
    (Number(view.start) || 0) + ((Number(view.count) || 1) >> 1), rows.length - 1));
  const centre = rows[centreIdx];
  if (!centre) return;
  const centreDate = String(centre.date).slice(0, 10);
  _viewSync.applying = true;
  try {
    for (const [key, entry] of _chartRegistry) {
      if (key === sourceKey) continue;
      const otherRows = entry.getRows();
      if (!otherRows || !otherRows.length) continue;
      const idx = dateIndexOf(otherRows, centreDate);
      const count = (entry.getView() || {}).count || 60;
      entry.setView(chartJumpView(otherRows.length, count, "date", idx));
    }
  } finally {
    _viewSync.applying = false;
  }
}
