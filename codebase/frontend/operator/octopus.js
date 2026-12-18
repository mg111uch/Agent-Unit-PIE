// Interactive octopus map over GET /api/operator/system (read-only).
const NS = 'http://www.w3.org/2000/svg';
const $ = (id) => document.getElementById(id);
const stage = $('stage');
const svg = $('octopus');
const tooltip = $('tooltip');
const inspector = $('inspector');
const gate = $('gate');
const modal = $('sourceModal');
const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

const CX = 600;
const CY = 320;
const HEART_IDS = ['H1', 'H2', 'H3'];
const CENTRE_IDS = ['C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9'];
const ARM_IDS = ['A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A7', 'A8'];
const MECH_IDS = ['M1', 'M2', 'M3', 'M4', 'M5', 'M6', 'M7', 'M8', 'M9', 'M10', 'M11', 'M12'];
const HEART_POS = { H1: [600, 270], H2: [553, 350], H3: [647, 350] };
const ARM_ANGLES = [175, 150, 125, 100, 80, 55, 30, 5];
const ARM_REACH = [390, 415, 430, 440, 440, 430, 415, 390];
const SHORT = {
  H1: 'Cognition', H2: 'Action', H3: 'Survival',
  C1: 'Strategic', C2: 'Perception', C3: 'Memory', C4: 'Science', C5: 'Planning',
  C6: 'Economic', C7: 'Engineering', C8: 'Operational', C9: 'Adaptive',
  A1: 'Reality', A2: 'Knowledge', A3: 'Experiment', A4: 'Creation',
  A5: 'Economy', A6: 'Operations', A7: 'Comms', A8: 'Exploration',
  M1: 'Modes', M2: 'Adapt', M3: 'Suckers', M4: 'Ink', M5: 'Soft body', M6: 'Repair',
  M7: 'Jet', M8: 'Balance', M9: 'Immune', M10: 'Budget', M11: 'Lab', M12: 'Ecology',
};
const CATS = {
  H: { layer: 'Heart', plural: 'Hearts', cls: 'heart', note: 'Three driving hearts: cognition, action, survival & growth.' },
  C: { layer: 'Cognitive centre', plural: 'Centres', cls: 'centre', note: 'Nine cognitive centres for strategy, perception, memory, science, planning, economy, engineering, operations and adaptation.' },
  A: { layer: 'Capability arm', plural: 'Arms', cls: 'arm', note: 'Eight capability arms reaching into reality, knowledge, experiments, creation, economy, operations, comms and exploration.' },
  M: { layer: 'Biological mechanism', plural: 'Mechanisms', cls: 'mech', note: 'Twelve cross-cutting mechanisms spanning modes, adaptability, sensing, defence, structure, repair, emergency response, homeostasis, immunity, metabolism, experimentation and ecology.' },
};
const state = { filter: 'all', query: '', selected: null };
let items = [];
let byId = {};
let gapMap = {};
let mapMeta = null;
let nodes = {};
let arms = [];
let rafId = 0;
let loaded = false;

const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => (
  { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
));
const inline = (v) => esc(v).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
const svgEl = (tag, attrs = {}, parent) => {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (parent) parent.appendChild(n);
  return n;
};
const token = () => localStorage.getItem('pie_jwt') || '';

async function api(path) {
  const headers = {};
  if (token()) headers.Authorization = `Bearer ${token()}`;
  const res = await fetch(path, { headers });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(body.detail || `HTTP ${res.status}`);
    err.status = res.status;
    throw err;
  }
  return body;
}

function showGate(title, msg, opts = {}) {
  gate.hidden = false;
  gate.classList.toggle('error', !!opts.error);
  $('gateTitle').textContent = title;
  $('gateMsg').textContent = msg;
  $('gateAuth').hidden = !opts.auth;
  $('gateRetry').hidden = !opts.retry;
}
const hideGate = () => { gate.hidden = true; };

