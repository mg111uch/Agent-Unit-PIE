// Replay persistence + stale-data badge (loaded after paper_replay.js).
// Persistence helpers live here to keep paper_replay.js under the 500-line cap;
// paper_replay.js calls them at runtime via typeof guards.

const REPLAY_STORE_KEY = "pie_replay_v1";

function saveReplayState() {
  if (typeof _replay === "undefined") return;
  try {
    const doc = {
      ts: Date.now(), gen: _replay._gen || 0,
      calendar: _replay.calendar, cursorDate: _replay.cursorDate,
      positions: _replay.positions, exits: _replay.exits, booked: _replay.booked,
      replacedFor: [...(_replay.replacedFor || [])], snapshots: _replay._snapshots || {},
      selectedSymbol: _replay.selected && _replay.selected.symbol,
      barsBySymbol: _replay.barsBySymbol,
    };
    let text = JSON.stringify(doc);
    if (text.length >= 4000000) {
      delete doc.barsBySymbol;
      doc.barsPending = true;
      text = JSON.stringify(doc);
    }
    try {
      localStorage.setItem(REPLAY_STORE_KEY, text);
    } catch (quota) {
      delete doc.barsBySymbol;
      doc.barsPending = true;
      localStorage.setItem(REPLAY_STORE_KEY, JSON.stringify(doc));
    }
  } catch (e) { /* persistence is best effort */ }
}

function loadReplayState() {
  try {
    const doc = JSON.parse(localStorage.getItem(REPLAY_STORE_KEY) || "null");
    if (!doc || !Array.isArray(doc.calendar) || !Array.isArray(doc.positions)
        || !doc.calendar.includes(doc.cursorDate)) return null;
    return doc;
  } catch (e) { return null; }
}

function clearReplayState() {
  try { localStorage.removeItem(REPLAY_STORE_KEY); } catch (e) { /* ignore */ }
}

function restoreReplay(saved) {
  _replay.calendar = saved.calendar;
  _replay.cursorDate = saved.cursorDate;
  _replay.positions = saved.positions || [];
  _replay.barsBySymbol = saved.barsBySymbol || {};
  _replay.exits = saved.exits || {};
  _replay.booked = saved.booked || {};
  _replay.replacedFor = new Set(saved.replacedFor || []);
  _replay._snapshots = saved.snapshots || {};
  _replay.selected = _replay.positions.find((x) => x.symbol === saved.selectedSymbol)
    || _replay.positions[0] || null;
  _posViews.length = 0;
  _replay._gen = (_replay._gen || 0) + 1;
  ["replay-step-next", "replay-step-back", "replay-reset"]
    .forEach((id) => { if ($(id)) $(id).disabled = !_replay.calendar.length; });
  $("replay-msg").textContent =
    `restored (saved ${Math.max(0, Math.round((Date.now() - (saved.ts || Date.now())) / 1000))}s ago)`;
  renderReplay();
  loadPatternBoxes(_replay.cursorDate);
}

// --- stale-data badge ------------------------------------------------
function _isoDates(text) {
  return (String(text).match(/\d{4}-\d{2}-\d{2}/g) || []).sort();
}

function _checkStaleData() {
  const summary = document.getElementById("bhav-summary");
  const asof = document.getElementById("asof");
  const series = _isoDates(summary ? summary.textContent : "");
  const header = _isoDates(asof ? asof.textContent : "");
  if (!series.length || !header.length) return;
  const newestSeries = series[series.length - 1];
  const headerDate = header[0];
  const days = Math.round((Date.parse(newestSeries) - Date.parse(headerDate)) / 86400000);
  let badge = document.getElementById("stale-badge");
  if (days > 0) {
    if (!badge) {
      badge = document.createElement("span");
      badge.id = "stale-badge";
      badge.className = "badge";
      const head = document.querySelector("header");
      if (head) head.appendChild(badge);
    }
    badge.textContent = `data ahead of league asof by ${days}d`;
  } else if (badge) {
    badge.remove();
  }
}

try { localStorage.removeItem("pie_collapsed_v1"); } catch (e) { /* ignore */ }
_checkStaleData();
setInterval(_checkStaleData, 60000);
