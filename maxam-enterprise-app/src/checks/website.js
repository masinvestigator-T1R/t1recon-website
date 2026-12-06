'use strict';

const tls = require('tls');
const crypto = require('crypto');
const { URL } = require('url');
const { finding } = require('../lib/status');

const HEADER_CHECKS = [
  'strict-transport-security',
  'content-security-policy',
  'x-content-type-options',
  'referrer-policy',
  'permissions-policy',
  'x-frame-options'
];

async function fetchWithTimeout(url, ms = 12000) {
  const controller = new AbortController();
  const t = setTimeout(() => controller.abort(), ms);
  try {
    const res = await fetch(url, {
      signal: controller.signal,
      redirect: 'follow',
      headers: { 'User-Agent': 'MaxamEnterprise/1.0 (read-only monitor)' }
    });
    const buf = Buffer.from(await res.arrayBuffer());
    return { res, buf };
  } finally {
    clearTimeout(t);
  }
}

function checkTls(hostname, port = 443) {
  return new Promise((resolve) => {
    const socket = tls.connect(
      { host: hostname, port, servername: hostname, rejectUnauthorized: false, timeout: 10000 },
      () => {
        const cert = socket.getPeerCertificate();
        const authorized = socket.authorized;
        socket.end();
        if (!cert || !cert.valid_to) {
          resolve({ ok: false, authorized, error: 'No certificate' });
          return;
        }
        const validTo = new Date(cert.valid_to);
        const daysLeft = Math.floor((validTo - Date.now()) / 86400000);
        resolve({
          ok: true,
          authorized,
          subject: cert.subject,
          issuer: cert.issuer,
          validFrom: cert.valid_from,
          validTo: cert.valid_to,
          daysLeft,
          fingerprint256: cert.fingerprint256
        });
      }
    );
    socket.on('error', (err) => resolve({ ok: false, error: err.message }));
    socket.on('timeout', () => {
      socket.destroy();
      resolve({ ok: false, error: 'TLS timeout' });
    });
  });
}

function gradeHeaders(headers) {
  const present = [];
  const missing = [];
  for (const h of HEADER_CHECKS) {
    if (headers.get(h)) present.push(h);
    else missing.push(h);
  }
  const score = Math.round((present.length / HEADER_CHECKS.length) * 100);
  let grade = 'F';
  if (score >= 90) grade = 'A';
  else if (score >= 75) grade = 'B';
  else if (score >= 50) grade = 'C';
  else if (score >= 30) grade = 'D';
  return { score, grade, present, missing };
}

function contentHash(buf) {
  return crypto.createHash('sha256').update(buf).digest('hex');
}

async function checkWebsite(asset, previousHash = null) {
  const findings = [];
  const result = {
    id: asset.id,
    name: asset.name,
    url: asset.url,
    type: 'website',
    findings,
    uptime: null,
    tls: null,
    headers: null,
    contentHash: null,
    status: 'unknown'
  };

  let hostname;
  try {
    hostname = new URL(asset.url).hostname;
  } catch {
    findings.push(finding('website_down', 'threat', `Invalid URL: ${asset.url}`));
    result.status = 'threat';
    return result;
  }

  try {
    const started = Date.now();
    const { res, buf } = await fetchWithTimeout(asset.url);
    result.uptime = {
      ok: res.ok || (res.status >= 200 && res.status < 500),
      statusCode: res.status,
      ms: Date.now() - started,
      finalUrl: res.url
    };
    if (!result.uptime.ok) {
      findings.push(
        finding('website_down', 'threat', `${asset.name} returned HTTP ${res.status}`, {
          statusCode: res.status
        })
      );
    }

    result.headers = gradeHeaders(res.headers);
    if (result.headers.score < 50) {
      findings.push(
        finding('security_headers_weak', 'warning', `Security headers grade ${result.headers.grade}`, {
          missing: result.headers.missing
        })
      );
    }

    result.contentHash = contentHash(buf);
    if (previousHash && previousHash !== result.contentHash) {
      findings.push(
        finding('content_changed', 'threat', 'Website content hash changed since last check (possible defacement)', {
          previousHash,
          currentHash: result.contentHash
        })
      );
    }
  } catch (err) {
    result.uptime = { ok: false, error: err.message };
    findings.push(finding('website_down', 'threat', `Site unreachable: ${err.message}`));
  }

  result.tls = await checkTls(hostname);
  if (!result.tls.ok) {
    findings.push(finding('tls_expired', 'threat', `TLS check failed: ${result.tls.error || 'unknown'}`));
  } else if (result.tls.daysLeft < 0) {
    findings.push(finding('tls_expired', 'threat', 'TLS certificate expired'));
  } else if (result.tls.daysLeft <= 21) {
    findings.push(
      finding('tls_expiring_soon', 'warning', `TLS certificate expires in ${result.tls.daysLeft} days`, {
        daysLeft: result.tls.daysLeft
      })
    );
  } else if (!result.tls.authorized) {
    findings.push(finding('tls_expired', 'warning', 'TLS certificate chain not trusted by Node'));
  }

  result.status = findings.length
    ? findings.some((f) => f.severity === 'threat')
      ? 'threat'
      : 'warning'
    : 'healthy';
  return result;
}

module.exports = { checkWebsite, checkTls, gradeHeaders, contentHash, HEADER_CHECKS };