function centrePos(i) {
  const a = (-90 + i * 40) * Math.PI / 180;
  return { x: CX + 172 * Math.cos(a), y: CY + 132 * Math.sin(a) };
}
function mechPos(i) {
  const a = (-90 + i * 30) * Math.PI / 180;
  return { x: 600 + 560 * Math.cos(a), y: 465 + 390 * Math.sin(a) };
}
function cubicPoint(p0, p1, p2, p3, t) {
  const u = 1 - t;
  const a = u * u * u, b = 3 * u * u * t, c = 3 * u * t * t, d = t * t * t;
  return { x: a * p0.x + b * p1.x + c * p2.x + d * p3.x, y: a * p0.y + b * p1.y + c * p2.y + d * p3.y };
}
function cubicTangent(p0, p1, p2, p3, t) {
  const u = 1 - t;
  return {
    x: 3 * u * u * (p1.x - p0.x) + 6 * u * t * (p2.x - p1.x) + 3 * t * t * (p3.x - p2.x),
    y: 3 * u * u * (p1.y - p0.y) + 6 * u * t * (p2.y - p1.y) + 3 * t * t * (p3.y - p2.y),
  };
}
function itemFor(id) {
  return byId[id] || {
    id, responsibility: SHORT[id] || id, status: 'UNKNOWN', evidence_label: 'UNKNOWN',
    detail: 'No canonical detail was parsed for this node; open architecture_map.md.',
    evidence: 'UNKNOWN', evidence_pointers: [], refs: [], source_path: 'organism_architecture/architecture_map.md',
  };
}

function buildStatic() {
  const bg = $('bgLayer');
  let seed = 1337;
  const rnd = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
  for (let i = 0; i < 72; i++) {
    const star = svgEl('circle', {
      class: 'star', cx: (rnd() * 1200).toFixed(1), cy: (rnd() * 900).toFixed(1),
      r: (0.6 + rnd() * 1.9).toFixed(2),
    }, bg);
    star.style.animationDelay = `${(rnd() * 6).toFixed(2)}s`;
    star.style.animationDuration = `${(3.5 + rnd() * 5).toFixed(2)}s`;
  }
  const links = $('linksLayer');
  svgEl('ellipse', { class: 'orbit-ring', cx: 600, cy: 465, rx: 560, ry: 390 }, links);
  svgEl('ellipse', { class: 'orbit-ring inner', cx: 600, cy: 320, rx: 280, ry: 225 }, links);
  MECH_IDS.forEach((id, i) => {
    const p = mechPos(i);
    svgEl('line', { class: 'spoke', x1: CX, y1: CY, x2: p.x.toFixed(1), y2: p.y.toFixed(1) }, links);
  });
  const spokes = $('spokesLayer');
  CENTRE_IDS.forEach((id, i) => {
    const p = centrePos(i);
    svgEl('line', { class: 'core-spoke', x1: CX, y1: CY, x2: p.x.toFixed(1), y2: p.y.toFixed(1) }, spokes);
  });
}

function makeNode({ id, x, y, r, fill, cls, label, labelDy, layer }) {
  const it = itemFor(id);
  const cat = CATS[id[0]];
  const g = svgEl('g', {
    class: `node ${cls}`, transform: `translate(${x.toFixed(1)} ${y.toFixed(1)})`,
    tabindex: '0', role: 'button', 'aria-label': `${id} ${it.responsibility} — ${it.status}`,
  }, layer);
  g.dataset.id = id;
  svgEl('circle', { class: 'halo', r: r + 9, fill, 'fill-opacity': '.3' }, g);
  svgEl('circle', { class: 'selection-ring', r: r + 9, fill: 'none', stroke: '#67e8f9', 'stroke-width': '2' }, g);
  svgEl('circle', { class: 'node-body', r, fill }, g);
  const idText = svgEl('text', { class: 'node-id', x: 0, y: 0 }, g);
  idText.textContent = id;
  if (label) {
    const lab = svgEl('text', { class: 'node-label', x: 0, y: labelDy || r + 14 }, g);
    lab.textContent = label;
  }
  nodes[id] = { g, layer: cat?.layer || '', r };
  g.addEventListener('pointerenter', (e) => showTip(id, e.clientX, e.clientY));
  g.addEventListener('pointermove', (e) => positionTip(e.clientX, e.clientY));
  g.addEventListener('pointerleave', hideTip);
  g.addEventListener('focus', () => {
    const b = g.getBoundingClientRect();
    showTip(id, b.left + b.width / 2, b.top + b.height / 2);
  });
  g.addEventListener('blur', hideTip);
  g.addEventListener('click', (e) => { e.stopPropagation(); selectNode(id); });
  g.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); selectNode(id); }
  });
  return g;
}

