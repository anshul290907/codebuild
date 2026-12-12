import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          maplibre: ['maplibre-gl'],
          charts: ['recharts'],
          motion: ['framer-motion'],
          three: ['three'],
          globe: ['react-globe.gl'],
        },
      },
    },
  },
})
