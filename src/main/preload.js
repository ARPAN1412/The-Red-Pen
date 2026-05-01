const { contextBridge, ipcRenderer } = require('electron/renderer')

contextBridge.exposeInMainWorld('api', {
  gradeEssay: (essay) => ipcRenderer.invoke('grade-essay', essay),
  getHistory: () => ipcRenderer.invoke('get-history'),
  deleteHistory: (id) => ipcRenderer.invoke('delete-history', id),
  getHealth: () => ipcRenderer.invoke('get-health'),
  getSampleEssay: () => ipcRenderer.invoke('get-sample-essay'),
  getProfile: () => ipcRenderer.invoke('get-profile'),
  getProgress: () => ipcRenderer.invoke('get-progress')
})
