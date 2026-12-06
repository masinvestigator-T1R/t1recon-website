'use strict';

const path = require('path');
const os = require('os');
const fs = require('fs');

function homeDir() {
  return process.env.HOME || os.homedir();
}

function appDataDir() {
  const base =
    process.env.MAXAM_ENTERPRISE_DATA ||
    path.join(homeDir(), 'Library', 'Application Support', 'MaxamEnterprise');
  fs.mkdirSync(base, { recursive: true });
  return base;
}

function configPath() {
  return path.join(appDataDir(), 'assets.json');
}

function alertsPath() {
  return path.join(appDataDir(), 'alerts.json');
}

function hashesPath() {
  return path.join(appDataDir(), 'content-hashes.json');
}

function quarantineVaultPath() {
  const p = path.join(appDataDir(), 'quarantine-vault');
  fs.mkdirSync(p, { recursive: true });
  return p;
}

function quarantineIndexPath() {
  return path.join(appDataDir(), 'quarantine-index.json');
}

function scanBaselinePath() {
  return path.join(appDataDir(), 'file-baselines.json');
}

function defaultScanFolders() {
  const home = homeDir();
  return [
    path.join(home, 'Downloads'),
    path.join(home, 'Documents'),
    path.join(home, 'Desktop')
  ];
}

module.exports = {
  homeDir,
  appDataDir,
  configPath,
  alertsPath,
  hashesPath,
  quarantineVaultPath,
  quarantineIndexPath,
  scanBaselinePath,
  defaultScanFolders
};