function buildNodes() {
  HEART_IDS.forEach((id) => {
    const [x, y] = HEART_POS[id];
    makeNode({ id, x, y, r: 25, fill: 'url(#heartGradient)', cls: 'node-heart', label: SHORT[id], labelDy: 35, layer: $('coreLayer') });
  });
  CENTRE_IDS.forEach((id, i) => {
    const p = centrePos(i);
    makeNode({ id, x: p.x, y: p.y, r: 21, fill: 'url(#centreGradient)', cls: 'node-centre', label: SHORT[id], labelDy: 33, layer: $('nodesLayer') });
  });
  MECH_IDS.forEach((id, i) => {
    const p = mechPos(i);
    makeNode({ id, x: p.x, y: p.y, r: 22, fill: 'url(#mechGradient)', cls: 'node-mech', label: SHORT[id], labelDy: 34, layer: $('mechanismLayer') });
  });
}

function buildArms() {
  const armsLayer = $('armsLayer');
  const nodesLayer = $('nodesLayer');
  ARM_IDS.forEach((id, i) => {
    const glow = svgEl('path', { class: 'arm-glow' }, armsLayer);
    const body = svgEl('path', { class: 'arm-body' }, armsLayer);
    const core = svgEl('path', { class: 'arm-core' }, armsLayer);
    const suckers = [];
    for (let k = 0; k < 8; k++) {
      const el = svgEl('circle', { class: 'sucker', r: (3.8 - k * 0.22).toFixed(2) }, armsLayer);
      suckers.push({ el, t: 0.36 + k * 0.08, side: k % 2 ? 1 : -1 });
    }
    const node = makeNode({
      id, x: 0, y: 0, r: 25, fill: 'url(#armNodeGradient)', cls: 'node-arm-tip',
      label: SHORT[id], labelDy: 34, layer: nodesLayer,
    });
    arms.push({ id, angle: ARM_ANGLES[i], reach: ARM_REACH[i], phase: i * 0.85 + 0.4, glow, body, core, suckers, node });
  });
}

function updateArm(arm, t) {
  const rad = arm.angle * Math.PI / 180;
  const ux = Math.cos(rad), uy = Math.sin(rad);
  const px = -uy, py = ux;
  const p0 = { x: CX + ux * 75, y: CY + uy * 75 };
  const tipSway = Math.sin(t * 0.55 + arm.phase) * 7;
  const p3 = { x: CX + ux * arm.reach + px * tipSway, y: CY + uy * arm.reach + py * tipSway };
  const p1 = {
    x: CX + ux * (75 + (arm.reach - 75) * 0.34) + px * Math.sin(t * 0.55 + arm.phase + 0.6) * 10,
    y: CY + uy * (75 + (arm.reach - 75) * 0.34) + py * Math.sin(t * 0.55 + arm.phase + 0.6) * 10,
  };
  const p2 = {
    x: CX + ux * (75 + (arm.reach - 75) * 0.72) + px * Math.sin(t * 0.55 + arm.phase + 1.5) * 20,
    y: CY + uy * (75 + (arm.reach - 75) * 0.72) + py * Math.sin(t * 0.55 + arm.phase + 1.5) * 20,
  };
  const d = `M ${p0.x.toFixed(1)} ${p0.y.toFixed(1)} C ${p1.x.toFixed(1)} ${p1.y.toFixed(1)}, ${p2.x.toFixed(1)} ${p2.y.toFixed(1)}, ${p3.x.toFixed(1)} ${p3.y.toFixed(1)}`;
  arm.glow.setAttribute('d', d);
  arm.body.setAttribute('d', d);
  arm.core.setAttribute('d', d);
  arm.node.setAttribute('transform', `translate(${p3.x.toFixed(1)} ${p3.y.toFixed(1)})`);
  arm.suckers.forEach((s, idx) => {
    const pt = cubicPoint(p0, p1, p2, p3, s.t);
    const tan = cubicTangent(p0, p1, p2, p3, s.t);
    const len = Math.hypot(tan.x, tan.y) || 1;
    const nx = -tan.y / len, ny = tan.x / len;
    const off = s.side * (5.2 - idx * 0.15);
    s.el.setAttribute('cx', (pt.x + nx * off).toFixed(1));
    s.el.setAttribute('cy', (pt.y + ny * off).toFixed(1));
    s.el.setAttribute('r', (3.8 - idx * 0.22).toFixed(2));
  });
}

