// Paper-league sidepanel. Talks to /api/paper/*; values are rendered as-is
// from the CLI (no finance logic here). Token from localStorage or input.
const $ = (id) => document.getElementById(id);
const key = () => localStorage.getItem("pie_jwt") || $("jwt").value.trim();
let _selectedTree = "";
let _selectedStrategy = "";
let _lastPortfolio = null;

async function api(path, opts = {}) {
  const headers = { "Content-Type": "application/json", ...(opts.headers || {}) };
  const token = key();
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(path, { ...opts, headers });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.detail || `HTTP ${res.status}`);
  return body;
}

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = (v, d = 0) => (v == null || v === "" ? "—" : Number(v).toFixed(d));
const sign = (v, d = 0) => v == null ? "—" : (Number(v) > 0 ? "+" : "") + Number(v).toFixed(d);
const cls = (v) => Number(v) > 0 ? "pos" : Number(v) < 0 ? "neg" : "dim";
const msg = (t) => { $("msg").textContent = t || ""; };

function kv(label, value, color = "") {
  return `<div class="kv"><b class="${color}">${esc(value)}</b><span>${esc(label)}</span></div>`;
}

function positions(p) {
  if (!p.positions || !p.positions.length) return '<p class="empty">(no open positions)</p>';
  const rows = p.positions.map((q) => `<tr>
    <td class="mono">${esc(q.symbol)}</td><td class="mono">${esc(q.qty)}</td>
    <td class="mono">${num(q.entry, 2)}</td><td class="mono dim">${esc(q.t_in)}</td>
    <td class="mono">${esc(q.hold_days)}</td><td class="mono">${num(q.live, 1)}</td>
    <td class="mono ${cls(q.unreal)}">${sign(q.unreal)} ${esc(q.unreal_pct)}</td>
    <td class="mono">${num(q.holding)}</td><td class="mono dim">${esc(q.status)}</td></tr>`).join("");
  return `<div class="scroll"><table><thead><tr><th>Symbol</th><th>Qty</th><th>Entry</th>
    <th>Since</th><th>Hold</th><th>Live</th><th>Unreal</th><th>Holding</th><th>Status</th>
    </tr></thead><tbody>${rows}</tbody></table></div>`;
}

function modeCard(name, m) {
  const grid = [
    kv("Day P&L", `${sign(m.day_pnl)} (${m.day_pct})`, cls(m.day_pnl)),
    kv("Overall", `${sign(m.overall)} (${m.overall_pct})`, cls(m.overall)),
    kv("Holding", `Rs${num(m.holding)}`), kv("Realized", sign(m.realized), cls(m.realized)),
    kv("Unrealized", sign(m.unrealized), cls(m.unrealized)),
    kv("Settled cash", `Rs${num(m.settled)}`),
  ].join("");
  return `<div class="card"><h2>${esc(name)} · ${esc(m.open)} open · ${esc(m.closed_n)} closed</h2>
    <div class="grid">${grid}</div>${positions(m)}</div>`;
}

function renderPortfolio(p) {
  _lastPortfolio = p;
  $("asof").textContent = `as of ${p.as_of || "?"}`;
  const mode = p.price_mode || "closed";
  $("mode").textContent = mode === "live" ? "CMP live" : mode === "cache" ? "CMP cache" : "closed bars";
  $("mode").className = `badge ${mode}`;
  if (p.tree_id) $("asof").textContent += ` · ${p.tree_id}`;
  const strategies = p.trees || [];
  if (!strategies.length) {
    $("portfolio").innerHTML = '<p class="empty">No trees / positions yet.</p>';
    return;
  }
  const active = strategies.find((s) => s.strategy === _selectedStrategy)
    || strategies.find((s) => s.strategy === p.leader) || strategies[0];
  const chips = strategies.length > 1
    ? `<div class="bar" id="strategy-chips">${strategies.map((s) =>
      `<button type="button" data-strategy="${esc(s.strategy)}" style="${s.strategy === active.strategy ? "background:#161b24" : ""}">${esc(s.strategy)}${p.leader === s.strategy ? " ★" : ""}</button>`).join("")}</div>`
    : "";
  const modes = Object.entries(active.modes || {}).filter(([, m]) => m.open || m.closed_n);
  const lead = p.leader === active.strategy ? '<span class="badge live">leader</span>' : "";
  const cards = `<div class="card active"><div class="card-head"><strong>${esc(active.strategy)}</strong>${lead}</div></div>`
    + modes.map(([name, m]) => modeCard(name, m)).join("");
  $("portfolio").innerHTML = chips + cards;
  $("portfolio").querySelectorAll("button[data-strategy]").forEach((btn) => {
    btn.onclick = () => {
      _selectedStrategy = btn.dataset.strategy;
      if (_lastPortfolio) renderPortfolio(_lastPortfolio);
    };
  });
}

