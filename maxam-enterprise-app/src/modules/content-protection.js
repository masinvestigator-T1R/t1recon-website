'use strict';

/**
 * Content protection: integrity baselines, ransomware mass-change,
 * Time Machine status, optional app-managed encrypted backup + restore test,
 * Drive exposure stubs, website tamper, brand leak/impersonation watch.
 * Additive / reversible / no password handling.
 */

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { execFile } = require('child_process');
const { promisify } = require('util');
const { finding } = require('../lib/status');
const { homeDir, appDataDir, defaultScanFolders } = require('../lib/paths');
const { loadBaselines, saveBaselines } = require('../lib/store');
const { audit } = require('../lib/transparency');
const { detectRansomwareLikeChanges, walkFiles, sha256File } = require('./anti-malware');

const execFileAsync = promisify(execFile);

function contentDir() {
  const p = path.join(appDataDir(), 'content-protection');
  fs.mkdirSync(p, { recursive: true });
  return p;
}

function snapshotsDir() {
  const p = path.join(contentDir(), 'snapshots');
  fs.mkdirSync(p, { recursive: true });
  return p;
}

function backupDir() {
  const p = path.join(contentDir(), 'encrypted-backups');
  fs.mkdirSync(p, { recursive: true });
  return p;
}

async function hashTree(folder, { maxFiles = 200 } = {}) {
  const files = walkFiles(folder, { maxFiles, maxDepth: 4 });
  const map = {};
  for (const file of files) {
    try {
      const st = fs.statSync(file);
      if (!st.isFile() || st.size > 50 * 1024 * 1024) continue;
      map[file] = {
        sha256: await sha256File(file),
        size: st.size,
        mtime: st.mtime.toISOString(),
        ext: path.extname(file).toLowerCase()
      };
    } catch {
      /* ignore unreadable */
    }
  }
  return map;
}

async function runIntegrityMonitor(folders = defaultScanFolders()) {
  audit.log({
    action: 'content_integrity_scan',
    module: 'content-protection',
    reason: 'File integrity monitoring against hash baselines',
    dataAccessed: { folders }
  });

  const baselines = loadBaselines();
  const findings = [];
  const changes = [];
  const next = { ...baselines };
  const scanned = [];

  for (const folder of folders) {
    if (!fs.existsSync(folder)) continue;
    const map = await hashTree(folder);
    for (const [file, meta] of Object.entries(map)) {
      scanned.push({ path: file, ...meta });
      const prev = baselines[file];
      if (prev && prev.sha256 && prev.sha256 !== meta.sha256) {
        const f = finding('content_integrity_change', 'threat', `Unexpected content change: ${file}`, {
          checkId: 'CONTENT-INTEGRITY',
          file,
          previousHash: prev.sha256,
          currentHash: meta.sha256
        });
        findings.push(f);
        changes.push({ file, previousHash: prev.sha256, currentHash: meta.sha256 });
      }
      next[file] = meta;
    }
  }

  findings.push(...detectRansomwareLikeChanges(scanned, baselines));

  // Automatic snapshot protection when ransomware-like or many changes
  if (findings.some((f) => /ransomware|integrity_change/i.test(f.code)) && changes.length) {
    const snap = createSnapshot(changes.slice(0, 30).map((c) => c.file), 'auto-integrity');
    findings.push(
      finding('content_snapshot_taken', 'warning', `Automatic snapshot saved (${snap.id}) before further changes`, {
        snapshotId: snap.id
      })
    );
  }

  saveBaselines(next);
  return {
    module: 'content-protection',
    scannedFiles: scanned.length,
    changes,
    findings,
    status: findings.some((f) => f.severity === 'threat')
      ? 'threat'
      : findings.length
        ? 'warning'
        : 'healthy'
  };
}

function createSnapshot(files, reason = 'manual') {
  const id = `snap-${Date.now()}`;
  const dir = path.join(snapshotsDir(), id);
  fs.mkdirSync(dir, { recursive: true });
  const saved = [];
  for (const file of files) {
    try {
      if (!fs.existsSync(file) || !fs.statSync(file).isFile()) continue;
      const dest = path.join(dir, path.basename(file) + '.' + crypto.randomBytes(3).toString('hex'));
      fs.copyFileSync(file, dest);
      saved.push({ original: file, snapshot: dest });
    } catch {
      /* skip */
    }
  }
  const meta = { id, reason, at: new Date().toISOString(), files: saved };
  fs.writeFileSync(path.join(dir, 'meta.json'), JSON.stringify(meta, null, 2));
  audit.log({
    action: 'content_snapshot',
    module: 'content-protection',
    reason: `Snapshot (${reason})`,
    dataAccessed: { id, count: saved.length }
  });
  return meta;
}

async function checkTimeMachine() {
  try {
    const { stdout } = await execFileAsync('tmutil', ['status'], { timeout: 8000 });
    const running = /Running = 1/i.test(stdout);
    const raw = stdout.slice(0, 2000);
    audit.log({
      action: 'timemachine_status',
      module: 'content-protection',
      reason: 'Checked Time Machine status (read-only)',
      dataAccessed: { running }
    });
    return {
      available: true,
      running,
      raw,
      findings: running
        ? []
        : [
            finding('content_tm_idle', 'warning', 'Time Machine not currently running — verify backups are configured', {
              checkId: 'CONTENT-TM'
            })
          ]
    };
  } catch (err) {
    return {
      available: false,
      findings: [
        finding('content_tm_missing', 'warning', 'Time Machine status unavailable — confirm backups on this Mac', {
          errorClass: 'unavailable'
        })
      ]
    };
  }
}

/**
 * App-managed encrypted backup using openssl AES-256-CBC with a locally generated key file.
 * Key never leaves the Mac; not an account password.
 */
