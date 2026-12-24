async function post(url, data) {
  try {
    const r = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams(data || {}),
    });
    if (!r.ok) throw new Error("save failed");
    return true;
  } catch (e) {
    alert("save failed");
    return false;
  }
}

// one editor box per topic: click item to load, act via bar below box
function wireTopic(sec) {
  if (sec._wired) return;
  sec._wired = 1;
  const tid = sec.dataset.topic;
  const ta = sec.querySelector(".addinput");
  const c = sec.querySelector(".count");
  const bar = sec.querySelector(".ibar");
  const sel = bar.querySelector(".sel");
  const btns = Object.fromEntries([...bar.querySelectorAll("[data-ib]")].map(b => [b.dataset.ib, b]));
  let cur = null; // {id, status}
  let orig = ""; // text loaded into the editor (baseline for dirty check)

  const setCount = () => { c.textContent = ta.value.length; };
  const setDirty = v => { sec._dirty = !!v; };
  const setSel = (id, status) => {
    cur = id ? { id, status } : null;
    sec.querySelectorAll(".it.sel").forEach(x => x.classList.remove("sel"));
    if (cur) sec.querySelector(`.it[data-id="${id}"]`)?.classList.add("sel");
    ["save", "del", "flip", "clear"].forEach(k => btns[k].disabled = !cur);
    sel.textContent = cur ? `#${cur.id} (${cur.status})` : "";
  };
  const loadItem = li => {
    ta.value = li.querySelector(".body").textContent;
    orig = ta.value;
    setCount();
    setDirty(false);
    setSel(li.dataset.id, li.closest(".lst").dataset.status);
    ta.focus({ preventScroll: true });
  };
  sec.addEventListener("click", e => {
    if (e.target.closest("button, textarea, input, summary")) return;
    const li = e.target.closest(".it");
    if (li) loadItem(li);
  });
  ta.addEventListener("input", () => {
    setCount();
    setDirty(ta.value !== orig);
    if (!ta.value.trim()) setSel(null);
  });
  ta.addEventListener("keydown", async e => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      const v = ta.value.trim(); if (!v) return;
      const ok = cur ? await post(`/items/${cur.id}/edit`, { body: v })
                     : await post("/items", { topic_id: tid, body: v, status: "planned" });
      if (ok) reloadTopics();
    }
    if (e.key === "Escape") { // cancel edit: restore baseline
      ta.value = orig;
      setCount();
      setDirty(false);
      if (!cur) { ta.value = ""; setCount(); }
      ta.focus({ preventScroll: true });
    }
  });
  bar.addEventListener("click", async e => {
    const b = e.target.closest("[data-ib]"); if (!b || b.disabled) return;
    const v = ta.value.trim();
    let ok = false;
    if (b.dataset.ib === "add" && v) {
      ok = await post("/items", { topic_id: tid, body: v, status: "planned" });
    }
    if (b.dataset.ib === "save" && cur && v) {
      ok = await post(`/items/${cur.id}/edit`, { body: v });
    }
    if (b.dataset.ib === "del" && cur) {
      if (sec._dirty && !confirm("Discard unsaved text in the editor?")) return;
      if (!confirm("delete?")) return;
      ok = await post(`/items/${cur.id}/delete`, {});
    }
    if (b.dataset.ib === "flip" && cur) {
      if (sec._dirty && !confirm("Discard unsaved text in the editor?")) return;
      const to = cur.status === "planned" ? "done" : "planned";
      forceOpen(tid, to);
      ok = await post(`/items/${cur.id}/move`, { status: to });
    }
    if (b.dataset.ib === "clear") {
      ta.value = ""; orig = ""; setCount(); setDirty(false); setSel(null);
      ta.focus({ preventScroll: true });
    }
    if (ok) reloadTopics();
  });
}

