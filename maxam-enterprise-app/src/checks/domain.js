'use strict';

const { finding } = require('../lib/status');

async function rdapLookup(domain) {
  const url = `https://rdap.org/domain/${encodeURIComponent(domain)}`;
  const controller = new AbortController();
  const t = setTimeout(() => controller.abort(), 12000);
  try {
    const res = await fetch(url, {
      signal: controller.signal,
      headers: { Accept: 'application/rdap+json, application/json' }
    });
    if (!res.ok) return { ok: false, status: res.status };
    const data = await res.json();
    const event = (data.events || []).find((e) => e.eventAction === 'expiration');
    const expires = event ? new Date(event.eventDate) : null;
    const daysLeft = expires ? Math.floor((expires - Date.now()) / 86400000) : null;
    return {
      ok: true,
      expires: expires ? expires.toISOString() : null,
      daysLeft,
      status: data.status || [],
      registrar: (data.entities || [])
        .filter((e) => (e.roles || []).includes('registrar'))
        .map((e) => e.vcardArray?.[1]?.find((v) => v[0] === 'fn')?.[3])
        .filter(Boolean)[0] || null
    };
  } catch (err) {
    return { ok: false, error: err.message };
  } finally {
    clearTimeout(t);
  }
}

async function checkDomainExpiry(asset) {
  const findings = [];
  const rdap = await rdapLookup(asset.domain);
  if (!rdap.ok) {
    findings.push(
      finding('domain_expired', 'warning', `RDAP lookup failed for ${asset.domain}`, {
        error: rdap.error || rdap.status
      })
    );
  } else if (rdap.daysLeft != null && rdap.daysLeft < 0) {
    findings.push(finding('domain_expired', 'threat', `Domain ${asset.domain} appears expired`));
  } else if (rdap.daysLeft != null && rdap.daysLeft <= 30) {
    findings.push(
      finding('domain_expiring', 'warning', `Domain ${asset.domain} expires in ${rdap.daysLeft} days`, {
        daysLeft: rdap.daysLeft
      })
    );
  }

  return {
    id: asset.id,
    domain: asset.domain,
    type: 'domain-expiry',
    rdap,
    findings,
    status: findings.some((f) => f.severity === 'threat')
      ? 'threat'
      : findings.length
        ? 'warning'
        : 'healthy'
  };
}

module.exports = { rdapLookup, checkDomainExpiry };
