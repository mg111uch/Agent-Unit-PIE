// Council Context Pack view: builds deterministic Markdown packs from the
// read-only /api/operator/context-pack API. Loaded before operator.js.

function packSize(bytes) {
  const n = Number(bytes) || 0;
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / 1024 / 1024).toFixed(2)} MB`;
}

function renderContext() {
  const presets = state.presets || [];
  const pack = state.pack;
  const presetCards = presets.map((p) => {
    const files = (p.files || []).map((f) => `<li><code>${esc(f.path)}</code>${f.group ? ` <span class="meta">· ${esc(f.group)}</span>` : ''}${f.note ? `<br><span class="meta">${esc(f.note)}</span>` : ''}</li>`).join('');
    return `<article class="card preset-card">
      <div class="preset-main">
        <div class="row"><strong>${esc(p.label)}</strong>${badge(`${p.file_count} files`)}</div>
        <p>${esc(p.purpose || '')}</p>
        <p class="meta">Audience: ${esc(p.audience || 'unknown')}</p>
        <button type="button" class="link" data-pack-preset="${esc(p.id)}">Build pack →</button>
      </div>
      <details class="preset-files" open><summary>Files (${p.file_count})</summary><ul>${files}</ul></details>
    </article>`;
  }).join('');
  let packSection = '';
  if (pack) {
    const stats = `<div class="grid">
      <div class="card"><h3>Files</h3><div>${pack.stats.included}${pack.stats.missing ? ` <span class="error-text">/ ${pack.stats.missing} missing</span>` : ''}</div></div>
      <div class="card"><h3>Size</h3><div>${packSize(pack.stats.bytes)}</div></div>
      <div class="card"><h3>Lines</h3><div>${Number(pack.stats.lines).toLocaleString()}</div></div>
      <div class="card"><h3>~Tokens</h3><div>${Number(pack.stats.estimated_tokens).toLocaleString()}</div></div>
    </div>`;
    const warnings = (pack.warnings || []).length
      ? `<h3>Warnings</h3><ul>${pack.warnings.map((w) => `<li>${esc(w)}</li>`).join('')}</ul>`
      : '<p class="meta">No freshness or completeness warnings.</p>';
    const sources = (pack.sources || []).map((s) => `<tr>
      <td>${s.ok ? badge(s.freshness || 'unknown', s.freshness || 'unknown') : badge('missing', 'missing')}</td>
      <td>${s.ok ? evidenceBtn(s.path, s.path) : esc(s.path)}</td>
      <td class="meta">${esc(s.group || '')}</td>
      <td class="meta">${s.ok ? `${packSize(s.byte_size)} · ${s.line_count}${s.truncated ? ' (excerpt)' : ''} lines` : esc(s.error || '')}</td>
    </tr>`).join('');
    packSection = `<section class="card">
      <h2>${esc(pack.label)}</h2>
      <p class="meta">pack_id: <strong>${esc(pack.pack_id)}</strong> · generated ${esc(pack.generated_at)}</p>
      <p class="meta">Question: ${esc(pack.question)}</p>
      ${stats}
      ${warnings}
      <div class="row">
        <button type="button" data-pack-copy>${state.packCopied ? '✓ Copied' : 'Copy Markdown'}</button>
        <button type="button" data-pack-download>Download .md</button>
        <button type="button" data-pack-publish>${state.packPublishing ? 'Publishing…' : 'Approve & publish'}</button>
        <span class="meta">Same pack_id ⇒ identical corpus for every council member.</span>
      </div>
      <p class="meta">Publishing writes an immutable copy under <code>pie_development_intelligence/agent_packets/context/published/</code> and records the approver in the context_pack workflow.</p>
      <h3>Included sources</h3>
      <table style="width:100%;border-collapse:collapse"><thead><tr><th align="left">Freshness</th><th align="left">Path</th><th align="left">Group</th><th align="left">Size / lines</th></tr></thead><tbody>${sources}</tbody></table>
    </section>
    <details class="card">
      <summary>Preview first 6,000 characters</summary>
      <pre>${esc(pack.markdown.slice(0, 6000))}</pre>
    </details>`;
  }
  return `
    <section class="card">
      <h2>Council Context Packs</h2>
      <p>Build one deterministic Markdown file for an external planning agent. Packs are curated server-side from an allowlist, carry a stable pack_id, source hashes, freshness warnings and a standard council response shape.</p>
      <label>Council question<br><textarea id="packQuestion" rows="2" style="width:100%">${esc(state.packQuestion)}</textarea></label>
      <p class="meta">Optional. Included verbatim in the pack; leave blank for the default review question.</p>
    </section>
    <h2>Presets</h2>
    <div class="preset-list">${presetCards || '<p class="card meta">No presets available.</p>'}</div>
    ${state.packLoading ? '<p class="card">Building pack and hashing sources…</p>' : ''}
    ${state.packError ? `<p class="card error-text">${esc(state.packError)}</p>` : ''}
    ${packSection}
    ${state.published ? `<section class="card">
      <h2>Published pack</h2>
      <p>${badge('published', 'VERIFIED')} <code>${esc(state.published.published_path || '')}</code></p>
      <p class="meta">approved by ${esc(state.published.approved_by || 'unknown')} at ${esc(state.published.published_at || state.published.published?.published_at || 'unknown')} · sha256 ${esc((state.published.sha256 || '').slice(0, 16))}</p>
      ${state.published.published_path ? evidenceBtn(state.published.published_path, 'Open published pack') : ''}
    </section>` : ''}`;
}

function cycleDiagram(c) {
  const stages = c.stages || [];
  if (!stages.length) return '';
  const done = stages.filter((s) => s.status === 'done').length;
  const selected = stages.find((s) => s.id === state.cycleStage)
    || stages.find((s) => s.status === 'current') || stages[0];
  const nodes = stages.map((s, i) => `
    <button type="button" class="cycle-node ${s.status}${selected && selected.id === s.id ? ' selected' : ''}" data-cycle-stage="${esc(s.id)}">
      <span class="cycle-agent">${esc(s.agent)}</span>
      <span class="cycle-title">${i + 1}. ${esc(s.title)}</span>
      ${badge(s.status, s.status === 'done' ? 'VERIFIED' : s.status === 'current' ? 'PROPOSED' : '')}
    </button>${i < stages.length - 1 ? '<span class="cycle-arrow" aria-hidden="true">→</span>' : ''}`).join('');
  const detail = selected ? `<div class="cycle-detail">
      <h4>${esc(selected.title)} — ${esc(selected.agent)} ${badge(selected.status, selected.status === 'done' ? 'VERIFIED' : selected.status === 'current' ? 'PROPOSED' : '')}</h4>
      <p style="margin:4px 0 8px">${esc(selected.detail || '')}</p>
      <div class="meta">Give this agent</div><div>${esc(selected.give)}</div>
      <div class="meta">Expect back (save as)</div><div><code>${esc(selected.expect)}</code></div>
    </div>` : '';
  const sm = c.sm || {};
  const nxt = sm.next || {};
  const sk = sm.next_skip || {};
  const ctl = `<div class="row cycle-ctl-row">
      <button type="button" class="cycle-ctl-btn back" data-cycle-ctl="back" ${sm.can_back ? '' : 'disabled'}>← Step back</button>
      <button type="button" class="cycle-ctl-btn skip" data-cycle-ctl="skip" data-skip-member="${esc(sk.member || '')}" data-skip-stage="${esc(sk.stage || '')}" data-skip-target="${esc(sk.target || '')}" ${sk.enabled ? '' : 'disabled'} title="${esc(sk.hint || 'Record current agent turn as unavailable and move on')}">Skip turn${sk.member ? ` (${esc(sk.member)})` : ''} ⤼</button>
      <select id="skipAuthor" aria-label="Standby author recorded when an author turn is skipped">
        <option value="">standby: default</option>
        <option>D (DeepSeek)</option><option>M (Muse)</option><option>C (ChatGPT)</option><option>G (Gemini)</option><option>X (Grok)</option>
      </select>
      <button type="button" class="cycle-ctl-btn advance" data-cycle-ctl="advance" ${nxt.ready ? '' : 'disabled'} title="${esc(nxt.hint || '')}">Advance SM${nxt.target ? ` → ${esc(nxt.target)}` : ''} →</button>
      <span class="meta">SM node: <code>${esc(sm.current || '—')}</code>${nxt.hint ? ` · ${esc(nxt.hint)}` : ''}</span>
    </div>`;
  return `<section class="card">
    <h2>Council cycle — ${esc(c.batch)} <span class="meta">(${done}/${stages.length} stages done · click a stage)</span></h2>
    ${ctl}
    <div class="cycle-bar"><div style="width:${stages.length ? Math.round(done / stages.length * 100) : 0}%"></div></div>
    <div class="cycle-flow">${nodes}</div>
    ${detail}
    <p class="meta">Blind reviews first (no member sees another's), then reveal/reconcile.
    Author ≠ implementer ≠ verifier per item. <code>NO_CHANGE_REQUIRED</code> is a valid handout.</p>
  </section>`;
}

function renderCouncil(c) {
  if (!c) return '<p class="card">Loading council rotation…</p>';
  const bundles = (c.bundles || []).map((b) => `<tr>
      <td>${b.exists ? badge('ready', 'VERIFIED') : badge('missing', 'missing')}</td>
      <td>${b.exists ? evidenceBtn(b.path, b.path) : `<code>${esc(b.path)}</code>`}</td>
      <td class="meta">${b.exists ? packSize(b.bytes) : '—'}</td></tr>`).join('');
  const turns = (c.turns || []).map((t) => `<tr>
      <td>${t.turn}</td><td><strong>${esc(t.handout)}</strong></td>
      <td>${esc(t.reviewer)}</td><td>${badge(t.status, t.status)}</td></tr>`).join('');
  const failure = c.draft_failure
    ? `<p class="card error-text">Author stalled: ${esc(c.draft_failure.reason || '')} — ${esc(c.draft_failure.detail || '')} (${esc(c.draft_failure.partial || '')}). Next: assign standby author (ChatGPT/Gemini/Grok) at <code>author_fallback</code>.</p>` : '';
  return `
    ${cycleDiagram(c)}
    <section class="card">
      <h2>Council turn rotation — ${esc(c.batch)}</h2>
      <p class="meta">State key <code>${esc(c.key)}</code> · current node:
        <strong>${esc(c.current || 'not started')}</strong> · author: <strong>${esc(c.author)}</strong> ·
        turns recorded: ${esc(c.turns_done)} / ${esc((c.turns || []).length)}</p>
      ${failure}
      <p class="meta">One reviewer per handout, one turn at a time (Claude never reviews its own work).
      Free-tier authors hit output/usage limits — <code>author_fallback</code> reassigns to a standby member instead of waiting.</p>
    </section>
    <section class="card">
      <h3>Review turns</h3>
      <table style="width:100%;border-collapse:collapse"><thead><tr><th align="left">Turn</th><th align="left">Handout</th><th align="left">Reviewer</th><th align="left">Status</th></tr></thead><tbody>${turns}</tbody></table>
    </section>
    <section class="card">
      <h3>Context files (upload one per chat; paste COMMON_INSTRUCTION.md)</h3>
      <table style="width:100%;border-collapse:collapse"><thead><tr><th align="left">Status</th><th align="left">File</th><th align="left">Size</th></tr></thead><tbody>${bundles}</tbody></table>
      <p class="meta">Web chats: paste <code>COMMON_INSTRUCTION.md</code> + upload the Context-tab pack — no bundle needed. Bundles above are the fallback for single-file-only agents (<code>context_pack_sm.py bundle</code>, INPUT_FILES §0).</p>
    </section>`;
}

async function cycleCtl(action, el) {
  if (action === 'skip') {
    const m = (el && el.dataset && el.dataset.skipMember) || 'agent';
    const stg = (el && el.dataset && el.dataset.skipStage) || '';
    const tgt = (el && el.dataset && el.dataset.skipTarget) || '';
    if (!window.confirm(`Skip ${m} turn at ${stg}? It will be recorded as unavailable and the cycle moves to ${tgt}.`)) return;
  }
  try {
    await api('/api/operator/council/ctl', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ batch: 'batch11', action,
        author: action === 'skip' && $('skipAuthor') ? $('skipAuthor').value : '' }),
    });
    $('msg').textContent = action === 'advance' ? 'Stage advanced.' : action === 'skip' ? 'Turn skipped (recorded unavailable).' : 'Stepped back.';
    $('msg').className = '';
  } catch (e) {
    $('msg').textContent = e.message;
    $('msg').className = 'error';
  }
  loadView('council');
}

async function buildPack(preset) {
  const qEl = $('packQuestion');
  const question = qEl ? qEl.value.trim() : state.packQuestion;
  state.packQuestion = question;
  state.packLoading = true;
  state.packError = null;
  state.packCopied = false;
  state.published = null;
  renderView();
  try {
    const url = '/api/operator/context-pack?preset=' + encodeURIComponent(preset)
      + '&question=' + encodeURIComponent(question);
    state.pack = await api(url);
  } catch (e) {
    state.packError = e.message;
  }
  state.packLoading = false;
  renderView();
}

async function publishPack() {
  const pack = state.pack;
  if (!pack || state.packPublishing) return;
  const name = window.prompt('Approver name for the publish record:', 'human-owner');
  if (!name || !name.trim()) return;
  if (!window.confirm(`Publish ${pack.pack_id} to agent_packets/context/published/?`)) return;
  state.packPublishing = true;
  state.packError = null;
  renderView();
  try {
    state.published = await api('/api/operator/context-pack/publish', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        preset: pack.preset,
        question: pack.question,
        pack_id: pack.pack_id,
        approved_by: name.trim(),
        confirm: true,
      }),
    });
  } catch (e) {
    state.packError = e.message;
  }
  state.packPublishing = false;
  renderView();
}

async function copyPack() {
  const pack = state.pack;
  if (!pack) return;
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(pack.markdown);
    } else {
      const ta = document.createElement('textarea');
      ta.value = pack.markdown;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      ta.remove();
    }
    state.packCopied = true;
    setTimeout(() => { state.packCopied = false; if (state.view === 'context') renderView(); }, 2000);
  } catch (e) {
    state.packError = 'Copy failed: ' + (e.message || e);
  }
  renderView();
}

function downloadPack() {
  const pack = state.pack;
  if (!pack) return;
  const blob = new Blob([pack.markdown], { type: 'text/markdown;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${pack.pack_id || 'council_context_pack'}.md`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 0);
}
