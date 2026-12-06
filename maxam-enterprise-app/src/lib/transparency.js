'use strict';

/**
 * Transparency Center — tamper-evident audit log of every action.
 * No hidden behavior, no telemetry, no silent changes.
 */

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { appDataDir } = require('./paths');

const LOG_FILE = () => path.join(appDataDir(), 'transparency-audit.jsonl');
const META_FILE = () => path.join(appDataDir(), 'transparency-meta.json');
const SCHEDULE_FILE = () => path.join(appDataDir(), 'scheduled-jobs.json');

const CAPABILITIES = {
  title: 'What Maxam Enterprise can see and do',
  principles: [
    'Read-only monitoring by default.',
    'Never stores, requests, changes, rotates, or resets passwords, API keys, or account access.',
    'Never writes to the macOS Keychain and never asks for an administrator (sudo) password.',
    'Never silently deletes files — quarantine is move-to-vault only after you confirm, and always reversible.',
    'No telemetry. Nothing is uploaded except optional lookups you enable (hashes only, never file contents).',
    'Every action is written to this Transparency log.'
  ],
  canSee: [
    { id: 'files_scan', label: 'File names, sizes, hashes, and signatures in folders you choose to scan (Downloads, Documents, Desktop, external drives)' },
    { id: 'persistence', label: 'LaunchAgents, LaunchDaemons, login items, cron, configuration profiles (list + metadata)' },
    { id: 'tcc', label: 'Privacy permission grants (Accessibility, Screen Recording, Input Monitoring, Camera, Mic, Full Disk Access) when readable' },
    { id: 'processes', label: 'Running process names and listening/established network sockets (via system tools)' },
    { id: 'browser_ext', label: 'Installed browser extension manifests (Chrome/Safari paths)' },
    { id: 'dns_tls', label: 'Public DNS records and TLS certificate metadata for domains you configure' },
    { id: 'website', label: 'Public HTTP responses for websites you configure (for uptime/headers/content hash)' }
  ],
  canDo: [
    { id: 'scan', label: 'Run local malware and spyware scans' },
    { id: 'notify', label: 'Show macOS notifications for critical findings and protection health' },
    { id: 'quarantine', label: 'Move a file into the Quarantine Vault only after your confirmation (reversible restore)' },
    { id: 'sentinel', label: 'Install/start Maxam Sentinel LaunchAgent (bundled) to keep protection alive in the background' },
    { id: 'cache', label: 'Cache last-known-good network results locally for offline use' }
  ],
  cannotDo: [
    { id: 'passwords', label: 'Read, store, request, change, rotate, or reset account passwords / API keys' },
    { id: 'keychain', label: 'Write secrets into the macOS Keychain' },
    { id: 'sudo', label: 'Prompt for or use an administrator (sudo) password' },
    { id: 'lockout', label: 'Anything that could lock you out of an account or device' },
    { id: 'silent_delete', label: 'Delete files or revoke system permissions without you' },
    { id: 'telemetry', label: 'Send usage analytics or file contents to Maxam/T1 servers' }
  ]
};

const DATA_FLOWS = [
  {
    id: 'local_only',
    name: 'Local malware & spyware protection',
    leavesMac: false,
    detail: 'Heuristics, persistence review, TCC reads, process/port review, Gatekeeper/codesign, bundled signature hints — all stay on your Mac.'
  },
  {
    id: 'clamav',
    name: 'ClamAV (if installed via Homebrew)',
    leavesMac: false,
    detail: 'Scans files locally. Definition updates use ClamAV’s own freshclam (not Maxam servers).'
  },
  {
    id: 'malwarebazaar',
    name: 'MalwareBazaar hash lookup',
    leavesMac: true,
    sends: 'SHA-256 hash only',
    never: 'file contents, filenames, or account data',
    destination: 'https://mb-api.abuse.ch/api/v1/'
  },
  {
    id: 'virustotal',
    name: 'VirusTotal hash lookup (optional)',
    leavesMac: true,
    sends: 'SHA-256 hash only, using VIRUSTOTAL_API_KEY from your environment',
    never: 'file contents',
    destination: 'https://www.virustotal.com/api/v3/files/{hash}'
  },
  {
    id: 'urlhaus',
    name: 'URLhaus host reputation',
    leavesMac: true,
    sends: 'hostname only',
    never: 'email bodies or files',
    destination: 'https://urlhaus-api.abuse.ch/v1/host/'
  },
  {
    id: 'dns',
    name: 'Public DNS lookups',
    leavesMac: true,
    sends: 'domain name queries (MX/TXT/A)',
    never: 'mailbox contents',
    destination: 'system DNS resolvers'
  },
  {
    id: 'rdap',
    name: 'RDAP domain expiry',
    leavesMac: true,
    sends: 'domain name',
    never: 'personal files',
    destination: 'https://rdap.org/domain/{domain}'
  },
  {
    id: 'hibp',
    name: 'Have I Been Pwned (optional / k-anonymity)',
    leavesMac: true,
    sends: 'email address or password-hash prefix only when you enable breach checks',
    never: 'full passwords',
    destination: 'haveibeenpwned.com API'
  }
];

