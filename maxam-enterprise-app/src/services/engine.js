'use strict';

/**
 * Orchestrates Full Check / quick scan / module runs.
 * Malware + spyware are first.
 */

const { worstStatus } = require('../lib/status');
const { loadAssets, appendAlert, loadHashes, saveHashes } = require('../lib/store');
const { audit, upsertSchedule, explainAlert } = require('../lib/transparency');
const { getNetworkState } = require('../lib/network');
const { quickMalwareScan, fullMalwareScan, createDownloadWatcher, createLaunchAgentWatcher } = require('../modules/anti-malware');
const { quickSpywareScan, fullSpywareScan, createPermissionWatchStub, createCameraMicWatcher } = require('../modules/anti-spyware');
const { runBlueprintMalwareChecks, runBlueprintSpywareChecks } = require('../checks/blueprint-macos');
const { runPhishingModule } = require('../modules/anti-phishing');
const { runHackModule } = require('../modules/anti-hack');
const { build360Gate } = require('../modules/gate360');
const { runContentProtection } = require('../modules/content-protection');
const { checkWebsite } = require('../checks/website');
const { checkDomainEmailAuth } = require('../checks/dns-email');
const { checkDomainExpiry } = require('../checks/domain');
const { checkReputation } = require('../checks/reputation');
const { recordHeartbeat } = require('../sentinel/sentinel');
const { getRecommendation } = require('../config/recommendations');

function isMock(assets, flag) {
  return Boolean(flag || assets.mockMode || process.env.MAXAM_MOCK === '1');
}

async function runQuickProtectionScan({ mock } = {}) {
  const assets = loadAssets();
  const useMock = isMock(assets, mock);
  audit.log({
    action: 'quick_scan_start',
    module: 'engine',
    reason: 'Launch/scheduled quick scan (malware + spyware first)',
    dataAccessed: { mock: useMock }
  });

  const [malwareBase, spywareBase, blueprintMalware, blueprintSpyware] = await Promise.all([
    quickMalwareScan({ mock: useMock }),
    quickSpywareScan({ mock: useMock }),
    useMock
      ? Promise.resolve({ checks: [], findings: [], status: 'healthy' })
      : runBlueprintMalwareChecks(),
    useMock
      ? Promise.resolve({ checks: [], findings: [], status: 'healthy' })
      : runBlueprintSpywareChecks()
  ]);

  const malware = {
    ...malwareBase,
    blueprint: blueprintMalware,
    findings: [...(malwareBase.findings || []), ...(blueprintMalware.findings || [])],
    status: worstStatus(malwareBase.status, blueprintMalware.status)
  };
  const spyware = {
    ...spywareBase,
    blueprint: blueprintSpyware,
    findings: [...(spywareBase.findings || []), ...(blueprintSpyware.findings || [])],
    status: worstStatus(spywareBase.status, blueprintSpyware.status)
  };

  recordHeartbeat('malware', true);
  recordHeartbeat('spyware', true);

  const combined = worstStatus(malware.status, spyware.status);
  const findings = [...malware.findings, ...spyware.findings];

  for (const f of findings.filter((x) => x.severity === 'threat').slice(0, 10)) {
    appendAlert({
      module: f.code?.startsWith('CHK-MAC-07') || f.code?.includes('spyware') ? 'anti-spyware' : 'anti-malware',
      severity: f.severity,
      message: f.message,
      code: f.code,
      details: f.details,
      recommendation: getRecommendation(f.code),
      explain: explainAlert(f)
    });
  }

  audit.log({
    action: 'quick_scan_complete',
    module: 'engine',
    reason: `Quick scan complete — overall ${combined}`,
    dataAccessed: {
      malwareStatus: malware.status,
      spywareStatus: spyware.status,
      findingCount: findings.length
    },
    level: combined === 'threat' ? 'alert' : 'info'
  });

  return {
    at: new Date().toISOString(),
    overall: combined,
    network: getNetworkState(),
    malware,
    spyware,
    findings
  };
}

