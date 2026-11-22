// Dataset tab: read-only views of research_datasets (market.db) and the NSE
// bhav archive (bhav_copy.db). Helpers ($/api/esc/num/kv) come from paper.js.

let _dsWired = false;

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

async function loadRegistry() {
  try {
    const d = await api("/api/paper/datasets");
    const rows = d.items.map((x) => `<tr>
      <td class="mono">${esc(x.id)}</td><td>${esc(x.name)}</td>
      <td class="mono">${esc(x.universe)}</td><td class="mono">${esc(x.timeframe)}</td>
      <td class="mono dim">${esc(x.start_ts || "—")} → ${esc(x.end_ts || "—")}</td>
      <td class="mono">${x.members.length}</td>
      <td><button data-ds="${esc(x.id)}">Details</button></td></tr>`);
    $("datasets").innerHTML = table(["Id", "Name", "Universe", "Timeframe", "Window", "Members", ""], rows);
    $("datasets").querySelectorAll("button[data-ds]").forEach((b) => {
      b.onclick = () => showDetail(d.items.find((x) => x.id === b.dataset.ds));
    });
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

function candleChart(rows) {
  const bars = rows.filter((r) => Number.isFinite(Number(r.open))
    && Number.isFinite(Number(r.close)));
  if (bars.length < 2) return '<p class="empty">Need at least 2 bars to chart.</p>';
  const W = 640, H = 360, top = 20, bot = 280, vTop = 292, vBot = 346;
  const hi = Math.max(...bars.map((r) => Number(r.high ?? r.close)));
  const lo = Math.min(...bars.map((r) => Number(r.low ?? r.close)));
  const span = (hi - lo) || 1;
  const y = (v) => bot - (Number(v) - lo) / span * (bot - top);
  const step = W / bars.length;
  const bw = Math.max(1, Math.min(10, step * 0.62));
  const maxVol = Math.max(...bars.map((r) => Number(r.qty) || 0)) || 1;
  const parts = bars.map((r, i) => {
    const x = (i + 0.5) * step;
    const o = Number(r.open), c = Number(r.close);
    const h = Number(r.high ?? c), l = Number(r.low ?? c);
    const up = c >= o;
    const color = up ? "#3fae77" : "#d9616a";
    const bodyTop = Math.min(y(o), y(c));
    const bodyH = Math.max(1, Math.abs(y(o) - y(c)));
    const volH = (Number(r.qty) || 0) / maxVol * (vBot - vTop);
    return `<line x1="${x.toFixed(1)}" y1="${y(Math.max(o, c, h)).toFixed(1)}" x2="${x.toFixed(1)}"`
      + ` y2="${y(Math.min(o, c, l)).toFixed(1)}" stroke="${color}" stroke-width="1"`
      + ` vector-effect="non-scaling-stroke"/>`
      + `<rect x="${(x - bw / 2).toFixed(1)}" y="${bodyTop.toFixed(1)}" width="${bw.toFixed(1)}"`
      + ` height="${bodyH.toFixed(1)}" fill="${color}"/>`
      + `<rect x="${(x - bw / 2).toFixed(1)}" y="${(vBot - volH).toFixed(1)}" width="${bw.toFixed(1)}"`
      + ` height="${volH.toFixed(1)}" fill="${color}" opacity="0.4"/>`;
  }).join("");
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" preserveAspectRatio="none"
    style="aspect-ratio:16/9;background:#0b0e13;border:1px solid #222733;border-radius:6px;margin-bottom:10px">
    <line x1="0" y1="${bot}" x2="${W}" y2="${bot}" stroke="#2a2f3a" stroke-width="1"
      vector-effect="non-scaling-stroke"/>
    <line x1="0" y1="${vBot}" x2="${W}" y2="${vBot}" stroke="#2a2f3a" stroke-width="1"
      vector-effect="non-scaling-stroke"/>
    ${parts}
    <text x="4" y="12" fill="#6b7482" font-size="10">${num(hi, 2)}</text>
    <text x="4" y="${bot - 3}" fill="#6b7482" font-size="10">${num(lo, 2)}</text>
    <text x="4" y="${H - 3}" fill="#6b7482" font-size="10">${esc(bars[0].date)}</text>
    <text x="${W - 4}" y="${H - 3}" fill="#6b7482" font-size="10" text-anchor="end">${esc(bars[bars.length - 1].date)}</text>
    <text x="${W - 4}" y="12" fill="#6b7482" font-size="10" text-anchor="end">green up · red down · volume</text>
    </svg>`;
}

async function loadSeries(symbol, days) {
  $("series").innerHTML = '<p class="empty">Loading…</p>';
  try {
    const d = await api(`/api/paper/datasets/bhav/series?symbol=${encodeURIComponent(symbol)}&days=${days}`);
    const rows = d.rows.map((r) => `<tr>
      <td class="mono">${esc(r.date)}</td><td class="mono">${num(r.open, 2)}</td>
      <td class="mono">${num(r.high, 2)}</td><td class="mono">${num(r.low, 2)}</td>
      <td class="mono">${num(r.close, 2)}</td><td class="mono">${num(r.qty)}</td>
      <td class="mono">${num(r.deliv_per, 1)}%</td><td class="mono">${num(r.turnover_lacs, 1)}</td></tr>`);
    $("chart").innerHTML = candleChart(d.rows);
    $("series").innerHTML = `<p class="meta">${esc(d.symbol)} · ${d.rows.length} daily bars</p>`
      + table(["Date", "Open", "High", "Low", "Close", "Qty", "Deliv", "Turnover (lac)"], rows);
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
    loadSeries(String(f.get("symbol") || "").trim(), Number(f.get("days")) || 60);
  };
  $("f-oi").onsubmit = (e) => {
    e.preventDefault();
    loadOI(String(new FormData(e.target).get("date") || "").trim());
  };
}

window.loadDatasets = function () {
  if (!_dsWired) {
    wireDatasets();
    _dsWired = true;
    loadSeries("RELIANCE", 60);
    loadOI("");
  }
  return Promise.all([loadRegistry(), loadBhavSummary(), loadSymbols()]);
};
