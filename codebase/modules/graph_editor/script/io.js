import { state, modal, modalText, modalTitle, statusEl, currentFile, setCurrentFile, setStatus, setDirty, esc, LS_KEY } from './core.js';
import { snapshot, pushUndo } from './mutations.js';
import { render } from './render.js';

export function exportData() {
    return {
        nodes: state.nodes.map((n) => {
            const t = [n.id, n.label, n.shape, n.color, Math.round(n.x), Math.round(n.y), Math.round(n.w), Math.round(n.h)];
            if (n.ref || n.mdRef) t.push(n.ref || '');
            if (n.mdRef) t.push(n.mdRef);
            return t;
        }),
        edges: state.edges.map((e) => [e.from, e.to, e.label, (e.points || []).map((p) => [Math.round(p.x), Math.round(p.y)])]),
    };
}

export function showModal(mode) {
    const isExport = mode === 'export';
    modalTitle.textContent = isExport ? 'Export JSON' : 'Paste JSON to import';
    modalText.readOnly = isExport;
    modalText.value = isExport ? JSON.stringify(exportData(), null, 2) : '';
    document.getElementById('modal-copy').style.display = isExport ? '' : 'none';
    document.getElementById('modal-download').style.display = isExport ? '' : 'none';
    document.getElementById('modal-import').style.display = isExport ? 'none' : '';
    modal.hidden = false;
    modalText.focus();
    if (!isExport) modalText.select();
}

export function hideModal() { modal.hidden = true; }

function refreshReadOnlyUI() {
    const banner = document.getElementById('readonly-banner');
    if (banner) {
        banner.hidden = !state.readOnly;
        banner.textContent = state.derived
            ? '🔒 Derived Subgraphs view — read-only (switch to Main to edit)'
            : '🔒 Read-only contract graph — editing & saving disabled';
    }
    const saveBtn = document.getElementById('btn-save');
    if (saveBtn) saveBtn.disabled = state.readOnly;
    const newBtn = document.getElementById('btn-new');
    if (newBtn) newBtn.disabled = state.readOnly;
}

export function importData(text, options = {}) {
    let data;
    try { data = JSON.parse(text); } catch (err) { alert('Invalid JSON: ' + err.message); return; }
    if (!Array.isArray(data.nodes) || !Array.isArray(data.edges)) { alert('Expected {"nodes":[...],"edges":[...]}'); return; }
    pushUndo();
    state.nodes = [];
    state.edges = [];
    state.seq = 1;
    state.seqEdge = 0;
    // Contract-format (dict) graphs render read-only: convert goal/next
    // shape into display tuples; saving is blocked client- and server-side.
    const isDict = data.nodes.length > 0 && data.nodes[0] && typeof data.nodes[0] === 'object' && !Array.isArray(data.nodes[0]);
    const derived = options.derived === true;
    state.readOnly = !!isDict || derived;
    state.derived = derived;
    state.hierarchy = derived && Array.isArray(data.meta && data.meta.hierarchy) ? data.meta.hierarchy : [];
    state.collapsed = new Set();
    state.viewNodes = null;
    state.viewEdges = null;
    state.baseMtimeNs = null;
    let gridCol = 0, gridRow = 0;
    data.nodes.forEach((t) => {
        if (isDict) {
            const goal = String(t.goal || t.id || '').split('\n')[0].slice(0, 80);
            const shape = ['rect', 'diamond', 'ellipse'].includes(t.shape) ? t.shape : 'rect';
            const x = Number.isFinite(t.x) ? t.x : gridCol;
            const y = Number.isFinite(t.y) ? t.y : gridRow;
            const w = Number.isFinite(t.w) ? t.w : 180;
            const h = Number.isFinite(t.h) ? t.h : 70;
            const ref = t.subgraph ? String(t.subgraph).split(':')[0] : '';
            state.nodes.push({ id: String(t.id), label: goal, shape, color: t.color || '#e0e0ff', x, y, w, h, ref, mdRef: String(t.mdRef || '') });
            gridCol += w + 60;
            if (gridCol > 1600) { gridCol = 0; gridRow += h + 80; }
            return;
        }
        const [id, label = '', shape = 'rect', color = '#ffffff', x = gridCol, y = gridRow, w = 150, h = 70, ref = '', mdRef = ''] = t;
        state.nodes.push({ id: String(id), label, shape, color, x, y, w, h, ref: String(ref || ''), mdRef: String(mdRef || '') });
        gridCol += w + 60;
        if (gridCol > 1600) { gridCol = 0; gridRow += h + 80; }
    });
    data.edges.forEach((t) => state.edges.push({
        id: 'e' + state.seqEdge++,
        from: String(t[0]),
        to: String(t[1]),
        label: t[2] || '',
        points: Array.isArray(t[3]) ? t[3].map((p) => ({ x: p[0], y: p[1] })) : [],
    }));
    state.sel = null;
    render();
    refreshReadOnlyUI();
    setStatus((derived ? 'DERIVED subgraphs view — ' : state.readOnly ? 'READ-ONLY contract graph — ' : 'Imported ')
        + state.nodes.length + ' nodes, ' + state.edges.length + ' edges');
}