function renderTrees(data) {
  const items = data.items || [];
  if (!items.length) { $("trees").innerHTML = '<p class="empty">No trees — legacy flat league.</p>'; return; }
  const rows = items.map((t) => `<tr data-tree="${esc(t.tree_id)}" title="Show positions" style="cursor:pointer">
    <td class="mono">${esc(t.tree_id)}</td><td>${esc(t.policy || "—")}</td>
    <td class="mono dim">${esc((t.run_id || "—").slice(0, 18))}</td>
    <td><span class="badge ${t.status === "ACTIVE" ? "live" : ""}">${esc(t.status)}</span></td>
    <td class="mono">${esc(t.subtrees)}</td><td class="mono">${esc(t.open)}</td>
    <td class="mono">${num(t.holding)}</td><td class="mono dim">${esc(t.members.join(", "))}</td>
    </tr>`).join("");
  $("trees").innerHTML = `<div class="scroll"><table><thead><tr><th>Tree</th><th>Policy</th>
    <th>Run</th><th>Status</th><th>Subtrees</th><th>Open</th><th>Holding</th><th>Members</th>
    </tr></thead><tbody>${rows}</tbody></table></div>`;
  $("trees").querySelectorAll("tr[data-tree]").forEach((tr) => {
    if (tr.dataset.tree === _selectedTree) tr.style.background = "#161b24";
    tr.onclick = () => {
      _selectedTree = _selectedTree === tr.dataset.tree ? "" : tr.dataset.tree;
      _selectedStrategy = "";
      $("trees").querySelectorAll("tr[data-tree]").forEach((row) => {
        row.style.background = row.dataset.tree === _selectedTree ? "#161b24" : "";
      });
      loadPortfolio();
      document.getElementById("portfolio").scrollIntoView({ behavior: "smooth", block: "start" });
    };
  });
}

function statTable(title, obj, cols) {
  const entries = Object.entries(obj || {});
  if (!entries.length) return `<h2>${esc(title)}</h2><p class="empty">No matured data yet.</p>`;
  const rows = entries.map(([name, v]) => `<tr><td class="mono">${esc(name)}</td>`
    + cols.map(([k, label]) => `<td class="mono">${esc(v[k] ?? "—")}</td>`).join("") + "</tr>").join("");
  return `<h2>${esc(title)}</h2><div class="scroll"><table><thead><tr><th>Strategy</th>`
    + cols.map(([, label]) => `<th>${esc(label)}</th>`).join("") + `</tr></thead><tbody>${rows}</tbody></table></div>`;
}

function renderShadow(d) {
  const picks = d.picks || {}, ic = d.ic || {};
  const note = [d.picks && d.picks.note, d.ic && d.ic.note].filter(Boolean).join(" · ");
  $("shadow").innerHTML = statTable("Forward-OOS picks", picks.strategies || picks,
      [["picks", "Picks"], ["hit", "Hit rate"], ["avg_excess", "Avg excess"]])
    + statTable("Rank IC", ic.strategies || ic,
        [["mean_ic", "Mean IC"], ["t", "t"], ["dates", "Dates"]])
    + (note ? `<p class="meta">${esc(note)}</p>` : "");
}

