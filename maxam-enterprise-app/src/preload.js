'use strict';

const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('maxam', {
  getState: () => ipcRenderer.invoke('app:getState'),
  quickScan: () => ipcRenderer.invoke('scan:quick'),
  fullCheck: () => ipcRenderer.invoke('scan:full'),
  getGate360: () => ipcRenderer.invoke('gate360:get'),
  saveAssets: (assets) => ipcRenderer.invoke('assets:save', assets),
  analyzeUrl: (url) => ipcRenderer.invoke('phishing:url', url),
  analyzeEml: (filePath) => ipcRenderer.invoke('phishing:eml', filePath),
  listQuarantine: () => ipcRenderer.invoke('quarantine:list'),
  quarantineAdd: (payload) => ipcRenderer.invoke('quarantine:add', payload),
  quarantineRestore: (id) => ipcRenderer.invoke('quarantine:restore', id),
  transparencyFeed: () => ipcRenderer.invoke('transparency:feed'),
  transparencyExport: () => ipcRenderer.invoke('transparency:export'),
  explain: (finding) => ipcRenderer.invoke('transparency:explain', finding),
  getHealth: () => ipcRenderer.invoke('health:get'),
  runSelfTest: () => ipcRenderer.invoke('health:selftest'),
  getRecommendation: (code) => ipcRenderer.invoke('recommendation:get', code),
  splashDone: () => ipcRenderer.invoke('splash:done'),
  onScanUpdated: (cb) => ipcRenderer.on('scan:updated', (_e, data) => cb(data)),
  onRealtime: (cb) => ipcRenderer.on('realtime:event', (_e, data) => cb(data))
});
