import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In dev (npm run dev) proxy API + WebSocket to the backend on :8000.
// In Docker, nginx does the same (see nginx.conf).
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://localhost:8000",
      "/ws": { target: "ws://localhost:8000", ws: true },
    },
  },
});
