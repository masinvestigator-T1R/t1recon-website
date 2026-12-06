'use strict';

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => [...document.querySelectorAll(sel)];

let state = null;
let lastScan = null;

function statusClass(s) {
  if (s === 'threat' || s === 'breached') return 'threat';
  if (s === 'warning' || s === 'open' || s === 'gap') return 'warning';
  if (s === 'healthy' || s === 'guarded' || s === 'protected') return 'healthy';
  return 'unknown';
}

function showSplashThenApp() {
  setTimeout(() => {
    $('#splash').classList.add('hidden');
    $('#app').classList.remove('hidden');
    if (window.maxam?.splashDone) window.maxam.splashDone();
  }, 1400);
}

function switchView(name) {
  $$('.nav button').forEach((b) => b.classList.toggle('active', b.dataset.view === name));
  $$('.view').forEach((v) => v.classList.toggle('hidden', v.id !== `view-${name}`));
}

function renderFindings(el, findings = []) {
  if (!findings.length) {
    el.innerHTML = '<li class="muted">No findings — looking good.</li>';
    return;
  }
  el.innerHTML = findings
    .slice(0, 40)
    .map(
      (f) => `<li>
        <div class="code-id">${f.code || f.details?.checkId || ''}</div>
        <div><strong>${f.severity}</strong> — ${escapeHtml(f.message)}</div>
        <button class="btn ghost" data-explain='${escapeAttr(JSON.stringify(f))}'>Explain</button>
      </li>`
    )
    .join('');
  el.querySelectorAll('[data-explain]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const finding = JSON.parse(btn.getAttribute('data-explain'));
      const explain = await window.maxam.explain(finding);
      switchView('alerts');
      const box = $('#explainBox');
      box.classList.remove('hidden');
      box.innerHTML = `<h4>Explain this alert</h4>
        <p>${escapeHtml(explain.plainEnglish || explain.title)}</p>
        <pre class="code">${escapeHtml(JSON.stringify(explain, null, 2))}</pre>`;
    });
  });
}

function escapeHtml(s) {
  return String(s || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}
function escapeAttr(s) {
  return String(s || '').replace(/'/g, '&#39;');
}

function renderProtect(scan) {
  if (!scan) return;
  const overall = scan.overall || 'unknown';
  const orb = $('#combinedStatus');
  orb.textContent = overall;
  orb.className = `status-orb ${statusClass(overall)}`;

  const banner = $('#threatBanner');
  if (overall === 'threat') {
    banner.classList.remove('hidden');
    banner.textContent = 'Threat detected — review Malware & Spyware findings. Quarantine is reversible and never deletes.';
  } else {
    banner.classList.add('hidden');
  }

  const m = scan.malware || {};
  const s = scan.spyware || {};
  const mLine = document.querySelector('[data-mod="malware"]');
  const sLine = document.querySelector('[data-mod="spyware"]');
  mLine.textContent = `Status: ${m.status || '—'}${m.mock ? ' (mock)' : ''}`;
  sLine.textContent = `Status: ${s.status || '—'}${s.mock ? ' (mock)' : ''}`;
  mLine.className = `status-line ${statusClass(m.status)}`;
  sLine.className = `status-line ${statusClass(s.status)}`;
  renderFindings($('#malwareFindings'), m.findings || []);
  renderFindings($('#spywareFindings'), s.findings || []);

  const ios = s.iphoneChecklist || state?.lastSpywareChecklist;
  if (ios?.items) {
    $('#iosChecklist').innerHTML = ios.items
      .map((i) => `<div><strong>${i.severity}</strong> — ${escapeHtml(i.label)}</div>`)
      .join('');
  }
}

function renderHealth(health) {
  if (!health) {
    $('#healthPanel').innerHTML = '<p class="muted">Sentinel health not available yet.</p>';
    return;
  }
  const tests = health.tests || {};
  const rows = Object.entries(tests)
    .map(([k, v]) => `<div>${v.pass ? '✅' : '❌'} <strong>${k}</strong> — ${v.method || v.statusLabel || ''} <span class="muted">${v.at || ''}</span></div>`)
    .join('') || '<div class="muted">No self-tests yet — click Run self-tests.</div>';
  $('#healthPanel').innerHTML = `
    <p><span class="dot ${health.color || 'yellow'}"></span>
      <strong>${health.status || 'unknown'}</strong>
      · uptime ${health.uptimePercent24h ?? '—'}%
      · last pass ${health.lastSelfTestPass == null ? '—' : health.lastSelfTestPass ? 'yes' : 'no'}
    </p>
    <p class="muted">Updated ${health.updatedAt || '—'}</p>
    ${rows}
    <pre class="code">${escapeHtml(JSON.stringify({ clamav: health.clamav, network: health.network }, null, 2))}</pre>
  `;
}

function renderGates(gate) {
  if (!gate) return;
  const s = gate.summary || {};
  $('#gateSummary').textContent = `${s.guarded || 0} guarded · ${s.open || 0} open · ${s.breached || 0} breached · ${s.gaps || 0} gaps`;
  $('#gateGrid').innerHTML = (gate.gates || [])
    .map(
      (g) => `<div class="gate ${g.state}">
        <div class="state">${g.state}</div>
        <h4>${escapeHtml(g.label)}</h4>
        <p>${escapeHtml(g.control || 'No verified control (gap)')}</p>
        <p>Last verified: ${escapeHtml(g.lastVerified || 'never')}</p>
        <button class="btn ghost" data-recheck="${escapeAttr(g.recheckAction)}">Recheck</button>
      </div>`
    )
    .join('');
  $$('#gateGrid [data-recheck]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      btn.textContent = '…';
      const scan = await window.maxam.fullCheck();
      lastScan = scan;
      renderProtect(scan);
      renderGates(scan.gate360);
      renderHack(scan);
      btn.textContent = 'Recheck';
    });
  });
}

