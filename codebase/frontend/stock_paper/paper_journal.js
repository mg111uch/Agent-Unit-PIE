// Manual tab: candidates, pattern toggles, journal history/close, run-screen.
// Classic script: globals shared with paper_replay.js and paper.js.

let _manualCands = [];

const PATTERN_KEY = "pie_manual_patterns";

const ALL_PATTERNS = ["P1", "P2", "P3", "P4", "P5"];
// 2026-12-22: P4 alone is −₹59.8k and P5 alone −₹6.6k across 23 recorded
// months; they stay chart-only until a positive sample earns them back.
const DEFAULT_TRADE_PATTERNS = ["P1", "P2", "P3"];

function enabledPatterns() {
  try {
    const raw = localStorage.getItem(PATTERN_KEY);
    const parsed = raw ? JSON.parse(raw) : null;
    return Array.isArray(parsed) ? parsed : DEFAULT_TRADE_PATTERNS;
  } catch { return DEFAULT_TRADE_PATTERNS; }
}

// Persist pattern toggles even if the card wiring never ran (delegated, always on).
document.addEventListener("change", (e) => {
  const el = e.target && e.target.closest && e.target.closest("[data-pattern]");
  if (!el) return;
  const on = [...document.querySelectorAll("[data-pattern]")]
    .filter((x) => x.checked).map((x) => x.dataset.pattern);
  try { localStorage.setItem(PATTERN_KEY, JSON.stringify(on)); } catch (err) { /* ignore */ }
});

function patternToken(value) {
  const m = /^(P\d+)/.exec(String(value || "").toUpperCase());
  return m ? m[1] : "";
}

function patternOf(candidate) {
  return patternToken(candidate.pattern);
}

let _candSort = { key: null, dir: 1 };
// O7 (2026-12-22): a candidate's filter verdict / quality stays hidden until a
// human label is recorded. The journal POST (server timestamp) is the proof of
// order; auto-replace rows never carry a label.
const _labeledCands = new Set();
const _candKey = (c) => `${c && c.symbol}|${c && c.trigger_date}`;
const _labelShown = (c) => _labeledCands.has(_candKey(c));

function renderManualCandidates() {
  const min8 = $("cand-min8").checked;
  const enabled = new Set(enabledPatterns());
  const items = _manualCands.filter((c) => enabled.has(patternOf(c))
    && (!min8 || (c.target_pct != null && Number(c.target_pct) >= 8)));
  if (!items.length) {
    $("manual-cands").innerHTML = '<p class="empty">No candidates.</p>';
    return;
  }
  let display = items.slice();
  if (_candSort.key) {
    const val = (c) => {
      const v = c[_candSort.key];
      return v == null || v === "" || Number.isNaN(Number(v)) ? null : Number(v);
    };
    display.sort((a, b) => {
      const va = val(a), vb = val(b);
      if (va == null && vb == null) return 0;
      if (va == null) return 1;
      if (vb == null) return -1;
      return (va - vb) * _candSort.dir;
    });
  }
  const rows = display.map((c) => {
    const pct = c.target_pct == null ? null : Number(c.target_pct);
    const good = pct != null && pct >= 8;
    const i = _manualCands.indexOf(c);
    const shown = _labelShown(c) || c.quality_score !== undefined || c.filter_v1 !== undefined;
    const fv = c.filter_v1;
    const filterCell = !shown ? '<span class="badge dim" title="record a label first">hidden</span>'
      : !fv ? "—"
        : fv.verdict === "PASS" ? '<span class="badge good">PASS</span>'
          : `<span class="badge neg" title="${esc((fv.reasons || []).join(", "))}">REJECT</span>`;
    const labelCell = shown ? '<span class="meta">labeled</span>'
      : `<button type="button" data-label="take" data-i="${i}">Approve</button> `
        + `<button type="button" data-label="reject" data-i="${i}">Reject</button>`;
    return `<tr class="cand-row" data-i="${i}">
      <td class="mono">${esc(c.symbol)}</td><td>${esc(c.pattern)}</td>
      <td class="mono dim">${esc(c.trigger_date || "—")}</td>
      <td class="mono">${num(c.close, 2)}</td>
      <td class="mono"><span class="badge ${good ? "good" : "dim"}">${pct == null ? "—" : pct.toFixed(2) + "%"}</span></td>
      <td class="mono">${shown ? (c.quality_score == null ? "—" : num(c.quality_score, 1)) : "🔒"}</td>
      <td class="mono">${num(c.invalidation, 2)}</td><td class="mono">${num(c.target, 2)}</td>
      <td>${filterCell}</td><td>${labelCell}</td></tr>`;
  }).join("");
  const arrow = (k) => (_candSort.key === k ? (_candSort.dir > 0 ? " ▲" : " ▼") : "");
  $("manual-cands").innerHTML = `<div class="scroll"><table><thead><tr>
    <th>Symbol</th><th>Pattern</th><th>Trigger</th><th>Close</th>
    <th><span data-sort="target_pct" style="cursor:pointer">Target%${arrow("target_pct")}</span></th>
    <th><span data-sort="quality_score" style="cursor:pointer">Quality${arrow("quality_score")}</span></th>
    <th>Invalidation</th><th>Target</th><th>Filter</th><th>Label</th></tr></thead><tbody>${rows}</tbody></table></div>`;
  $("manual-cands").querySelectorAll("[data-sort]").forEach((el) => {
    el.onclick = () => {
      const key = el.dataset.sort;
      if (_candSort.key === key) _candSort.dir *= -1;
      else _candSort = { key, dir: 1 };
      renderManualCandidates();
    };
  });
}

