'use strict';

/**
 * Anti-spyware module (TOP PRIORITY with anti-malware).
 * Objective-See / TCC / persistence oriented checks. Read-only by default.
 *
 * Covers:
 * - TCC-style permission grants (Accessibility, Screen Recording, Input Monitoring, Camera, Mic, FDA)
 * - Keylogger / stalkerware indicators (event taps hints, hidden launch agents, profiles, MDM)
 * - Unexpected remote-access tools / VNC / Screen Sharing / SSH
 * - Camera / microphone in-use detection (macOS)
 * - Outbound connection review (unknown destinations)
 * - Browser extension review (Safari/Chrome)
 * - iPhone spyware checklist + optional MVT guidance
 */

const fs = require('fs');
const path = require('path');
const { execFile } = require('child_process');
const { promisify } = require('util');
const { finding } = require('../lib/status');
const { homeDir } = require('../lib/paths');

const execFileAsync = promisify(execFile);

// Known-good bundle id prefixes / names (non-exhaustive allowlist for heuristics)
const TRUSTED_BUNDLE_PREFIXES = [
  'com.apple.',
  'com.microsoft.',
  'com.google.',
  'com.adobe.',
  'com.spotify.',
  'com.slack.',
  'com.electron.',
  'com.maxam.',
  'com.t1recon.'
];

const REMOTE_ACCESS_HINTS = [
  /teamviewer/i,
  /anydesk/i,
  /splashtop/i,
  /logmein/i,
  /vnc/i,
  /chrome.?remote/i,
  /parsec/i,
  /rustdesk/i,
  /screens\s*connect/i,
  /gotomypc/i,
  /ammyy/i,
  /supremo/i
];

const KEYLOGGER_HINTS = [
  /keylog/i,
  /keystroke/i,
  /input.?monitor/i,
  /stalker/i,
  /spyware/i,
  /refog/i,
  /hoverwatch/i,
  /mspy/i,
  /flexispy/i,
  /clevguard/i,
  /xnspy/i,
  /cocospy/i
];

function isDarwin() {
  return process.platform === 'darwin';
}

function isTrustedName(name = '') {
  return TRUSTED_BUNDLE_PREFIXES.some((p) => name.startsWith(p) || name.includes(p));
}

/**
 * Parse TCC-ish grant evidence.
 * Full TCC.db needs Full Disk Access; we use `tccutil` unavailability + sqlite when readable,
 * plus public `sqlite3` read of ~/Library/Application Support/com.apple.TCC/TCC.db when permitted,
 * and fall back to privacy panel heuristics via `plutil` / system_profiler.
 */
async function reviewTccGrants() {
  const findings = [];
  const grants = [];
  const servicesOfInterest = [
    'kTCCServiceAccessibility',
    'kTCCServiceScreenCapture',
    'kTCCServiceListenEvent',
    'kTCCServiceCamera',
    'kTCCServiceMicrophone',
    'kTCCServiceSystemPolicyAllFiles'
  ];

  const dbPaths = [
    path.join(homeDir(), 'Library', 'Application Support', 'com.apple.TCC', 'TCC.db'),
    '/Library/Application Support/com.apple.TCC/TCC.db'
  ];

  let readDb = null;
  for (const db of dbPaths) {
    if (!fs.existsSync(db)) continue;
    try {
      const { stdout } = await execFileAsync(
        'sqlite3',
        [
          db,
          'SELECT service, client, auth_value, auth_reason FROM access;'
        ],
        { timeout: 8000 }
      );
      readDb = db;
      for (const line of stdout.split('\n').filter(Boolean)) {
        const [service, client, authValue, authReason] = line.split('|');
        if (!servicesOfInterest.includes(service)) continue;
        const allowed = String(authValue) === '2' || String(authValue) === '3';
        if (!allowed) continue;
        const entry = { service, client, authValue, authReason, db };
        grants.push(entry);
        if (!isTrustedName(client)) {
          const sev = /Accessibility|ListenEvent|ScreenCapture|SystemPolicyAllFiles/.test(service)
            ? 'threat'
            : 'warning';
          findings.push(
            finding('spyware_tcc_unknown', sev, `Unknown app has ${service}: ${client}`, entry)
          );
        }
      }
      break;
    } catch (err) {
      findings.push(
        finding(
          'spyware_tcc_unreadable',
          'warning',
          `TCC database not readable (${path.basename(db)}). Grant Full Disk Access to Maxam Enterprise for deeper review — or review manually in System Settings → Privacy & Security.`,
          { db, error: err.message }
        )
      );
    }
  }

  if (!readDb && isDarwin()) {
    findings.push(
      finding(
        'spyware_tcc_manual',
        'warning',
        'Review Privacy & Security grants manually: Accessibility, Screen Recording, Input Monitoring, Camera, Microphone, Full Disk Access. Flag apps you do not recognize.',
        { services: servicesOfInterest }
      )
    );
  }

  return { grants, findings, db: readDb };
}

