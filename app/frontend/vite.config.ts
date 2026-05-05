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
  },
})