async function showManualChart(c) {
  if (!c) return;
  $("manual-readout").textContent = "Loading…";
  try {
    const d = await api(`/api/paper/datasets/bhav/series?symbol=${encodeURIComponent(c.symbol)}&days=0`);
    const opts = {
      overlay: {
        invalidation: c.invalidation, target: c.target,
        base_high: c.base_high, gap_ref: c.gap_ref,
      },
    };
    if (typeof showMainChart === "function") {
      showMainChart(d.rows, { ...opts, symbol: c.symbol, initialCount: 120 });
    } else {
      $("chart").innerHTML = candleChart(d.rows, opts);
      attachChartHover($("chart").querySelector("svg"), d.rows, {
        ohlcEl: $("chart-ohlc"), volEl: $("chart-vol"),
      }, { syncId: "charts", panelKey: "main" });
    }
    $("chart-title").textContent = `${c.symbol} · ${_patternShort(c.pattern)} · trigger ${c.trigger_date} @${c.close}`;
    const seriesSymbol = document.querySelector('#f-series [name="symbol"]');
    if (seriesSymbol) seriesSymbol.value = c.symbol;
    $("manual-readout").textContent = `chart: ${c.symbol} · ${d.rows.length} bars`;
    const f = $("f-journal");
    const set = (name, value) => {
      const el = f.elements.namedItem(name);
      if (el) el.value = value == null ? "" : value;
    };
    set("symbol", c.symbol);
    set("pattern", c.pattern);
    set("entry", c.close);
    set("invalidation", c.invalidation);
    set("target", c.target);
    updateRiskHint();
    window._activePatChip = c.symbol;
    document.querySelectorAll(".pat-sym.active").forEach((b) => { if (!b.textContent.startsWith(c.symbol)) b.classList.remove("active"); });
    document.querySelectorAll(".pat-sym").forEach((b) => { if (b.textContent.startsWith(c.symbol)) b.classList.add("active"); });
  } catch (e) { $("manual-readout").textContent = `Error: ${e.message}`; }
}

async function labelCandidate(c, label) {
  if (!c) return;
  const body = {
    symbol: c.symbol, pattern: _patternShort(c.pattern),
    trigger_date: String(c.trigger_date || "").slice(0, 10),
    label: label === "reject" ? "REJECT" : "APPROVE",
    reason: `blind ${label} before verdict`,
    seed: String(typeof _replayRunId !== "undefined" ? _replayRunId : ""),
    engine_version: "manual-journal-v2",
  };
  try {
    await api("/api/paper/manual/label", { method: "POST", body: JSON.stringify(body) });
    _labeledCands.add(_candKey(c));   // reveal only AFTER the server recorded it
    if (typeof loadManual === "function") await loadManual();
    else renderManualCandidates();
  } catch (err) {
    $("manual-note").textContent = `label error: ${err.message}`;
  }
}

async function submitJournal(e) {
  e.preventDefault();
  const f = new FormData(e.target);
  const body = {
    symbol: String(f.get("symbol") || "").trim(),
    pattern: String(f.get("pattern") || "").trim(),
    decision: String(f.get("decision") || "take"),
    entry: Number(f.get("entry")),
    invalidation: Number(f.get("invalidation")),
    target: Number(f.get("target")),
    size_shares: Number(f.get("size_shares") || 0),
    risk_inr: Number(f.get("risk_inr") || 0),
    thesis: String(f.get("thesis") || "").trim(),
    event_note: String(f.get("event_note") || "").trim(),
    reason: String(f.get("reason") || "").trim(),
    screen_date: String(f.get("screen_date") || "").trim(),
    engine_version: "manual-journal-v2",
  };
  $("manual-msg").textContent = "Saving…";
  try {
    const out = await api("/api/paper/manual/journal", { method: "POST", body: JSON.stringify(body) });
    $("manual-msg").textContent = `Saved: ${out.rows ?? "?"} rows · ${out.path || ""}`;
  } catch (err) { $("manual-msg").textContent = `Error: ${err.message}`; }
}

