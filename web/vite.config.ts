import { defineConfig } from "vite";

// Im Entwicklungsmodus gehen /api-Aufrufe an `vitalog serve` (Port 8000).
export default defineConfig({
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8000",
    },
  },
  build: {
    outDir: "dist",
  },
});