async function detectRemoteAccessAndSharing() {
  const findings = [];
  const details = {};

  if (!isDarwin()) {
    return { findings, details: { skipped: true, platform: process.platform } };
  }

  // Screen Sharing / Remote Management / SSH via systemsetup / launchctl / netstat hints
  try {
    const { stdout } = await execFileAsync('launchctl', ['print-disabled', 'system'], { timeout: 8000 });
    details.launchctlDisabled = stdout.slice(0, 2000);
  } catch {
    /* ignore */
  }

  try {
    const { stdout } = await execFileAsync('systemsetup', ['-getremotelogin'], { timeout: 5000 });
    details.remoteLogin = stdout.trim();
    if (/On/i.test(stdout)) {
      findings.push(
        finding('spyware_ssh_enabled', 'warning', 'Remote Login (SSH) is enabled', {
          raw: stdout.trim()
        })
      );
    }
  } catch (err) {
    details.remoteLoginError = err.message;
  }

  // Listening VNC / screen sharing ports
  try {
    const { stdout } = await execFileAsync('lsof', ['-nP', '-iTCP:5900', '-sTCP:LISTEN'], {
      timeout: 8000
    });
    if (stdout.trim()) {
      details.vnc = stdout.trim();
      findings.push(
        finding('spyware_vnc_listening', 'threat', 'VNC/Screen Sharing port 5900 is listening', {
          raw: stdout.trim().slice(0, 1000)
        })
      );
    }
  } catch {
    details.vnc = null;
  }

  // Installed apps matching remote-access tools
  const appDirs = ['/Applications', path.join(homeDir(), 'Applications')];
  const remoteApps = [];
  for (const dir of appDirs) {
    if (!fs.existsSync(dir)) continue;
    for (const name of fs.readdirSync(dir)) {
      if (REMOTE_ACCESS_HINTS.some((re) => re.test(name))) {
        remoteApps.push(path.join(dir, name));
        findings.push(
          finding('spyware_remote_tool', 'warning', `Remote-access tool present: ${name}`, {
            path: path.join(dir, name)
          })
        );
      }
    }
  }
  details.remoteApps = remoteApps;

  return { findings, details };
}

async function detectKeyloggerIndicators() {
  const findings = [];
  const home = homeDir();
  const agentDirs = [
    path.join(home, 'Library', 'LaunchAgents'),
    '/Library/LaunchAgents',
    '/Library/LaunchDaemons'
  ];

  for (const dir of agentDirs) {
    if (!fs.existsSync(dir)) continue;
    for (const name of fs.readdirSync(dir)) {
      if (!name.endsWith('.plist')) continue;
      const full = path.join(dir, name);
      let raw = '';
      try {
        raw = fs.readFileSync(full, 'utf8');
      } catch {
        continue;
      }
      if (KEYLOGGER_HINTS.some((re) => re.test(name) || re.test(raw))) {
        findings.push(
          finding('spyware_keylogger_indicator', 'threat', `Possible stalkerware/keylogger launch item: ${name}`, {
            path: full
          })
        );
      }
      // Hidden agent + RunAtLoad is classic spyware pattern
      if (/LSUIElement|HideAgent/i.test(raw) && /RunAtLoad/i.test(raw) && !isTrustedName(name)) {
        findings.push(
          finding('spyware_hidden_agent', 'threat', `Hidden RunAtLoad agent (spyware pattern): ${name}`, {
            path: full
          })
        );
      }
      // Event tap / input monitoring strings in plist
      if (/CGEventTap|IOHIDManager|event.?tap|InputMonitoring/i.test(raw)) {
        findings.push(
          finding('spyware_event_tap', 'threat', `Launch item references event tap / input monitoring: ${name}`, {
            path: full
          })
        );
      }
    }
  }

  // Login items (modern + legacy)
  const loginItemsPath = path.join(
    home,
    'Library',
    'Application Support',
    'com.apple.backgroundtaskmanagementagent',
    'backgrounditems.btm'
  );
  if (fs.existsSync(loginItemsPath)) {
    findings.push(
      finding(
        'spyware_login_items_review',
        'warning',
        'Login items database present — review System Settings → General → Login Items for unknown entries',
        { path: loginItemsPath }
      )
    );
  }

  return { findings };
}

