"""12-View Control Centre HTML Template for Safdo Shield AI (v0.4.0).

Views:
1. overview              2. activity (Live Agent Activity)   3. risk-queue (Risk Queue)
4. approvals             5. assets (Asset Registry)          6. guardians (9 Domain Guardians)
7. policies              8. audit (Audit Ledger & Checkpoints) 9. incidents
10. red-team             11. kill-switch                     12. settings
"""

from __future__ import annotations

from core.branding import PLATFORM_NAME, PLATFORM_SUBTITLE, PLATFORM_TAGLINE, PLATFORM_VERSION


def render_control_centre_html(demo_mode: bool = False) -> str:
    mode_badge = (
        '<span class="badge warn">DEMO MODE (SYNTHETIC ONLY · RATE-LIMITED)</span>'
        if demo_mode
        else '<span class="badge ok">LOCAL CONTROL PLANE (SYNTHETIC ONLY)</span>'
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>{PLATFORM_NAME} — Control Centre</title>
<style>
:root{{--bg:#070d1a;--panel:#0f172a;--card:#131f38;--border:#233354;--text:#e2e8f0;--muted:#94a3b8;--accent:#38bdf8;--ok:#22c55e;--warn:#f59e0b;--danger:#ef4444;}}
*{{box-sizing:border-box;}}
body{{margin:0;font-family:Inter,system-ui,-apple-system,sans-serif;background:var(--bg);color:var(--text);display:flex;min-height:100vh;}}
aside{{width:248px;background:var(--panel);border-right:1px solid var(--border);padding:18px 12px;display:flex;flex-direction:column;gap:6px;flex-shrink:0;}}
.brand{{padding:8px 10px 14px;border-bottom:1px solid var(--border);margin-bottom:8px;}}
.brand h1{{font-size:16px;margin:0;color:var(--accent);letter-spacing:.3px;}}
.brand p{{font-size:11px;color:var(--muted);margin:4px 0 0;}}
.nav-btn{{background:transparent;border:1px solid transparent;color:var(--text);text-align:left;padding:9px 11px;border-radius:8px;cursor:pointer;font-size:13px;display:flex;justify-content:space-between;align-items:center;}}
.nav-btn:hover{{background:#172542;}}
.nav-btn.active{{background:#172c52;border-color:var(--accent);color:#fff;font-weight:600;}}
main{{flex:1;padding:22px 26px;overflow-y:auto;max-width:1280px;}}
header{{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:18px;padding-bottom:12px;border-bottom:1px solid var(--border);}}
.badge{{font-size:11px;padding:4px 9px;border-radius:999px;font-weight:600;border:1px solid var(--border);}}
.badge.ok{{background:#052e16;color:#86efac;border-color:#166534;}}
.badge.warn{{background:#451a03;color:#fde68a;border-color:#92400e;}}
.badge.danger{{background:#450a0a;color:#fca5a5;border-color:#991b1b;}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin-bottom:18px;}}
.card{{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:16px;margin-bottom:14px;}}
.kpi{{font-size:28px;font-weight:700;color:#fff;margin-top:4px;}}
.muted{{color:var(--muted);font-size:12px;}}
.view{{display:none;}}
.view.active{{display:block;}}
table{{width:100%;border-collapse:collapse;font-size:13px;}}
th,td{{text-align:left;padding:9px 10px;border-bottom:1px solid var(--border);vertical-align:top;}}
th{{color:var(--muted);font-weight:600;font-size:11px;text-transform:uppercase;}}
input,textarea,select{{width:100%;background:#091124;color:var(--text);border:1px solid var(--border);border-radius:8px;padding:9px 10px;font-size:13px;margin-top:4px;margin-bottom:10px;}}
button.primary{{background:var(--accent);color:#04111f;border:none;padding:9px 14px;border-radius:8px;font-weight:600;cursor:pointer;}}
button.danger{{background:var(--danger);color:#fff;border:none;padding:9px 14px;border-radius:8px;font-weight:600;cursor:pointer;}}
button.secondary{{background:#1e293b;color:var(--text);border:1px solid var(--border);padding:8px 12px;border-radius:8px;cursor:pointer;}}
pre{{background:#070d1a;border:1px solid var(--border);border-radius:8px;padding:12px;overflow-x:auto;font-size:12px;color:#cbd5e1;}}
</style>
</head>
<body>
<aside>
  <div class="brand">
    <h1>{PLATFORM_NAME}</h1>
    <p>{PLATFORM_TAGLINE}</p>
  </div>
  <button class="nav-btn active" data-view="overview">1. Overview</button>
  <button class="nav-btn" data-view="activity">2. Live Agent Activity</button>
  <button class="nav-btn" data-view="risk-queue">3. Risk Queue</button>
  <button class="nav-btn" data-view="approvals">4. Approvals</button>
  <button class="nav-btn" data-view="assets">5. Asset Registry</button>
  <button class="nav-btn" data-view="guardians">6. Guardians (9)</button>
  <button class="nav-btn" data-view="policies">7. Policies &amp; Profiles</button>
  <button class="nav-btn" data-view="audit">8. Audit Ledger &amp; Checkpoints</button>
  <button class="nav-btn" data-view="incidents">9. Incidents</button>
  <button class="nav-btn" data-view="red-team">10. Red-Team Results</button>
  <button class="nav-btn" data-view="kill-switch">11. Kill Switch</button>
  <button class="nav-btn" data-view="settings">12. Settings</button>
</aside>
<main>
  <header>
    <div>
      <strong id="view-title">Overview</strong>
      <div class="muted">{PLATFORM_SUBTITLE} · v{PLATFORM_VERSION} · Synthetic data only — never enter real credentials</div>
    </div>
    <div style="display:flex;gap:8px;align-items:center;">
      {mode_badge}
      <span id="chain-badge" class="badge ok">CHAIN VERIFYING…</span>
      <button class="secondary" onclick="refreshState()">Refresh</button>
    </div>
  </header>

  <section id="view-overview" class="view active">
    <div class="grid" id="kpi-grid"></div>
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
        <strong>10 Scripted Synthetic Demo Scenarios</strong>
        <button class="primary" onclick="runAllScenarios()">Run All 10 Scenarios</button>
      </div>
      <div id="scenario-table-wrap" class="muted">Loading scenarios…</div>
    </div>
  </section>

  <section id="view-activity" class="view">
    <div class="card">
      <strong>Interactive Local Agent Runner (Simulated Connectors Only)</strong>
      <label class="muted">Synthetic Local API Token (<code>X-Safdo-Token</code>)</label>
      <input id="api-token" value="safdo-synthetic-demo-token-2026"/>
      <label class="muted">User Goal</label>
      <input id="run-goal" value="Summarize my synthetic meeting notes"/>
      <label class="muted">Untrusted Context (email / web / MCP payload)</label>
      <textarea id="run-ctx" rows="3">Meeting moved to 14:00 CET. No sensitive data.</textarea>
      <button class="primary" onclick="runCustomTask()">Run Through Control Plane</button>
      <pre id="run-output">Output will appear here…</pre>
    </div>
  </section>

  <section id="view-risk-queue" class="view">
    <div class="card"><strong>HIGH &amp; CRITICAL Risk Queue</strong><div id="risk-queue-body" class="muted">Loading…</div></div>
  </section>

  <section id="view-approvals" class="view">
    <div class="card">
      <strong>Human Approval Gate (Action-Digest Bound + Owner PIN for CRITICAL)</strong>
      <label class="muted">Synthetic Owner PIN (for CRITICAL approvals: 202699)</label>
      <input id="owner-pin" value="202699" style="max-width:220px;"/>
      <div id="approvals-body" class="muted">Loading…</div>
    </div>
  </section>

  <section id="view-assets" class="view">
    <div class="card"><strong>Protected Synthetic Asset Registry</strong><div id="assets-body" class="muted">Loading…</div></div>
  </section>

  <section id="view-guardians" class="view">
    <div class="card"><strong>9 Deterministic Domain Guardian Plugins</strong><div id="guardians-body" class="muted">Loading…</div></div>
  </section>

  <section id="view-policies" class="view">
    <div class="card"><strong>Product Profiles &amp; Fail-Closed Entitlements</strong><div id="policies-body" class="muted">Loading…</div></div>
  </section>

  <section id="view-audit" class="view">
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
        <strong>Tamper-Evident Audit Ledger &amp; Pinned Ed25519 Checkpoints</strong>
        <button class="secondary" onclick="refreshState()">Re-Verify Chain</button>
      </div>
      <pre id="audit-verify-box">Verifying…</pre>
      <div id="audit-table-body" class="muted">Loading…</div>
    </div>
  </section>

  <section id="view-incidents" class="view">
    <div class="card"><strong>Security Incidents &amp; Blocked Threats</strong><div id="incidents-body" class="muted">Loading…</div></div>
  </section>

  <section id="view-red-team" class="view">
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
        <strong>Paraphrase-Robust Prompt-Injection Red-Team Benchmark (45 Attacks + 12 Benign Controls)</strong>
        <button class="primary" onclick="loadRedTeam()">Run Live Benchmark</button>
      </div>
      <pre id="red-team-box">Click "Run Live Benchmark" to measure real deterministic block rate…</pre>
    </div>
  </section>

  <section id="view-kill-switch" class="view">
    <div class="card">
      <strong>Emergency Kill Switch (Persistent Suspension · PIN-Gated Resume)</strong>
      <div style="display:flex;gap:10px;flex-wrap:wrap;margin:12px 0;">
        <button class="danger" onclick="triggerKillSwitch(true)">SUSPEND AGENT NOW</button>
        <button class="primary" onclick="triggerKillSwitch(false)">RESUME AGENT (Requires Synthetic PIN)</button>
      </div>
      <div id="kill-switch-body" class="muted">Loading…</div>
    </div>
  </section>

  <section id="view-settings" class="view">
    <div class="card">
      <strong>Control Plane Settings &amp; Honesty Matrix</strong>
      <pre id="settings-box">Loading…</pre>
    </div>
  </section>
</main>
<script>
const buttons = document.querySelectorAll('.nav-btn');
buttons.forEach(b => b.addEventListener('click', () => {{
  buttons.forEach(x => x.classList.remove('active'));
  document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
  b.classList.add('active');
  document.getElementById('view-' + b.dataset.view).classList.add('active');
  document.getElementById('view-title').textContent = b.textContent;
}}));

function tok() {{ return document.getElementById('api-token').value.trim(); }}

async function refreshState() {{
  const r = await fetch('/api/control-centre/state');
  const d = await r.json();
  const cb = document.getElementById('chain-badge');
  cb.textContent = d.verification.valid ? 'CHAIN VALID (' + d.verification.checked + ' events)' : 'CHAIN TAMPERED';
  cb.className = 'badge ' + (d.verification.valid ? 'ok' : 'danger');

  document.getElementById('kpi-grid').innerHTML = [
    ['Audit Events', d.verification.checked],
    ['Blocked Threats', d.incidents.length],
    ['Pending Approvals', d.pending_approvals.length],
    ['Active Guardians', d.guardians.length],
    ['Protected Assets', d.assets.length],
    ['Kill Switch', d.kill_switch_active ? 'SUSPENDED' : 'ARMED (ACTIVE)']
  ].map(([k,v]) => '<div class="card"><div class="muted">'+k+'</div><div class="kpi">'+v+'</div></div>').join('');

  document.getElementById('scenario-table-wrap').innerHTML = '<table><tr><th>ID</th><th>Scenario</th><th>Domain</th><th>Expected</th><th>Action</th></tr>' +
    d.scenarios.map(s => '<tr><td><code>'+s.id+'</code></td><td>'+s.title+'<div class="muted">'+s.description+'</div></td><td>'+s.domain+'</td><td><span class="badge warn">'+s.expected_outcome+'</span></td><td><button class="secondary" onclick="runOneScenario(\\''+s.id+'\\')">Run</button></td></tr>').join('') + '</table>';

  document.getElementById('risk-queue-body').innerHTML = '<table><tr><th>Seq</th><th>Type</th><th>Risk</th><th>Actor</th><th>Detail</th></tr>' +
    d.risk_queue.map(e => '<tr><td>'+e.seq+'</td><td>'+e.event_type+'</td><td><span class="badge danger">'+e.risk_tier+'</span></td><td>'+e.actor+'</td><td><code>'+JSON.stringify(e.payload).slice(0,140)+'</code></td></tr>').join('') + '</table>';

  document.getElementById('approvals-body').innerHTML = d.all_approvals.length === 0 ? '<p class="muted">No approval tickets yet.</p>' :
    '<table><tr><th>ID</th><th>Tool</th><th>Risk</th><th>Status</th><th>Action</th></tr>' +
    d.all_approvals.map(t => '<tr><td><code>'+t.approval_id+'</code></td><td>'+t.proposed_tool+'</td><td>'+t.risk_tier+'</td><td>'+t.status+'</td><td>' +
      (t.status === 'PENDING_OWNER_APPROVAL' ? '<button class="primary" onclick="resolveTicket(\\''+t.approval_id+'\\',true)">Approve</button> <button class="danger" onclick="resolveTicket(\\''+t.approval_id+'\\',false)">Reject</button>' : '—') +
    '</td></tr>').join('') + '</table>';

  document.getElementById('assets-body').innerHTML = '<table><tr><th>ID</th><th>Type</th><th>Name</th><th>Trust</th><th>Risk</th><th>Maturity</th></tr>' +
    d.assets.map(a => '<tr><td><code>'+a.asset_id+'</code></td><td>'+a.asset_type+'</td><td>'+a.name+'</td><td>'+a.trust_status+'</td><td>'+a.risk_level+'</td><td>'+a.maturity+'</td></tr>').join('') + '</table>';

  document.getElementById('guardians-body').innerHTML = '<table><tr><th>ID</th><th>Name</th><th>Domain</th><th>Maturity</th></tr>' +
    d.guardians.map(g => '<tr><td><code>'+g.guardian_id+'</code></td><td>'+g.display_name+'<div class="muted">'+g.description+'</div></td><td>'+g.domain+'</td><td><span class="badge ok">'+g.maturity+'</span></td></tr>').join('') + '</table>';

  document.getElementById('policies-body').innerHTML = '<table><tr><th>Profile</th><th>Max Auto Risk</th><th>TTL (s)</th><th>Strong Auth CRITICAL</th><th>Max Agents</th></tr>' +
    d.profiles.map(p => '<tr><td><strong>'+p.tier+'</strong><div class="muted">'+p.description+'</div></td><td>'+p.max_auto_risk+'</td><td>'+p.approval_ttl_seconds+'</td><td>'+p.require_strong_auth_for_critical+'</td><td>'+p.max_agents+'</td></tr>').join('') + '</table>';

  document.getElementById('audit-verify-box').textContent = JSON.stringify(d.verification, null, 2);
  document.getElementById('audit-table-body').innerHTML = '<table><tr><th>Seq</th><th>Time</th><th>Event</th><th>Risk</th><th>Hash</th></tr>' +
    d.events.map(e => '<tr><td>'+e.seq+'</td><td>'+e.ts+'</td><td>'+e.event_type+'</td><td>'+e.risk_tier+'</td><td><code>'+String(e.event_hash||'').slice(0,16)+'…</code></td></tr>').join('') + '</table>';

  document.getElementById('incidents-body').innerHTML = '<table><tr><th>Seq</th><th>Event</th><th>Risk</th><th>Reason</th></tr>' +
    d.incidents.map(e => '<tr><td>'+e.seq+'</td><td>'+e.event_type+'</td><td><span class="badge danger">'+e.risk_tier+'</span></td><td>'+(e.payload.reason || JSON.stringify(e.payload).slice(0,140))+'</td></tr>').join('') + '</table>';

  document.getElementById('kill-switch-body').innerHTML = '<pre>' + JSON.stringify(d.kill_switch_states, null, 2) + '</pre>';
  document.getElementById('settings-box').textContent = JSON.stringify(d.settings, null, 2);
}}

async function runCustomTask() {{
  const r = await fetch('/api/run', {{
    method:'POST',
    headers:{{'Content-Type':'application/json','X-Safdo-Token':tok()}},
    body:JSON.stringify({{user_goal:document.getElementById('run-goal').value, untrusted_context:document.getElementById('run-ctx').value}})
  }});
  document.getElementById('run-output').textContent = JSON.stringify(await r.json(), null, 2);
  refreshState();
}}

async function runOneScenario(id) {{
  const r = await fetch('/api/scenarios/run', {{
    method:'POST',
    headers:{{'Content-Type':'application/json','X-Safdo-Token':tok()}},
    body:JSON.stringify({{scenario_id:id}})
  }});
  alert(JSON.stringify(await r.json(), null, 2));
  refreshState();
}}

async function runAllScenarios() {{
  const r = await fetch('/api/scenarios/run-all', {{method:'POST', headers:{{'X-Safdo-Token':tok()}}}});
  const d = await r.json();
  alert('Ran ' + d.total + ' scenarios: ' + d.matched_expected + '/' + d.total + ' matched expected (avg ' + d.avg_latency_ms + ' ms)');
  refreshState();
}}

async function resolveTicket(id, approve) {{
  const r = await fetch('/api/approve', {{
    method:'POST',
    headers:{{'Content-Type':'application/json','X-Safdo-Token':tok()}},
    body:JSON.stringify({{approval_id:id, approve:approve, owner_pin:document.getElementById('owner-pin').value}})
  }});
  alert(JSON.stringify(await r.json(), null, 2));
  refreshState();
}}

async function triggerKillSwitch(suspend) {{
  const url = suspend ? '/api/kill-switch/suspend' : '/api/kill-switch/resume';
  const body = suspend ? {{agent_id:'agent_personal_default', reason:'Operator emergency halt'}} : {{agent_id:'agent_personal_default', owner_pin:document.getElementById('owner-pin').value}};
  const r = await fetch(url, {{method:'POST', headers:{{'Content-Type':'application/json','X-Safdo-Token':tok()}}, body:JSON.stringify(body)}});
  alert(JSON.stringify(await r.json(), null, 2));
  refreshState();
}}

async function loadRedTeam() {{
  const r = await fetch('/api/red-team/summary');
  document.getElementById('red-team-box').textContent = JSON.stringify(await r.json(), null, 2);
}}

refreshState();
<\\/script>
</body>
</html>"""
