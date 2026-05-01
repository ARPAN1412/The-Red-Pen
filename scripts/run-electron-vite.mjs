import { spawn } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { dirname, join } from 'node:path'

const __dirname = dirname(fileURLToPath(import.meta.url))
const projectRoot = join(__dirname, '..')
const electronViteCli = join(projectRoot, 'node_modules', 'electron-vite', 'bin', 'electron-vite.js')
const electronBinary = process.platform === 'win32'
  ? join(projectRoot, 'node_modules', 'electron', 'dist', 'electron.exe')
  : join(projectRoot, 'node_modules', 'electron', 'dist', 'electron')

const rawArgs = process.argv.slice(2)
const command = rawArgs[0] || 'dev'

const env = { ...process.env }
delete env.ELECTRON_RUN_AS_NODE

const child =
  command === 'preview'
    ? spawn(electronBinary, ['.'], {
        cwd: projectRoot,
        env,
        stdio: 'inherit'
      })
    : spawn(process.execPath, [electronViteCli, ...rawArgs], {
        cwd: projectRoot,
        env,
        stdio: 'inherit'
      })

child.on('exit', (code, signal) => {
  if (signal) {
    process.kill(process.pid, signal)
    return
  }

  process.exit(code ?? 0)
})
