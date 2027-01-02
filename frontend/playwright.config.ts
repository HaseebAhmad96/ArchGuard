import { defineConfig } from '@playwright/test'
export default defineConfig({
  testDir: './browser',
  outputDir: '../.cache/playwright',
  timeout: 40000,
  use: { baseURL: 'http://127.0.0.1:5173', channel: process.env.BROWSER_CHANNEL || 'msedge' },
  webServer: {
    command: 'npm run dev -- --host 127.0.0.1',
    url: 'http://127.0.0.1:5173',
    reuseExistingServer: true,
  },
})
