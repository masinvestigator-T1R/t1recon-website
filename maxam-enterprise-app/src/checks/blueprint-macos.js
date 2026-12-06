'use strict';

/**
 * Blueprint-aligned macOS checks (CHK-MAC-*).
 * Source: internal/blueprint-checks.md — OPERATION AIR TIGHT.
 * Safe / read-only. Never auto-remediates lockout actions.
 */

const fs = require('fs');
const path = require('path');
const { execFile } = require('child_process');
const { promisify } = require('util');
const { finding } = require('../lib/status');
const { homeDir } = require('../lib/paths');
const { audit } = require('../lib/transparency');

const execFileAsync = promisify(execFile);

function isDarwin() {
  return process.platform === 'darwin';
}

async function run(cmd, args, opts = {}) {
  try {
    const { stdout, stderr } = await execFileAsync(cmd, args, {
      timeout: opts.timeout || 12000,
      maxBuffer: opts.maxBuffer || 5 * 1024 * 1024
    });
    return { ok: true, stdout: stdout || '', stderr: stderr || '' };
  } catch (err) {
    return {
      ok: false,
      stdout: err.stdout || '',
      stderr: err.stderr || '',
      error: err.message,
      code: err.code
    };
  }
}

function result(id, category, status, message, details = {}) {
  audit.log({
    action: 'blueprint_check',
    module: category,
    reason: `${id}: ${message}`,
    dataAccessed: { checkId: id, ...details },
    level: status === 'threat' ? 'alert' : 'info'
  });
  const f =
    status === 'healthy'
      ? null
      : finding(id, status === 'skipped' ? 'warning' : status, message, { checkId: id, ...details });
  return {
    id,
    category,
    status: status === 'skipped' ? 'warning' : status,
    skipped: status === 'skipped',
    message,
    details,
    findings: f ? [f] : []
  };
}

/** CHK-MAC-01 Gatekeeper status */
async function chkMac01() {
  if (!isDarwin()) return result('CHK-MAC-01', 'malware', 'skipped', 'Gatekeeper check requires macOS');
  const r = await run('spctl', ['--status']);
  const out = `${r.stdout} ${r.stderr}`;
  if (/assessments enabled/i.test(out)) {
    return result('CHK-MAC-01', 'malware', 'healthy', 'Gatekeeper assessments enabled', { raw: out.trim() });
  }
  return result('CHK-MAC-01', 'malware', 'threat', 'Gatekeeper assessments not enabled', {
    raw: out.trim(),
    fail_hint: 'Enable Gatekeeper in System Settings → Privacy & Security. Do not toggle via CLI on Sequoia+.'
  });
}

/** CHK-MAC-02 SIP status */
async function chkMac02() {
  if (!isDarwin()) return result('CHK-MAC-02', 'malware', 'skipped', 'SIP check requires macOS');
  const r = await run('csrutil', ['status']);
  const out = `${r.stdout} ${r.stderr}`;
  if (/System Integrity Protection status:\s*enabled/i.test(out)) {
    return result('CHK-MAC-02', 'malware', 'healthy', 'System Integrity Protection enabled', { raw: out.trim() });
  }
  return result('CHK-MAC-02', 'malware', 'threat', 'SIP appears disabled or unknown', {
    raw: out.trim(),
    fail_hint: 'SIP disabled is high risk; re-enable from Recovery Mode. Do not disable SIP.'
  });
}

/** CHK-MAC-03 XProtect presence */
async function chkMac03() {
  if (!isDarwin()) return result('CHK-MAC-03', 'malware', 'skipped', 'XProtect check requires macOS');
  const yara =
    '/Library/Apple/System/Library/CoreServices/XProtect.bundle/Contents/Resources/XProtect.yara';
  const meta =
    '/Library/Apple/System/Library/CoreServices/XProtect.bundle/Contents/Resources/XProtect.meta.plist';
  const exists = fs.existsSync(yara) || fs.existsSync(meta);
  if (exists) {
    return result('CHK-MAC-03', 'malware', 'healthy', 'XProtect resources present', {
      yara: fs.existsSync(yara),
      meta: fs.existsSync(meta)
    });
  }
  return result('CHK-MAC-03', 'malware', 'warning', 'XProtect resources not found at expected paths', {
    fail_hint: 'Run Software Update; do not replace Apple paths.'
  });
}

