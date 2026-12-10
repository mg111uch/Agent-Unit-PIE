// Approval inbox UI. Token comes from localStorage or the input box; in dev
// (AGENT_SKIP_AUTH=true) an empty token is enough.
const $ = (id) => document.getElementById(id);
const key = () => localStorage.getItem("pie_jwt") || $("jwt").value.trim();
let items = [], actor = "";

async function api(path, opts = {}) {
  const headers = { "Content-Type": "application/json", ...(opts.headers || {}) };
  const token = key();
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(path, { ...opts, headers });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.detail || `HTTP ${res.status}`);
  return body;
}

function card(item) {
  const el = document.createElement("div");
  el.className = `card tier${item.tier}`;
  const amount = item.amount_paise ? `₹${(item.amount_paise / 100).toFixed(2)}` : "—";
  el.innerHTML = `
    <strong>${item.title || item.action}</strong>
    <div class="meta">tier ${item.tier} · ${item.action} · ${amount} · by ${item.requested_by}
      · due ${item.due_at || "—"}${item.batchable ? " · batchable" : ""}</div>
    <div class="meta">${item.approvals?.length ? "approved by " + item.approvals.join(", ") : "no approvals yet"}</div>
    <div class="row">
      <input placeholder="reason (optional)" size="28">
      <button class="ok">Approve</button>
      <button class="no">Reject</button>
    </div>`;
  const reason = el.querySelector("input");
  const decide = async (decision) => {
    try {
      await api(`/api/economy/approvals/${item.item_id}/decide`, {
        method: "POST",
        body: JSON.stringify({ decision, reason: reason.value.trim() }),
      });
      $("msg").textContent = `${decision}d ${item.item_id}`;
      load();
    } catch (e) {
      $("msg").textContent = e.message;
    }
  };
  el.querySelector(".ok").onclick = () => decide("approve");
  el.querySelector(".no").onclick = () => decide("reject");
  return el;
}

async function load() {
  $("list").textContent = "Loading…";
  try {
    const out = await api("/api/economy/approvals");
    $("who").textContent = out.actor ? `signed in as ${out.actor}` : "";
    items = out.items || [];
    actor = out.actor || "";
    $("list").innerHTML = "";
    if (!out.items.length) {
      $("list").innerHTML = '<p class="meta">Nothing waiting. Queue an action via POST /api/economy/approvals.</p>';
      return;
    }
    out.items.forEach((i) => $("list").appendChild(card(i)));
  } catch (e) {
    $("list").innerHTML = `<p class="meta">${e.message}</p>`;
  }
}

$("batch").onclick = async () => {
  const ids = items.filter((i) => i.batchable && i.requested_by !== actor)
                   .map((i) => i.item_id);
  if (!ids.length) { $("msg").textContent = "No low-risk items to batch"; return; }
  try {
    const out = await api("/api/economy/approvals/batch", {
      method: "POST",
      body: JSON.stringify({ item_ids: ids, reason: "batch low-risk" }),
    });
    $("msg").textContent = `approved ${out.approved.length}, refused ${out.refused.length}`;
    load();
  } catch (e) { $("msg").textContent = e.message; }
};

$("save").onclick = () => {
  localStorage.setItem("pie_jwt", $("jwt").value.trim());
  load();
};
$("refresh").onclick = load;
$("jwt").value = localStorage.getItem("pie_jwt") || "";
load();

// --- H52 human-led pilot ledger (record-only) ---------------------------
async function loadPilot() {
  try {
    const out = await api("/api/economy/pilot");
    const f = out.funnel || {};
    const lines = Object.entries(f.stages || {}).map(([stage, item]) => {
      const o = item.origins || {};
      return `${stage.padEnd(16)} ${String(item.value)}  system=${o.system}  manual=${o.manual ?? o.manual_paise ?? "—"}`;
    });
    const t = f.time_to_first_revenue || {};
    lines.push(`time_to_first_revenue: ${t.status} (${t.days ?? "—"})`);
    $("pilotFunnel").textContent = lines.join("\n");
    $("pilotLeads").innerHTML = (out.leads || []).map((l) =>
      `<div class="meta">${l.lead_id} · ${l.company} · ${l.provenance} · ${l.relationship_strength}${l.erased_at ? " · erased" : ""}</div>`
    ).join("") || '<p class="meta">No warm leads recorded yet.</p>';
  } catch (e) {
    $("pilotFunnel").textContent = e.message;
  }
}

$("pAddLead").onclick = async () => {
  try {
    const out = await api("/api/economy/pilot/leads", {
      method: "POST",
      body: JSON.stringify({
        company: $("pCompany").value.trim(), how_known: $("pHow").value.trim(),
        provenance: $("pProvenance").value, role: $("pRole").value.trim(),
      }),
    });
    $("pLead").value = out.lead_id;
    $("msg").textContent = `lead ${out.created ? "recorded" : "already exists"}: ${out.lead_id}`;
    loadPilot();
  } catch (e) { $("msg").textContent = e.message; }
};

$("pAddEvent").onclick = async () => {
  try {
    const amount = $("pAmount").value ? Number($("pAmount").value) : undefined;
    const out = await api("/api/economy/pilot/events", {
      method: "POST",
      body: JSON.stringify({
        lead_id: $("pLead").value.trim(), event_type: $("pType").value,
        event_key: $("pKey").value.trim(), amount_paise: amount,
        reason: amount ? "manual payment reference" : "",
      }),
    });
    $("msg").textContent = `${out.event_type} ${out.idempotent ? "already recorded" : "recorded"}`;
    loadPilot();
  } catch (e) { $("msg").textContent = e.message; }
};

$("pDraft").onclick = async () => {
  try {
    const out = await api("/api/economy/pilot/draft", {
      method: "POST",
      body: JSON.stringify({ lead_id: $("pLead").value.trim(), offer: $("pOffer").value.trim() }),
    });
    $("pDraftOut").textContent = `${out.subject}\n\n${out.body}\n\n[${out.draft_id}] ${out.next_action}`;
  } catch (e) { $("pDraftOut").textContent = e.message; }
};

loadPilot();