function ensureBackupKey() {
  const keyPath = path.join(contentDir(), 'backup.key');
  if (!fs.existsSync(keyPath)) {
    fs.writeFileSync(keyPath, crypto.randomBytes(32));
    fs.chmodSync(keyPath, 0o600);
    audit.log({
      action: 'backup_key_created',
      module: 'content-protection',
      reason: 'Created local backup encryption key (stays on this Mac)',
      dataAccessed: { keyPath, note: 'Not an account password' }
    });
  }
  return keyPath;
}

async function createEncryptedBackup(files = []) {
  const keyPath = ensureBackupKey();
  const id = `bak-${Date.now()}`;
  const dir = path.join(backupDir(), id);
  fs.mkdirSync(dir, { recursive: true });
  const key = fs.readFileSync(keyPath);
  const manifest = [];

  let targets =
    files.length > 0
      ? files
      : walkFiles(path.join(homeDir(), 'Documents'), { maxFiles: 20, maxDepth: 2 }).slice(0, 10);

  if (!targets.length) {
    const seed = path.join(contentDir(), 'backup-seed.txt');
    fs.writeFileSync(seed, `Maxam Enterprise backup seed ${new Date().toISOString()}\n`);
    targets = [seed];
  }

  for (const file of targets) {
    try {
      if (!fs.existsSync(file) || !fs.statSync(file).isFile()) continue;
      const iv = crypto.randomBytes(16);
      const cipher = crypto.createCipheriv('aes-256-cbc', key, iv);
      const input = fs.readFileSync(file);
      const enc = Buffer.concat([cipher.update(input), cipher.final()]);
      const outName = crypto.createHash('sha256').update(file).digest('hex') + '.enc';
      fs.writeFileSync(path.join(dir, outName), Buffer.concat([iv, enc]));
      manifest.push({ original: file, blob: outName, size: input.length });
    } catch {
      /* skip */
    }
  }

  fs.writeFileSync(path.join(dir, 'manifest.json'), JSON.stringify({ id, at: new Date().toISOString(), manifest }, null, 2));
  audit.log({
    action: 'encrypted_backup_created',
    module: 'content-protection',
    reason: 'Created app-managed encrypted versioned backup',
    dataAccessed: { id, files: manifest.length }
  });
  return { id, dir, files: manifest.length };
}

async function restoreTestBackup(backupId) {
  const dir = path.join(backupDir(), backupId);
  const manifestPath = path.join(dir, 'manifest.json');
  if (!fs.existsSync(manifestPath)) {
    return { ok: false, message: 'Backup not found' };
  }
  const key = fs.readFileSync(ensureBackupKey());
  const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
  const testDir = path.join(contentDir(), 'restore-tests', backupId);
  fs.mkdirSync(testDir, { recursive: true });
  let restored = 0;
  for (const item of manifest.manifest.slice(0, 5)) {
    const blob = fs.readFileSync(path.join(dir, item.blob));
    const iv = blob.subarray(0, 16);
    const data = blob.subarray(16);
    const decipher = crypto.createDecipheriv('aes-256-cbc', key, iv);
    const plain = Buffer.concat([decipher.update(data), decipher.final()]);
    fs.writeFileSync(path.join(testDir, path.basename(item.original)), plain);
    restored++;
  }
  audit.log({
    action: 'backup_restore_test',
    module: 'content-protection',
    reason: 'Sentinel/app restore-tested encrypted backup into sandbox',
    dataAccessed: { backupId, restored, testDir }
  });
  return { ok: true, restored, testDir };
}

function brandImpersonationWatch(brands = ['t1recon.com', 'maxamtv.com']) {
  // Typosquat generation + optional DNS — offline-tolerant (generation is local)
  const findings = [];
  const candidates = [];
  for (const brand of brands) {
    const base = brand.replace(/\.(com|ca|net|org)$/i, '');
    const tlds = ['com', 'net', 'org', 'ca', 'info'];
    const muts = [
      base.replace(/o/g, '0'),
      base.replace(/i/g, '1'),
      base + '-secure',
      base + 'login',
      base.slice(0, -1),
      'my' + base
    ];
    for (const m of muts) {
      for (const t of tlds) {
        const host = `${m}.${t}`;
        if (host === brand) continue;
        candidates.push(host);
      }
    }
  }
  audit.log({
    action: 'brand_impersonation_watch',
    module: 'content-protection',
    reason: 'Generated typosquat candidates for brand leak/impersonation watch',
    dataAccessed: { brands, candidateCount: candidates.length, note: 'DNS resolve is optional / cached' }
  });
  return {
    brands,
    candidates: candidates.slice(0, 80),
    findings,
    status: 'healthy'
  };
}

async function runContentProtection({ mock = false } = {}) {
  if (mock) {
    return {
      module: 'content-protection',
      mock: true,
      integrity: { status: 'healthy', findings: [], scannedFiles: 12 },
      timeMachine: { available: true, running: false, findings: [] },
      brandWatch: brandImpersonationWatch(),
      findings: [],
      status: 'healthy'
    };
  }

  const integrity = await runIntegrityMonitor();
  const timeMachine = await checkTimeMachine();
  const brandWatch = brandImpersonationWatch();
  const findings = [...integrity.findings, ...timeMachine.findings, ...brandWatch.findings];
  return {
    module: 'content-protection',
    integrity,
    timeMachine,
    brandWatch,
    findings,
    status: findings.some((f) => f.severity === 'threat')
      ? 'threat'
      : findings.length
        ? 'warning'
        : 'healthy'
  };
}

module.exports = {
  runIntegrityMonitor,
  createSnapshot,
  checkTimeMachine,
  createEncryptedBackup,
  restoreTestBackup,
  brandImpersonationWatch,
  runContentProtection,
  hashTree
};
