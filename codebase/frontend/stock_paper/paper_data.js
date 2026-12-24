// Dataset tab: read-only views of research_datasets (market.db) and the NSE
// bhav archive (bhav_copy.db). Helpers ($/api/esc/num/kv) come from paper.js.

let _dsWired = false;
let _allTickers = null;
let _registryItems = [];

function table(cols, rows) {
  if (!rows.length) return '<p class="empty">No rows.</p>';
  return `<div class="scroll"><table><thead><tr>${cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead>
    <tbody>${rows.join("")}</tbody></table></div>`;
}

function showDetail(item) {
  const bounds = Object.entries(item.bounds || {});
  const meta = bounds.map(([k, v]) => kv(k, typeof v === "object" ? JSON.stringify(v) : v)).join("")
    + kv("snapshot hash", (item.snapshot || "—").slice(0, 16));
  $("ds-detail-title").textContent = `${item.name} · ${item.id}`;
  $("ds-detail").innerHTML = `<div class="grid">${meta}</div>
    <p class="meta">${item.members.length} members · ${esc(item.universe)} · ${esc(item.timeframe)}</p>
    <p class="mono" style="white-space:normal;line-height:1.8">${esc(item.members.join(", ") || "—")}</p>`;
  $("ds-detail-card").hidden = false;
}

function renderDatasets(items) {
  const rows = items.map((x) => `<tr>
      <td class="mono">${esc(x.id)}</td><td>${esc(x.name)}</td>
      <td class="mono">${esc(x.universe)}</td><td class="mono">${esc(x.timeframe)}</td>
      <td class="mono dim">${esc(x.start_ts || "—")} → ${esc(x.end_ts || "—")}</td>
      <td class="mono">${x.members.length}</td>
      <td><button data-ds="${esc(x.id)}">Details</button></td></tr>`);
  $("datasets").innerHTML = table(["Id", "Name", "Universe", "Timeframe", "Window", "Members", ""], rows);
  $("datasets").querySelectorAll("button[data-ds]").forEach((b) => {
    b.onclick = () => showDetail(items.find((x) => x.id === b.dataset.ds));
  });
}

async function loadRegistry() {
  try {
    const d = await api("/api/paper/datasets");
    _registryItems = d.items || [];
    renderDatasets(_registryItems);
  } catch (e) { $("datasets").innerHTML = `<p class="empty">${esc(e.message)}</p>`; }
}

async function loadBhavSummary() {
  try {
    const d = await api("/api/paper/datasets/bhav/summary");
    const cells = [kv("Rows", Number(d.rows || 0).toLocaleString()),
      kv("Symbols", Number(d.symbols || 0).toLocaleString()),
      kv("From", d.start || "—"), kv("To", d.end || "—"),
      kv("OI days", d.oi_days ?? "—"), kv("OI latest", d.oi_last || "—")];
    const ingest = (d.ingest || []).map((x) =>
      `<span class="badge">${esc(x.kind)} ${esc(x.status)}: ${x.n}</span>`).join(" ");
    $("bhav-summary").innerHTML = cells.join("")
      + `<div style="grid-column:1/-1;display:flex;gap:6px;flex-wrap:wrap">${ingest}</div>`;
  } catch (e) { $("bhav-summary").innerHTML = `<p class="empty">${esc(e.message)}</p>`; }
}

async function loadSymbols() {
  try {
    const d = await api("/api/paper/datasets/bhav/symbols?limit=200");
    $("bhav-syms").innerHTML = d.items.map((s) => `<option value="${esc(s)}"></option>`).join("");
  } catch (_) { /* optional convenience list */ }
}

async function loadAllTickers() {
  if (_allTickers) return;
  const d = await api("/api/paper/datasets/bhav/symbols?limit=5000");
  _allTickers = d.items || [];
  renderTickerList("");
}

function renderTickerList(q) {
  if (!_allTickers) return;
  const query = String(q || "").trim().toUpperCase();
  const filtered = query
    ? _allTickers.filter((s) => String(s).toUpperCase().includes(query))
    : _allTickers;
  $("ticker-count").textContent = `${filtered.length} / ${_allTickers.length}`;
  $("ticker-list").innerHTML = filtered.length
    ? filtered.map((s) => `<button type="button" data-sym="${esc(s)}">${esc(s)}</button>`).join("")
    : '<p class="empty">No matching tickers.</p>';
}

async function openTickerDrawer() {
  const drawer = $("ticker-drawer");
  drawer.classList.add("open");
  drawer.setAttribute("aria-hidden", "false");
  try { await loadAllTickers(); }
  catch (e) { $("ticker-list").innerHTML = `<p class="empty">${esc(e.message)}</p>`; }
  $("ticker-filter").focus();
}

function closeTickerDrawer() {
  $("ticker-drawer").classList.remove("open");
  $("ticker-drawer").setAttribute("aria-hidden", "true");
}

