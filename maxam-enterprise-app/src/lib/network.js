'use strict';

/**
 * Offline-tolerant network layer.
 * Users never see raw connection errors — calm offline/cached states only.
 */

const fs = require('fs');
const path = require('path');
const { appDataDir } = require('./paths');
const { audit } = require('./transparency');

const CACHE_FILE = () => path.join(appDataDir(), 'network-cache.json');
const STATE_FILE = () => path.join(appDataDir(), 'network-state.json');

function loadJson(file, fallback) {
  try {
    if (!fs.existsSync(file)) return structuredClone(fallback);
    return JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch {
    return structuredClone(fallback);
  }
}

function saveJson(file, data) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const tmp = `${file}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(data, null, 2));
  fs.renameSync(tmp, file);
}

function getNetworkState() {
  return loadJson(STATE_FILE(), {
    online: true,
    lastOnlineAt: null,
    lastOfflineAt: null,
    lastErrorClass: null
  });
}

function setNetworkState(patch) {
  const cur = getNetworkState();
  const next = { ...cur, ...patch };
  saveJson(STATE_FILE(), next);
  return next;
}

function cacheGet(key) {
  const cache = loadJson(CACHE_FILE(), {});
  return cache[key] || null;
}

function cacheSet(key, value, meta = {}) {
  const cache = loadJson(CACHE_FILE(), {});
  cache[key] = {
    value,
    cachedAt: new Date().toISOString(),
    ...meta
  };
  saveJson(CACHE_FILE(), cache);
  return cache[key];
}

function ageLabel(iso) {
  if (!iso) return 'unknown age';
  const ms = Date.now() - new Date(iso).getTime();
  if (ms < 60000) return 'just now';
  if (ms < 3600000) return `${Math.floor(ms / 60000)}m ago`;
  if (ms < 86400000) return `${Math.floor(ms / 3600000)}h ago`;
  return `${Math.floor(ms / 86400000)}d ago`;
}

function classifyNetworkError(err) {
  const msg = String(err && err.message ? err.message : err || '');
  if (/abort|timeout/i.test(msg)) return 'timeout';
  if (/ENOTFOUND|EAI_AGAIN|DNS/i.test(msg)) return 'dns';
  if (/ECONNREFUSED|ECONNRESET|EHOSTUNREACH|ENETUNREACH|network/i.test(msg)) return 'offline';
  if (/certificate|TLS|SSL/i.test(msg)) return 'tls';
  return 'unavailable';
}

async function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

/**
 * Fetch with retries, backoff, cache, and calm offline fallback.
 * Never throws raw network errors to callers for UX — returns { ok, offline, cached, ... }.
 */
async function resilientFetch(url, options = {}) {
  const {
    purpose = 'network lookup',
    cacheKey = url,
    timeoutMs = 8000,
    retries = 2,
    method = 'GET',
    headers = {},
    body,
    parse = 'json',
    sendSummary = 'request metadata only'
  } = options;

  audit.log({
    action: 'network_request',
    reason: purpose,
    dataAccessed: { destination: url, method, sent: sendSummary, neverSends: 'file contents or passwords' },
    level: 'info'
  });

  let lastErr = null;
  for (let attempt = 0; attempt <= retries; attempt++) {
    const controller = new AbortController();
    const t = setTimeout(() => controller.abort(), timeoutMs);
    try {
      const res = await fetch(url, {
        method,
        headers,
        body,
        signal: controller.signal
      });
      clearTimeout(t);
      let value;
      if (parse === 'text') value = await res.text();
      else if (parse === 'buffer') value = Buffer.from(await res.arrayBuffer());
      else value = await res.json();

      setNetworkState({ online: true, lastOnlineAt: new Date().toISOString(), lastErrorClass: null });
      const cached = cacheSet(cacheKey, { status: res.status, ok: res.ok, value }, { purpose, url });
      return {
        ok: res.ok,
        status: res.status,
        value,
        offline: false,
        cached: false,
        cachedAt: cached.cachedAt,
        source: 'live'
      };
    } catch (err) {
      clearTimeout(t);
      lastErr = err;
      if (attempt < retries) await sleep(300 * 2 ** attempt);
    }
  }

  const errClass = classifyNetworkError(lastErr);
  setNetworkState({
    online: false,
    lastOfflineAt: new Date().toISOString(),
    lastErrorClass: errClass
  });

  const hit = cacheGet(cacheKey);
  if (hit) {
    audit.log({
      action: 'network_cache_hit',
      reason: `Offline — using cached result for: ${purpose}`,
      dataAccessed: { cacheKey, cachedAt: hit.cachedAt, age: ageLabel(hit.cachedAt) },
      level: 'info'
    });
    return {
      ok: true,
      offline: true,
      cached: true,
      cachedAt: hit.cachedAt,
      age: ageLabel(hit.cachedAt),
      statusLabel: `Offline, using cached data (${ageLabel(hit.cachedAt)})`,
      value: hit.value?.value ?? hit.value,
      status: hit.value?.status,
      source: 'cache'
    };
  }

  audit.log({
    action: 'network_offline',
    reason: `Offline — no cache for: ${purpose}`,
    dataAccessed: { destination: url, errorClass: errClass },
    level: 'info'
  });

  return {
    ok: false,
    offline: true,
    cached: false,
    statusLabel: 'Offline, using local checks only',
    errorClass: errClass,
    source: 'none'
  };
}

function offlineResult(purpose, cachedKey) {
  const hit = cachedKey ? cacheGet(cachedKey) : null;
  if (hit) {
    return {
      ok: true,
      offline: true,
      cached: true,
      cachedAt: hit.cachedAt,
      age: ageLabel(hit.cachedAt),
      statusLabel: `Offline, using cached data (${ageLabel(hit.cachedAt)})`,
      value: hit.value?.value ?? hit.value,
      source: 'cache'
    };
  }
  return {
    ok: false,
    offline: true,
    cached: false,
    statusLabel: 'Offline, using local checks only',
    purpose,
    source: 'none'
  };
}

module.exports = {
  resilientFetch,
  cacheGet,
  cacheSet,
  ageLabel,
  getNetworkState,
  setNetworkState,
  classifyNetworkError,
  offlineResult
};
