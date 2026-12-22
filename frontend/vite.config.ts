import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, '.', 'PPI_')
  return {
    plugins: [react()],
    server: { proxy: { '/api': env.PPI_API_PROXY || 'http://127.0.0.1:8000' } },
    build: {
      rollupOptions: {
        output: {
          manualChunks: {
            react: ['react', 'react-dom', 'react-router-dom'],
            cytoscape: ['cytoscape', 'react-cytoscapejs'],
          },
        },
      },
    },
  }
})
