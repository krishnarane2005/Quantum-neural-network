import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  esbuild: {
    loader: "jsx",
    include: /src\/.*\.jsx?$/,
  },
  optimizeDeps: {
    esbuild: {
      loader: { ".js": "jsx" },
    },
  },
  server: {
    port: 3000,
    open: true,
    proxy: {
      "/predict": "http://localhost:8000",
      "/logs": "http://localhost:8000",
      "/stats": "http://localhost:8000",
      "/trend": "http://localhost:8000",
      "/health": "http://localhost:8000",
      "/ws": {
        target: "ws://localhost:8000",
        ws: true,
      },
    },
  },
});
