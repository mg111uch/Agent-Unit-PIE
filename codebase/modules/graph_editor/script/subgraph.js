import { state, currentFile, navStack, refInput, btnOpenRef, btnNavBack, nodeById, setCurrentFile, setStatus, dirty, setDirty } from './core.js';
import { refreshReadOnlyUI, importData } from './io.js';
import { pushUndo } from './mutations.js';
import { render } from './render.js';
import { updateRefUI } from './selection.js';
import { updateMdUI } from './md_link.js';
import { setActiveGraph } from './minimap.js';

const graphPicker = document.getElementById('graph-picker');
const VIEW_KEY = 'graph_editor_view_mode';

export function loadViewMode() {
    try {
        const v = localStorage.getItem(VIEW_KEY);
        if (v === 'main' || v === 'subgraphs') state.viewMode = v;
    } catch { /* ignore unavailable storage */ }
    return state.viewMode;
}

export function refreshViewToggle() {
    document.querySelectorAll('#view-toggle button').forEach((b) => {
        b.classList.toggle('active', b.dataset.view === state.viewMode);
    });
}

fetch('/api/graphs')
    .then((r) => r.json())
    .then((res) => {
        if (!res || res.ok === false) throw new Error((res && res.error) || 'Failed to list graphs');
        (res.graphs || []).forEach((f) => {
            const kind = res.kinds && res.kinds[f];
            const label = kind && kind !== 'tuple' ? `${f} (${kind})` : f;
            const opt = document.createElement('option');
            opt.value = f;
            opt.textContent = label;
            refInput.appendChild(opt);
            if (graphPicker) {
                const popt = document.createElement('option');
                popt.value = f;
                popt.textContent = label;
                graphPicker.appendChild(popt);
            }
        });
        render();
    })
    .catch(() => { /* keep just the none option */ });

export async function importFromUrl(path, opts = {}) {
    const derived = opts.derived === true;
    const url = (derived ? '/api/graph_derived?path=' : '/api/graph?path=') + encodeURIComponent(path);
    const res = await fetch(url);
    const mtime = res.headers.get('X-Graph-Mtime-Ns');
    const data = await res.json();
    if (!data || data.ok === false) throw new Error((data && data.error) || 'Failed to load graph');
    if (!Array.isArray(data.nodes) || !Array.isArray(data.edges)) throw new Error('Expected {"nodes":[...],"edges":[...]}');
    importData(JSON.stringify(data), { derived });
    state.baseMtimeNs = (!derived && mtime) ? Number(mtime) : null;
    refreshReadOnlyUI();
}

export async function openGraphFile(path, opts = {}) {
    const derived = opts.derived !== undefined ? opts.derived : state.viewMode === 'subgraphs';
    const force = opts.force === true;
    if (!force && path === (currentFile || '')) {
        if (path) setActiveGraph(path);
        return;
    }
    const parent = currentFile;
    await importFromUrl(path, { derived });
    if (opts.push && parent && parent !== path) navStack.push({ file: parent });
    setCurrentFile(path);
    const picker = document.getElementById('graph-picker');
    if (picker) picker.value = path;
    setActiveGraph(path);
    updateRefUI();
    updateMdUI();
    setDirty(false);
    const mode = derived ? ' [Subgraphs view]' : ' [Main view]';
    setStatus((opts.message || 'Opened ' + path) + mode + ' — '
        + state.nodes.length + ' nodes, ' + state.edges.length + ' edges');
}

if (graphPicker) {
    graphPicker.addEventListener('change', async () => {
        const target = graphPicker.value;
        if (!target || target === (currentFile || '')) return;
        if (dirty && !confirm('Discard unsaved changes and open ' + target + '?')) {
            graphPicker.value = currentFile || '';
            return;
        }
        try {
            await openGraphFile(target, { derived: state.viewMode === 'subgraphs', push: false });
        } catch (err) {
            graphPicker.value = currentFile || '';
            setStatus('Open failed: ' + err.message);
        }
    });
}

refInput.addEventListener('change', () => {
    if (state.readOnly) return;
    const n = state.sel && state.sel.type === 'node' ? nodeById(state.sel.id) : null;
    if (!n) return;
    pushUndo();
    n.ref = refInput.value.trim();
    render();
    setStatus(n.ref ? 'Node linked to ' + n.ref : 'Node link removed');
});

export async function openRefNode() {
    const n = state.sel && state.sel.type === 'node' ? nodeById(state.sel.id) : null;
    if (!n || !n.ref) return;
    if (n.ref === (currentFile || '')) { setStatus('Already viewing ' + n.ref); return; }
    try {
        await openGraphFile(n.ref, {
            derived: state.viewMode === 'subgraphs', push: true, message: 'Opened subgraph ' + n.ref,
        });
    } catch (err) {
        setStatus('Open failed: ' + err.message);
    }
}

export async function goBack() {
    const prev = navStack.pop();
    if (!prev) return;
    try {
        await openGraphFile(prev.file, { derived: state.viewMode === 'subgraphs', push: false });
        setStatus('Back to ' + (prev.file || '(unsaved)'));
    } catch (err) {
        setStatus('Back failed: ' + err.message);
    }
}

export async function openFromMap(path) {
    if (!path || path === (currentFile || '')) { if (path) setActiveGraph(path); return; }
    if (dirty && !confirm('Discard unsaved changes and open ' + path + '?')) return;
    try {
        await openGraphFile(path, { derived: state.viewMode === 'subgraphs', push: true });
    } catch (err) {
        setStatus('Open failed: ' + err.message);
    }
}

export async function setViewMode(mode) {
    if (!['main', 'subgraphs'].includes(mode) || mode === state.viewMode) return;
    if (dirty && !confirm('Discard unsaved changes and switch view?')) return;
    state.viewMode = mode;
    try { localStorage.setItem(VIEW_KEY, mode); } catch { /* ignore */ }
    refreshViewToggle();
    if (!currentFile) { render(); return; }
    try {
        await openGraphFile(currentFile, { derived: mode === 'subgraphs', force: true });
    } catch (err) {
        setStatus('View failed: ' + err.message);
    }
}

btnOpenRef.addEventListener('click', openRefNode);
btnNavBack.addEventListener('click', goBack);
document.querySelectorAll('#view-toggle button').forEach((b) => {
    b.addEventListener('click', () => setViewMode(b.dataset.view));
});
