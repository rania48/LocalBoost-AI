import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Le frontend appelle uniquement /api : en développement, Vite relaie vers le backend FastAPI (même origine).
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true, proxy: { '/api': 'http://127.0.0.1:8000', '/docs': 'http://127.0.0.1:8000', '/openapi.json': 'http://127.0.0.1:8000', '/static': 'http://127.0.0.1:8000' } },
  preview: { port: 5173, strictPort: true, proxy: { '/api': 'http://127.0.0.1:8000' } },
})
