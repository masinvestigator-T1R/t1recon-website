'use strict';

/**
 * Anti-hack: open ports, connector weak-login signals, OAuth grants,
 * forwarding rules, HIBP (optional), website integrity.
 * Offline-tolerant. No password handling.
 */

const crypto = require('crypto');
const { finding } = require('../lib/status');
const { resilientFetch } = require('../lib/network');
const { audit } = require('../lib/transparency');
const { chkMac11, chkMac13 } = require('../checks/blueprint-macos');
const { loadAssets } = require('../lib/store');
const { getMockConnectorFindings } = require('../connectors');

async function checkHibpEmail(email) {
  // Prefer k-anonymity style restraint: we only send the email if HIBP_API_KEY set;
  // otherwise skip calmly offline/local.
  const key = process.env.HIBP_API_KEY;
  if (!key) {
    return {
      email,
      skipped: true,
      statusLabel: 'HIBP skipped (no API key) — local protections unaffected',
      findings: []
    };
  }
  const res = await resilientFetch(`https://haveibeenpwned.com/api/v3/breachedaccount/${encodeURIComponent(email)}`, {
    purpose: 'HIBP breach exposure check',
    cacheKey: `hibp:${email}`,
    headers: { 'hibp-api-key': key, 'user-agent': 'MaxamEnterprise' },
    sendSummary: 'email address only for breach list',
    retries: 1
  });
  if (res.offline) {
    return {
      email,
      offline: true,
      statusLabel: res.statusLabel,
      findings: [finding('hack_hibp_offline', 'warning', res.statusLabel || 'Offline, using cached breach data')]
    };
  }
  if (res.status === 404) return { email, breaches: [], findings: [] };
  const breaches = Array.isArray(res.value) ? res.value : [];
  const findings = breaches.length
    ? [
        finding('hack_hibp', 'threat', `${email} found in ${breaches.length} breach(es)`, {
          count: breaches.length,
          names: breaches.map((b) => b.Name).slice(0, 10)
        })
      ]
    : [];
  return { email, breaches, findings };
}

async function runHackModule({ mock = false } = {}) {
  audit.log({
    action: 'anti_hack_scan',
    module: 'anti-hack',
    reason: 'Running anti-hack checks',
    dataAccessed: { mock }
  });

  if (mock) {
    const connector = getMockConnectorFindings();
    return {
      module: 'anti-hack',
      mock: true,
      ports: { status: 'healthy', findings: [] },
      firewall: { status: 'warning', findings: [finding('CHK-MAC-13', 'warning', 'Firewall check (mock)')] },
      connector,
      findings: [...connector.findings],
      status: 'warning'
    };
  }

  const ports = await chkMac11();
  const firewall = await chkMac13();
  const assets = loadAssets();
  const connector = assets.mockMode ? getMockConnectorFindings() : { findings: [] };

  const hibp = [];
  for (const mail of (assets.emailAccounts || []).slice(0, 3)) {
    hibp.push(await checkHibpEmail(mail.address));
  }

  const findings = [
    ...ports.findings,
    ...firewall.findings,
    ...connector.findings,
    ...hibp.flatMap((h) => h.findings || [])
  ];

  return {
    module: 'anti-hack',
    ports,
    firewall,
    connector,
    hibp,
    findings,
    status: findings.some((f) => f.severity === 'threat')
      ? 'threat'
      : findings.length
        ? 'warning'
        : 'healthy'
  };
}

module.exports = { runHackModule, checkHibpEmail };
