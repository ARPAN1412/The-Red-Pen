import * as electron from 'electron/main'
import { spawn } from 'node:child_process'
import { appendFileSync, existsSync, mkdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const { app, BrowserWindow, dialog, ipcMain } = electron
const __dirname = dirname(fileURLToPath(import.meta.url))
const APP_ROOT = join(__dirname, '../..')
const RENDERER_URL = process.env.ELECTRON_RENDERER_URL
const RENDERER_DIST = join(APP_ROOT, 'dist')
const SERVER_URL = 'http://127.0.0.1:5050'

let mainWindow = null
let pyServer = null

function writeStartupLog(message) {
  try {
    const baseDir = app.isReady() ? app.getPath('userData') : APP_ROOT
    mkdirSync(baseDir, { recursive: true })
    appendFileSync(join(baseDir, 'startup.log'), `${new Date().toISOString()} ${message}\n`)
  } catch {
    // Logging should never block startup.
  }
}

function resolveServerLaunch() {
  if (app.isPackaged) {
    // In packaged mode, use the PyInstaller-built standalone exe.
    // This exe bundles Python + all dependencies, so it works on any PC.
    const serverExe = join(process.resourcesPath, 'server_bin', 'app.exe')

    writeStartupLog(`[resolveServerLaunch] packaged mode, exe: ${serverExe}, exists: ${existsSync(serverExe)}`)

    if (!existsSync(serverExe)) {
      writeStartupLog(`[resolveServerLaunch] ERROR: server exe not found at ${serverExe}`)
      throw new Error(
        `Python server executable not found at:\n${serverExe}\n\n` +
          'The installer may be incomplete. Please re-download and reinstall the application.'
      )
    }

    return {
      command: serverExe,
      args: [],
      cwd: join(process.resourcesPath, 'server_bin')
    }
  }

  // Dev mode: use local venv python to run server/app.py directly.
  const localPythonCandidates =
    process.platform === 'win32'
      ? [
          join(APP_ROOT, '.venv-ml', 'Scripts', 'python.exe'),
          join(APP_ROOT, '.venv', 'Scripts', 'python.exe')
        ]
      : [
          join(APP_ROOT, '.venv-ml', 'bin', 'python'),
          join(APP_ROOT, '.venv', 'bin', 'python')
        ]

  const localPython = localPythonCandidates.find((candidate) => existsSync(candidate))

  return {
    command:
      process.env.ESSAY_GRADER_PYTHON_CMD ||
      localPython ||
      'python',
    args: [join(APP_ROOT, 'server', 'app.py')],
    cwd: join(APP_ROOT, 'server')
  }
}

function resolveServerEnv() {
  const userDataPath = app.getPath('userData')
  const modelPath = app.isPackaged
    ? join(process.resourcesPath, 'models', 'essay_grader_models.pkl')
    : join(APP_ROOT, 'models', 'essay_grader_models.pkl')
  const samplePath = app.isPackaged
    ? join(process.resourcesPath, 'training', 'data', 'essay_training_processed.csv')
    : join(APP_ROOT, 'training', 'data', 'essay_training_processed.csv')

  return {
    ...process.env,
    ESSAY_GRADER_DB_PATH: join(userDataPath, 'essays.db'),
    ESSAY_GRADER_MODEL_PATH: modelPath,
    ESSAY_GRADER_SAMPLE_PATH: samplePath
  }
}

async function isServerHealthy() {
  try {
    const response = await fetch(`${SERVER_URL}/health`, {
      signal: AbortSignal.timeout(1000)
    })
    return response.ok
  } catch {
    return false
  }
}

async function waitForServer(timeoutMs = 15000) {
  const startedAt = Date.now()
  while (Date.now() - startedAt < timeoutMs) {
    if (await isServerHealthy()) {
      return true
    }
    await new Promise((resolve) => setTimeout(resolve, 400))
  }
  return false
}

function startPythonServer() {
  if (pyServer) {
    return
  }

  const launch = resolveServerLaunch()
  writeStartupLog(`[startPythonServer] command: ${launch.command}`)
  writeStartupLog(`[startPythonServer] args: ${JSON.stringify(launch.args)}`)
  writeStartupLog(`[startPythonServer] cwd: ${launch.cwd}`)

  pyServer = spawn(launch.command, launch.args, {
    cwd: launch.cwd,
    env: resolveServerEnv(),
    stdio: 'pipe',
    windowsHide: true
  })

  pyServer.stdout.on('data', (chunk) => {
    const message = chunk.toString().trim()
    console.log(`[Python] ${message}`)
    writeStartupLog(`[Python] ${message}`)
  })

  pyServer.stderr.on('data', (chunk) => {
    const message = chunk.toString().trim()
    console.error(`[Python ERR] ${message}`)
    writeStartupLog(`[Python ERR] ${message}`)
  })

  pyServer.on('error', (error) => {
    const message = `[Python SPAWN ERROR] ${error.message}`
    console.error(message)
    writeStartupLog(message)
    pyServer = null
  })

  pyServer.on('exit', (code, signal) => {
    const message = `[Python] exited with code=${code ?? 'null'} signal=${signal ?? 'null'}`
    console.log(message)
    writeStartupLog(message)
    pyServer = null
  })
}

async function ensurePythonServer() {
  if (await isServerHealthy()) {
    return
  }

  startPythonServer()

  const healthy = await waitForServer(app.isPackaged ? 90000 : 15000)
  if (!healthy) {
    const logPath = join(app.getPath('userData'), 'startup.log')
    throw new Error(
      `Python grading server failed to start on ${SERVER_URL}\n\n` +
        `Check the startup log for details:\n${logPath}`
    )
  }
}

async function invokeJson(pathname, options = {}) {
  const response = await fetch(`${SERVER_URL}${pathname}`, options)
  const payload = await response.json().catch(() => ({}))

  if (!response.ok) {
    throw new Error(payload.error || payload.message || 'Backend request failed')
  }

  return payload
}

async function createWindow() {
  await ensurePythonServer()

  mainWindow = new BrowserWindow({
    width: 1220,
    height: 820,
    minWidth: 980,
    minHeight: 680,
    backgroundColor: '#f2ede3',
    title: 'The Red Pen',
    webPreferences: {
      preload: join(__dirname, '../preload/preload.mjs'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false
    }
  })

  if (RENDERER_URL) {
    await mainWindow.loadURL(RENDERER_URL)
  } else {
    await mainWindow.loadFile(join(RENDERER_DIST, 'index.html'))
  }
}

function stopPythonServer() {
  if (pyServer) {
    pyServer.kill()
    pyServer = null
  }
}

ipcMain.handle('grade-essay', async (_event, essay) =>
  invokeJson('/grade', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ essay })
  })
)

ipcMain.handle('get-history', async () => invokeJson('/history'))

ipcMain.handle('delete-history', async (_event, id) =>
  invokeJson(`/history/${id}`, {
    method: 'DELETE'
  })
)

ipcMain.handle('get-health', async () => invokeJson('/health'))

ipcMain.handle('get-sample-essay', async () => invokeJson('/sample'))

ipcMain.handle('get-profile', async () => invokeJson('/profile'))

ipcMain.handle('get-progress', async () => invokeJson('/progress'))

app.whenReady().then(async () => {
  writeStartupLog('Electron app ready.')
  await createWindow()

  app.on('activate', async () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      await createWindow()
    }
  })
}).catch((error) => {
  const message = error?.stack || error?.message || String(error)
  writeStartupLog(`[StartupError] ${message}`)
  try {
    dialog.showErrorBox('The Red Pen Startup Error', message)
  } catch {
    // Ignore dialog failures in headless/crash scenarios.
  }
  app.exit(1)
})

app.on('before-quit', stopPythonServer)

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit()
  }
})
