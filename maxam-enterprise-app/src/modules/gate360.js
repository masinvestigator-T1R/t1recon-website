'use strict';

/**
 * 360 Gate — single perimeter view of every entry point.
 * States: open | guarded | breached | gap (no verified control)
 */

const fs = require('fs');
const path = require('path');
const { worstStatus, finding } = require('../lib/status');
const { homeDir, defaultScanFolders } = require('../lib/paths');
const { loadAssets } = require('../lib/store');
const { audit } = require('../lib/transparency');
const { checkWebsite } = require('../checks/website');
const { checkDomainEmailAuth } = require('../checks/dns-email');
const { runBlueprintMalwareChecks, runBlueprintSpywareChecks, chkMac11, chkMac13 } = require('../checks/blueprint-macos');

function gate(id, label, category, state, control, extras = {}) {
  return {
    id,
    label,
    category,
    state, // open | guarded | breached | gap
    control: control || null,
    lastVerified: extras.lastVerified || new Date().toISOString(),
    findings: extras.findings || [],
    detail: extras.detail || null,
    recheckAction: extras.recheckAction || id
  };
}

function stateFromStatus(status, { hasControl = true } = {}) {
  if (!hasControl) return 'gap';
  if (status === 'threat') return 'breached';
  if (status === 'warning') return 'open';
  if (status === 'healthy') return 'guarded';
  return 'gap';
}

async function build360Gate({ mock = false, scanResults = null } = {}) {
  audit.log({
    action: 'gate360_build',
    module: 'gate360',
    reason: 'Building 360 Gate perimeter view',
    dataAccessed: { mock }
  });

  const assets = loadAssets();
  const gates = [];
  const now = new Date().toISOString();

  if (mock) {
    return mockGates(now);
  }

  // Websites
  for (const site of (assets.websites || []).filter((w) => w.enabled !== false)) {
    let status = 'unknown';
    let findings = [];
    try {
      const r = await checkWebsite(site);
      status = r.status;
      findings = r.findings;
    } catch {
      status = 'warning';
      findings = [finding('gate_website', 'warning', `Could not verify ${site.url} — offline or cached mode`)];
    }
    gates.push(
      gate(`web:${site.id}`, site.name || site.url, 'website', stateFromStatus(status), 'Uptime + TLS + headers + content hash', {
        lastVerified: now,
        findings,
        detail: site.url,
        recheckAction: `website:${site.id}`
      })
    );
  }

  // Domains
  for (const dom of (assets.domains || []).filter((d) => d.enabled !== false)) {
    let status = 'unknown';
    let findings = [];
    try {
      const r = await checkDomainEmailAuth(dom);
      status = r.status;
      findings = r.findings;
    } catch {
      status = 'warning';
    }
    gates.push(
      gate(`dom:${dom.id}`, dom.domain, 'domain', stateFromStatus(status), 'DNS SPF/DKIM/DMARC/MX + expiry', {
        lastVerified: now,
        findings,
        recheckAction: `domain:${dom.id}`
      })
    );
  }

  // Email accounts — connector or gap
  for (const mail of (assets.emailAccounts || []).filter((m) => m.enabled !== false)) {
    const connected = Boolean(mail.oauthConnected);
    const state = connected ? 'guarded' : 'gap';
    gates.push(
      gate(`mail:${mail.id}`, mail.address, 'email', state, connected ? 'Read-only Gmail connector' : null, {
        lastVerified: connected ? now : null,
        detail: connected ? 'Forwarding/OAuth/login review' : 'No verified control — connect read-only OAuth or enable mock mode',
        findings: connected
          ? []
          : [finding('gate_gap', 'warning', `Email gate has no verified control: ${mail.address}`, { checkId: 'GATE-EMAIL' })],
        recheckAction: `email:${mail.id}`
      })
    );
  }

  // Social
  for (const social of (assets.socialAccounts || []).filter((s) => s.enabled !== false)) {
    const connected = Boolean(social.oauthConnected);
    gates.push(
      gate(
        `social:${social.id}`,
        `${social.platform} ${social.handle || ''}`.trim(),
        'social',
        connected ? 'guarded' : 'gap',
        connected ? 'Read-only social connector' : null,
        {
          lastVerified: connected ? now : null,
          findings: connected
            ? []
            : [finding('gate_gap', 'warning', `Social gate gap: ${social.platform}`, { checkId: 'GATE-SOCIAL' })],
          recheckAction: `social:${social.id}`
        }
      )
    );
  }

  // Drive
  for (const drive of (assets.driveAccounts || []).filter((d) => d.enabled !== false)) {
    const connected = Boolean(drive.oauthConnected);
    gates.push(
      gate(`drive:${drive.id}`, drive.label || drive.email, 'drive', connected ? 'guarded' : 'gap', connected ? 'Drive share exposure audit' : null, {
        findings: connected
          ? []
          : [finding('gate_gap', 'warning', 'Google Drive gate has no verified control', { checkId: 'GATE-DRIVE' })],
        recheckAction: `drive:${drive.id}`
      })
    );
  }

  // Local network / open ports
  const ports = await chkMac11();
  gates.push(
    gate('net:listeners', 'Local network & open ports', 'network', stateFromStatus(ports.status), 'CHK-MAC-11 listener inventory', {
      lastVerified: now,
      findings: ports.findings,
      detail: `${(ports.details?.listeners || []).length} listeners`,
      recheckAction: 'CHK-MAC-11'
    })
  );

  // Firewall
  const fw = await chkMac13();
  gates.push(
    gate('net:firewall', 'macOS Application Firewall', 'network', stateFromStatus(fw.status), 'CHK-MAC-13', {
      lastVerified: now,
      findings: fw.findings,
      recheckAction: 'CHK-MAC-13'
    })
  );

  // iMac endpoint — malware + spyware blueprint
  const mal = scanResults?.malware || (await runBlueprintMalwareChecks());
  const spy = scanResults?.spyware || (await runBlueprintSpywareChecks());
  const endpointStatus = worstStatus(mal.status, spy.status);
  gates.push(
    gate('device:imac', 'iMac (endpoint)', 'device', stateFromStatus(endpointStatus), 'Anti-malware + anti-spyware (CHK-MAC-*)', {
      lastVerified: now,
      findings: [...(mal.findings || []), ...(spy.findings || [])].slice(0, 20),
      recheckAction: 'full-check'
    })
  );

  // iPhone — checklist only = gap until user confirms
  const iosConfirmed = Boolean(assets.iosChecklistConfirmed);
  gates.push(
    gate('device:iphone', 'iPhone', 'device', iosConfirmed ? 'guarded' : 'gap', iosConfirmed ? 'User-confirmed iOS hygiene checklist' : null, {
      detail: 'CHK-IOS-01 manual checklist + optional MVT path',
      findings: iosConfirmed
        ? []
        : [finding('gate_gap', 'warning', 'iPhone gate has no verified control yet — complete checklist', { checkId: 'CHK-IOS-01' })],
      recheckAction: 'ios-checklist'
    })
  );

  // Cloud / GitHub
  gates.push(
    gate('cloud:github', 'GitHub / cloud accounts', 'cloud', 'gap', null, {
      detail: 'Configure read-only audit connector',
      findings: [finding('gate_gap', 'warning', 'GitHub/cloud gate has no verified control', { checkId: 'GATE-GITHUB' })],
      recheckAction: 'github'
    })
  );

  // USB / external drives
  const volumes = listExternalVolumes();
  gates.push(
    gate('media:external', 'USB & external drives', 'media', volumes.length ? 'open' : 'guarded', 'Volume presence monitor + optional scan on mount', {
      lastVerified: now,
      detail: volumes.length ? volumes.join(', ') : 'No external volumes detected',
      findings: volumes.map((v) =>
        finding('gate_external', 'warning', `External volume present: ${v}`, { volume: v })
      ),
      recheckAction: 'volumes'
    })
  );

  // Downloads folder
  const downloads = path.join(homeDir(), 'Downloads');
  const downloadsExists = fs.existsSync(downloads);
  gates.push(
    gate('media:downloads', 'Downloads folder', 'media', downloadsExists ? 'open' : 'gap', 'Real-time new-file watch + malware quick scan', {
      lastVerified: now,
      detail: downloads,
      recheckAction: 'downloads-scan'
    })
  );

  const summary = {
    total: gates.length,
    guarded: gates.filter((g) => g.state === 'guarded').length,
    open: gates.filter((g) => g.state === 'open').length,
    breached: gates.filter((g) => g.state === 'breached').length,
    gaps: gates.filter((g) => g.state === 'gap').length
  };

  return { module: 'gate360', at: now, summary, gates };
}