async function loadPortfolio() {
  try {
    const payload = await api(`/api/paper/portfolio?tree=${encodeURIComponent(_selectedTree)}&cached=${$("cached").checked}`);
    if (!(payload.trees || []).some((s) => s.strategy === _selectedStrategy)) _selectedStrategy = "";
    renderPortfolio(payload);
  } catch (e) { $("portfolio").innerHTML = `<p class="empty">${esc(e.message)}</p>`; }
}
async function loadTrees() {
  try { renderTrees(await api("/api/paper/trees")); }
  catch (e) { $("trees").innerHTML = `<p class="empty">${esc(e.message)}</p>`; }
}
async function loadShadow() {
  try { renderShadow(await api(`/api/paper/shadow?horizon=${encodeURIComponent($("shadow-h").value)}`)); }
  catch (e) { $("shadow").innerHTML = `<p class="empty">${esc(e.message)}</p>`; }
}

async function action(path, body, confirmText) {
  if (confirmText && !window.confirm(confirmText)) return;
  $("msg").textContent = "Running…";
  try {
    const out = await api(path, { method: "POST", body: JSON.stringify(body) });
    $("out").textContent = JSON.stringify(out, null, 1);
    msg(`Done: ${path}`);
    await loadTrees();
    await loadPortfolio();
  } catch (e) { msg(e.message); $("out").textContent = e.message; }
}

function formBody(form) {
  const o = {};
  new FormData(form).forEach((v, k) => { o[k] = String(v).trim(); });
  return o;
}

function wire() {
  $("save").onclick = () => { localStorage.setItem("pie_jwt", $("jwt").value.trim()); refresh(); };
  $("refresh").onclick = refresh;
  $("cached").onchange = loadPortfolio;
  $("fetch-cmp").onclick = async () => {
    const btn = $("fetch-cmp");
    const box = $("cached");
    btn.disabled = true;
    try {
      box.checked = false;
      await loadPortfolio();  // fresh CMP fetch server-side
      box.checked = true;     // cache refreshed: subsequent loads stay offline by default
    } finally {
      btn.disabled = false;
    }
  };
  $("shadow-go").onclick = loadShadow;
  $("tabs").onclick = (e) => {
    const b = e.target.closest("button[data-tab]");
    if (!b) return;
    document.querySelectorAll("#tabs button").forEach((x) => x.classList.toggle("active", x === b));
    ["league", "datasets", "fooi"].forEach((t) => {
      $("tab-" + t).hidden = t !== b.dataset.tab;
    });
    if (b.dataset.tab === "league") loadLeague();
    if (b.dataset.tab === "datasets" && window.loadDatasets) window.loadDatasets();
    if (b.dataset.tab === "manual" && window.loadManual) window.loadManual();
  };
  $("f-next").onsubmit = (e) => {
    e.preventDefault(); const b = formBody(e.target);
    action("/api/paper/next", { trees: b.trees ? b.trees.split(/\s+/) : [] }, "Step all non-DEAD trees forward one day?");
  };
  $("f-migrate").onsubmit = (e) => {
    e.preventDefault(); const b = formBody(e.target);
    action("/api/paper/migrate", b, `Plan migration ${b.from_tree} → ${b.to_tree}? (read-only plan)`);
  };
  $("f-promote").onsubmit = (e) => {
    e.preventDefault(); action("/api/paper/promote", formBody(e.target), "Promote a new tree (demotes current ACTIVE)?");
  };
  document.querySelector('[data-alt="launch"]').onclick = () => {
    const f = $("f-promote");
    action("/api/paper/launch", formBody(f), "Launch a staggered cohort (keeps other ACTIVE trees)?");
  };
  $("f-backfill").onsubmit = (e) => {
    e.preventDefault(); const b = formBody(e.target);
    action("/api/paper/backfill", b, `Backfill ${b.universe} (network + writes bars)?`);
  };
  $("f-retire").onsubmit = (e) => {
    e.preventDefault(); const b = formBody(e.target);
    action("/api/paper/retire", { window_days: Number(b.window_days) }, "Retire ACTIVE trees past the window?");
  };
}

function loadLeague() {
  loadTrees().then(loadPortfolio);
  loadShadow();
}

function refresh() {
  const active = document.querySelector("#tabs button.active");
  const tab = active ? active.dataset.tab : "";
  if (tab === "league") loadLeague();
  else if (tab === "datasets" && window.loadDatasets) window.loadDatasets();
}

$("jwt").value = localStorage.getItem("pie_jwt") || "";
wire();
const _defTab = document.querySelector('[data-tab="datasets"]');
if (_defTab) _defTab.click();
