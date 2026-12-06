'use strict';

/**
 * Reversible quarantine vault.
 * Move-only after explicit user confirmation. Never delete.
 */

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { quarantineVaultPath, quarantineIndexPath } = require('../lib/paths');
const { loadQuarantineIndex, saveQuarantineIndex } = require('../lib/store');
const { audit } = require('../lib/transparency');

function sha256FileSync(filePath) {
  const hash = crypto.createHash('sha256');
  hash.update(fs.readFileSync(filePath));
  return hash.digest('hex');
}

function listQuarantine() {
  return loadQuarantineIndex();
}

/**
 * @param {string} sourcePath
 * @param {{ confirmed: boolean, reason?: string, findingCode?: string }} opts
 */
function quarantineFile(sourcePath, opts = {}) {
  if (!opts.confirmed) {
    throw new Error('Quarantine requires explicit user confirmation (confirmed: true)');
  }
  if (!fs.existsSync(sourcePath)) {
    throw new Error(`File not found: ${sourcePath}`);
  }

  const vault = quarantineVaultPath();
  const id = `q-${Date.now()}-${crypto.randomBytes(4).toString('hex')}`;
  const base = path.basename(sourcePath);
  const dest = path.join(vault, `${id}__${base}`);
  const stat = fs.statSync(sourcePath);
  const hash = stat.isFile() ? sha256FileSync(sourcePath) : null;

  fs.renameSync(sourcePath, dest);

  const entry = {
    id,
    originalPath: sourcePath,
    vaultPath: dest,
    basename: base,
    sha256: hash,
    size: stat.size,
    reason: opts.reason || 'User-confirmed quarantine',
    findingCode: opts.findingCode || null,
    quarantinedAt: new Date().toISOString(),
    restoredAt: null
  };

  const index = loadQuarantineIndex();
  index.unshift(entry);
  saveQuarantineIndex(index);

  audit.log({
    action: 'quarantine_move',
    module: 'anti-malware',
    reason: entry.reason,
    dataAccessed: {
      id,
      originalPath: sourcePath,
      vaultPath: dest,
      sha256: hash,
      note: 'File moved to vault — not deleted. Restore is one click.'
    },
    level: 'alert'
  });

  return entry;
}

function restoreQuarantined(id) {
  const index = loadQuarantineIndex();
  const entry = index.find((e) => e.id === id);
  if (!entry) throw new Error(`Quarantine entry not found: ${id}`);
  if (entry.restoredAt) throw new Error('Already restored');
  if (!fs.existsSync(entry.vaultPath)) throw new Error('Vault file missing');

  const destDir = path.dirname(entry.originalPath);
  fs.mkdirSync(destDir, { recursive: true });
  let dest = entry.originalPath;
  if (fs.existsSync(dest)) {
    dest = `${entry.originalPath}.restored-${Date.now()}`;
  }
  fs.renameSync(entry.vaultPath, dest);
  entry.restoredAt = new Date().toISOString();
  entry.restoredPath = dest;
  saveQuarantineIndex(index);

  audit.log({
    action: 'quarantine_restore',
    module: 'anti-malware',
    reason: 'User restored file from Quarantine Vault',
    dataAccessed: { id, restoredPath: dest, originalPath: entry.originalPath }
  });

  return entry;
}

module.exports = {
  listQuarantine,
  quarantineFile,
  restoreQuarantined,
  quarantineIndexPath
};
