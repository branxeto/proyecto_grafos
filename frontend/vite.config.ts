import react from '@vitejs/plugin-react'
import { defineConfig, searchForWorkspaceRoot } from 'vite'

// El frontend llama a /api/* y Vite lo redirige al backend FastAPI (uvicorn en :8000),
// así no hace falta habilitar CORS en la API. Timeout de 60 s: un cálculo en vivo del OP
// puede tardar ~20 s (OP_TIME_LIMIT_S) más la construcción del modelo.
// fs.allow: con VITE_USE_MOCKS=true, lib/api.ts importa los mocks de ../data/mock/op.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    fs: {
      allow: [searchForWorkspaceRoot(process.cwd()), '../data/mock/op'],
    },
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        timeout: 60_000,
        proxyTimeout: 60_000,
      },
    },
  },
})