// shared topic box: click a topic title to load it, act via buttons beside Add
const nt = document.getElementById("newtopic");
const ntInput = nt.name;
const ntSel = nt.querySelector(".tsel");
const ntBtns = Object.fromEntries([...nt.querySelectorAll("[data-tt]")].map(b => [b.dataset.tt, b]));
let curTopic = null; // topic id
const setTopicSel = id => {
  curTopic = id || null;
  document.querySelectorAll(".topic.tsel").forEach(x => x.classList.remove("tsel"));
  if (curTopic) document.querySelector(`.topic[data-topic="${curTopic}"]`)?.classList.add("tsel");
  ["save", "del", "clear"].forEach(k => ntBtns[k].disabled = !curTopic);
  ntSel.textContent = curTopic ? `#${curTopic}` : "";
};
document.addEventListener("click", e => {
  const sum = e.target.closest(".topic > .tsum");
  if (!sum) return;
  const sec = sum.closest(".topic");
  ntInput.value = sec.querySelector(".tname").textContent;
  setTopicSel(sec.dataset.topic);
});
ntInput.addEventListener("input", () => { if (!ntInput.value.trim()) setTopicSel(null); });
nt.addEventListener("submit", async e => {
  e.preventDefault();
  const v = ntInput.value.trim(); if (!v) return;
  const ok = curTopic ? await post(`/topics/${curTopic}/rename`, { name: v })
                      : await post("/topics", { name: v });
  if (ok) {
    if (!curTopic) { ntInput.value = ""; setTopicSel(null); }
    reloadTopics();
  }
});
nt.addEventListener("click", async e => {
  const b = e.target.closest("[data-tt]"); if (!b || b.disabled) return;
  const v = ntInput.value.trim();
  if (b.dataset.tt === "save" && curTopic && v) {
    if (await post(`/topics/${curTopic}/rename`, { name: v })) reloadTopics();
  }
  if (b.dataset.tt === "del" && curTopic) {
    const sec = document.querySelector(`.topic[data-topic="${curTopic}"]`);
    const msg = (sec?._dirty ? "Topic has unsaved text. " : "") + "delete topic?";
    if (!confirm(msg)) return;
    if (await post(`/topics/${curTopic}/delete`, {})) {
      ntInput.value = ""; setTopicSel(null); reloadTopics(null);
    }
  }
  if (b.dataset.tt === "clear") {
    ntInput.value = ""; setTopicSel(null); ntInput.focus({ preventScroll: true });
  }
});

// keep Planned/Done/topic collapse state across reloads
const LS = "planner_open";
const openState = JSON.parse(localStorage.getItem(LS) || "{}");
const saveOpen = () => localStorage.setItem(LS, JSON.stringify(openState));
function forceOpen(tid, sec) { openState[`t:${tid}:${sec}`] = true; saveOpen(); }
const applySecState = sec => sec.querySelectorAll("details[data-sec]").forEach(d => {
  const k = `t:${sec.dataset.topic}:` + d.dataset.sec;
  if (k in openState) d.open = openState[k];
});

// bodies live only for the open topic; closed ones are fetched on demand and dropped on close
async function ensureBody(sec) {
  if (sec.querySelector(".tbody") || sec._loading) return;
  sec._loading = 1;
  try {
    sec.insertAdjacentHTML("beforeend", await (await fetch(`/api/topic/${sec.dataset.topic}`)).text());
    applySecState(sec);
    wireTopic(sec);
    hookListsIn(sec);
  } catch (e) { console.warn("topic load failed", e); }
  finally { sec._loading = 0; }
}

function revealTopic(el) { // keep the whole expanded topic container in view
  requestAnimationFrame(() => requestAnimationFrame(() => {
    const pad = 8, vh = window.innerHeight;
    const r = el.getBoundingClientRect();
    if (r.top >= pad && r.bottom <= vh - pad) return;
    const delta = r.height > vh - pad * 2 || r.top < pad ? r.top - pad : r.bottom - (vh - pad);
    if (delta) window.scrollBy(0, delta);
  }));
}

function dropBody(sec) {
  const b = sec.querySelector(".tbody");
  if (!b) return;
  b.querySelectorAll(".lst").forEach(ul => RO && RO.unobserve(ul));
  b.remove();
  sec._dirty = false;
}

const setUrl = (v) => {
  const u = new URL(location.href);
  if (v) u.searchParams.set("topic", v); else u.searchParams.delete("topic");
  history.replaceState(null, "", u);
};

const RO = window.ResizeObserver ? new ResizeObserver(es => es.forEach(e => warm(e.target))) : null;

function initTopics() {
  // open the topic the last visit used; server already rendered ?topic (or the first one)
  const all = [...document.querySelectorAll(".topic")];
  const shown = all.find(s => s.querySelector(".tbody"));
  if (shown) wireTopic(shown);
  const want = all.find(s => openState["t:" + s.dataset.topic]);
  if (want && want !== shown) { if (shown) shown.open = false; want.open = true; }
  all.forEach(sec => { applySecState(sec); if (!sec.open) dropBody(sec); });
  saveOpen();
}

