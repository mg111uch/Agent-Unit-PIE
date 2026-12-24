// Read-only Operator Console. It only GETs /api/operator/* and /api/plugins;
// there are no mutation controls in this first slice.
const $ = (id) => document.getElementById(id);
const state = {
  view: 'home',
  data: null,
  filters: { source: 'all', priority: 'all', freshness: 'all', human: 'all' },
  presets: null,
  pack: null,
  packQuestion: '',
  packLoading: false,
  packError: null,
  packCopied: false,
  packPublishing: false,
  published: null,
};
const VIEWS = new Set(['home', 'decisions', 'work', 'system', 'context', 'council']);

const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => (
  { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
));

function val(v) {
  if (v === null || v === undefined || v === '') return '<span class="unknown">unknown</span>';
  if (typeof v === 'object') return `<pre>${esc(JSON.stringify(v, null, 2))}</pre>`;
  return esc(v);
}

function badge(text, cls = '') {
  return `<span class="badge ${esc(cls)}">${esc(text)}</span>`;
}

function evidenceBtn(path, label) {
  return `<button type="button" class="link" data-evidence="${esc(path)}">${esc(label || path)}</button>`;
}

function sourceLine(meta) {
  if (!meta) return '';
  const fresh = meta.exists === false ? 'missing' : (meta.freshness || 'unknown');
  const when = meta.mtime || (meta.error ? meta.error : 'no mtime');
  return `${badge(fresh, fresh)} <span class="meta">${esc(meta.path || '')} · ${esc(when)}</span>`;
}

function token() {
  return $('jwt').value.trim() || localStorage.getItem('pie_jwt') || '';
}

async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const t = token();
  if (t) headers.Authorization = `Bearer ${t}`;
  const res = await fetch(path, { ...options, headers });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = body.detail || `HTTP ${res.status}`;
    if (res.status === 401) throw new Error(`Authentication required: ${detail}`);
    throw new Error(detail);
  }
  return body;
}

function cardTitle(source, id) {
  return `${badge(source)} <strong>${esc(id)}</strong>`;
}

