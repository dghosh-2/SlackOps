import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The dashboard polls the backend API. In dev we proxy `/api` to the FastAPI
// server (default :8000). If you change API_PORT, update this target.
const API_TARGET = "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: false,
    proxy: {
      "/api": {
        target: API_TARGET,
        changeOrigin: true,
      },
    },
  },
});