document.addEventListener("toggle", e => {
  const d = e.target;
  if (!(d instanceof HTMLDetailsElement)) return;
  if (d.classList.contains("topic")) {
    if (d._revert) { d._revert = false; return; }
    if (!d.open && d._dirty && !confirm("Discard unsaved text in this topic?")) {
      d._revert = true; d.open = true; return;
    }
    const other = [...document.querySelectorAll(".topic[open]")].find(o => o !== d);
    if (d.open && other?._dirty &&
        !confirm(`Discard unsaved text in ${other.querySelector(".tname")?.textContent || "topic"}?`)) {
      d._revert = true; d.open = false; return;
    }
    openState["t:" + d.dataset.topic] = d.open;
    if (d.open) {
      if (other) { // accordion: one topic at a time
        other.open = false;
        openState["t:" + other.dataset.topic] = false;
        dropBody(other); // shrink now so reveal measures final layout
      }
      markUsed(d);
      if (sortSel && sortSel.value === "recent") sortTopics("recent");
      ensureBody(d).then(() => revealTopic(d));
      setUrl(d.dataset.topic);
    } else {
      dropBody(d);
      if (!document.querySelector(".topic[open]")) setUrl(null);
    }
  }
  else if (d.dataset.sec) openState[`t:${d.closest(".topic").dataset.topic}:` + d.dataset.sec] = d.open;
  else return;
  saveOpen();
}, true);

// ---- scroll viewport + lazy loading: PAGE rows visible, rest fetched on scroll ----
const PAGE = 5;

const mkItem = it => {
  const li = document.createElement("li");
  li.className = "it"; li.dataset.id = it.id; li.title = "click to load in editor";
  const b = document.createElement("span");
  b.className = "body"; b.textContent = it.body;   // textContent: no HTML injection
  li.append(b);
  return li;
};

function lockViewport(ul) {                 // height = first PAGE rows only, so it never grows when more load
  if (ul._locked || +ul.dataset.total <= PAGE || !ul.offsetHeight) return;
  const rows = [...ul.children].slice(0, PAGE);
  if (rows.length < PAGE || rows.some(r => !r.getBoundingClientRect().height)) return;
  const cs = getComputedStyle(ul);
  const h = rows.reduce((a, r) => a + r.getBoundingClientRect().height, 0)
    + parseFloat(cs.paddingTop) + parseFloat(cs.paddingBottom)
    + parseFloat(cs.borderTopWidth) + parseFloat(cs.borderBottomWidth);
  ul.classList.add("scroll");
  ul.style.maxHeight = h + "px";
  ul._locked = 1;
}

const relock = () => document.querySelectorAll(".lst").forEach(ul => {
  if (!ul._locked) return;
  ul._locked = 0; lockViewport(ul);
});

function syncMore(ul) {
  const m = ul.nextElementSibling;
  if (!(m && m.classList.contains("more"))) return;
  const left = Math.max(0, +ul.dataset.total - +ul.dataset.offset);
  if (!left) { m.style.display = "none"; return; }
  m.style.display = "";
  m.textContent = ul.dataset.busy ? "loading…" : `scroll (or click) for more · ${left} left`;
}

async function loadMore(ul) {
  const off = +ul.dataset.offset;
  if (ul.dataset.busy || off >= +ul.dataset.total) return;
  ul.dataset.busy = "1"; syncMore(ul);
  try {
    const q = new URLSearchParams({ topic: ul.dataset.topic, status: ul.dataset.status, offset: off, limit: PAGE });
    const d = await (await fetch(`/api/items?${q}`)).json();
    const frag = document.createDocumentFragment();
    (d.items || []).forEach(it => frag.append(mkItem(it)));
    ul.append(frag);                       // loaded rows are always a prefix, so drag index stays correct
    ul.dataset.offset = off + (d.items || []).length;
    ul.dataset.total = Math.max(+ul.dataset.total, d.total || 0);
  } catch (e) { console.warn("lazy load failed", e); }
  finally { delete ul.dataset.busy; syncMore(ul); }
}

// seed one extra slice so the 5-row box actually overflows -> scroll has something to scroll
function warm(ul) {
  if (ul._warmed || !ul.offsetHeight) return;
  ul._warmed = 1;
  lockViewport(ul);
  if (+ul.dataset.offset < +ul.dataset.total) loadMore(ul);
}

function hookListsIn(root) {
  root.querySelectorAll(".lst").forEach(ul => {
    if (ul._hooked) return;
    ul._hooked = 1;
    syncMore(ul);
    ul.addEventListener("scroll", () => {
      if (ul.scrollTop + ul.clientHeight >= ul.scrollHeight - 8) loadMore(ul);
    }, { passive: true });
    const m = ul.nextElementSibling;
    if (m && m.classList.contains("more")) m.addEventListener("click", () => loadMore(ul));
    if (RO) RO.observe(ul);
    warm(ul);
  });
}