function renderHome(home, decisions) {
  const sb = home.state_brief || {};
  const health = home.health || {};
  const work = home.active_work || {};
  const metrics = home.metrics || {};
  const unknowns = home.unknowns || [];
  const need = (decisions.cards || []).filter((c) => c.needs_human).slice(0, 6);
  const healthRows = Object.entries(health).map(([k, v]) => (
    `<div class="card"><h3>${esc(k)}</h3><div>${val(v)}</div></div>`
  )).join('');
  const unknownRows = unknowns.length
    ? unknowns.map((u) => `<li><strong>${esc(u.section)}.${esc(u.key)}</strong>: ${esc(u.reason)} <span class="meta">(${esc(u.source)})</span></li>`).join('')
    : '<li class="meta">No explicit unknowns reported in state_brief.</li>';
  const steps = (work.next_steps || []).length
    ? `<ol>${work.next_steps.map((s) => `<li>${esc(s)}</li>`).join('')}</ol>`
    : '<p class="unknown">No next steps parsed; open the source.</p>';
  const pendingCanonical = (metrics.pending_canonical_decisions || []).join(', ') || 'none';
  const proposedCoord = (metrics.proposed_coordination_decisions || []).join(', ') || 'none';
  const stale = (metrics.stale_or_missing_sources || []).length
    ? `<ul>${metrics.stale_or_missing_sources.map((s) => `<li>${esc(s.path)} — ${esc(s.freshness)}${s.error ? ': ' + esc(s.error) : ''}</li>`).join('')}</ul>`
    : '<p class="meta">All listed canonical sources exist and are fresh (24h threshold).</p>';
  const completion = metrics.task_completion || {};
  return `
    <section class="card">
      <h2>Measured brief</h2>
      <p>${esc(home.what_is_pie?.summary || '')}</p>
      <div class="row">${(home.what_is_pie?.links || []).map((l) => evidenceBtn(l.path, l.label)).join(' · ')}</div>
      <p class="meta">State brief generated: ${esc(sb.generated_at || 'unknown')} · commit ${esc(sb.commit || 'unknown')} · branch ${esc(sb.branch || 'unknown')}</p>
      ${sb.ok ? '' : `<p class="error-text">State brief unavailable: ${esc(sb.error || 'unknown error')}</p>`}
      ${sourceLine(sb.meta)}
    </section>
    <h2>Health (measured where available; unknown stays unknown)</h2>
    <div class="grid">${healthRows}</div>
    <div class="two-col">
      <section class="card">
        <h2>Explicit unknowns</h2>
        <ul>${unknownRows}</ul>
        <div class="meta">${evidenceBtn('generated_reports/state_brief.json', 'Open state_brief.json')}</div>
      </section>
      <section class="card">
        <h2>Active work / next steps</h2>
        ${steps}
        <div class="meta">${evidenceBtn(work.source_path || 'pie_development_intelligence/state/NEXT_TURN.md', 'Open NEXT_TURN.md')} · ${sourceLine(work.meta)}</div>
      </section>
    </div>
    <section class="card">
      <h2>Top decisions needing the human</h2>
      ${need.length ? need.map((c) => `<div class="card">${cardTitle(c.source, c.id)} ${c.needs_human ? badge('needs human', 'human') : ''}
        <div>${esc(c.question || c.title || '')}</div>
        <div class="meta">${esc(c.recommendation || c.status || '')} · ${evidenceBtn(c.source_path, c.source_path)}</div></div>`).join('')
        : '<p class="meta">No pending human decisions parsed.</p>'}
      <button type="button" class="link" data-view-jump="decisions">Open all decisions →</button>
    </section>
    <section class="card">
      <h2>Operator measures</h2>
      <ul>
        <li>Open architecture backlog proposals: ${val(metrics.open_decision_backlog)} (human-owner flagged: ${val(metrics.human_owner_backlog_items)})</li>
        <li>Gaps recorded: ${val(metrics.gaps_recorded)}</li>
        <li>Canonical decisions pending/open: ${esc(pendingCanonical)}</li>
        <li>Coordination decisions proposed: ${esc(proposedCoord)}</li>
        <li>Handout completion: ${completion.handouts_total ? esc(`${completion.complete} complete / ${completion.partial} partial / ${completion.other} other of ${completion.handouts_total}`) : val(completion)}</li>
        <li>Decision latency: ${metrics.decision_latency_days === null ? `<span class="unknown">unknown</span> <span class="meta">(${esc(metrics.decision_latency_note || '')})</span>` : val(metrics.decision_latency_days)}</li>
        <li>Blocked/overdue: ${metrics.blocked_overdue === null ? `<span class="unknown">unknown</span> <span class="meta">(${esc(metrics.blocked_overdue_note || '')})</span>` : val(metrics.blocked_overdue)}</li>
      </ul>
      <h3>Stale or missing sources</h3>
      ${stale}
    </section>
    <section class="card">
      <h2>Sources and freshness</h2>
      <ul>${(home.sources || []).map((s) => `<li>${sourceLine(s)} ${badge(s.evidence_label || 'DOCUMENTED')} ${evidenceBtn(s.path, 'view')}</li>`).join('')}</ul>
    </section>`;
}