export { refreshReadOnlyUI };

export function save() {
    try { localStorage.setItem(LS_KEY, snapshot()); } catch (e) { /* ignore */ }
}

export async function saveCurrentFile() {
    if (!currentFile) return;
    if (state.derived) { setStatus('Derived Subgraphs view — switch to Main to edit/save'); return; }
    if (state.readOnly) { setStatus('Read-only contract graph — saving disabled'); return; }
    save();
    try {
        const res = await fetch('/api/save', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path: currentFile, data: exportData(), base_mtime_ns: state.baseMtimeNs }),
        });
        const out = await res.json();
        if (out.ok) {
            if (out.mtime_ns != null) state.baseMtimeNs = out.mtime_ns;
            const bak = out.backup ? ' (backup: ' + out.backup.split('/').pop() + ')' : '';
            setStatus('Saved to ' + currentFile + bak); setDirty(false);
        } else if (out.conflict) {
            setStatus('Save conflict: file changed on disk since load');
            if (confirm('This graph changed on disk since you loaded it. Reload the disk version? (your unsaved edits will be lost)')) {
                const { importFromUrl } = await import('./subgraph.js');
                await importFromUrl(currentFile);
                setDirty(false);
            }
        } else if (Array.isArray(out.errors) && out.errors.length) {
            setStatus('Save rejected: ' + out.errors.join('; ').slice(0, 300));
        } else setStatus('Save failed: ' + (out.error || 'unknown error'));
    } catch (err) {
        setStatus('Save failed: ' + err.message);
    }
}

document.getElementById('btn-export').addEventListener('click', () => showModal('export'));
document.getElementById('btn-paste').addEventListener('click', () => showModal('import'));
document.getElementById('modal-close').addEventListener('click', hideModal);
modal.addEventListener('click', (e) => { if (e.target === modal) hideModal(); });
document.getElementById('modal-import').addEventListener('click', () => { importData(modalText.value); setCurrentFile(null); hideModal(); });
document.getElementById('modal-copy').addEventListener('click', async () => {
    await navigator.clipboard.writeText(modalText.value);
    setStatus('Copied to clipboard');
});
document.getElementById('modal-download').addEventListener('click', () => {
    const blob = new Blob([modalText.value], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'graph.json';
    a.click();
    URL.revokeObjectURL(a.href);
});
document.getElementById('btn-import').addEventListener('click', () => document.getElementById('file-input').click());
document.getElementById('file-input').addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setCurrentFile(file.name);
    const reader = new FileReader();
    reader.onload = () => {
        importData(reader.result);
        statusEl.innerHTML = esc(currentFile) + '<br>' + state.nodes.length + ' nodes, ' + state.edges.length + ' edges';
    };
    reader.readAsText(file);
    e.target.value = '';
});
document.getElementById('btn-save').addEventListener('click', saveCurrentFile);