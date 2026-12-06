'use strict';

const { describe, it, before } = require('node:test');
const assert = require('node:assert/strict');
const os = require('os');
const path = require('path');
const fs = require('fs');

process.env.MAXAM_ENTERPRISE_DATA = fs.mkdtempSync(path.join(os.tmpdir(), 'maxam-trans-'));

const { log, readFeed, verifyChain, CAPABILITIES, DATA_FLOWS } = require('../src/lib/transparency');

describe('transparency audit', () => {
  it('exposes capabilities and data flows', () => {
    assert.ok(CAPABILITIES.canSee.length > 0);
    assert.ok(DATA_FLOWS.some((f) => f.id === 'malwarebazaar'));
  });

  it('writes tamper-evident chain', () => {
    log({ action: 'test_event', reason: 'unit test', dataAccessed: { x: 1 } });
    log({ action: 'test_event_2', reason: 'unit test 2', dataAccessed: { y: 2 } });
    const feed = readFeed({ limit: 10 });
    assert.ok(feed.length >= 2);
    const chain = verifyChain();
    assert.equal(chain.ok, true);
    assert.ok(chain.checked >= 2);
  });
});