let _journalRows = [];
let _journalFilter = "";

function updateRiskHint() {
  const form = $("f-journal");
  const hint = $("journal-risk-hint");
  if (!form || !hint) return;
  const value = (name) => Number(form.elements.namedItem(name)?.value);
  const entry = value("entry"), invalidation = value("invalidation"), size = value("size_shares");
  if (!(entry > 0) || !(invalidation > 0)) { hint.textContent = ""; return; }
  if (entry <= invalidation) { hint.textContent = "stop must be below entry"; return; }
  const budget = 0.01 * 50000;
  const maxSharesByRisk = Math.floor(budget / (entry - invalidation));
  const sleeveShares = Math.floor((50000 / 3) / entry);
  const suggested = Math.min(sleeveShares, maxSharesByRisk);
  hint.textContent = `1% risk: max ${maxSharesByRisk} sh (₹${budget} budget)`
    + ` · sleeve max ${sleeveShares} sh → suggested ${suggested}`
    + (Number.isFinite(size) && size > suggested ? " · ⚠ size exceeds suggested" : "");
}

function _journalMetrics(row) {
  const entry = Number(row.entry), exit = Number(row.exit_price), inv = Number(row.invalidation);
  if (!Number.isFinite(entry) || entry === 0 || !Number.isFinite(exit)) return { net: null, r: null };
  return {
    net: (exit - entry) / entry * 10000 - 46,
    r: Number.isFinite(inv) && entry !== inv ? (exit - entry) / (entry - inv) : null,
  };
}

function renderJournal() {
  const closed = _journalRows.filter((r) =>
    String(r.decision).toLowerCase() === "take" && r.exit_price != null && r.exit_price !== "");
  const nets = closed.map((r) => _journalMetrics(r).net).filter((v) => v != null);
  const rs = closed.map((r) => _journalMetrics(r).r).filter((v) => v != null);
  const mean = (xs) => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null);
  const exp = mean(nets), avgR = mean(rs);
  const win = nets.length ? nets.filter((v) => v > 0).length / nets.length * 100 : null;
  $("journal-stats").textContent = closed.length
    ? `closed ${closed.length} · expectancy net ${exp == null ? "—" : exp.toFixed(0)} bps`
      + ` · win% ${win == null ? "—" : win.toFixed(0)} · avg R ${avgR == null ? "—" : avgR.toFixed(2)}`
    : "0 closed";
  const byPattern = {};
  closed.forEach((r) => {
    const key = _patternShort(r.pattern);
    const bucket = byPattern[key] || (byPattern[key] = { n: 0, pnl: 0, sized: true });
    bucket.n += 1;
    const qty = Number(r.size_shares), entry = Number(r.entry), exit = Number(r.exit_price);
    if (Number.isFinite(qty) && qty > 0 && Number.isFinite(entry) && Number.isFinite(exit)) {
      bucket.pnl += qty * (exit - entry);
    } else {
      bucket.sized = false;
    }
  });
  const pnlEl = $("journal-pnl");
  if (pnlEl) {
    pnlEl.textContent = "all history · " + (Object.keys(byPattern).length
      ? Object.entries(byPattern).map(([k, b]) => `${k}: ${b.n} closed`
        + (b.sized ? `, realised ₹${b.pnl.toFixed(0)}` : " (no sizes recorded)")).join(" · ")
      : "no closed trades");
  }
  const filtered = _journalRows.filter((r) => !_journalFilter
    || `${r.symbol || ""} ${r.pattern || ""}`.toLowerCase().includes(_journalFilter.toLowerCase()));
  const rows = filtered.map((r) => {
    const isClosed = r.exit_price != null && r.exit_price !== "";
    const m = _journalMetrics(r);
    const exit = isClosed ? `${esc(r.exit_date || "?")}@${num(r.exit_price, 2)}` : "OPEN";
    return `<tr><td class="mono dim">${esc(r.recorded_at || "")}</td><td class="mono">${esc(r.symbol)}</td>
      <td>${esc(r.pattern || "")}</td><td>${esc(r.decision || "")}</td>
      <td class="mono">${num(r.entry, 2)}</td><td class="mono">${num(r.invalidation, 2)}</td>
      <td class="mono">${num(r.target, 2)}</td><td class="mono">${exit}</td>
      <td class="mono ${m.net != null && m.net >= 0 ? "pos" : m.net != null ? "neg" : ""}">${m.net == null ? "—" : `${m.net.toFixed(0)} bps`} / ${m.r == null ? "—" : m.r.toFixed(2) + "R"}</td></tr>`;
  }).join("");
  $("journal-history").innerHTML = table(
    ["Recorded", "Symbol", "Pattern", "Decision", "Entry", "Invalid", "Target", "Exit", "Net bps/R"], rows);
  const open = _journalRows.filter((r) =>
    String(r.decision).toLowerCase() === "take" && (r.exit_price == null || r.exit_price === ""));
  $("jc-row").innerHTML = open.map((r) => {
    const value = esc(JSON.stringify({ recorded_at: r.recorded_at, symbol: r.symbol }));
    return `<option value="${value}">${esc(r.symbol)} · ${esc(_patternShort(r.pattern))} · ${esc(r.recorded_at)}</option>`;
  }).join("");
  if (!$("jc-exit-date").value) $("jc-exit-date").value = new Date().toISOString().slice(0, 10);
}