function renderDecisions(data) {
  const f = state.filters;
  const cards = data.cards || [];
  const filtered = cards.filter((c) => {
    if (f.source !== 'all' && c.source !== f.source) return false;
    if (f.priority !== 'all' && (c.priority || '') !== f.priority) return false;
    if (f.human === 'yes' && !c.needs_human) return false;
    if (f.human === 'no' && c.needs_human) return false;
    if (f.freshness !== 'all') {
      const fresh = c.meta?.exists === false ? 'missing' : (c.meta?.freshness || 'unknown');
      if (fresh !== f.freshness) return false;
    }
    return true;
  });
  const options = (all, label, entries) => entries.map(([v, t]) =>
    `<option value="${esc(v)}"${all === v ? ' selected' : ''}>${esc(t)}</option>`).join('');
  const sources = [...new Set(cards.map((c) => c.source))].map((s) => [s, s]);
  const prior = [['P0', 'P0'], ['P1', 'P1'], ['P2', 'P2']];
  const fresh = [['fresh', 'fresh'], ['stale', 'stale'], ['missing', 'missing']];
  const details = (c) => {
    if (!c.details) return '';
    return `<ul>${Object.entries(c.details).map(([k, v]) => `<li><strong>${esc(k)}</strong>: ${esc(v)}</li>`).join('')}</ul>`;
  };
  const cardHtml = (c) => {
    const meta = c.meta || {};
    const freshState = meta.exists === false ? 'missing' : (meta.freshness || 'unknown');
    const extra = c.source === 'canonical_decisions'
      ? `<div class="meta">state: ${esc(c.status)} · decided: ${esc(c.decided_at || 'unknown')} · owner: ${esc(c.owner || 'unknown')}</div><p>${esc(c.note || '')}</p>`
      : c.source === 'decision_register'
        ? `<div>${esc(c.question || '')}</div><div class="meta">status: ${esc(c.status)} · ${esc(c.source_owner || '')}</div><p>${esc(c.note || '')}</p>`
        : `<div>${esc(c.question || '')}</div><div class="meta">priority: ${esc(c.priority || 'unknown')} · recommendation: ${esc(c.recommendation || '')} · human owner: ${esc(c.human_owner || '')}</div><p>${esc(c.details?.['question/proposal'] || '')}</p>${details(c)}`;
    return `<article class="card" data-source="${esc(c.source)}">
      <div class="row">${cardTitle(c.source, c.id)} ${c.needs_human ? badge('needs human', 'human') : ''} ${badge(c.evidence_label || 'UNKNOWN')} ${badge(freshState, freshState)}</div>
      ${extra}
      <div class="row">${evidenceBtn(c.source_path, c.source_path)} <span class="meta">${esc(meta.mtime || meta.error || '')}</span>${c.gap_refs ? `<span class="meta">gaps: ${esc(c.gap_refs)}</span>` : ''}</div>
    </article>`;
  };
  return `
    <section class="card">
      <h2>Decision inbox</h2>
      <p class="meta">Read-only cards from canonical/coordination sources. No action controls are exposed in this slice.</p>
      <div class="row">
        <label>Source <select id="fSource">${options(f.source, 'source', [['all', 'all'], ...sources])}</select></label>
        <label>Priority <select id="fPriority">${options(f.priority, 'priority', [['all', 'all'], ...prior])}</select></label>
        <label>Freshness <select id="fFreshness">${options(f.freshness, 'freshness', [['all', 'all'], ...fresh])}</select></label>
        <label>Needs human <select id="fHuman">${options(f.human, 'human', [['all', 'all'], ['yes', 'yes'], ['no', 'no']])}</select></label>
      </div>
      <div class="meta">${filtered.length} of ${cards.length} cards shown</div>
    </section>
    <section class="card">
      <h3>Economy approvals (existing surface)</h3>
      <p class="meta">${esc(data.economy?.note || '')}</p>
      <a href="${esc(data.economy?.page || '/approvals.html')}" target="_blank" rel="noopener">Open existing approval inbox ↗</a>
    </section>
    ${filtered.length ? filtered.map(cardHtml).join('') : '<p class="card">No cards match the current filters.</p>'}`;
}

