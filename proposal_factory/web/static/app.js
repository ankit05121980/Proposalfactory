const api = {
  async get(url) { const r = await fetch(url); if (!r.ok) throw new Error(await r.text()); return r.json(); },
  async post(url, body) {
    const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    if (!r.ok) throw new Error(await r.text());
    return r.json();
  },
};

let META = { domains: [], artifact_types: [], frameworks: [], export_formats: [] };
let SELECTED_TYPES = new Set(['Proposal', 'Architecture Document', 'Compliance Response']);

function el(html) { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstChild; }

function artifactCard(a) {
  const score = a.review_score != null
    ? `<span class="score ${a.review_score >= 90 ? 'high' : 'mid'}">${a.review_score.toFixed(0)}/100</span>` : '';
  const tags = (a.tags || []).map(t => `<span>${t}</span>`).join('');
  const exports = META.export_formats.map(f =>
    `<a href="/api/artifacts/${a.id}/export/${f}" target="_blank">${f.toUpperCase()}</a>`).join('');
  return `<div class="result">
    <h4>${a.title}</h4>
    <div class="meta">${a.type} · ${a.domain} · ~${a.pages} pages · ${a.words.toLocaleString()} words${a.slides ? ' · ' + a.slides + ' slides' : ''}${a.diagrams ? ' · ' + a.diagrams + ' diagrams' : ''} · review ${score}</div>
    <div>${a.summary || a.subtitle || ''}</div>
    <div class="tags">${tags}</div>
    <div class="actions">
      <a href="/api/artifacts/${a.id}/view" target="_blank">View</a>
      ${exports}
    </div>
  </div>`;
}

function renderArtifacts(container, artifacts) {
  container.innerHTML = artifacts.length ? artifacts.map(artifactCard).join('') : '<p class="hint">No artifacts.</p>';
}

// --- Tabs ---
document.querySelectorAll('.tab').forEach(tab => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
    tab.classList.add('active');
    document.getElementById(tab.dataset.tab).classList.add('active');
    if (tab.dataset.tab === 'library') loadLibrary();
    if (tab.dataset.tab === 'expand') loadStats();
    if (tab.dataset.tab === 'agents') loadAgents();
  });
});

// --- Init ---
async function init() {
  try {
    const h = await api.get('/api/health');
    const badge = document.getElementById('mode-badge');
    badge.textContent = h.mode === 'llm' ? `LLM: ${h.model}` : 'Offline engine';
    badge.className = 'badge ' + (h.mode === 'llm' ? 'badge-ok' : 'badge-off');
  } catch (e) {}

  META = await api.get('/api/domains');
  const domainOpts = META.domains.map(d => `<option>${d}</option>`).join('');
  ['g-domain', 'cs-domain', 'cmp-domain'].forEach(id => document.getElementById(id).innerHTML = domainOpts);
  document.getElementById('cmp-fw').innerHTML = META.frameworks.map(f => `<option>${f}</option>`).join('');
  document.getElementById('g-domain').value = 'Banking';

  const inc = document.getElementById('g-include');
  ['Proposal', 'Architecture Document', 'Compliance Response', 'Case Study', 'Knowledge Article'].forEach(t => {
    const c = el(`<div class="chip ${SELECTED_TYPES.has(t) ? 'on' : ''}">${t}</div>`);
    c.addEventListener('click', () => {
      if (SELECTED_TYPES.has(t)) { SELECTED_TYPES.delete(t); c.classList.remove('on'); }
      else { SELECTED_TYPES.add(t); c.classList.add('on'); }
    });
    inc.appendChild(c);
  });

  document.getElementById('lib-type').innerHTML += META.artifact_types.map(t => `<option>${t}</option>`).join('');
  document.getElementById('lib-domain').innerHTML += META.domains.map(d => `<option>${d}</option>`).join('');
}

// --- Generate ---
document.getElementById('g-run').addEventListener('click', async () => {
  const status = document.getElementById('g-status');
  status.textContent = 'Agents collaborating to build your package…';
  status.className = 'status busy';
  const docText = document.getElementById('g-docs').value.trim();
  const body = {
    client_name: document.getElementById('g-client').value,
    engagement_name: document.getElementById('g-engagement').value,
    domain: document.getElementById('g-domain').value,
    target_pages: parseInt(document.getElementById('g-pages').value),
    include: [...SELECTED_TYPES],
    documents: docText ? [{ filename: 'input.txt', text: docText }] : [],
    generate_presentation: document.getElementById('g-pres').checked,
    run_review: document.getElementById('g-review').checked,
  };
  try {
    const res = await api.post('/api/generate', body);
    status.textContent = `Done — ${res.artifacts.length} artifacts generated.`;
    status.className = 'status';
    document.getElementById('g-orchestration').innerHTML =
      '<div class="orchestration"><b>Agent collaboration log</b><ul>' +
      res.orchestration.map(s => `<li><b>${s.agent}:</b> ${s.summary}</li>`).join('') + '</ul></div>';
    renderArtifacts(document.getElementById('g-results'), res.artifacts);
  } catch (e) { status.textContent = 'Error: ' + e.message; status.className = 'status'; }
});

