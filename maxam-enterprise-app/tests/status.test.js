'use strict';

const { describe, it } = require('node:test');
const assert = require('node:assert/strict');
const { worstStatus, finding, summarizeFindings } = require('../src/lib/status');

describe('status helpers', () => {
  it('picks worst status', () => {
    assert.equal(worstStatus('healthy', 'warning'), 'warning');
    assert.equal(worstStatus('warning', 'threat'), 'threat');
    assert.equal(worstStatus('healthy', 'unknown', 'healthy'), 'healthy');
  });

  it('summarizes findings', () => {
    assert.equal(summarizeFindings([]), 'healthy');
    assert.equal(
      summarizeFindings([finding('x', 'warning', 'w'), finding('y', 'threat', 't')]),
      'threat'
    );
  });
});
