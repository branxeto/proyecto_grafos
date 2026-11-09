import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// El frontend llama a /api/* y Vite lo redirige al backend FastAPI (uvicorn en :8000),
// así no hace falta habilitar CORS en la API.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
