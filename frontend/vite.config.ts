import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      // Adresse des Dashboards, z. B. NOUS_API=https://... npm run dev
      '/api': { target: process.env.NOUS_API ?? 'http://localhost:8000', changeOrigin: true }
    }
  }
})