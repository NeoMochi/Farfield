import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development the UI runs on Vite (port 5173) and forwards /api to the
// Python backend, so the browser only ever talks to one address.
const backend = `http://127.0.0.1:${process.env.FARFIELD_PORT ?? "8420"}`;

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": { target: backend, ws: true, changeOrigin: true },
    },
  },
});
