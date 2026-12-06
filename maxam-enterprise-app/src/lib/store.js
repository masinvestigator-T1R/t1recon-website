'use strict';

const fs = require('fs');
const path = require('path');
const {
  configPath,
  alertsPath,
  hashesPath,
  quarantineIndexPath,
  scanBaselinePath,
  appDataDir
} = require('./paths');

function readJson(file, fallback) {
  try {
    if (!fs.existsSync(file)) return structuredClone(fallback);
    return JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch {
    return structuredClone(fallback);
  }
}

function writeJson(file, data) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const tmp = `${file}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(data, null, 2));
  fs.renameSync(tmp, file);
}

function loadDefaultAssets() {
  const defaults = require('../config/default-assets.json');
  return structuredClone(defaults);
}

function loadAssets() {
  const file = configPath();
  if (!fs.existsSync(file)) {
    const defaults = loadDefaultAssets();
    writeJson(file, defaults);
    return defaults;
  }
  return readJson(file, loadDefaultAssets());
}

function saveAssets(assets) {
  writeJson(configPath(), assets);
  return assets;
}

function loadAlerts() {
  return readJson(alertsPath(), []);
}

function appendAlert(alert) {
  const list = loadAlerts();
  list.unshift({
    id: `alert-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    at: new Date().toISOString(),
    ...alert
  });
  writeJson(alertsPath(), list.slice(0, 500));
  return list[0];
}

function loadHashes() {
  return readJson(hashesPath(), {});
}

function saveHashes(map) {
  writeJson(hashesPath(), map);
}

function loadQuarantineIndex() {
  return readJson(quarantineIndexPath(), []);
}

function saveQuarantineIndex(list) {
  writeJson(quarantineIndexPath(), list);
}

function loadBaselines() {
  return readJson(scanBaselinePath(), {});
}

function saveBaselines(map) {
  writeJson(scanBaselinePath(), map);
}

module.exports = {
  appDataDir,
  loadDefaultAssets,
  loadAssets,
  saveAssets,
  loadAlerts,
  appendAlert,
  loadHashes,
  saveHashes,
  loadQuarantineIndex,
  saveQuarantineIndex,
  loadBaselines,
  saveBaselines,
  readJson,
  writeJson
};
