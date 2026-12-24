// Derived-subgraph collapse/expand model (read-only view).
import { state } from './core.js';

export function activeCollapsedPrefixes() {
    const collapsed = [...(state.collapsed || [])].sort((a, b) => a.length - b.length);
    const active = [];
    for (const p of collapsed) {
        if (!active.some((outer) => p.startsWith(outer) && p.length > outer.length)) active.push(p);
    }
    return active;
}

export function visibleModel() {
    const nodes = state.nodes;
    const edges = state.edges;
    if (!state.derived || !(state.collapsed && state.collapsed.size)) return { nodes, edges };
    const prefixes = activeCollapsedPrefixes();
    if (!prefixes.length) return { nodes, edges };
    const hidden = new Map();
    for (const p of prefixes) {
        for (const n of nodes) if (n.id.startsWith(p)) hidden.set(n.id, p);
    }
    const placeholders = new Map();
    const outNodes = nodes.filter((n) => !hidden.has(n.id));
    for (const p of prefixes) {
        const group = (state.hierarchy || []).find((g) => g.prefix === p)
            || { prefix: p, graph: p.replace(/\/$/, '').split('/').pop() };
        const hiddenNodes = nodes.filter((n) => hidden.get(n.id) === p);
        if (!hiddenNodes.length) continue;
        const xs = hiddenNodes.map((n) => n.x), ys = hiddenNodes.map((n) => n.y);
        const node = {
            id: p.replace(/\/$/, '') + '/__collapsed__',
            label: `▸ ${group.graph || group.label || 'subgraph'} (${hiddenNodes.length})`,
            shape: 'rect', color: '#d0d7ff',
            x: (Math.min(...xs) + Math.max(...xs)) / 2,
            y: (Math.min(...ys) + Math.max(...ys)) / 2,
            w: 210, h: 70, ref: '', mdRef: '', collapsedGroup: p,
        };
        placeholders.set(p, node);
        outNodes.push(node);
    }
    const mapId = (id) => {
        if (!hidden.has(id)) return id;
        const ph = placeholders.get(hidden.get(id));
        return ph ? ph.id : id;
    };
    const outEdges = [];
    const seen = new Set();
    let seq = 0;
    for (const e of edges) {
        const fromHidden = hidden.has(e.from), toHidden = hidden.has(e.to);
        if (fromHidden && toHidden && hidden.get(e.from) === hidden.get(e.to)) continue;
        const from = mapId(e.from), to = mapId(e.to);
        if (from === to && (fromHidden || toHidden)) continue;
        const key = `${from}|${to}|${e.label || ''}`;
        if (seen.has(key)) continue;
        seen.add(key);
        const remapped = from !== e.from || to !== e.to;
        outEdges.push({
            ...e,
            id: remapped ? `ce${seq++}` : e.id,
            from, to,
            points: remapped ? [] : e.points,
        });
    }
    return { nodes: outNodes, edges: outEdges };
}

export function collapseAll() {
    if (!state.derived) return;
    state.collapsed = new Set((state.hierarchy || []).map((g) => g.prefix));
}

export function expandAll() {
    state.collapsed = new Set();
}

export function expandGroup(prefix) {
    if (!prefix) return false;
    return state.collapsed.delete(prefix);
}

export function refreshDerivedControls() {
    const controls = document.getElementById('derived-controls');
    if (!controls) return;
    controls.hidden = !state.derived;
    const has = state.derived && (state.hierarchy || []).length > 0 && (state.nodes || []).length > 0;
    const collapseBtn = document.getElementById('btn-collapse-all');
    const expandBtn = document.getElementById('btn-expand-all');
    if (collapseBtn) collapseBtn.disabled = !has;
    if (expandBtn) expandBtn.disabled = !has || !(state.collapsed && state.collapsed.size);
}
