import { defineConfig } from '@playwright/test'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const repoRoot = path.resolve(__dirname, '..')
const venvPython = process.platform === 'win32'
  ? path.join(repoRoot, '.venv', 'Scripts', 'python.exe')
  : 'python'

const e2ePort = process.env.E2E_PORT || '18765'

export default defineConfig({
  testDir: './e2e',
  timeout: 45_000,
  retries: 0,
  use: {
    baseURL: `http://127.0.0.1:${e2ePort}`,
    headless: true,
    viewport: { width: 1280, height: 800 },
  },
  webServer: {
    command: `"${process.env.E2E_PYTHON || venvPython}" e2e/run_e2e_backend.py`,
    url: `http://127.0.0.1:${e2ePort}/api/health/`,
    timeout: 60_000,
    reuseExistingServer: false,
    env: {
      ...process.env,
      E2E_PORT: e2ePort,
    },
  },
})