function startArms() {
  if (rafId) cancelAnimationFrame(rafId);
  if (prefersReduced) { arms.forEach((a) => updateArm(a, 0.5)); return; }
  const t0 = performance.now();
  const tick = (now) => {
    const t = (now - t0) / 1000 + 0.5;
    arms.forEach((a) => updateArm(a, t));
    rafId = requestAnimationFrame(tick);
  };
  rafId = requestAnimationFrame(tick);
}

function showTip(id, x, y) {
  const it = itemFor(id);
  const cat = CATS[id[0]];
  tooltip.innerHTML = `<div class="tip-id">${esc(id)} · ${esc(cat?.layer || '')}</div>
    <div class="tip-title">${esc(it.responsibility)}</div>
    <div class="tip-sub">${esc(it.status)} · ${esc(it.evidence_label)}</div>`;
  tooltip.hidden = false;
  positionTip(x, y);
}
function positionTip(clientX, clientY) {
  if (tooltip.hidden) return;
  const rect = stage.getBoundingClientRect();
  const tw = tooltip.offsetWidth || 220, th = tooltip.offsetHeight || 76;
  let x = clientX - rect.left + 14, y = clientY - rect.top + 14;
  if (x + tw > rect.width - 8) x = clientX - rect.left - tw - 14;
  if (y + th > rect.height - 8) y = clientY - rect.top - th - 14;
  tooltip.style.left = `${Math.max(8, x)}px`;
  tooltip.style.top = `${Math.max(8, y)}px`;
}
function hideTip() { tooltip.hidden = true; }

function matches(it) {
  if (state.filter !== 'all' && it.id[0] !== state.filter) return false;
  const q = state.query.trim().toLowerCase();
  if (!q) return true;
  return `${it.id} ${it.responsibility} ${it.status} ${it.evidence_label} ${it.detail || ''} ${it.evidence || ''}`
    .toLowerCase().includes(q);
}

function applyFilter() {
  let shown = 0;
  for (const [id, rec] of Object.entries(nodes)) {
    const match = matches(itemFor(id));
    if (match) shown += 1;
    rec.g.classList.toggle('dimmed', !match && id !== state.selected);
  }
  const hint = document.querySelector('.legend .hint');
  if (hint) {
    hint.textContent = state.filter === 'all' && !state.query
      ? 'Click a node to inspect · hover for quick read · search or filter layers'
      : `Showing ${shown} of ${items.length} responsibilities · click a glowing node to inspect`;
  }
}

function selectNode(id) {
  state.selected = id && byId[id] ? id : null;
  for (const [nid, rec] of Object.entries(nodes)) rec.g.classList.toggle('selected', nid === state.selected);
  applyFilter();
  if (state.selected) renderDetail(state.selected);
  else renderIntro();
  try {
    history.replaceState(null, '', state.selected ? `#${encodeURIComponent(state.selected)}` : location.pathname + location.search);
  } catch { /* cross-origin frame history restrictions */ }
}