async function runFullCheck({ mock } = {}) {
  const assets = loadAssets();
  const useMock = isMock(assets, mock);
  audit.log({
    action: 'full_check_start',
    module: 'engine',
    reason: 'One-click Full Check',
    dataAccessed: { mock: useMock }
  });

  const quick = await runQuickProtectionScan({ mock: useMock });
  const malware = useMock ? quick.malware : await fullMalwareScan({ mock: false });
  const spyware = useMock ? quick.spyware : await fullSpywareScan({ mock: false });
  const phishing = await runPhishingModule({ mock: useMock });
  const hack = await runHackModule({ mock: useMock });
  const content = await runContentProtection({ mock: useMock });

  // Asset monitoring
  const websites = [];
  const hashes = loadHashes();
  for (const site of (assets.websites || []).filter((w) => w.enabled !== false)) {
    try {
      const r = await checkWebsite(site, hashes[site.id]);
      if (r.contentHash) {
        hashes[site.id] = r.contentHash;
      }
      websites.push(r);
    } catch {
      websites.push({
        id: site.id,
        name: site.name,
        status: 'warning',
        findings: [],
        offline: true,
        statusLabel: 'Offline, using cached data'
      });
    }
  }
  saveHashes(hashes);

  const domains = [];
  for (const dom of (assets.domains || []).filter((d) => d.enabled !== false)) {
    try {
      const auth = await checkDomainEmailAuth(dom);
      const expiry = await checkDomainExpiry(dom);
      let rep = { findings: [], status: 'healthy' };
      try {
        rep = await checkReputation(dom.domain);
      } catch {
        rep = { findings: [], status: 'healthy', offline: true };
      }
      domains.push({
        ...auth,
        expiry,
        reputation: rep,
        findings: [...auth.findings, ...expiry.findings, ...rep.findings],
        status: worstStatus(auth.status, expiry.status, rep.status)
      });
    } catch {
      domains.push({ id: dom.id, domain: dom.domain, status: 'warning', findings: [], offline: true });
    }
  }

  const gate = await build360Gate({
    mock: useMock,
    scanResults: { malware, spyware }
  });

  const overall = worstStatus(
    malware.status,
    spyware.status,
    phishing.status,
    hack.status,
    content.status,
    ...websites.map((w) => w.status),
    ...domains.map((d) => d.status)
  );

  upsertSchedule({
    id: 'full-check',
    name: 'Full Check',
    everyMinutes: assets.recheckIntervalMinutes || 15,
    lastRun: new Date().toISOString(),
    nextRun: new Date(Date.now() + (assets.recheckIntervalMinutes || 15) * 60000).toISOString()
  });

  const result = {
    at: new Date().toISOString(),
    overall,
    network: getNetworkState(),
    malware,
    spyware,
    phishing,
    hack,
    content,
    websites,
    domains,
    gate360: gate,
    findings: [
      ...malware.findings,
      ...spyware.findings,
      ...phishing.findings,
      ...hack.findings,
      ...content.findings
    ]
  };

  audit.log({
    action: 'full_check_complete',
    module: 'engine',
    reason: `Full Check complete — overall ${overall}`,
    dataAccessed: { overall, gates: gate.summary },
    level: overall === 'threat' ? 'alert' : 'info'
  });

  return result;
}

function startRealtimeMonitors(onEvent) {
  const stops = [];
  try {
    stops.push(createDownloadWatcher((e) => onEvent({ ...e, module: 'anti-malware' })));
    stops.push(createLaunchAgentWatcher((e) => onEvent({ ...e, module: 'anti-malware' })));
    stops.push(createPermissionWatchStub((e) => onEvent({ ...e, module: 'anti-spyware' })));
    stops.push(createCameraMicWatcher((e) => onEvent({ ...e, module: 'anti-spyware' })));
  } catch (err) {
    audit.log({
      action: 'realtime_monitor_error',
      reason: err.message,
      module: 'engine'
    });
  }
  upsertSchedule({
    id: 'realtime-monitors',
    name: 'Real-time monitors (downloads, launch agents, TCC, camera)',
    everyMinutes: 0,
    nextRun: 'continuous'
  });
  return () => stops.forEach((s) => s && s());
}

module.exports = {
  runQuickProtectionScan,
  runFullCheck,
  startRealtimeMonitors
};
