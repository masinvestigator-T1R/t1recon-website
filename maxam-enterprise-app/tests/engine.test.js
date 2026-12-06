'use strict';

const { describe, it } = require('node:test');
const assert = require('node:assert/strict');
const os = require('os');
const path = require('path');
const fs = require('fs');

process.env.MAXAM_ENTERPRISE_DATA = fs.mkdtempSync(path.join(os.tmpdir(), 'maxam-eng-'));
process.env.MAXAM_MOCK = '1';

const { runQuickProtectionScan, runFullCheck } = require('../src/services/engine');

describe('engine', () => {
  it('quick scan prioritizes malware and spyware', async () => {
    const r = await runQuickProtectionScan({ mock: true });
    assert.ok(r.malware);
    assert.ok(r.spyware);
    assert.ok(['healthy', 'warning', 'threat'].includes(r.overall));
  });

  it('full check includes gate360 and modules', async () => {
    const r = await runFullCheck({ mock: true });
    assert.ok(r.gate360);
    assert.ok(r.phishing);
    assert.ok(r.hack);
    assert.ok(r.content);
  });
});