function renderWork(data) {
  const nt = data.next_turn || {};
  const ho = data.handouts || {};
  const ci = data.ci_local || {};
  const sections = (nt.sections || []).map((s) => `<div class="card"><h3>${esc(s.heading || 'Notes')}</h3>${(s.lines || []).map((l) => `<div>${esc(l)}</div>`).join('')}</div>`).join('');
  const steps = (nt.next_steps || []).length
    ? `<ol>${nt.next_steps.map((s) => `<li>${esc(s)}</li>`).join('')}</ol>`
    : '<p class="unknown">No next steps parsed.</p>';
  const recent = (ho.recent || []).map((r) => `<tr><td>${esc(r.id)}</td><td>${esc(r.title)}</td><td>${esc(r.status)}</td><td>${esc(r.date)}</td></tr>`).join('');
  const ciSummary = ci.summary
    ? `<p>overall: <strong>${esc(ci.summary.overall)}</strong> · tier ${esc(ci.summary.tier)} · at ${esc(ci.summary.generated_at)} · commit ${esc(ci.summary.commit)} · failed ${esc(JSON.stringify(ci.summary.failed || []))} · steps ${esc(ci.summary.step_count)}</p>`
    : `<p class="error-text">CI artefact unavailable: ${esc(ci.error || 'missing')}</p>`;
  return `
    <section class="card">
      <h2>Active work (NEXT_TURN)</h2>
      ${nt.error ? `<p class="error-text">${esc(nt.error)}</p>` : ''}
      <h3>Next steps</h3>
      ${steps}
      <div class="meta">${evidenceBtn('pie_development_intelligence/state/NEXT_TURN.md', 'Open NEXT_TURN.md')} ${sourceLine(nt.meta)}</div>
    </section>
    ${sections || '<p class="card unknown">No NEXT_TURN content parsed.</p>'}
    <section class="card">
      <h2>Handout sequence (PLAN_STATE)</h2>
      <p>${val(ho.counts)} · total ${val(ho.total)}</p>
      ${ho.error ? `<p class="error-text">${esc(ho.error)}</p>` : ''}
      <table style="width:100%;border-collapse:collapse"><thead><tr><th align="left">ID</th><th align="left">Title</th><th align="left">Status</th><th align="left">Date</th></tr></thead><tbody>${recent}</tbody></table>
      <div class="meta">${evidenceBtn('system_devpt_reports/sim_twn/PLAN_STATE.md', 'Open PLAN_STATE.md')} ${sourceLine(ho.meta)}</div>
    </section>
    <section class="card">
      <h2>Local CI</h2>
      ${ciSummary}
      <div class="meta">${evidenceBtn('system_devpt_reports/sim_twn/ci_local_run.json', 'Open ci_local_run.json')} ${sourceLine(ci.meta)}</div>
    </section>`;
}

function renderSystem(data) {
  const arch = data.architecture_map || {};
  const own = data.ownership || {};
  const gaps = data.gaps || {};
  const archRows = (arch.items || []).map((a) => `<tr><td>${esc(a.id)}</td><td>${esc(a.responsibility)}</td><td>${esc(a.status)}</td><td>${badge(a.evidence_label || 'UNKNOWN')}</td><td>${evidenceBtn(a.source_path, 'source')}</td></tr>`).join('');
  const modules = (own.modules || []).map((m) => `<div class="card"><strong>${esc(m.module)}</strong> ${badge(m.class || 'UNKNOWN')} <span class="meta">owner: ${esc(m.owner)}</span><div class="meta">state: ${esc(m.state_ownership)}</div><div>${esc(m.responsibility)}</div></div>`).join('');
  const gapCards = (gaps.items || []).map((g) => `<article class="card">
      <div class="row"><strong>${esc(g.id)}</strong> ${badge(g.evidence_label || 'UNKNOWN')} <span class="meta">disposition: ${esc(g.disposition)}</span></div>
      <div>${esc(g.description)}</div>
      <div class="meta">Impact: ${esc(g.impact)}</div>
      <div class="meta">Minimum evidence: ${esc(g.minimum_evidence)}</div>
      <div class="row">${evidenceBtn(g.source_path, g.source_path)}</div>
    </article>`).join('');
  return `
    <section class="card">
      <h2>Architecture map</h2>
      <p class="meta">${esc(arch.count ?? 'unknown')} responsibilities mapped · ${sourceLine(arch.meta)}</p>
      <table style="width:100%;border-collapse:collapse"><thead><tr><th align="left">ID</th><th align="left">Responsibility</th><th align="left">Maturity/status</th><th align="left">Label</th><th></th></tr></thead><tbody>${archRows}</tbody></table>
      <div class="meta">${evidenceBtn('organism_architecture/architecture_map.md', 'Open architecture_map.md')} · <a class="link" href="/operator/octopus.html" target="_blank" rel="noopener">Open interactive octopus map ↗</a></div>
    </section>
    <section class="card">
      <h2>Ownership and interfaces</h2>
      <p class="meta">${esc(own.module_count ?? 'unknown')} modules documented · ${sourceLine(own.meta)}</p>
      ${own.error ? `<p class="error-text">${esc(own.error)}</p>` : modules}
      <div class="meta">${evidenceBtn('organism_architecture/ownership_interfaces.md', 'Open ownership_interfaces.md')}</div>
    </section>
    <section>
      <h2>Gaps and conflicts (${esc(gaps.count ?? 'unknown')}) · ${sourceLine(gaps.meta)}</h2>
      ${gapCards || '<p class="card unknown">No gaps parsed.</p>'}
    </section>
    <section class="card">
      <h2>Decision backlog</h2>
      <p class="meta">${esc(data.decision_backlog?.count ?? 'unknown')} proposals · ${sourceLine(data.decision_backlog?.meta)}</p>
      ${evidenceBtn('organism_architecture/decision_backlog.md', 'Open decision_backlog.md')}
    </section>`;
}