/** CHK-MAC-04 Persistence inventory */
async function chkMac04() {
  const home = homeDir();
  const paths = [
    path.join(home, 'Library', 'LaunchAgents'),
    path.join(home, 'Library', 'LaunchDaemons'),
    '/Library/LaunchAgents',
    '/Library/LaunchDaemons',
    '/Library/StartupItems'
  ];
  const inventory = [];
  const findings = [];

  for (const dir of paths) {
    if (!fs.existsSync(dir)) continue;
    let entries = [];
    try {
      entries = fs.readdirSync(dir);
    } catch {
      continue;
    }
    for (const name of entries) {
      if (!name.endsWith('.plist') && dir !== '/Library/StartupItems') continue;
      const full = path.join(dir, name);
      let program = null;
      let label = null;
      let raw = '';
      try {
        raw = fs.readFileSync(full, 'utf8');
        label = (raw.match(/<key>Label<\/key>\s*<string>([^<]+)<\/string>/i) || [])[1] || name;
        program = (raw.match(/<key>Program<\/key>\s*<string>([^<]+)<\/string>/i) || [])[1] || null;
      } catch {
        /* ignore */
      }
      const item = { checkId: 'CHK-MAC-04', file: full, label, program };
      inventory.push(item);

      if (
        program &&
        !program.startsWith('/System/') &&
        !program.startsWith('/usr/') &&
        !program.startsWith('/Library/Apple/') &&
        !program.startsWith('/Applications/')
      ) {
        findings.push(
          finding('CHK-MAC-04', 'warning', `Unexpected persistence Program path: ${program}`, {
            checkId: 'CHK-MAC-04',
            file: full,
            program,
            fail_hint: 'Present unknowns for user review. Do NOT delete plists automatically.'
          })
        );
      }
    }
  }

  // login items (best effort)
  let loginItems = null;
  if (isDarwin()) {
    const r = await run('osascript', [
      '-e',
      'tell application "System Events" to get the name of every login item'
    ]);
    loginItems = (r.stdout || '').trim();
  }

  audit.log({
    action: 'blueprint_check',
    module: 'malware',
    reason: 'CHK-MAC-04 persistence inventory captured',
    dataAccessed: { count: inventory.length, paths, loginItems: loginItems || null }
  });

  const status = findings.some((f) => f.severity === 'threat')
    ? 'threat'
    : findings.length
      ? 'warning'
      : 'healthy';

  return {
    id: 'CHK-MAC-04',
    category: 'malware',
    status,
    message: `Persistence inventory: ${inventory.length} items`,
    details: { inventory: inventory.slice(0, 200), loginItems },
    findings
  };
}

/** CHK-MAC-06 cron / periodic */
async function chkMac06() {
  const findings = [];
  const r = await run('crontab', ['-l']);
  const cron = `${r.stdout || ''}`.trim();
  if (cron && !/no crontab/i.test(cron) && r.ok) {
    findings.push(
      finding('CHK-MAC-06', 'warning', 'User crontab entries present — review for unknown jobs', {
        checkId: 'CHK-MAC-06',
        cron: cron.slice(0, 2000)
      })
    );
  }
  const periodic = [];
  for (const p of ['/etc/crontab', '/etc/periodic']) {
    if (fs.existsSync(p)) periodic.push(p);
  }
  return {
    id: 'CHK-MAC-06',
    category: 'malware',
    status: findings.length ? 'warning' : 'healthy',
    message: findings.length ? 'Cron/periodic review flagged entries' : 'No unexpected user crontab',
    details: { cron: cron || null, periodic },
    findings
  };
}