function renderIntro() {
  const meta = mapMeta ? `${esc(mapMeta.freshness || 'unknown')} · updated ${esc(mapMeta.mtime || 'unknown')}` : 'source metadata unavailable';
  inspector.innerHTML = `
    <span class="eyebrow">Operator read model</span>
    <h2>One organism, ${items.length} mapped responsibilities.</h2>
    <p class="lead">This octopus renders the same canonical architecture baseline as a living map: three hearts and nine cognitive centres in the head, eight capability arms, and twelve cross-cutting mechanisms in orbit.</p>
    <p class="lead">Select any node to inspect its maturity, reconciliation note, evidence pointers and referenced gaps. Filter layers or search to dim unrelated nodes.</p>
    <div class="intro-layers">
      <div class="intro-layer"><i class="dot ly-dot dot-H"></i><div><b>${HEART_IDS.length} Hearts</b><span>${esc(CATS.H.note)}</span></div></div>
      <div class="intro-layer"><i class="dot ly-dot dot-C"></i><div><b>${CENTRE_IDS.length} Cognitive centres</b><span>${esc(CATS.C.note)}</span></div></div>
      <div class="intro-layer"><i class="dot ly-dot dot-A"></i><div><b>${ARM_IDS.length} Capability arms</b><span>${esc(CATS.A.note)}</span></div></div>
      <div class="intro-layer"><i class="dot ly-dot dot-M"></i><div><b>${MECH_IDS.length} Mechanisms</b><span>${esc(CATS.M.note)}</span></div></div>
    </div>
    <p class="section-label">Source freshness</p>
    <div class="evidence-box">organism_architecture/architecture_map.md · ${meta}</div>
    <div class="inspector-actions">
      <button class="ghost-btn" type="button" data-action="source">Open architecture_map.md</button>
      <a class="ghost-btn" href="/operator/" target="_blank" rel="noopener">Operator console ↗</a>
    </div>
    <div class="readonly-note">Read-only visual layer. It reads the existing canonical map through <code>/api/operator/system</code>; it does not write docs, code or a second store.</div>`;
}

function renderDetail(id) {
  const it = itemFor(id);
  const cat = CATS[id[0]] || { layer: 'Responsibility' };
  const labels = String(it.evidence_label || 'UNKNOWN').split('/');
  const badges = labels.map((lab) => `<span class="badge label-${esc(lab)}">${esc(lab)}</span>`).join('');
  const refs = it.refs || [];
  const refPills = refs.length
    ? `<p class="section-label">Related gaps & decisions</p><div class="ref-list">${refs.map((r) => `<span class="ref-pill ${r.startsWith('ORG-D') ? 'decision' : ''}">${esc(r)}</span>`).join('')}</div>`
    : '';
  const gapNotes = refs.filter((r) => r.startsWith('ORG-G') && gapMap[r]).slice(0, 3).map((r) => {
    const g = gapMap[r];
    return `<div class="gap-note"><b>${esc(r)}</b> ${esc(g.description || '')} <span>· ${esc(g.disposition || 'unresolved')}</span></div>`;
  }).join('');
  inspector.innerHTML = `
    <span class="eyebrow">${esc(cat.layer)} · ${esc(id)}</span>
    <div class="detail-head"><span class="id-pill">${esc(id)}</span>${badges}</div>
    <h2>${esc(it.responsibility)}</h2>
    <div class="status-line"><span class="marker"></span><div><strong>Maturity</strong> · ${esc(it.status || 'unknown')}</div></div>
    <p class="section-label">Reconciliation note</p>
    <p class="detail-copy">${inline(it.detail || 'No detail text parsed; open architecture_map.md.')}</p>
    ${refPills}${gapNotes}
    <p class="section-label">Evidence pointers</p>
    <div class="evidence-box">${inline(it.evidence || 'UNKNOWN')}</div>
    <div class="inspector-actions">
      <button class="ghost-btn" type="button" data-action="source">Open architecture_map.md</button>
      <button class="ghost-btn" type="button" data-action="clear">Back to overview</button>
    </div>`;
}

async function openSource() {
  modal.hidden = false;
  $('modalTitle').textContent = 'organism_architecture/architecture_map.md';
  $('modalMeta').textContent = 'Loading canonical evidence…';
  $('modalBody').textContent = 'Loading…';
  try {
    const out = await api('/api/operator/evidence?path=' + encodeURIComponent('organism_architecture/architecture_map.md'));
    if (!out.ok) throw new Error(out.error || 'Evidence unavailable');
    const m = out.meta || {};
    $('modalMeta').textContent = `${out.evidence_label || 'DOCUMENTED'} · ${m.freshness || 'unknown'} · mtime ${m.mtime || 'unknown'} · ${out.line_count || 0} lines · sha256 ${String(m.sha256 || '').slice(0, 16)}`;
    $('modalBody').textContent = out.content;
  } catch (e) {
    $('modalMeta').textContent = 'Unavailable';
    $('modalBody').textContent = e.message;
  }
}
const closeModal = () => { modal.hidden = true; };