document.getElementById('g-upload').addEventListener('click', async () => {
  const files = document.getElementById('g-files').files;
  if (!files.length) { alert('Choose files first'); return; }
  const status = document.getElementById('g-status');
  status.textContent = 'Uploading & generating…'; status.className = 'status busy';
  const fd = new FormData();
  fd.append('client_name', document.getElementById('g-client').value);
  fd.append('engagement_name', document.getElementById('g-engagement').value);
  fd.append('domain', document.getElementById('g-domain').value);
  fd.append('target_pages', document.getElementById('g-pages').value);
  for (const f of files) fd.append('files', f);
  try {
    const r = await fetch('/api/upload', { method: 'POST', body: fd });
    const res = await r.json();
    status.textContent = `Parsed ${res.parsed_documents.length} docs; generated ${res.artifacts.length} artifacts.`;
    status.className = 'status';
    renderArtifacts(document.getElementById('g-results'), res.artifacts);
  } catch (e) { status.textContent = 'Error: ' + e.message; status.className = 'status'; }
});

// --- Library ---
async function loadLibrary() {
  const type = document.getElementById('lib-type').value;
  const domain = document.getElementById('lib-domain').value;
  const qs = new URLSearchParams();
  if (type) qs.set('type', type);
  if (domain) qs.set('domain', domain);
  const res = await api.get('/api/artifacts?' + qs.toString());
  renderArtifacts(document.getElementById('lib-results'), res.artifacts);
}
document.getElementById('lib-refresh').addEventListener('click', loadLibrary);

// --- Search ---
document.getElementById('s-run').addEventListener('click', async () => {
  const q = document.getElementById('s-query').value;
  const mode = document.getElementById('s-mode').value;
  const out = document.getElementById('s-results');
  if (!q) return;
  const res = await api.get(`/api/search?q=${encodeURIComponent(q)}&mode=${mode}&top_k=12`);
  if (mode === 'graph') {
    out.innerHTML = `<div class="result"><h4>Graph matches</h4><div>${(res.matches||[]).join(', ') || 'none'}</div></div>`;
    return;
  }
  out.innerHTML = (res.results || []).map(r =>
    `<div class="result"><h4>${r.title}</h4>
     <div class="meta">${r.type} · ${r.domain} · score ${r.score}</div>
     <div class="actions"><a href="/api/artifacts/${r.id}/view" target="_blank">View</a></div></div>`).join('')
    || '<p class="hint">No results.</p>';
});

// --- Factory ---
async function factory(url, body, label) {
  const out = document.getElementById('factory-results');
  out.innerHTML = `<p class="hint">Generating ${label}…</p>`;
  try { const res = await api.post(url, body); renderArtifacts(out, res.artifacts); }
  catch (e) { out.innerHTML = 'Error: ' + e.message; }
}
document.getElementById('cs-run').addEventListener('click', () =>
  factory('/api/case-studies', { domain: document.getElementById('cs-domain').value, count: parseInt(document.getElementById('cs-count').value) }, 'case studies'));
document.getElementById('kn-run').addEventListener('click', () =>
  factory('/api/knowledge', { count: parseInt(document.getElementById('kn-count').value) }, 'knowledge articles'));
document.getElementById('cmp-run').addEventListener('click', () =>
  factory('/api/compliance', { framework: document.getElementById('cmp-fw').value, domain: document.getElementById('cmp-domain').value }, 'compliance response'));
document.getElementById('pr-run').addEventListener('click', () =>
  factory('/api/presentation', { deck_type: document.getElementById('pr-type').value, slide_count: parseInt(document.getElementById('pr-slides').value) }, 'deck'));

// --- Agents ---
async function loadAgents() {
  const res = await api.get('/api/agents');
  document.getElementById('agents-list').innerHTML = res.agents.map(a =>
    `<div class="agent"><div class="name">${a.name}</div><div class="role">${a.role}</div></div>`).join('');
}

// --- Expand / Stats ---
async function loadStats() {
  const s = await api.get('/api/stats');
  const t = s.targets, met = s.targets_met;
  const rows = [
    ['Documents', s.total, t.documents, met.documents],
    ['Architecture templates', s.by_type['Architecture Document'] || 0, t.architecture_templates, met.architecture_templates],
    ['Proposal templates', (s.by_type['Proposal Section'] || 0) + (s.by_type['RFP Template'] || 0), t.proposal_templates, met.proposal_templates],
    ['Case studies', s.by_type['Case Study'] || 0, t.case_studies, met.case_studies],
  ];
  document.getElementById('stats').innerHTML = '<div class="targets">' + rows.map(([label, cur, target, ok]) => {
    const pct = Math.min(100, (cur / target) * 100);
    return `<div class="target-row"><span>${label}</span>
      <div class="bar"><div style="width:${pct}%"></div></div>
      <span>${cur.toLocaleString()}/${target.toLocaleString()}</span>
      <span class="pill ${ok ? 'met' : 'unmet'}">${ok ? 'met' : 'open'}</span></div>`;
  }).join('') + '</div>' +
  `<p class="hint">Search index: ${s.search_index} · Knowledge graph: ${s.graph.nodes} nodes / ${s.graph.edges} edges</p>`;

  const gap = await api.get('/api/gap-analysis');
  document.getElementById('gap').innerHTML =
    `<p class="hint">Missing domains: ${gap.missing_domains.join(', ') || 'none'}<br>` +
    `Missing frameworks: ${gap.missing_frameworks.join(', ') || 'none'}<br>` +
    `Missing knowledge topics: ${gap.missing_topics.length}</p>`;
}
document.getElementById('ex-run').addEventListener('click', async () => {
  const st = document.getElementById('ex-status');
  st.textContent = 'Expanding repository…'; st.className = 'status busy';
  try {
    const res = await api.post('/api/expand', { max_new: parseInt(document.getElementById('ex-batch').value) });
    st.textContent = `Produced ${res.produced} artifacts (${JSON.stringify(res.types)}). Repository total: ${res.repository_total}.`;
    st.className = 'status';
    loadStats();
  } catch (e) { st.textContent = 'Error: ' + e.message; st.className = 'status'; }
});

init();
