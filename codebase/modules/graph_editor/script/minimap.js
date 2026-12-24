const panel = document.getElementById('minimap');
const PREFS_KEY = 'graph_editor_minimap_prefs';
let graphIndex = null;
let activeFile = null;
let onNavigate = null;
let lastLayout = null;
let bound = false;
const miniView = { scale: 1, tx: 0, ty: 0 };
let panelDrag = null, miniDrag = null, resizeDrag = null;

function loadPrefs() {
    try { return JSON.parse(localStorage.getItem(PREFS_KEY) || '{}') || {}; } catch { return {}; }
}
let prefs = loadPrefs();

function savePrefs() {
    try { localStorage.setItem(PREFS_KEY, JSON.stringify(prefs)); } catch { /* ignore */ }
}

function applyPrefs() {
    if (!panel) return;
    if (Number.isFinite(prefs.width)) panel.style.width = prefs.width + 'px';
    if (Number.isFinite(prefs.height)) panel.style.height = prefs.height + 'px';
    if (Number.isFinite(prefs.left) && Number.isFinite(prefs.top)) {
        panel.style.left = prefs.left + 'px';
        panel.style.top = prefs.top + 'px';
        panel.style.right = 'auto';
        panel.style.bottom = 'auto';
    }
    panel.classList.toggle('collapsed', !!prefs.collapsed);
}