function setupHeader() {
  const count = (prefix) => items.filter((it) => it.id.startsWith(prefix)).length;
  $('stats').innerHTML = `
    <span class="stat-pill"><i class="dot dot-all"></i><b>${items.length}</b> mapped</span>
    <span class="stat-pill"><i class="dot dot-H"></i><b>${count('H')}</b> hearts</span>
    <span class="stat-pill"><i class="dot dot-C"></i><b>${count('C')}</b> centres</span>
    <span class="stat-pill"><i class="dot dot-A"></i><b>${count('A')}</b> arms</span>
    <span class="stat-pill"><i class="dot dot-M"></i><b>${count('M')}</b> mechanisms</span>`;
  document.querySelectorAll('.filter-chip').forEach((btn) => {
    const f = btn.dataset.filter;
    const b = btn.querySelector('b');
    if (b) b.textContent = f === 'all' ? items.length : count(f);
  });
  $('search').placeholder = `Search ${items.length} responsibilities…`;
}

async function loadData() {
  showGate('Summoning the organism…', 'Reading the canonical architecture map.');
  try {
    const data = await api('/api/operator/system');
    const map = data.architecture_map || {};
    const nextItems = map.items || [];
    if (!nextItems.length) throw new Error('architecture_map returned no mapped responsibilities (source missing or empty)');
    items = nextItems;
    byId = Object.fromEntries(items.map((it) => [it.id, it]));
    gapMap = Object.fromEntries((data.gaps?.items || []).map((g) => [g.id, g]));
    mapMeta = map.meta || null;
    if (loaded) {
      ['bgLayer', 'linksLayer', 'armsLayer', 'spokesLayer', 'coreLayer', 'nodesLayer', 'mechanismLayer']
        .forEach((id) => { $(id).innerHTML = ''; });
      nodes = {};
      arms = [];
      if (rafId) { cancelAnimationFrame(rafId); rafId = 0; }
    }
    loaded = true;
    buildStatic();
    buildNodes();
    buildArms();
    setupHeader();
    startArms();
    const initial = decodeURIComponent(location.hash.replace(/^#/, ''));
    selectNode(initial && byId[initial] ? initial : null);
    hideGate();
  } catch (e) {
    if (e.status === 401) {
      showGate('Human token required', 'Enter a human JWT token (or run the backend with AGENT_SKIP_AUTH=true for local dev).', { error: true, auth: true });
    } else {
      showGate('Could not load the architecture map', e.message || 'Unknown error', { error: true, retry: true });
    }
  }
}

$('filters').addEventListener('click', (e) => {
  const btn = e.target.closest('[data-filter]');
  if (!btn) return;
  state.filter = btn.dataset.filter;
  document.querySelectorAll('.filter-chip').forEach((b) => b.classList.toggle('active', b === btn));
  applyFilter();
});
$('search').addEventListener('input', (e) => { state.query = e.target.value; applyFilter(); });
$('reset').addEventListener('click', () => {
  state.filter = 'all';
  state.query = '';
  $('search').value = '';
  document.querySelectorAll('.filter-chip').forEach((b) => b.classList.toggle('active', b.dataset.filter === 'all'));
  selectNode(null);
});
inspector.addEventListener('click', (e) => {
  const btn = e.target.closest('[data-action]');
  if (!btn) return;
  if (btn.dataset.action === 'source') openSource();
  if (btn.dataset.action === 'clear') selectNode(null);
});
$('gateSave').addEventListener('click', () => {
  const val = $('gateToken').value.trim();
  if (val) localStorage.setItem('pie_jwt', val);
  else localStorage.removeItem('pie_jwt');
  loadData();
});
$('gateToken').addEventListener('keydown', (e) => { if (e.key === 'Enter') $('gateSave').click(); });
$('gateRetry').addEventListener('click', loadData);
$('modalClose').addEventListener('click', closeModal);
modal.addEventListener('click', (e) => { if (e.target === modal) closeModal(); });
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && !modal.hidden) closeModal();
});
loadData();
