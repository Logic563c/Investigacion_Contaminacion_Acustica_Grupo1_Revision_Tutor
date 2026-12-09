import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// El navegador solo habla con Vite (mismo origen); Vite reenvía /api al backend. Así la cookie del investigador y el
// token CSRF funcionan sin CORS. En Docker API_PROXY_TARGET=http://api:8000; fuera de Docker, el backend local.
const destino = process.env.API_PROXY_TARGET || 'http://127.0.0.1:8000'
const proxy = { '/api': { target: destino, changeOrigin: false } }
const host = process.env.VITE_BIND || '127.0.0.1'

export default defineConfig({
  plugins: [react()],
  server: { host, port: 5173, strictPort: true, proxy },
  preview: { host, port: 4173, strictPort: true, proxy },
})