function esc(s) {
    return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function shortLabel(name) {
    return String(name).replace(/\.json$/i, '').replace(/_/g, ' ');
}

function boxCenter(b) {
    return { x: b.x + b.w / 2, y: b.y + b.h / 2 };
}

function clipToBox(box, toward) {
    const c = boxCenter(box);
    const dx = toward.x - c.x, dy = toward.y - c.y;
    if (!dx && !dy) return c;
    const tx = dx ? (box.w / 2) / Math.abs(dx) : Infinity;
    const ty = dy ? (box.h / 2) / Math.abs(dy) : Infinity;
    const t = Math.min(tx, ty);
    return { x: c.x + dx * t, y: c.y + dy * t };
}

function graphIssues(name) {
    const per = graphIndex && graphIndex.validation && graphIndex.validation.per_graph;
    const item = (per && per[name]) || {};
    return { errors: item.errors || [], warnings: item.warnings || [] };
}

function annotationTotal() {
    const per = (graphIndex && graphIndex.validation && graphIndex.validation.per_graph) || {};
    let errors = 0, warnings = 0;
    Object.values(per).forEach((v) => {
        errors += (v.errors || []).length;
        warnings += (v.warnings || []).length;
    });
    return { errors, warnings };
}

function clampMiniView() {
    if (!lastLayout) return;
    const W = lastLayout.width, H = lastLayout.height;
    miniView.scale = Math.min(6, Math.max(1, miniView.scale));
    miniView.tx = Math.min(0, Math.max(W * (1 - miniView.scale), miniView.tx));
    miniView.ty = Math.min(0, Math.max(H * (1 - miniView.scale), miniView.ty));
}

function zoomAt(clientX, clientY, factor) {
    if (!panel || !lastLayout) return;
    const svg = panel.querySelector('#mini-svg');
    if (!svg) return;
    const rect = svg.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const px = (clientX - rect.left) / rect.width * lastLayout.width;
    const py = (clientY - rect.top) / rect.height * lastLayout.height;
    const old = miniView.scale;
    const ns = Math.min(6, Math.max(1, old * factor));
    const cx = (px - miniView.tx) / old, cy = (py - miniView.ty) / old;
    miniView.scale = ns;
    miniView.tx = px - cx * ns;
    miniView.ty = py - cy * ns;
    clampMiniView();
}

function resetZoom() {
    miniView.scale = 1; miniView.tx = 0; miniView.ty = 0;
}

function toggleCollapsed() {
    prefs.collapsed = !prefs.collapsed;
    if (panel) panel.classList.toggle('collapsed', prefs.collapsed);
    savePrefs();
    renderMinimap();
}

export function renderMinimap() {
    if (!panel) return;
    if (!graphIndex) {
        panel.innerHTML = '<div class="mini-empty">Graph map loading…</div>';
        return;
    }
    const layout = graphIndex.layout || { boxes: {}, width: 200, height: 100, lanes: {} };
    lastLayout = layout;
    clampMiniView();
    const boxes = layout.boxes || {};
    const graphs = graphIndex.graphs || {};
    const links = [];
    (graphIndex.links || []).forEach((l) => {
        if (!boxes[l.from] || !boxes[l.to]) return;
        const a = boxCenter(boxes[l.from]), z = boxCenter(boxes[l.to]);
        const p1 = clipToBox(boxes[l.from], z), p2 = clipToBox(boxes[l.to], a);
        links.push(`<line class="mini-edge${l.from === activeFile || l.to === activeFile ? ' hot' : ''}" x1="${p1.x}" y1="${p1.y}" x2="${p2.x}" y2="${p2.y}" marker-end="url(#mini-arrow)"/>`);
    });
    const lane = layout.lanes && layout.lanes.unlinked;
    const laneSvg = lane ? `<text class="mini-lane" x="${lane.x}" y="26">Unlinked lane</text>` : '';
    const boxSvg = Object.entries(boxes).sort((a, b) => a[0].localeCompare(b[0])).map(([name, b]) => {
        const active = name === activeFile;
        const kind = graphs[name] && graphs[name].kind === 'dict' ? 'dict' : 'tuple';
        const issues = graphIssues(name);
        const flag = issues.errors.length ? ' error' : (issues.warnings.length ? ' warn' : '');
        const notes = issues.errors.concat(issues.warnings);
        const tip = `${name} (${kind}) — click to open` + (notes.length ? '\nWARNINGS:\n' + notes.join('\n') : '');
        const badge = notes.length ? `<circle class="mini-badge${issues.errors.length ? ' error' : ''}" cx="${b.x + b.w - 8}" cy="${b.y + 8}" r="5"/><text class="mini-bang" x="${b.x + b.w - 8}" y="${b.y + 11}">!</text>` : '';
        return `<g class="mini-box${active ? ' active' : ''}${name === graphIndex.root ? ' root' : ''}${flag}" data-file="${esc(name)}" role="button" tabindex="0">
            <title>${esc(tip)}</title>
            <rect x="${b.x}" y="${b.y}" width="${b.w}" height="${b.h}" rx="5"/>
            <text x="${b.x + 9}" y="${b.y + 21}">${esc(shortLabel(name))}</text>${badge}
        </g>`;
    }).join('');
    const totals = annotationTotal();
    const count = Object.keys(graphs).length;
    const warnHtml = totals.warnings || totals.errors
        ? `<div class="mini-issues" title="Hover graph boxes for per-graph details">${totals.errors ? `⛔ ${totals.errors} error(s) ` : ''}⚠ ${totals.warnings} validation warning(s)</div>` : '';
    const viewport = miniView.scale > 1.01
        ? `<rect class="mini-viewport" x="${-miniView.tx / miniView.scale}" y="${-miniView.ty / miniView.scale}" width="${layout.width / miniView.scale}" height="${layout.height / miniView.scale}"/>`
        : '';
    const transform = `translate(${miniView.tx},${miniView.ty}) scale(${miniView.scale})`;
    panel.innerHTML = `<div class="mini-head" title="Drag to move panel">
            <span>GRAPH MAP</span>
            <span class="mini-meta">${count} graphs · ${totals.warnings ? `<span class="mini-warn">⚠ ${totals.warnings}</span> · ` : ''}<button id="mini-reset" title="Reset minimap zoom">⟲</button><button id="mini-collapse" title="${prefs.collapsed ? 'Expand minimap' : 'Collapse minimap'}">${prefs.collapsed ? '▸' : '▾'}</button></span>
        </div>
        <div class="mini-body"${prefs.collapsed ? ' hidden' : ''}>
            <svg id="mini-svg" viewBox="0 0 ${Math.max(120, layout.width)} ${Math.max(80, layout.height)}" preserveAspectRatio="xMidYMid meet">
                <defs><marker id="mini-arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0,0 L8,4 L0,8 z" fill="#58a6ff"/></marker></defs>
                <g transform="${transform}">${laneSvg}${links.join('')}${boxSvg}</g>
                ${viewport}
            </svg>
            ${warnHtml}
        </div>
        <div id="mini-resize" title="Resize minimap"></div>`;
}

export function setActiveGraph(file) {
    activeFile = file || null;
    renderMinimap();
}

function bindEvents() {
    if (!panel || bound) return;
    bound = true;
    panel.addEventListener('click', (e) => {
        const col = e.target.closest('#mini-collapse');
        if (col) { e.stopPropagation(); toggleCollapsed(); return; }
        const rst = e.target.closest('#mini-reset');
        if (rst) { e.stopPropagation(); resetZoom(); renderMinimap(); return; }
        const box = e.target.closest('.mini-box');
        if (box && onNavigate) onNavigate(box.dataset.file);
    });
    panel.addEventListener('keydown', (e) => {
        if (e.key !== 'Enter' && e.key !== ' ') return;
        const box = e.target.closest('.mini-box');
        if (box) { e.preventDefault(); if (onNavigate) onNavigate(box.dataset.file); }
    });
    panel.addEventListener('wheel', (e) => {
        if (!e.target.closest('#mini-svg') || !lastLayout) return;
        e.preventDefault();
        zoomAt(e.clientX, e.clientY, e.deltaY < 0 ? 1.2 : 1 / 1.2);
        renderMinimap();
    }, { passive: false });
    panel.addEventListener('mousedown', (e) => {
        if (e.button !== 0) return;
        if (e.target.closest('#mini-resize')) {
            e.preventDefault();
            const r = panel.getBoundingClientRect();
            resizeDrag = { sx: e.clientX, sy: e.clientY, w: r.width, h: r.height };
            return;
        }
        const head = e.target.closest('.mini-head');
        if (head && !e.target.closest('button')) {
            e.preventDefault();
            const r = panel.getBoundingClientRect();
            panelDrag = { sx: e.clientX, sy: e.clientY, left: r.left, top: r.top };
            return;
        }
        const svg = e.target.closest('#mini-svg');
        if (svg && !e.target.closest('.mini-box') && miniView.scale > 1 && lastLayout) {
            e.preventDefault();
            miniDrag = { sx: e.clientX, sy: e.clientY, tx: miniView.tx, ty: miniView.ty,
                         rect: svg.getBoundingClientRect(), layout: lastLayout };
        }
    });
    document.addEventListener('mousemove', (e) => {
        if (resizeDrag) {
            const w = Math.max(220, Math.min(window.innerWidth - 8, resizeDrag.w + e.clientX - resizeDrag.sx));
            const h = Math.max(90, Math.min(window.innerHeight - 8, resizeDrag.h + e.clientY - resizeDrag.sy));
            panel.style.width = w + 'px';
            panel.style.height = h + 'px';
            prefs.width = Math.round(w); prefs.height = Math.round(h);
            return;
        }
        if (panelDrag) {
            const left = Math.min(window.innerWidth - 80, Math.max(0, panelDrag.left + e.clientX - panelDrag.sx));
            const top = Math.min(window.innerHeight - 40, Math.max(0, panelDrag.top + e.clientY - panelDrag.sy));
            panel.style.left = left + 'px';
            panel.style.top = top + 'px';
            panel.style.right = 'auto';
            panel.style.bottom = 'auto';
            prefs.left = Math.round(left); prefs.top = Math.round(top);
            return;
        }
        if (miniDrag) {
            const dx = (e.clientX - miniDrag.sx) / miniDrag.rect.width * miniDrag.layout.width;
            const dy = (e.clientY - miniDrag.sy) / miniDrag.rect.height * miniDrag.layout.height;
            miniView.tx = miniDrag.tx + dx;
            miniView.ty = miniDrag.ty + dy;
            clampMiniView();
            renderMinimap();
        }
    });
    document.addEventListener('mouseup', () => {
        if (resizeDrag || panelDrag || miniDrag) savePrefs();
        resizeDrag = null; panelDrag = null; miniDrag = null;
    });
}

export function initMinimap(navigateCb) {
    onNavigate = navigateCb;
    applyPrefs();
    bindEvents();
    renderMinimap();
    fetch('/api/graph_index')
        .then((r) => r.json())
        .then((res) => {
            if (!res || res.ok === false) throw new Error((res && res.error) || 'index failed');
            graphIndex = res;
            renderMinimap();
        })
        .catch((err) => {
            if (panel) panel.innerHTML = `<div class="mini-empty">Graph map unavailable: ${esc(err.message)}</div>`;
        });
}
