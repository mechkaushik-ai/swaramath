import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The workbench talks to `swaramath serve` on this machine only; /api is proxied to it.
const api = { target: 'http://127.0.0.1:8000', rewrite: (p: string) => p.replace(/^\/api/, '') }

export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': api } },
  preview: { proxy: { '/api': api } },
})