async function detectCameraMicInUse() {
  const findings = [];
  const details = {};
  if (!isDarwin()) return { findings, details: { skipped: true } };

  // Controllers / device activity via system_profiler + lsof on AppleCamera/CoreMediaIO
  try {
    const { stdout } = await execFileAsync(
      'lsof',
      ['-n'],
      { timeout: 12000, maxBuffer: 20 * 1024 * 1024 }
    );
    const lines = stdout.split('\n');
    const cam = lines.filter((l) => /AppleCamera|VDC|CoreMediaIO|iOSScreenCapture/i.test(l));
    const mic = lines.filter((l) => /CoreAudio|AggregateDevice|AppleHDAEngineInput|Microphone/i.test(l) && !/Google Chrome Helper|Code Helper|Electron/i.test(l));
    details.cameraLines = cam.slice(0, 20);
    details.micLines = mic.slice(0, 20);
    if (cam.length) {
      const procs = [...new Set(cam.map((l) => l.split(/\s+/)[0]))];
      findings.push(
        finding('spyware_camera_in_use', 'threat', `Camera appears in use by: ${procs.join(', ')}`, {
          processes: procs
        })
      );
    }
    if (mic.length > 5) {
      const procs = [...new Set(mic.map((l) => l.split(/\s+/)[0]))].slice(0, 10);
      findings.push(
        finding('spyware_mic_in_use', 'warning', `Microphone-related handles open by: ${procs.join(', ')}`, {
          processes: procs
        })
      );
    }
  } catch (err) {
    details.error = err.message;
  }

  return { findings, details };
}

async function reviewOutboundConnections() {
  const findings = [];
  let connections = [];
  if (!isDarwin() && process.platform !== 'linux') {
    return { findings, connections };
  }
  try {
    const { stdout } = await execFileAsync('lsof', ['-nP', '-iTCP', '-sTCP:ESTABLISHED'], {
      timeout: 12000,
      maxBuffer: 10 * 1024 * 1024
    });
    connections = stdout
      .split('\n')
      .slice(1)
      .filter(Boolean)
      .map((l) => l.trim());

    for (const line of connections.slice(0, 80)) {
      if (REMOTE_ACCESS_HINTS.some((re) => re.test(line)) || KEYLOGGER_HINTS.some((re) => re.test(line))) {
        findings.push(
          finding('spyware_outbound_suspicious', 'threat', `Suspicious established connection: ${line.slice(0, 180)}`, {
            line
          })
        );
      }
      // Raw IP destinations on uncommon high ports from user apps — soft flag
      if (/\d+\.\d+\.\d+\.\d+:\d+/.test(line) && /:(4444|5555|6666|1337|31337|8081|9001)->/.test(line)) {
        findings.push(
          finding('spyware_outbound_unknown', 'warning', `Unusual outbound destination/port: ${line.slice(0, 180)}`, {
            line
          })
        );
      }
    }
  } catch (err) {
    findings.push(finding('spyware_outbound_error', 'warning', `Outbound review failed: ${err.message}`));
  }
  return { findings, connections: connections.slice(0, 50) };
}