function listExternalVolumes() {
  const vols = [];
  const root = '/Volumes';
  if (!fs.existsSync(root)) return vols;
  try {
    for (const name of fs.readdirSync(root)) {
      if (name === 'Macintosh HD' || name.startsWith('.')) continue;
      vols.push(path.join(root, name));
    }
  } catch {
    /* ignore */
  }
  return vols;
}

function mockGates(now) {
  const gates = [
    gate('web:t1recon', 't1recon.com', 'website', 'open', 'Uptime + TLS + headers + content hash', {
      lastVerified: now,
      findings: [finding('spf_adjacent', 'warning', 'Email auth gaps on related domain')]
    }),
    gate('web:maxamtv', 'maxamtv.com', 'website', 'guarded', 'Uptime + TLS + headers + content hash', { lastVerified: now }),
    gate('dom:t1recon', 't1recon.com DNS', 'domain', 'breached', 'SPF/DKIM/DMARC', {
      lastVerified: now,
      findings: [finding('spf_missing', 'threat', 'SPF missing on t1recon.com')]
    }),
    gate('mail:enterprise', 'maxam.enterprise@gmail.com', 'email', 'gap', null, {
      findings: [finding('gate_gap', 'warning', 'No verified email connector')]
    }),
    gate('social:x', 'X account', 'social', 'gap', null),
    gate('drive:primary', 'Google Drive', 'drive', 'gap', null),
    gate('net:listeners', 'Open ports', 'network', 'guarded', 'CHK-MAC-11', { lastVerified: now }),
    gate('device:imac', 'iMac', 'device', 'open', 'Anti-malware + anti-spyware', { lastVerified: now }),
    gate('device:iphone', 'iPhone', 'device', 'gap', null, {
      findings: [finding('gate_gap', 'warning', 'iPhone checklist not confirmed')]
    }),
    gate('cloud:github', 'GitHub', 'cloud', 'gap', null),
    gate('media:external', 'USB & external drives', 'media', 'guarded', 'Volume monitor', { lastVerified: now }),
    gate('media:downloads', 'Downloads', 'media', 'open', 'Download watch + scan', { lastVerified: now })
  ];
  return {
    module: 'gate360',
    at: now,
    mock: true,
    summary: {
      total: gates.length,
      guarded: gates.filter((g) => g.state === 'guarded').length,
      open: gates.filter((g) => g.state === 'open').length,
      breached: gates.filter((g) => g.state === 'breached').length,
      gaps: gates.filter((g) => g.state === 'gap').length
    },
    gates
  };
}

module.exports = { build360Gate, listExternalVolumes, gate, stateFromStatus };
