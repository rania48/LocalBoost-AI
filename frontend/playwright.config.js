import { defineConfig } from '@playwright/test'
import Module from 'node:module'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

// Les scénarios sont rangés dans ../tests/e2e : on leur donne accès aux dépendances du frontend.
const here = path.dirname(fileURLToPath(import.meta.url))
process.env.NODE_PATH = [path.join(here, 'node_modules'), process.env.NODE_PATH].filter(Boolean).join(path.delimiter)
Module._initPaths()

export default defineConfig({
  testDir: '../tests/e2e',
  timeout: 120_000,
  workers: 1,
  reporter: [['list'], ['json', { outputFile: path.join(here, '../resultats/playwright-results.json') }]],
  use: {
    baseURL: process.env.BASE_URL || 'http://127.0.0.1:5173',
    viewport: { width: 1920, height: 1080 },
    locale: 'fr-FR',
    // Chrome installé sur la machine (le navigateur Playwright n'a pas pu être téléchargé)
    launchOptions: process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {},
    permissions: ['clipboard-read', 'clipboard-write'],
  },
})
