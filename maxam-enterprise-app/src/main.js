'use strict';

const path = require('path');
const fs = require('fs');
const {
  app,
  BrowserWindow,
  ipcMain,
  Notification,
  Tray,
  nativeImage,
  Menu,
  shell,
  dialog
} = require('electron');

const { loadAssets, saveAssets, loadAlerts, appendAlert } = require('./lib/store');
const { audit, readFeed, verifyChain, exportLogs, listSchedules, CAPABILITIES, DATA_FLOWS, explainAlert } = require('./lib/transparency');
const { getNetworkState } = require('./lib/network');
const { runQuickProtectionScan, runFullCheck, startRealtimeMonitors } = require('./services/engine');
const { listQuarantine, quarantineFile, restoreQuarantined } = require('./modules/quarantine');
const { analyzeUrl, analyzeEmlFile } = require('./modules/anti-phishing');
const { build360Gate } = require('./modules/gate360');
const { installLaunchAgent, loadHealth, runSelfTests, statusPath } = require('./sentinel/sentinel');
const { connectorStatus } = require('./connectors');
const { getRecommendation } = require('./config/recommendations');
const { appDataDir } = require('./lib/paths');

let mainWindow = null;
let tray = null;
let stopMonitors = null;
let splashDone = false;

const MOCK = process.argv.includes('--mock') || process.env.MAXAM_MOCK === '1';

function brandIcon() {
  const jpg = path.join(__dirname, 'assets', 'maxam-enterprise-icon-1024.jpg');
  const svg = path.join(__dirname, 'assets', 'brand-mark.svg');
  if (fs.existsSync(jpg)) return nativeImage.createFromPath(jpg);
  return nativeImage.createEmpty();
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 860,
    minWidth: 1024,
    minHeight: 700,
    title: 'Maxam Enterprise',
    backgroundColor: '#0B1220',
    show: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false
    }
  });

  mainWindow.loadFile(path.join(__dirname, 'renderer', 'index.html'));
  mainWindow.once('ready-to-show', () => {
    mainWindow.show();
  });
}

function createTray() {
  const img = brandIcon();
  const trayImg = img.isEmpty() ? nativeImage.createEmpty() : img.resize({ width: 18, height: 18 });
  tray = new Tray(trayImg);
  tray.setToolTip('Maxam Enterprise');
  tray.setContextMenu(
    Menu.buildFromTemplate([
      {
        label: 'Open Maxam Enterprise',
        click: () => (mainWindow ? mainWindow.show() : createWindow())
      },
      {
        label: 'Quick Scan',
        click: () => runQuickAndNotify()
      },
      { type: 'separator' },
      { label: 'Quit', click: () => app.quit() }
    ])
  );
}

function notify(title, body) {
  if (Notification.isSupported()) {
    new Notification({ title, body }).show();
  }
  audit.log({ action: 'notification', reason: title, dataAccessed: { body }, module: 'app' });
}

async function runQuickAndNotify() {
  const result = await runQuickProtectionScan({ mock: MOCK });
  if (result.overall === 'threat') {
    notify('Maxam Enterprise', 'Critical protection findings — open the dashboard');
  }
  if (mainWindow) mainWindow.webContents.send('scan:updated', result);
  return result;
}

function ensureSentinelInstalled() {
  const marker = path.join(appDataDir(), 'sentinel', 'installed.json');
  if (fs.existsSync(marker)) return loadHealth();
  try {
    const scriptPath = path.join(__dirname, 'sentinel', 'sentinel.js');
    const result = installLaunchAgent({ nodeBin: process.execPath, scriptPath });
    // Also start a local daemon child for non-mac / first-run proof
    require('child_process').spawn(process.execPath, [scriptPath, '--daemon', MOCK ? '--mock' : ''], {
      detached: true,
      stdio: 'ignore'
    }).unref();
    fs.writeFileSync(marker, JSON.stringify({ at: new Date().toISOString(), ...result }, null, 2));
    notify('Maxam Sentinel', 'Background protection installed and started automatically');
  } catch (err) {
    audit.log({
      action: 'sentinel_install_error',
      reason: err.message,
      module: 'sentinel',
      level: 'alert'
    });
  }
  return loadHealth();
}