// ---- topic ordering: datewise | alphabetically | recently used | total items ----
const SORT_KEY = "planner_sort", SORTS = ["date", "alpha", "recent", "items"];
const sortSel = document.getElementById("sortby");
const filterInput = document.getElementById("filter");
const tname = el => el.querySelector(".tname")?.textContent || "";
const topicTotal = sec => {
  const m = (sec.querySelector(".tcounts")?.textContent || "").split("|");
  return (+m[0] || 0) + (+m[1] || 0);
};
const sorters = {
  date: (a, b) => (b.dataset.created || "").localeCompare(a.dataset.created || "")
    || (+b.dataset.topic || 0) - (+a.dataset.topic || 0),
  alpha: (a, b) => tname(a).localeCompare(tname(b), undefined, { sensitivity: "base" })
    || (+a.dataset.topic || 0) - (+b.dataset.topic || 0),
  recent: (a, b) => (b.dataset.used || "").localeCompare(a.dataset.used || "")
    || (b.dataset.created || "").localeCompare(a.dataset.created || "")
    || (+b.dataset.topic || 0) - (+a.dataset.topic || 0),
  items: (a, b) => topicTotal(b) - topicTotal(a)
    || tname(a).localeCompare(tname(b), undefined, { sensitivity: "base" }),
};
function sortTopics(mode) {
  const box = document.getElementById("topics");
  if (!box) return;
  [...box.querySelectorAll(".topic")].sort(sorters[mode] || sorters.date)
    .forEach(el => box.appendChild(el));
}
function nowTs() {
  const d = new Date(), p = n => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}
function markUsed(el) {
  el.dataset.used = nowTs();
  const tid = encodeURIComponent(el.dataset.topic);
  fetch(`/topics/${tid}/used`, { method: "POST" }).catch(() => {});
}

// ---- client-side filter: topic name matches show all items; else matching items show too ----
function applyFilter(q) {
  const needle = (q || "").trim().toLowerCase();
  document.querySelectorAll(".topic").forEach(sec => {
    const nameHit = !needle || tname(sec).toLowerCase().includes(needle);
    let itemHit = false;
    sec.querySelectorAll(".it").forEach(li => {
      const hit = nameHit || !needle || li.textContent.toLowerCase().includes(needle);
      li.style.display = hit ? "" : "none";
      if (hit && needle && !nameHit) itemHit = true;
    });
    sec.style.display = (!needle || nameHit || itemHit) ? "" : "none";
  });
}

// ---- in-place refresh after mutations (no full page reload; keeps scroll/sort/filter) ----
async function reloadTopics(openTid) {
  const u = new URL(location.href);
  if (sortSel) u.searchParams.set("sort", sortSel.value);
  const tid = openTid === undefined
    ? (document.querySelector(".topic[open]")?.dataset.topic || null) : openTid;
  if (tid) u.searchParams.set("topic", tid); else u.searchParams.delete("topic");
  history.replaceState(null, "", u);
  let html;
  try {
    const r = await fetch(u.pathname + u.search, { cache: "no-store" });
    if (!r.ok) return;
    html = await r.text();
  } catch (e) { return; }
  const doc = new DOMParser().parseFromString(html, "text/html");
  const box = document.getElementById("topics"), newBox = doc.getElementById("topics");
  if (!box || !newBox) return;
  box.innerHTML = newBox.innerHTML;
  const tot = document.getElementById("totals"), newTot = doc.getElementById("totals");
  if (tot && newTot) tot.textContent = newTot.textContent;
  initTopics();
  hookListsIn(box);
  if (sortSel) sortTopics(sortSel.value);
  if (filterInput) applyFilter(filterInput.value);
}

if (sortSel) {
  const saved = localStorage.getItem(SORT_KEY);
  const urlSort = new URL(location.href).searchParams.get("sort");
  const initial = SORTS.includes(urlSort) ? urlSort : (SORTS.includes(saved) ? saved : "date");
  sortSel.value = initial;
  localStorage.setItem(SORT_KEY, initial);
  const syncSortUrl = () => {
    const u = new URL(location.href);
    u.searchParams.set("sort", sortSel.value);
    history.replaceState(null, "", u);
  };
  if (urlSort !== initial) syncSortUrl();
  sortSel.addEventListener("change", () => {
    localStorage.setItem(SORT_KEY, sortSel.value);
    syncSortUrl();
    sortTopics(sortSel.value);
    applyFilter(filterInput?.value || "");
  });
  // The server-rendered open topic counts as used so "Recently used" has a real order.
  const openT = document.querySelector(".topic[open]");
  if (openT && !openT.dataset.used) markUsed(openT);
}
if (filterInput) filterInput.addEventListener("input", () => applyFilter(filterInput.value));

initTopics();
hookListsIn(document);
if (sortSel) sortTopics(sortSel.value);
if (filterInput && filterInput.value) applyFilter(filterInput.value);

window.addEventListener("resize", relock);
document.fonts?.ready.then(relock).catch(() => {});