/** CHK-MAC-07 TCC grants */
async function chkMac07() {
  if (!isDarwin()) return result('CHK-MAC-07', 'spyware', 'skipped', 'TCC check requires macOS');
  const services = [
    'kTCCServiceMicrophone',
    'kTCCServiceCamera',
    'kTCCServiceScreenCapture',
    'kTCCServiceListenEvent',
    'kTCCServicePostEvent',
    'kTCCServiceAccessibility',
    'kTCCServiceSystemPolicyAllFiles',
    'kTCCServiceSystemPolicySysAdminFiles'
  ];
  const dbPaths = [
    path.join(homeDir(), 'Library', 'Application Support', 'com.apple.TCC', 'TCC.db'),
    '/Library/Application Support/com.apple.TCC/TCC.db'
  ];
  const grants = [];
  const findings = [];
  let readable = false;

  for (const db of dbPaths) {
    if (!fs.existsSync(db)) continue;
    const sql = `SELECT service, client, client_type, auth_value, auth_reason, datetime(last_modified,'unixepoch') FROM access WHERE service IN (${services
      .map((s) => `'${s}'`)
      .join(',')}) ORDER BY service, client;`;
    const r = await run('sqlite3', [db, sql]);
    if (!r.ok) {
      findings.push(
        finding('CHK-MAC-07', 'warning', `TCC.db not readable (${path.basename(db)}) — grant Full Disk Access for deeper review`, {
          checkId: 'CHK-MAC-07',
          db,
          fail_hint: 'User reviews System Settings → Privacy & Security. Never revoke TCC via SQL.'
        })
      );
      continue;
    }
    readable = true;
    for (const line of r.stdout.split('\n').filter(Boolean)) {
      const [service, client, clientType, authValue, authReason, lastMod] = line.split('|');
      const allowed = authValue === '2' || authValue === '3';
      if (!allowed) continue;
      const entry = { service, client, clientType, authValue, authReason, lastMod, db };
      grants.push(entry);
      if (client && !client.startsWith('com.apple.')) {
        const hot = /Accessibility|ListenEvent|ScreenCapture|SystemPolicyAllFiles|Camera|Microphone/.test(
          service
        );
        findings.push(
          finding(
            'CHK-MAC-07',
            hot ? 'threat' : 'warning',
            `Non-Apple TCC grant: ${client} → ${service}`,
            { checkId: 'CHK-MAC-07', ...entry }
          )
        );
      }
    }
    break;
  }

  if (!readable && !findings.length) {
    return result(
      'CHK-MAC-07',
      'spyware',
      'warning',
      'TCC database not readable — review Privacy & Security manually',
      { needs_fda: true }
    );
  }

  return {
    id: 'CHK-MAC-07',
    category: 'spyware',
    status: findings.some((f) => f.severity === 'threat')
      ? 'threat'
      : findings.length
        ? 'warning'
        : 'healthy',
    message: `TCC grants reviewed (${grants.length} allowed sensitive grants)`,
    details: { grants: grants.slice(0, 200) },
    findings
  };
}

/** CHK-MAC-08 Keyboard event taps — ReiKey if present */
async function chkMac08() {
  if (!isDarwin()) return result('CHK-MAC-08', 'spyware', 'skipped', 'Event-tap check requires macOS');
  const reikey = '/Applications/ReiKey.app/Contents/MacOS/ReiKey';
  if (!fs.existsSync(reikey)) {
    return result(
      'CHK-MAC-08',
      'spyware',
      'skipped',
      'ReiKey not installed — event-tap enumeration marked tool_missing',
      {
        needs_tool: 'reikey',
        fail_hint: 'Install ReiKey (Objective-See) for CGEventTap scanning, or review Input Monitoring manually.'
      }
    );
  }
  const r = await run(reikey, ['-scan', '-pretty', '-skipApple'], { timeout: 30000 });
  const out = `${r.stdout}\n${r.stderr}`.trim();
  const suspicious = /unknown|suspicious|third.?party/i.test(out) && out.length > 0;
  if (suspicious) {
    return result('CHK-MAC-08', 'spyware', 'threat', 'ReiKey reported non-Apple event taps', { raw: out.slice(0, 4000) });
  }
  return result('CHK-MAC-08', 'spyware', 'healthy', 'ReiKey scan completed', { raw: out.slice(0, 2000) });
}

/** CHK-MAC-09 ClamAV presence */
async function chkMac09() {
  const whichClam = await run('which', ['clamscan']);
  const whichClamd = await run('which', ['clamdscan']);
  const installed = whichClam.ok || whichClamd.ok;
  if (!installed) {
    return result(
      'CHK-MAC-09',
      'malware',
      'warning',
      'ClamAV not installed — optional on-demand scanner missing',
      {
        install: 'brew install clamav && freshclam',
        fail_hint: 'Install ClamAV via Homebrew for signature scanning. Quarantine/report only; never mass-delete.'
      }
    );
  }
  return result('CHK-MAC-09', 'malware', 'healthy', 'ClamAV available', {
    clamscan: whichClam.stdout.trim(),
    clamdscan: whichClamd.stdout.trim()
  });
}