function renderHack(scan) {
  if (!scan?.hack) {
    $('#hackPanel').textContent = 'Run Full Check to refresh.';
    return;
  }
  $('#hackPanel').innerHTML = `<pre class="code">${escapeHtml(JSON.stringify(scan.hack, null, 2))}</pre>`;
}

function renderAlerts(alerts = []) {
  $('#alertsList').innerHTML =
    alerts
      .map(
        (a) => `<div class="alert-item">
          <div class="code-id">${escapeHtml(a.code || '')}</div>
          <strong>${escapeHtml(a.severity || a.severity)}</strong> — ${escapeHtml(a.message)}
          <div class="muted">${escapeHtml(a.at || '')}</div>
        </div>`
      )
      .join('') || '<p class="muted">No alerts yet.</p>';
}

function renderQuarantine(list = []) {
  $('#quarantineList').innerHTML =
    list
      .map(
        (q) => `<div class="q-item">
          <strong>${escapeHtml(q.basename)}</strong>
          <div class="muted">${escapeHtml(q.originalPath)}</div>
          <div class="muted">${q.restoredAt ? 'Restored ' + q.restoredAt : 'In vault · ' + q.quarantinedAt}</div>
          ${q.restoredAt ? '' : `<button class="btn ghost" data-restore="${q.id}">Restore</button>`}
        </div>`
      )
      .join('') || '<p class="muted">Vault empty.</p>';
  $$('[data-restore]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      await window.maxam.quarantineRestore(btn.dataset.restore);
      const q = await window.maxam.listQuarantine();
      renderQuarantine(q);
    });
  });
}

function renderTransparency(st) {
  const caps = st.capabilities;
  $('#capsBox').innerHTML = `
    <p>${(caps.principles || []).map(escapeHtml).join('<br/>')}</p>
    <h4>Can see</h4>
    <ul>${(caps.canSee || []).map((c) => `<li>${escapeHtml(c.label)}</li>`).join('')}</ul>
    <h4>Can do</h4>
    <ul>${(caps.canDo || []).map((c) => `<li>${escapeHtml(c.label)}</li>`).join('')}</ul>
    <h4>Cannot do</h4>
    <ul>${(caps.cannotDo || []).map((c) => `<li>${escapeHtml(c.label)}</li>`).join('')}</ul>
  `;
  $('#flowsBox').innerHTML = (st.dataFlows || [])
    .map(
      (f) => `<div class="q-item"><strong>${escapeHtml(f.name)}</strong>
        <div class="muted">${f.leavesMac ? 'Leaves Mac: ' + escapeHtml(f.sends || '') : 'Stays on this Mac'}</div>
        <div class="muted">${escapeHtml(f.detail || f.never || '')}</div></div>`
    )
    .join('');
  $('#schedBox').innerHTML =
    (st.schedules || [])
      .map((j) => `<div class="q-item"><strong>${escapeHtml(j.name || j.id)}</strong><div class="muted">Next: ${escapeHtml(String(j.nextRun))}</div></div>`)
      .join('') || '<p class="muted">No schedules yet.</p>';
  $('#feedBox').innerHTML = (st.transparency || [])
    .map(
      (e) => `<div class="item"><time>${escapeHtml(e.at)}</time>
        <div><strong>${escapeHtml(e.action)}</strong> — ${escapeHtml(e.reason)}</div>
        <div class="muted">${escapeHtml(JSON.stringify(e.dataAccessed || {}))}</div></div>`
    )
    .join('');
}

