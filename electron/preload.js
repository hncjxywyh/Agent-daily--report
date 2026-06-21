const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('electronAPI', {
  selectDirectory: () => ipcRenderer.invoke('dialog:selectDirectory'),
  openInFolder: (path) => ipcRenderer.invoke('shell:openInFolder', path),
  platform: process.platform
})