function reviewBrowserExtensions() {
  const findings = [];
  const extensions = [];
  const home = homeDir();

  // Chrome
  const chromeRoots = [
    path.join(home, 'Library', 'Application Support', 'Google', 'Chrome', 'Default', 'Extensions'),
    path.join(home, 'Library', 'Application Support', 'Google', 'Chrome', 'Profile 1', 'Extensions')
  ];
  for (const root of chromeRoots) {
    if (!fs.existsSync(root)) continue;
    for (const id of fs.readdirSync(root)) {
      const extDir = path.join(root, id);
      if (!fs.statSync(extDir).isDirectory()) continue;
      let name = id;
      try {
        const versions = fs.readdirSync(extDir).filter((v) => fs.statSync(path.join(extDir, v)).isDirectory());
        const manifestPath = path.join(extDir, versions[0], 'manifest.json');
        if (fs.existsSync(manifestPath)) {
          const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
          name = manifest.name || id;
          const perms = [
            ...(manifest.permissions || []),
            ...(manifest.host_permissions || []),
            ...((manifest.content_scripts || []).flatMap((c) => c.matches || []))
          ];
          const entry = { browser: 'chrome', id, name, permissions: perms };
          extensions.push(entry);
          const risky = perms.some((p) =>
            /tabs|webRequest|proxy|<all_urls>|clipboardRead|nativeMessaging|debugger/i.test(String(p))
          );
          if (risky && !/Google|Apple|1Password|LastPass|Bitwarden|uBlock/i.test(name)) {
            findings.push(
              finding('spyware_browser_extension', 'warning', `Chrome extension with powerful permissions: ${name}`, entry)
            );
          }
        }
      } catch {
        extensions.push({ browser: 'chrome', id, name });
      }
    }
  }

  // Safari (app extensions path)
  const safariExt = path.join(home, 'Library', 'Safari', 'Extensions');
  if (fs.existsSync(safariExt)) {
    for (const name of fs.readdirSync(safariExt)) {
      extensions.push({ browser: 'safari', name });
      findings.push(
        finding('spyware_safari_extension', 'warning', `Safari extension present — verify legitimacy: ${name}`, {
          name
        })
      );
    }
  }

  return { extensions, findings };
}

function iphoneSpywareChecklist() {
  return {
    title: 'iPhone spyware checklist',
    mvtGuidance:
      'Optional: use Mobile Verification Toolkit (MVT) from Amnesty International on a computer backup — https://github.com/mvt-project/mvt — for advanced IOCs. Run only on a machine you trust; MVT is analysis-only.',
    items: [
      {
        id: 'profiles',
        label: 'Settings → General → VPN & Device Management — remove unknown configuration profiles / MDM',
        severity: 'threat'
      },
      {
        id: 'lockdown',
        label: 'Enable Lockdown Mode (Settings → Privacy & Security) if at elevated risk',
        severity: 'warning'
      },
      {
        id: 'device_admins',
        label: 'Check for unknown device management / corporate MDM enrollment',
        severity: 'threat'
      },
      {
        id: 'battery',
        label: 'Review Battery usage for unknown apps draining power in background',
        severity: 'warning'
      },
      {
        id: 'cellular_data',
        label: 'Review Cellular Data usage for apps you rarely open',
        severity: 'warning'
      },
      {
        id: 'safari_extensions',
        label: 'Safari → Extensions — disable unknown content blockers / extensions',
        severity: 'warning'
      },
      {
        id: 'recording',
        label: 'Control Center — unexpected orange/green mic or camera indicators',
        severity: 'threat'
      },
      {
        id: 'icloud',
        label: 'Verify iCloud Find My / account email matches your Apple ID (no silent takeover)',
        severity: 'threat'
      },
      {
        id: 'unknown_apps',
        label: 'Look for unknown apps or profiles installed via links (stalkerware often rebrands)',
        severity: 'threat'
      },
      {
        id: 'reboot',
        label: 'Hard reboot periodically; note if device behaves differently after reboot (common spyware trait)',
        severity: 'warning'
      }
    ]
  };
}

async function detectMdmEnrollment() {
  const findings = [];
  if (!isDarwin()) return { findings };
  try {
    const { stdout } = await execFileAsync('profiles', ['status', '-type', 'enrollment'], { timeout: 8000 });
    if (/MDM enrollment: Yes/i.test(stdout) || /Enrolled via DEP: Yes/i.test(stdout)) {
      findings.push(
        finding('spyware_mdm_enrolled', 'threat', 'Mac appears MDM-enrolled — confirm this is expected', {
          raw: stdout.trim()
        })
      );
    }
  } catch {
    /* profiles may require privileges */
  }
  return { findings };
}