function registerIpc() {
  ipcMain.handle('app:getState', async () => {
    const assets = loadAssets();
    return {
      assets,
      alerts: loadAlerts().slice(0, 100),
      network: getNetworkState(),
      health: loadHealth(),
      quarantine: listQuarantine(),
      schedules: listSchedules(),
      capabilities: CAPABILITIES,
      dataFlows: DATA_FLOWS,
      connectors: connectorStatus(assets),
      transparency: readFeed({ limit: 100 }),
      chain: verifyChain(),
      mock: MOCK || assets.mockMode,
      brandIcon: 'assets/brand-mark.svg'
    };
  });

  ipcMain.handle('scan:quick', async () => runQuickAndNotify());
  ipcMain.handle('scan:full', async () => {
    const result = await runFullCheck({ mock: MOCK });
    if (result.overall === 'threat') notify('Maxam Enterprise', 'Full Check found threats');
    if (mainWindow) mainWindow.webContents.send('scan:updated', result);
    return result;
  });

  ipcMain.handle('gate360:get', async () => build360Gate({ mock: MOCK || loadAssets().mockMode }));
  ipcMain.handle('assets:save', async (_e, assets) => {
    audit.log({ action: 'assets_saved', reason: 'User edited asset registry', dataAccessed: { keys: Object.keys(assets) } });
    return saveAssets(assets);
  });
  ipcMain.handle('phishing:url', async (_e, url) => analyzeUrl(url, { mock: MOCK }));
  ipcMain.handle('phishing:eml', async (_e, filePath) => analyzeEmlFile(filePath));
  ipcMain.handle('quarantine:list', async () => listQuarantine());
  ipcMain.handle('quarantine:add', async (_e, payload) => {
    const { sourcePath, reason, findingCode } = payload;
    return quarantineFile(sourcePath, { confirmed: true, reason, findingCode });
  });
  ipcMain.handle('quarantine:restore', async (_e, id) => restoreQuarantined(id));
  ipcMain.handle('transparency:feed', async () => readFeed({ limit: 300 }));
  ipcMain.handle('transparency:export', async () => {
    const dest = path.join(app.getPath('downloads'), `maxam-transparency-${Date.now()}.json`);
    exportLogs(dest);
    return dest;
  });
  ipcMain.handle('transparency:explain', async (_e, finding) => explainAlert(finding));
  ipcMain.handle('health:get', async () => loadHealth());
  ipcMain.handle('health:selftest', async () => runSelfTests({ mock: MOCK }));
  ipcMain.handle('recommendation:get', async (_e, code) => getRecommendation(code));
  ipcMain.handle('splash:done', async () => {
    splashDone = true;
    return true;
  });
}

app.whenReady().then(async () => {
  audit.log({
    action: 'app_launch',
    reason: 'Maxam Enterprise started',
    dataAccessed: { platform: process.platform, mock: MOCK }
  });

  registerIpc();
  ensureSentinelInstalled();
  createWindow();
  createTray();

  // Auto quick scan at launch
  setTimeout(() => {
    runQuickAndNotify().catch((err) => {
      audit.log({ action: 'launch_scan_error', reason: err.message, module: 'engine' });
    });
  }, 1200);

  // Scheduled recheck
  const assets = loadAssets();
  const every = Math.max(5, assets.recheckIntervalMinutes || 15) * 60 * 1000;
  setInterval(() => {
    runQuickAndNotify().catch(() => {});
  }, every);

  stopMonitors = startRealtimeMonitors((evt) => {
    appendAlert({
      module: evt.module || 'realtime',
      severity: 'warning',
      message: `Realtime: ${evt.type}`,
      details: evt
    });
    notify('Maxam Enterprise', `Realtime monitor: ${evt.type}`);
    if (mainWindow) mainWindow.webContents.send('realtime:event', evt);
  });

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  // Keep tray / sentinel; on macOS don't quit
  if (process.platform !== 'darwin') {
    if (stopMonitors) stopMonitors();
    app.quit();
  }
});