async function loadSeries(symbol, days) {
  $("series").innerHTML = '<p class="empty">Loading…</p>';
  try {
    // Fetch full history (days=0): backend caps at 2000 rows and symbols have
    // <=1725 days, so this is complete. `days` only sizes the initial window.
    const d = await api(`/api/paper/datasets/bhav/series?symbol=${encodeURIComponent(symbol)}&days=0`);
    const weeklyBox = document.querySelector('#f-series [name="weekly"]');
    const weekly = !!(weeklyBox && weeklyBox.checked);
    const aggLen = weekly ? aggregateWeekly(d.rows).length : d.rows.length;
    const requested = Number(days);
    const base = Number.isFinite(requested) ? requested : 60;
    const initialCount = base === 0
      ? aggLen
      : weekly
        ? Math.min(aggLen, Math.max(10, Math.round(base / 5)))
        : Math.min(base, aggLen);
    $("chart-title").textContent = `${d.symbol} · ${d.rows.length} bars${weekly ? " · weekly" : ""}`;
    showMainDaily(d.rows, { symbol: d.symbol, weekly, initialCount });
    $("series").innerHTML = `<p class="meta">${esc(d.symbol)} · ${d.rows.length} daily bars · OHLCV in chart (hover for values)</p>`;
  } catch (e) { $("series").innerHTML = `<p class="empty">${esc(e.message)}</p>`; }
}

async function loadOI(date) {
  $("oi").innerHTML = '<p class="empty">Loading…</p>';
  try {
    const q = date ? `?date=${encodeURIComponent(date)}` : "";
    const d = await api("/api/paper/datasets/bhav/oi" + q);
    const rows = d.rows.map((r) => `<tr><td>${esc(r.client)}</td><td>${esc(r.field)}</td>
      <td class="mono">${num(r.value)}</td></tr>`);
    $("oi").innerHTML = `<p class="meta">${esc(d.date || "—")} · ${d.rows.length} rows</p>`
      + table(["Client", "Field", "Value"], rows);
  } catch (e) { $("oi").innerHTML = `<p class="empty">${esc(e.message)}</p>`; }
}

function wireDatasets() {
  $("f-series").onsubmit = (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    const days = Number(f.get("days"));
    loadSeries(String(f.get("symbol") || "").trim(), Number.isFinite(days) ? days : 60);
  };
  $("f-oi").onsubmit = (e) => {
    e.preventDefault();
    loadOI(String(new FormData(e.target).get("date") || "").trim());
  };
  $("tickers-open").onclick = openTickerDrawer;
  $("ticker-close").onclick = closeTickerDrawer;
  document.querySelectorAll("[data-range]").forEach((btn) => {
    btn.onclick = () => window.setMainRange(Number(btn.dataset.range));
  });
  const jumpActive = (mode) => {
    const key = window._activeChartKey || "C1";
    const date = $("chart-jump-date") ? $("chart-jump-date").value : "";
    if (key === "C1") {
      if (typeof window.jumpMainChart === "function") window.jumpMainChart(mode, date);
    } else if (typeof window.jumpPosChart === "function") {
      window.jumpPosChart(Number(key[1]) - 2, mode, date);
    }
  };
  if ($("chart-jump-start")) $("chart-jump-start").onclick = () => jumpActive("start");
  if ($("chart-jump-end")) $("chart-jump-end").onclick = () => jumpActive("end");
  if ($("chart-jump-go")) $("chart-jump-go").onclick = () => jumpActive("date");
  if ($("chart-jump-date")) {
    $("chart-jump-date").addEventListener("keydown", (e) => {
      if (e.key === "Enter") { e.preventDefault(); jumpActive("date"); }
    });
  }
  document.addEventListener("keydown", (e) => {
    const tag = (e.target && e.target.tagName) || "";
    if (["INPUT", "SELECT", "TEXTAREA"].includes(tag)) return;
    if (e.key === "Home") { e.preventDefault(); jumpActive("start"); }
    else if (e.key === "End") { e.preventDefault(); jumpActive("end"); }
  });
  if ($("chart-sync")) $("chart-sync").onchange = (e) => { _viewSync.on = e.target.checked; };
  if ($("ds-filter")) $("ds-filter").oninput = (e) => {
    const q = e.target.value.trim().toLowerCase();
    renderDatasets(_registryItems.filter((x) =>
      !q || `${x.id} ${x.name}`.toLowerCase().includes(q)));
  };
  $("ticker-filter").oninput = (e) => renderTickerList(e.target.value);
  $("ticker-list").onclick = (e) => {
    const b = e.target.closest("button[data-sym]");
    if (!b) return;
    const sym = b.dataset.sym;
    $("f-series").elements.namedItem("symbol").value = sym;
    $("f-series").elements.namedItem("days").value = "250";
    loadSeries(sym, 250);
    closeTickerDrawer();
  };
}

window.loadDatasets = function () {
  if (!_dsWired) {
    wireDatasets();
    _dsWired = true;
    loadSeries("RELIANCE", 250);
    loadOI("");
  }
  return Promise.all([loadRegistry(), loadBhavSummary(), loadSymbols()]);
};
