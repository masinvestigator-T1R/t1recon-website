'use strict';

const { describe, it } = require('node:test');
const assert = require('node:assert/strict');
const os = require('os');
const path = require('path');
const fs = require('fs');

process.env.MAXAM_ENTERPRISE_DATA = fs.mkdtempSync(path.join(os.tmpdir(), 'maxam-sent-'));
process.env.MAXAM_MOCK = '1';

const {
  selfTestEicar,
  selfTestSpywareFixture,
  selfTestPhishing,
  selfTestConnectivity,
  runSelfTests,
  EICAR
} = require('../src/sentinel/sentinel');

describe('Maxam Sentinel self-tests', () => {
  it('has EICAR string', () => {
    assert.match(EICAR, /EICAR-STANDARD-ANTIVIRUS-TEST-FILE/);
  });

  it('detects EICAR with bundled heuristic', async () => {
    const r = await selfTestEicar(true);
    assert.equal(r.pass, true);
  });

  it('flags synthetic spyware fixture', async () => {
    const r = await selfTestSpywareFixture(true);
    assert.equal(r.pass, true);
  });

  it('flags phishing fixture', async () => {
    const r = await selfTestPhishing(true);
    assert.equal(r.pass, true);
  });

  it('handles connectivity loss calmly', async () => {
    const r = await selfTestConnectivity();
    assert.equal(r.pass, true);
  });

  it('runSelfTests produces health JSON fields', async () => {
    const h = await runSelfTests({ mock: true });
    assert.ok(h.tests.eicar);
    assert.ok(['green', 'red', 'yellow'].includes(h.color));
    assert.ok(h.history.length >= 1);
  });
});
