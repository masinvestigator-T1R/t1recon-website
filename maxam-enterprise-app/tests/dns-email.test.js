'use strict';

const { describe, it } = require('node:test');
const assert = require('node:assert/strict');
const { pickSpf, pickDmarc, pickDkim } = require('../src/checks/dns-email');

describe('dns-email parsers', () => {
  it('picks SPF', () => {
    assert.equal(pickSpf(['hello', 'v=spf1 include:_spf.google.com ~all']), 'v=spf1 include:_spf.google.com ~all');
    assert.equal(pickSpf(['nope']), null);
  });
  it('picks DMARC', () => {
    assert.ok(pickDmarc(['v=DMARC1; p=none;']));
  });
  it('picks DKIM', () => {
    assert.ok(pickDkim(['v=DKIM1; k=rsa; p=abc']));
  });
});
