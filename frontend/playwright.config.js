import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  timeout: 120_000,
  workers: 1,
  reporter: [['list'], ['json', { outputFile: '../resultats/playwright-results.json' }]],
  use: {
    baseURL: process.env.BASE_URL || 'http://127.0.0.1:5173',
    viewport: { width: 1440, height: 900 },
    locale: 'fr-FR',
    // Chrome installé sur la machine (le navigateur Playwright n'a pas pu être téléchargé)
    launchOptions: process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {},
    permissions: ['clipboard-read', 'clipboard-write'],
  },
})