async function loadJournal() {
  try {
    const d = await api("/api/paper/manual/journal");
    _journalRows = (d.rows || []).slice().sort((a, b) =>
      String(b.recorded_at).localeCompare(String(a.recorded_at)));
    renderJournal();
  } catch (e) { $("journal-history").innerHTML = `<p class="empty">${esc(e.message)}</p>`; }
}

async function closeJournalTrade(e) {
  e.preventDefault();
  const selected = $("jc-row").value;
  if (!selected) { $("journal-msg").textContent = "No open take rows to close."; return; }
  let key;
  try { key = JSON.parse(selected); } catch { $("journal-msg").textContent = "Bad row selection."; return; }
  const body = {
    recorded_at: key.recorded_at, symbol: key.symbol,
    exit_date: $("jc-exit-date").value,
    exit_price: Number($("jc-exit-price").value),
    exit_reason: $("jc-exit-reason").value,
  };
  if (!body.exit_date || !Number.isFinite(body.exit_price)) {
    $("journal-msg").textContent = "Exit date and price are required.";
    return;
  }
  $("journal-msg").textContent = "Closing…";
  try {
    const out = await api("/api/paper/manual/journal/close", { method: "POST", body: JSON.stringify(body) });
    $("journal-msg").textContent = `Closed: ${out.row?.symbol || key.symbol} · ${out.rows ?? "?"} rows`;
    await loadJournal();
  } catch (err) { $("journal-msg").textContent = `Error: ${err.message}`; }
}

async function runScreen() {
  const btn = $("cand-run");
  btn.disabled = true;
  $("manual-note").textContent = "Screen running…";
  try {
    const body = { universe: $("cand-universe").value };
    if ($("cand-asof").value) body.asof = $("cand-asof").value;
    const out = await api("/api/paper/manual/screen", { method: "POST", body: JSON.stringify(body) });
    await loadManual();
    $("manual-note").textContent = `screen done: ${out.items?.length ?? "?"} candidates`
      + (out.summary?.asof ? ` · asof ${out.summary.asof}` : "");
  } catch (e) {
    $("manual-note").textContent = /already running|409/i.test(e.message)
      ? "screen already running" : `screen error: ${e.message}`;
  } finally { btn.disabled = false; }
}

async function loadManual() {
  ensureManualWired();
  try {
    const d = await api("/api/paper/manual/candidates");
    _manualCands = d.items || [];
    $("manual-note").textContent = d.note || `${_manualCands.length} candidates`;
    renderManualCandidates();
    loadJournal();
  } catch (e) { $("manual-cands").innerHTML = `<p class="empty">${esc(e.message)}</p>`; }
}

window.loadManual = loadManual;

function _patternShort(pattern) {
  const m = /^(P\d+)/.exec(String(pattern || ""));
  return m ? m[1] : String(pattern || "");
}

// event_note attestation (MANUAL_STRATEGY §3: note event-day entries). The
// journal form markup lives in paper.html, which is not owned this round, so
// the journal module injects its own field once at load.
const _journalForm = document.getElementById("f-journal");
if (_journalForm && !_journalForm.elements.namedItem("event_note")) {
  const _eventLabel = document.createElement("label");
  _eventLabel.textContent = "Event note";
  const _eventInput = document.createElement("input");
  _eventInput.name = "event_note";
  _eventInput.size = 24;
  _eventInput.placeholder = "earnings/news within 5 sessions";
  _eventLabel.appendChild(_eventInput);
  const _submitBtn = _journalForm.querySelector('button[type="submit"]');
  _journalForm.insertBefore(_eventLabel, _submitBtn || null);
}
