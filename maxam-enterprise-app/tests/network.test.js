'use strict';

const { describe, it } = require('node:test');
const assert = require('node:assert/strict');
const os = require('os');
const path = require('path');
const fs = require('fs');

process.env.MAXAM_ENTERPRISE_DATA = fs.mkdtempSync(path.join(os.tmpdir(), 'maxam-net-'));

const { classifyNetworkError, cacheSet, cacheGet, ageLabel, offlineResult } = require('../src/lib/network');

describe('offline-tolerant network', () => {
  it('classifies errors without raw dumps', () => {
    assert.equal(classifyNetworkError(new Error('ENOTFOUND foo')), 'dns');
    assert.equal(classifyNetworkError(new Error('timeout')), 'timeout');
    assert.equal(classifyNetworkError(new Error('ECONNRESET')), 'offline');
  });

  it('caches last-known-good', () => {
    cacheSet('demo', { ok: true, value: { hello: 1 } }, { purpose: 'test' });
    const hit = cacheGet('demo');
    assert.ok(hit.cachedAt);
    assert.equal(hit.value.value.hello, 1);
    assert.match(ageLabel(hit.cachedAt), /just now|ago|m/);
  });

  it('offlineResult prefers cache', () => {
    const r = offlineResult('test', 'demo');
    assert.equal(r.cached, true);
    assert.match(r.statusLabel, /Offline, using cached data/);
  });
});