function renderSettings(st) {
  $('#mockToggle').checked = Boolean(st.assets?.mockMode || st.mock);
  const setup = st.connectors?.setup || {};
  $('#connectorSetup').innerHTML = Object.entries(setup)
    .map(
      ([k, steps]) =>
        `<h4>${escapeHtml(k)} connector</h4><ol>${steps.map((s) => `<li>${escapeHtml(s)}</li>`).join('')}</ol>`
    )
    .join('');
  $('#assetsEditor').value = JSON.stringify(st.assets || {}, null, 2);
}

function renderNetwork(net) {
  const pill = $('#netPill');
  if (!net || net.online === false) {
    pill.textContent = 'Offline, using cached data';
    pill.className = 'pill offline';
  } else {
    pill.textContent = 'Online';
    pill.className = 'pill online';
  }
}

async function refresh() {
  state = await window.maxam.getState();
  renderNetwork(state.network);
  renderHealth(state.health);
  renderAlerts(state.alerts);
  renderQuarantine(state.quarantine);
  renderTransparency(state);
  renderSettings(state);
  const gate = await window.maxam.getGate360();
  renderGates(gate);
}

function bind() {
  $$('.nav button').forEach((b) => b.addEventListener('click', () => switchView(b.dataset.view)));
  $('#btnQuick').addEventListener('click', async () => {
    $('#btnQuick').disabled = true;
    lastScan = await window.maxam.quickScan();
    renderProtect(lastScan);
    renderNetwork(lastScan.network);
    $('#btnQuick').disabled = false;
  });
  $('#btnFull').addEventListener('click', async () => {
    $('#btnFull').disabled = true;
    lastScan = await window.maxam.fullCheck();
    renderProtect(lastScan);
    renderGates(lastScan.gate360);
    renderHack(lastScan);
    renderNetwork(lastScan.network);
    await refresh();
    $('#btnFull').disabled = false;
  });
  $('#btnSelfTest').addEventListener('click', async () => {
    const h = await window.maxam.runSelfTest();
    renderHealth(h);
  });
  $('#btnExportLogs').addEventListener('click', async () => {
    const dest = await window.maxam.transparencyExport();
    alert(`Exported Transparency log to:\n${dest}`);
  });
  $('#btnSaveAssets').addEventListener('click', async () => {
    try {
      const assets = JSON.parse($('#assetsEditor').value);
      await window.maxam.saveAssets(assets);
      alert('Assets saved locally.');
    } catch (err) {
      alert('Invalid JSON: ' + err.message);
    }
  });
  $('#mockToggle').addEventListener('change', async () => {
    const assets = JSON.parse($('#assetsEditor').value);
    assets.mockMode = $('#mockToggle').checked;
    $('#assetsEditor').value = JSON.stringify(assets, null, 2);
    await window.maxam.saveAssets(assets);
  });
  $('#phishForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const r = await window.maxam.analyzeUrl($('#phishUrl').value);
    $('#phishOut').textContent = JSON.stringify(r, null, 2);
  });
  $('#emlForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const r = await window.maxam.analyzeEml($('#emlPath').value);
    $('#phishOut').textContent = JSON.stringify(r, null, 2);
  });

  if (window.maxam.onScanUpdated) {
    window.maxam.onScanUpdated((scan) => {
      lastScan = scan;
      renderProtect(scan);
      if (scan.gate360) renderGates(scan.gate360);
      if (scan.hack) renderHack(scan);
    });
  }
}

async function boot() {
  showSplashThenApp();
  bind();
  if (!window.maxam) {
    // Headless browser preview fallback
    $('#combinedStatus').textContent = 'demo';
    return;
  }
  await refresh();
  lastScan = await window.maxam.quickScan();
  renderProtect(lastScan);
}

boot();
