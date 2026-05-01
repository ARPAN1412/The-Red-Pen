function requireElectronBridge() {
  if (typeof window === 'undefined' || typeof window.api !== 'object' || window.api === null) {
    throw new Error('Electron IPC bridge is unavailable.')
  }

  return window.api
}

export const graderApi = {
  gradeEssay(essay) {
    return requireElectronBridge().gradeEssay(essay)
  },

  getHistory() {
    return requireElectronBridge().getHistory()
  },

  deleteHistory(id) {
    return requireElectronBridge().deleteHistory(id)
  },

  getHealth() {
    return requireElectronBridge().getHealth()
  },

  getSampleEssay() {
    return requireElectronBridge().getSampleEssay()
  },

  getProfile() {
    return requireElectronBridge().getProfile()
  },

  getProgress() {
    return requireElectronBridge().getProgress()
  }
}
