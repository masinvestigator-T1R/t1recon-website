'use strict';

const dns = require('dns').promises;
const { finding } = require('../lib/status');

async function resolveTxt(name) {
  try {
    const records = await dns.resolveTxt(name);
    return records.map((parts) => parts.join(''));
  } catch (err) {
    if (err.code === 'ENODATA' || err.code === 'ENOTFOUND') return [];
    throw err;
  }
}

async function resolveMx(domain) {
  try {
    return await dns.resolveMx(domain);
  } catch (err) {
    if (err.code === 'ENODATA' || err.code === 'ENOTFOUND') return [];
    throw err;
  }
}

function pickSpf(txts) {
  return txts.find((t) => /^v=spf1\b/i.test(t)) || null;
}

function pickDmarc(txts) {
  return txts.find((t) => /^v=DMARC1\b/i.test(t)) || null;
}

function pickDkim(txts) {
  return txts.find((t) => /v=DKIM1/i.test(t) || /\bp=/i.test(t)) || null;
}

async function checkDomainEmailAuth(asset) {
  const domain = asset.domain;
  const selector = asset.dkimSelector || 'google';
  const findings = [];
  const result = {
    id: asset.id,
    name: asset.name || domain,
    domain,
    type: 'domain',
    mx: [],
    spf: null,
    dkim: null,
    dmarc: null,
    findings,
    status: 'unknown'
  };

  try {
    result.mx = await resolveMx(domain);
    if (!result.mx.length) {
      findings.push(finding('mx_missing', 'threat', `No MX records for ${domain}`));
    }

    const apexTxt = await resolveTxt(domain);
    result.spf = pickSpf(apexTxt);
    if (!result.spf) {
      findings.push(finding('spf_missing', 'threat', `SPF missing on ${domain}`));
    }

    const dmarcTxt = await resolveTxt(`_dmarc.${domain}`);
    result.dmarc = pickDmarc(dmarcTxt);
    if (!result.dmarc) {
      findings.push(finding('dmarc_missing', 'threat', `DMARC missing on ${domain}`));
    }

    const dkimTxt = await resolveTxt(`${selector}._domainkey.${domain}`);
    result.dkim = pickDkim(dkimTxt);
    if (!result.dkim) {
      findings.push(
        finding('dkim_missing', 'warning', `DKIM selector "${selector}" not published for ${domain}`, {
          selector
        })
      );
    }
  } catch (err) {
    findings.push(finding('mx_missing', 'warning', `DNS check error: ${err.message}`));
  }

  result.status = findings.some((f) => f.severity === 'threat')
    ? 'threat'
    : findings.length
      ? 'warning'
      : 'healthy';
  return result;
}

module.exports = {
  checkDomainEmailAuth,
  resolveTxt,
  resolveMx,
  pickSpf,
  pickDmarc,
  pickDkim
};
