import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { dirname, join } from 'node:path'

const __dirname = dirname(fileURLToPath(import.meta.url))
const projectRoot = join(__dirname, '..')
const rawArgs = process.argv.slice(2)

if (rawArgs.length === 0) {
  console.error('Usage: node scripts/run-python.mjs <script-or-module> [args...]')
  process.exit(1)
}

const pythonCandidates =
  process.platform === 'win32'
    ? [
        join(projectRoot, '.venv-ml', 'Scripts', 'python.exe'),
        join(projectRoot, '.venv', 'Scripts', 'python.exe')
      ]
    : [
        join(projectRoot, '.venv-ml', 'bin', 'python'),
        join(projectRoot, '.venv', 'bin', 'python')
      ]

const pythonCommand = pythonCandidates.find((candidate) => existsSync(candidate)) || 'python'

const child = spawn(pythonCommand, rawArgs, {
  cwd: projectRoot,
  stdio: 'inherit',
  env: process.env
})

child.on('exit', (code, signal) => {
  if (signal) {
    process.kill(process.pid, signal)
    return
  }

  process.exit(code ?? 0)
})