function ensureLog() {
  fs.mkdirSync(appDataDir(), { recursive: true });
  if (!fs.existsSync(META_FILE())) {
    fs.writeFileSync(
      META_FILE(),
      JSON.stringify({ chainHead: null, entries: 0, createdAt: new Date().toISOString() }, null, 2)
    );
  }
  if (!fs.existsSync(LOG_FILE())) fs.writeFileSync(LOG_FILE(), '');
}

function readMeta() {
  ensureLog();
  return JSON.parse(fs.readFileSync(META_FILE(), 'utf8'));
}

function writeMeta(meta) {
  fs.writeFileSync(META_FILE(), JSON.stringify(meta, null, 2));
}

function hashEntry(prevHash, entryWithoutHash) {
  const payload = JSON.stringify({ prevHash, ...entryWithoutHash });
  return crypto.createHash('sha256').update(payload).digest('hex');
}

function log(event) {
  ensureLog();
  const meta = readMeta();
  const base = {
    id: `evt-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    at: new Date().toISOString(),
    action: event.action || 'event',
    reason: event.reason || '',
    dataAccessed: event.dataAccessed || {},
    level: event.level || 'info',
    module: event.module || 'core'
  };
  const prevHash = meta.chainHead || 'GENESIS';
  const entryHash = hashEntry(prevHash, base);
  const entry = { ...base, prevHash, entryHash };
  fs.appendFileSync(LOG_FILE(), `${JSON.stringify(entry)}\n`);
  meta.chainHead = entryHash;
  meta.entries = (meta.entries || 0) + 1;
  meta.updatedAt = base.at;
  writeMeta(meta);
  return entry;
}

function readFeed({ limit = 200 } = {}) {
  ensureLog();
  const lines = fs.readFileSync(LOG_FILE(), 'utf8').split('\n').filter(Boolean);
  const items = lines
    .slice(-limit)
    .map((l) => {
      try {
        return JSON.parse(l);
      } catch {
        return null;
      }
    })
    .filter(Boolean)
    .reverse();
  return items;
}

function verifyChain() {
  ensureLog();
  const lines = fs.readFileSync(LOG_FILE(), 'utf8').split('\n').filter(Boolean);
  let prev = 'GENESIS';
  let checked = 0;
  for (const line of lines) {
    const entry = JSON.parse(line);
    const { entryHash, prevHash, ...rest } = entry;
    if (prevHash !== prev) return { ok: false, at: checked, reason: 'prevHash mismatch' };
    const expect = hashEntry(prevHash, rest);
    if (expect !== entryHash) return { ok: false, at: checked, reason: 'entryHash mismatch' };
    prev = entryHash;
    checked++;
  }
  return { ok: true, checked };
}

function exportLogs(destPath) {
  ensureLog();
  const feed = readFeed({ limit: 100000 });
  const payload = {
    exportedAt: new Date().toISOString(),
    chain: verifyChain(),
    capabilities: CAPABILITIES,
    dataFlows: DATA_FLOWS,
    schedules: listSchedules(),
    entries: feed
  };
  fs.writeFileSync(destPath, JSON.stringify(payload, null, 2));
  log({
    action: 'export_transparency_log',
    reason: 'User exported Transparency Center logs',
    dataAccessed: { destPath, entries: feed.length }
  });
  return destPath;
}

function listSchedules() {
  try {
    if (!fs.existsSync(SCHEDULE_FILE())) return [];
    return JSON.parse(fs.readFileSync(SCHEDULE_FILE(), 'utf8'));
  } catch {
    return [];
  }
}

function saveSchedules(jobs) {
  fs.mkdirSync(appDataDir(), { recursive: true });
  fs.writeFileSync(SCHEDULE_FILE(), JSON.stringify(jobs, null, 2));
  log({
    action: 'update_schedules',
    reason: 'Scheduled jobs list updated',
    dataAccessed: { jobs: jobs.map((j) => ({ id: j.id, nextRun: j.nextRun })) }
  });
  return jobs;
}

function upsertSchedule(job) {
  const jobs = listSchedules();
  const idx = jobs.findIndex((j) => j.id === job.id);
  if (idx >= 0) jobs[idx] = { ...jobs[idx], ...job };
  else jobs.push(job);
  return saveSchedules(jobs);
}

function explainAlert(finding) {
  return {
    title: finding.message || finding.code,
    plainEnglish: finding.reason || finding.message,
    evidence: finding.details || finding.dataAccessed || {},
    code: finding.code,
    severity: finding.severity,
    whatWeAccessed: finding.dataAccessed || finding.details || {},
    whatWeDidNotDo: [
      'Did not change any passwords',
      'Did not delete any files',
      'Did not revoke system permissions',
      'Did not contact your accounts'
    ],
    reversible: true
  };
}

const audit = { log };

module.exports = {
  CAPABILITIES,
  DATA_FLOWS,
  audit,
  log,
  readFeed,
  verifyChain,
  exportLogs,
  listSchedules,
  saveSchedules,
  upsertSchedule,
  explainAlert
};
