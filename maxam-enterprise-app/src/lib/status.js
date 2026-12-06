'use strict';

const LEVELS = { healthy: 0, warning: 1, threat: 2, unknown: -1 };

function worstStatus(...statuses) {
  let worst = 'healthy';
  let score = 0;
  for (const s of statuses) {
    if (!s || s === 'unknown') continue;
    const n = LEVELS[s] ?? 0;
    if (n > score) {
      score = n;
      worst = s;
    }
  }
  return worst;
}

function finding(code, severity, message, details = {}) {
  return {
    code,
    severity: severity === 'threat' || severity === 'warning' || severity === 'healthy' ? severity : 'warning',
    message,
    details,
    at: new Date().toISOString()
  };
}

function summarizeFindings(findings = []) {
  if (!findings.length) return 'healthy';
  return worstStatus(...findings.map((f) => f.severity));
}

module.exports = { LEVELS, worstStatus, finding, summarizeFindings };
