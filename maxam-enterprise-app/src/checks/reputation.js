'use strict';

const dns = require('dns').promises;
const { finding } = require('../lib/status');

/**
 * Free reputation / blocklist checks (no API keys required).
 * - Spamhaus DBL via DNS
 * - URLhaus host query (abuse.ch)
 */
async function checkSpamhausDbl(domain) {
  const q = `${domain}.dbl.spamhaus.org`;
  try {
    const addrs = await dns.resolve4(q);
    return { listed: true, answers: addrs };
  } catch (err) {
    if (err.code === 'ENOTFOUND' || err.code === 'ENODATA') return { listed: false };
    return { listed: false, error: err.message };
  }
}

async function checkUrlhaus(host) {
  try {
    const res = await fetch('https://urlhaus-api.abuse.ch/v1/host/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: `host=${encodeURIComponent(host)}`,
      signal: AbortSignal.timeout(10000)
    });
    if (!res.ok) return { ok: false, status: res.status };
    const data = await res.json();
    const listed = data.query_status === 'ok' && Array.isArray(data.urls) && data.urls.length > 0;
    return {
      ok: true,
      listed,
      count: listed ? data.urls.length : 0,
      query_status: data.query_status
    };
  } catch (err) {
    return { ok: false, error: err.message };
  }
}

async function checkReputation(domainOrHost) {
  const findings = [];
  const spamhaus = await checkSpamhausDbl(domainOrHost);
  const urlhaus = await checkUrlhaus(domainOrHost);

  if (spamhaus.listed) {
    findings.push(
      finding('reputation_listed', 'threat', `${domainOrHost} listed on Spamhaus DBL`, { source: 'spamhaus' })
    );
  }
  if (urlhaus.listed) {
    findings.push(
      finding('reputation_listed', 'threat', `${domainOrHost} has URLhaus hits (${urlhaus.count})`, {
        source: 'urlhaus',
        count: urlhaus.count
      })
    );
  }

  return {
    host: domainOrHost,
    spamhaus,
    urlhaus,
    findings,
    status: findings.length ? 'threat' : 'healthy'
  };
}

module.exports = { checkSpamhausDbl, checkUrlhaus, checkReputation };