async function openEvidence(path) {
  $('drawer').hidden = false;
  $('drawerTitle').textContent = path;
  $('drawerBody').innerHTML = '<p class="meta">Loading…</p>';
  try {
    const out = await api('/api/operator/evidence?path=' + encodeURIComponent(path));
    if (!out.ok) {
      $('drawerBody').innerHTML = `<p class="error-text">${esc(out.error || 'unavailable')}</p>
        <p class="meta">Missing or unreadable evidence is shown as an explicit error.</p>`;
      return;
    }
    const m = out.meta || {};
    $('drawerBody').innerHTML = `
      <p>${badge(out.evidence_label || 'DOCUMENTED')} ${badge(m.freshness || 'unknown', m.freshness || 'unknown')}</p>
      <p class="meta">mtime: ${esc(m.mtime || 'unknown')} · size: ${esc(m.size_bytes)} B · lines: ${esc(out.line_count)} · sha256: ${esc((m.sha256 || '').slice(0, 16))}${out.truncated ? ' · truncated' : ''}</p>
      <pre>${esc(out.content)}</pre>`;
  } catch (e) {
    $('drawerBody').innerHTML = `<p class="error-text">${esc(e.message)}</p>`;
  }
}

function renderView() {
  if (state.view === 'context') {
    $('view').innerHTML = renderContext();
    bindViewControls();
    return;
  }
  if (state.view === 'council') {
    $('view').innerHTML = renderCouncil((state.data || {}).council);
    bindViewControls();
    return;
  }
  const d = state.data;
  if (!d) return;
  if (state.view === 'home') $('view').innerHTML = renderHome(d.home, d.decisions);
  else if (state.view === 'decisions') $('view').innerHTML = renderDecisions(d.decisions);
  else if (state.view === 'work') $('view').innerHTML = renderWork(d.work);
  else if (state.view === 'system') $('view').innerHTML = renderSystem(d.system);
  bindViewControls();
}

function bindViewControls() {
  const bind = (id, key) => {
    const el = $(id);
    if (el) el.onchange = () => { state.filters[key] = el.value; renderView(); };
  };
  bind('fSource', 'source');
  bind('fPriority', 'priority');
  bind('fFreshness', 'freshness');
  bind('fHuman', 'human');
  document.querySelectorAll('[data-view-jump]').forEach((el) => {
    el.onclick = () => switchView(el.getAttribute('data-view-jump'));
  });
  const question = $('packQuestion');
  if (question) question.oninput = () => { state.packQuestion = question.value; };
  document.querySelectorAll('[data-pack-preset]').forEach((el) => {
    el.onclick = () => buildPack(el.getAttribute('data-pack-preset'));
  });
  const copy = document.querySelector('[data-pack-copy]');
  if (copy) copy.onclick = copyPack;
  const download = document.querySelector('[data-pack-download]');
  if (download) download.onclick = downloadPack;
  const publish = document.querySelector('[data-pack-publish]');
  if (publish) publish.onclick = publishPack;
  document.querySelectorAll('[data-cycle-stage]').forEach((el) => {
    el.onclick = () => { state.cycleStage = el.getAttribute('data-cycle-stage'); renderView(); };
  });
  document.querySelectorAll('[data-cycle-ctl]').forEach((el) => {
    el.onclick = () => cycleCtl(el.getAttribute('data-cycle-ctl'), el);
  });
}

