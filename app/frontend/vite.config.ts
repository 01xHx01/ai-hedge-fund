import react from '@vitejs/plugin-react'
import path from 'path'
import { defineConfig } from 'vite'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    // Must bind to 0.0.0.0 for Docker container access (Pitfall 1)
    host: "0.0.0.0",
    port: 5173,
    proxy: {
      // MCP server endpoint
      "/mcp": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      // Backend route prefixes (from app/backend/routes/__init__.py)
      "/hedge-fund": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      "/api-keys": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      "/flows": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      "/storage": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      "/ollama": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      "/language-models": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      "/health": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      "/ping": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
})