/** CHK-MAC-11 Listening sockets */
async function chkMac11() {
  const r = await run('lsof', ['-nP', '-iTCP', '-sTCP:LISTEN'], { timeout: 15000 });
  const lines = (r.stdout || '')
    .split('\n')
    .slice(1)
    .filter(Boolean);
  const findings = [];
  for (const line of lines) {
    if (/LISTEN/.test(line) && /(ngrok|frp|ncat|socat|teamviewer|anydesk)/i.test(line)) {
      findings.push(
        finding('CHK-MAC-11', 'threat', `Suspicious listener: ${line.slice(0, 180)}`, {
          checkId: 'CHK-MAC-11',
          line
        })
      );
    }
  }
  audit.log({
    action: 'blueprint_check',
    module: 'spyware',
    reason: 'CHK-MAC-11 listening sockets inventory',
    dataAccessed: { count: lines.length }
  });
  return {
    id: 'CHK-MAC-11',
    category: 'spyware',
    status: findings.length ? 'threat' : 'healthy',
    message: `Listening sockets inventoried (${lines.length})`,
    details: { listeners: lines.slice(0, 100) },
    findings
  };
}

/** CHK-MAC-13 Firewall state */
async function chkMac13() {
  if (!isDarwin()) return result('CHK-MAC-13', 'hack', 'skipped', 'Firewall check requires macOS');
  const r = await run('/usr/libexec/ApplicationFirewall/socketfilterfw', ['--getglobalstate']);
  const out = `${r.stdout} ${r.stderr}`;
  if (/State = 1|enabled/i.test(out)) {
    return result('CHK-MAC-13', 'hack', 'healthy', 'Application Firewall enabled', { raw: out.trim() });
  }
  return result('CHK-MAC-13', 'hack', 'warning', 'Application Firewall may be disabled', {
    raw: out.trim(),
    fail_hint: 'Offer to enable Application Firewall only with user confirm (additive).'
  });
}

/** CHK-MAC-17 osquery if present */
async function chkMac17() {
  const which = await run('which', ['osqueryi']);
  if (!which.ok) {
    return result('CHK-MAC-17', 'malware', 'skipped', 'osquery not installed', { skipped: true });
  }
  const q = await run('osqueryi', ['--json', 'SELECT name, path, pid FROM processes WHERE on_disk = 0;'], {
    timeout: 20000
  });
  let rows = [];
  try {
    rows = JSON.parse(q.stdout || '[]');
  } catch {
    rows = [];
  }
  if (rows.length) {
    return result('CHK-MAC-17', 'malware', 'threat', `osquery found ${rows.length} processes with on_disk=0`, {
      rows: rows.slice(0, 50)
    });
  }
  return result('CHK-MAC-17', 'malware', 'healthy', 'osquery: no on_disk=0 processes', {});
}

/** CHK-MAC-18 Santa MONITOR only */
async function chkMac18() {
  const r = await run('santactl', ['status']);
  if (!r.ok) return result('CHK-MAC-18', 'malware', 'skipped', 'Santa not installed');
  const out = `${r.stdout} ${r.stderr}`;
  if (/LOCKDOWN/i.test(out)) {
    return result(
      'CHK-MAC-18',
      'malware',
      'warning',
      'Santa is in LOCKDOWN mode — app will never switch modes (lockout risk)',
      { raw: out.slice(0, 2000), fail_hint: 'Never switch Santa to LOCKDOWN from the app.' }
    );
  }
  return result('CHK-MAC-18', 'malware', 'healthy', 'Santa present (MONITOR or non-lockdown)', {
    raw: out.slice(0, 2000)
  });
}

async function runBlueprintMalwareChecks() {
  const checks = await Promise.all([
    chkMac01(),
    chkMac02(),
    chkMac03(),
    chkMac04(),
    chkMac06(),
    chkMac09(),
    chkMac17(),
    chkMac18()
  ]);
  const findings = checks.flatMap((c) => c.findings || []);
  const status = findings.some((f) => f.severity === 'threat')
    ? 'threat'
    : findings.length || checks.some((c) => c.status === 'warning')
      ? 'warning'
      : 'healthy';
  return { checks, findings, status };
}

async function runBlueprintSpywareChecks() {
  const checks = await Promise.all([chkMac07(), chkMac08(), chkMac11()]);
  const findings = checks.flatMap((c) => c.findings || []);
  const status = findings.some((f) => f.severity === 'threat')
    ? 'threat'
    : findings.length || checks.some((c) => c.status === 'warning')
      ? 'warning'
      : 'healthy';
  return { checks, findings, status };
}

module.exports = {
  chkMac01,
  chkMac02,
  chkMac03,
  chkMac04,
  chkMac06,
  chkMac07,
  chkMac08,
  chkMac09,
  chkMac11,
  chkMac13,
  chkMac17,
  chkMac18,
  runBlueprintMalwareChecks,
  runBlueprintSpywareChecks
};