async function loadView(view) {
  state.view = view;
  $('msg').textContent = 'Loading…';
  $('msg').className = '';
  $('view').innerHTML = '<p class="card">Loading…</p>';
  document.querySelectorAll('#tabs button').forEach((b) => {
    b.classList.toggle('active', b.getAttribute('data-view') === view);
  });
  try {
    if (view === 'context') {
      if (!state.presets) {
        const data = await api('/api/operator/context-pack/presets');
        state.presets = data.presets || [];
      }
    } else if (view === 'home') {
      const [home, decisions] = await Promise.all([
        api('/api/operator/home'), api('/api/operator/decisions'),
      ]);
      state.data = { ...(state.data || {}), home, decisions };
    } else {
      const data = await api('/api/operator/' + view);
      state.data = { ...(state.data || {}), [view]: data };
    }
    $('msg').textContent = '';
    renderView();
  } catch (e) {
    $('msg').textContent = e.message.includes('Authentication required')
      ? 'Authentication required — enter a human JWT token (or use the local dev bypass).'
      : e.message;
    $('msg').className = 'error';
    $('view').innerHTML = `<p class="card error-text">${esc(e.message)}</p>`;
  }
}

function switchView(view) {
  if (!VIEWS.has(view)) view = 'home';
  if (location.hash !== '#' + view) history.replaceState(null, '', '#' + view);
  loadView(view);
}

$('tabs').onclick = (e) => {
  const btn = e.target.closest('button[data-view]');
  if (btn) switchView(btn.getAttribute('data-view'));
};
$('view').onclick = (e) => {
  const btn = e.target.closest('[data-evidence]');
  if (btn) openEvidence(btn.getAttribute('data-evidence'));
};
$('saveToken').onclick = () => {
  localStorage.setItem('pie_jwt', $('jwt').value.trim());
  loadView(state.view);
};
$('refresh').onclick = () => loadView(state.view);
$('restartServer').onclick = async () => {
  if (!confirm('Restart the backend server? In-flight requests will drop for a few seconds.')) return;
  const btn = $('restartServer');
  btn.disabled = true;
  let before = null;
  try { before = await api('/api/operator/catalog-stamp'); } catch (e) { /* stamp is best-effort */ }
  let mode = '?';
  try {
    const out = await api('/api/operator/server/restart', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ confirm: true }),
    });
    mode = out.mode || '?';
    if (out.note) $('msg').textContent = out.note;
  } catch (e) {
    // exec mode can drop the connection after the response is sent: keep polling.
    mode = 'unknown (connection dropped)';
  }
  $('msg').className = '';
  $('msg').textContent = 'Restarting… waiting for the server to come back.';
  for (let i = 0; i < 20; i++) {
    await new Promise((r) => setTimeout(r, 1000));
    try {
      const s = await api('/api/operator/catalog-stamp');
      $('msg').textContent = `Server restarted · mode ${mode} · generation ${before?.generation ?? '?'} → ${s.generation} · catalog ${s.hash}`;
      loadView(state.view);
      btn.disabled = false;
      return;
    } catch (e) { /* not back yet */ }
  }
  $('msg').className = 'error';
  $('msg').textContent = 'Server did not come back within 20s — check manually (python codebase/server.py or systemctl status pie).';
  btn.disabled = false;
};
$('drawerClose').onclick = () => { $('drawer').hidden = true; };
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && !$('drawer').hidden) $('drawer').hidden = true;
});

$('jwt').value = localStorage.getItem('pie_jwt') || '';
const initialView = (location.hash || '').replace(/^#/, '');
switchView(VIEWS.has(initialView) ? initialView : 'home');