async function quickSpywareScan({ mock = false } = {}) {
  if (mock) return mockSpywareResult('quick');

  const findings = [];
  const tcc = await reviewTccGrants();
  findings.push(...tcc.findings);

  const keylog = await detectKeyloggerIndicators();
  findings.push(...keylog.findings);

  const remote = await detectRemoteAccessAndSharing();
  findings.push(...remote.findings);

  const av = await detectCameraMicInUse();
  findings.push(...av.findings);

  const outbound = await reviewOutboundConnections();
  findings.push(...outbound.findings);

  const browsers = reviewBrowserExtensions();
  findings.push(...browsers.findings);

  const mdm = await detectMdmEnrollment();
  findings.push(...mdm.findings);

  const status = findings.some((f) => f.severity === 'threat')
    ? 'threat'
    : findings.length
      ? 'warning'
      : 'healthy';

  return {
    module: 'anti-spyware',
    mode: 'quick',
    scannedAt: new Date().toISOString(),
    tccGrants: tcc.grants,
    remote: remote.details,
    cameraMic: av.details,
    outboundSample: outbound.connections.slice(0, 15),
    extensions: browsers.extensions.slice(0, 40),
    iphoneChecklist: iphoneSpywareChecklist(),
    findings,
    status
  };
}

async function fullSpywareScan(opts = {}) {
  if (opts.mock) return mockSpywareResult('full');
  const quick = await quickSpywareScan({ mock: false });
  return { ...quick, mode: 'full' };
}

function mockSpywareResult(mode = 'quick') {
  const findings = [
    finding('spyware_tcc_unknown', 'threat', 'Unknown app has kTCCServiceAccessibility: com.unknown.monitor', {
      service: 'kTCCServiceAccessibility',
      client: 'com.unknown.monitor'
    }),
    finding('spyware_hidden_agent', 'threat', 'Hidden RunAtLoad agent (spyware pattern): com.unknown.agent.plist', {
      path: '~/Library/LaunchAgents/com.unknown.agent.plist'
    }),
    finding('spyware_camera_in_use', 'warning', 'Camera appears in use by: FaceTime (demo)'),
    finding(
      'spyware_browser_extension',
      'warning',
      'Chrome extension with powerful permissions: “Helper Tools”',
      { browser: 'chrome', name: 'Helper Tools' }
    )
  ];
  return {
    module: 'anti-spyware',
    mode,
    scannedAt: new Date().toISOString(),
    mock: true,
    tccGrants: [{ service: 'kTCCServiceAccessibility', client: 'com.unknown.monitor', authValue: '2' }],
    extensions: [{ browser: 'chrome', name: 'Helper Tools' }],
    iphoneChecklist: iphoneSpywareChecklist(),
    findings,
    status: 'threat'
  };
}

function createPermissionWatchStub(onEvent, { intervalMs = 30000 } = {}) {
  // Poll TCC grant count when readable; emit on growth
  let prev = 0;
  const timer = setInterval(async () => {
    try {
      const { grants } = await reviewTccGrants();
      if (grants.length > prev && prev > 0) {
        onEvent({
          type: 'new_permission_grant',
          count: grants.length,
          at: new Date().toISOString()
        });
      }
      prev = grants.length;
    } catch {
      /* ignore */
    }
  }, intervalMs);
  if (timer.unref) timer.unref();
  return () => clearInterval(timer);
}

function createCameraMicWatcher(onEvent, { intervalMs = 20000 } = {}) {
  let prevCam = false;
  const timer = setInterval(async () => {
    const { findings } = await detectCameraMicInUse();
    const cam = findings.some((f) => f.code === 'spyware_camera_in_use');
    if (cam && !prevCam) {
      onEvent({ type: 'camera_in_use', at: new Date().toISOString(), findings });
    }
    prevCam = cam;
  }, intervalMs);
  if (timer.unref) timer.unref();
  return () => clearInterval(timer);
}

module.exports = {
  reviewTccGrants,
  detectRemoteAccessAndSharing,
  detectKeyloggerIndicators,
  detectCameraMicInUse,
  reviewOutboundConnections,
  reviewBrowserExtensions,
  iphoneSpywareChecklist,
  detectMdmEnrollment,
  quickSpywareScan,
  fullSpywareScan,
  mockSpywareResult,
  createPermissionWatchStub,
  createCameraMicWatcher,
  TRUSTED_BUNDLE_PREFIXES,
  REMOTE_ACCESS_HINTS,
  KEYLOGGER_HINTS
};
