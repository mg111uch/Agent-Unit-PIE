import { setCurrentFile, setStatus, setDirty } from './core.js';
import { render } from './render.js';
import { importFromUrl, openFromMap, loadViewMode, refreshViewToggle } from './subgraph.js';
import { initMinimap, setActiveGraph } from './minimap.js';
import { updateRefUI } from './selection.js';
import { updateMdUI } from './md_link.js';
import { setTool } from './interactions.js';
import { collapseAll, expandAll } from './derived.js';

initMinimap(openFromMap);
const initialMode = loadViewMode();
refreshViewToggle();

importFromUrl('main_agent.json', { derived: initialMode === 'subgraphs' })
    .then(() => {
        setCurrentFile('main_agent.json');
        const picker = document.getElementById('graph-picker');
        if (picker) picker.value = 'main_agent.json';
        setActiveGraph('main_agent.json');
        updateRefUI();
        updateMdUI();
        setDirty(false);
        setStatus('Loaded main_agent.json [' + (initialMode === 'subgraphs' ? 'Subgraphs' : 'Main') + ' view]');
    })
    .catch((err) => {
        setStatus('Autoload main_agent.json failed: ' + err.message + ' — starting blank canvas');
        render();
    });
document.getElementById('btn-collapse-all')?.addEventListener('click', () => {
    collapseAll();
    render();
    setStatus('Collapsed derived subgraphs — double-click a placeholder to expand');
});
document.getElementById('btn-expand-all')?.addEventListener('click', () => {
    expandAll();
    render();
    setStatus('Expanded all derived subgraphs');
});
setTool('select');
