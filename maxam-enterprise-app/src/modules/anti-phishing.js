'use strict';

/**
 * Anti-phishing: URL / .eml analysis + brand typosquat watch.
 * Offline-tolerant reputation lookups.
 */

const fs = require('fs');
const { URL } = require('url');
const { finding } = require('../lib/status');
const { resilientFetch } = require('../lib/network');
const { audit } = require('../lib/transparency');
const { brandImpersonationWatch } = require('./content-protection');

const BRANDS = ['t1recon.com', 'maxamtv.com', 'tier1recon'];

function looksLikeLookalike(hostname) {
  const host = hostname.toLowerCase();
  for (const b of BRANDS) {
    const base = b.replace(/\.(com|ca)$/i, '');
    if (host === b) continue;
    if (host.includes(base) && host !== b && !host.endsWith(`.${b}`)) return { brand: b, host };
    if (host.replace(/0/g, 'o').includes(base) && host !== b) return { brand: b, host };
  }
  return null;
}

function analyzeHeadersFromEml(text) {
  const findings = [];
  const spf = /Received-SPF:\s*(\w+)/i.exec(text);
  const dkim = /DKIM-Signature:/i.test(text);
  const dmarc = /dmarc\s*=\s*(\w+)/i.exec(text) || /Authentication-Results:[\s\S]*dmarc=(\w+)/i.exec(text);
  if (spf && !/pass/i.test(spf[1])) {
    findings.push(finding('phish_spf_fail', 'threat', `SPF result: ${spf[1]}`, { checkId: 'CHK-MAIL-PHISH' }));
  }
  if (!dkim) {
    findings.push(finding('phish_dkim_missing', 'warning', 'No DKIM-Signature header in .eml', { checkId: 'CHK-MAIL-PHISH' }));
  }
  if (dmarc && !/pass/i.test(dmarc[1])) {
    findings.push(finding('phish_dmarc_fail', 'threat', `DMARC result: ${dmarc[1]}`, { checkId: 'CHK-MAIL-PHISH' }));
  }
  if (/Content-Type:.*application\/(zip|x-msdownload|javascript)/i.test(text)) {
    findings.push(finding('phish_risky_attachment', 'threat', 'Risky attachment content-type detected', { checkId: 'CHK-MAIL-PHISH' }));
  }
  return { spf: spf?.[1] || null, dkim, dmarc: dmarc?.[1] || null, findings };
}

async function analyzeUrl(urlString, { mock = false } = {}) {
  audit.log({
    action: 'phishing_url_analyze',
    module: 'anti-phishing',
    reason: 'Analyze URL for phishing indicators',
    dataAccessed: { url: urlString }
  });

  if (mock) {
    return {
      url: urlString,
      status: 'threat',
      findings: [
        finding('phish_lookalike', 'threat', 'Lookalike domain detected in mock mode', { url: urlString }),
        finding('phish_reputation', 'threat', 'Known-bad test URL flagged', { checkId: 'SELFTEST-PHISH' })
      ],
      mock: true
    };
  }

  const findings = [];
  let hostname = '';
  try {
    hostname = new URL(urlString).hostname;
  } catch {
    findings.push(finding('phish_bad_url', 'threat', 'URL could not be parsed'));
    return { url: urlString, status: 'threat', findings };
  }

  const lookalike = looksLikeLookalike(hostname);
  if (lookalike) {
    findings.push(
      finding('phish_lookalike', 'threat', `Possible lookalike of ${lookalike.brand}: ${lookalike.host}`, lookalike)
    );
  }

  // Redirect chain — offline tolerant
  const redirects = [];
  try {
    const res = await resilientFetch(urlString, {
      purpose: 'Phishing redirect-chain probe',
      cacheKey: `phish:redirect:${hostname}`,
      timeoutMs: 8000,
      retries: 1,
      parse: 'text',
      sendSummary: 'GET headers/body length only — not stored as mail content'
    });
    if (res.offline) {
      findings.push(
        finding('phish_offline', 'warning', res.statusLabel || 'Offline, using cached data for URL reputation', {
          offline: true
        })
      );
    }
  } catch {
    findings.push(finding('phish_offline', 'warning', 'Offline, using local phishing heuristics only'));
  }

  const rep = await resilientFetch('https://urlhaus-api.abuse.ch/v1/host/', {
    purpose: 'URLhaus host reputation for phishing check',
    cacheKey: `urlhaus:${hostname}`,
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: `host=${encodeURIComponent(hostname)}`,
    sendSummary: 'hostname only',
    retries: 1
  });
  if (rep.ok && !rep.offline && rep.value?.query_status === 'ok' && rep.value?.urls?.length) {
    findings.push(
      finding('phish_reputation', 'threat', `Host listed on URLhaus (${rep.value.urls.length} URLs)`, {
        host: hostname
      })
    );
  } else if (rep.offline) {
    findings.push(finding('phish_offline', 'warning', rep.statusLabel || 'Offline, using cached data'));
  }

  const status = findings.some((f) => f.severity === 'threat')
    ? 'threat'
    : findings.length
      ? 'warning'
      : 'healthy';

  return { url: urlString, hostname, redirects, findings, status };
}

async function analyzeEmlFile(filePath) {
  const text = fs.readFileSync(filePath, 'utf8');
  audit.log({
    action: 'phishing_eml_analyze',
    module: 'anti-phishing',
    reason: 'Analyze dropped .eml locally',
    dataAccessed: { filePath, bytes: text.length, note: 'Processed locally; not uploaded' }
  });
  const header = analyzeHeadersFromEml(text);
  const urls = [...text.matchAll(/https?:\/\/[^\s"'<>]+/gi)].map((m) => m[0]).slice(0, 10);
  const urlResults = [];
  for (const u of urls.slice(0, 3)) {
    urlResults.push(await analyzeUrl(u));
  }
  const findings = [...header.findings, ...urlResults.flatMap((u) => u.findings)];
  return {
    filePath,
    header,
    urls,
    urlResults,
    findings,
    status: findings.some((f) => f.severity === 'threat')
      ? 'threat'
      : findings.length
        ? 'warning'
        : 'healthy'
  };
}

async function runPhishingModule({ mock = false } = {}) {
  const watch = brandImpersonationWatch();
  const sample = await analyzeUrl('https://t1recon.com', { mock });
  return {
    module: 'anti-phishing',
    brandWatch: watch,
    sampleSite: sample,
    findings: [...watch.findings, ...sample.findings],
    status: sample.status
  };
}

module.exports = {
  analyzeUrl,
  analyzeEmlFile,
  analyzeHeadersFromEml,
  looksLikeLookalike,
  runPhishingModule,
  BRANDS
};
