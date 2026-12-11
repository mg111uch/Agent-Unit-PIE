import { state, currentFile, navStack, refInput, btnOpenRef, btnNavBack, nodeById, setCurrentFile, setStatus, dirty, setDirty } from './core.js';
import { refreshReadOnlyUI } from './io.js';
import { importData } from './io.js';
import { pushUndo } from './mutations.js';
import { render } from './render.js';
import { updateRefUI } from './selection.js';
import { updateMdUI } from './md_link.js';

const graphPicker = document.getElementById('graph-picker');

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

if (graphPicker) {
    graphPicker.addEventListener('change', async () => {
        const target = graphPicker.value;
        if (!target || target === (currentFile || '')) return;
        if (dirty && !confirm('Discard unsaved changes and open ' + target + '?')) {
            graphPicker.value = currentFile || '';
            return;
        }
        try {
            await importFromUrl(target);
            setCurrentFile(target);
            updateRefUI();
            updateMdUI();
            setDirty(false);
            setStatus('Opened ' + target + ' — ' + state.nodes.length + ' nodes, ' + state.edges.length + ' edges');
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

export async function importFromUrl(path) {
    const res = await fetch('/api/graph?path=' + encodeURIComponent(path));
    const mtime = res.headers.get('X-Graph-Mtime-Ns');
    const data = await res.json();
    if (!data || data.ok === false) throw new Error((data && data.error) || 'Failed to load graph');
    if (!Array.isArray(data.nodes) || !Array.isArray(data.edges)) throw new Error('Expected {"nodes":[...],"edges":[...]}');
    importData(JSON.stringify(data));
    state.baseMtimeNs = mtime ? Number(mtime) : null;
    refreshReadOnlyUI();
}

export async function openRefNode() {
    const n = state.sel && state.sel.type === 'node' ? nodeById(state.sel.id) : null;
    if (!n || !n.ref) return;
    if (n.ref === (currentFile || '')) { setStatus('Already viewing ' + n.ref); return; }
    const parent = currentFile;
    try {
        await importFromUrl(n.ref);
        if (parent) navStack.push({ file: parent });
        setCurrentFile(n.ref);
        setStatus('Opened subgraph ' + n.ref + ' — ' + state.nodes.length + ' nodes, ' + state.edges.length + ' edges');
        updateRefUI();
    } catch (err) {
        setStatus('Open failed: ' + err.message);
    }
}

export async function goBack() {
    const prev = navStack.pop();
    if (!prev) return;
    try {
        await importFromUrl(prev.file);
        setCurrentFile(prev.file);
        setStatus('Back to ' + (prev.file || '(unsaved)'));
    } catch (err) {
        setStatus('Back failed: ' + err.message);
    }
}

btnOpenRef.addEventListener('click', openRefNode);
btnNavBack.addEventListener('click', goBack);