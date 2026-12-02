import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In dev, /api is proxied to the FastAPI backend so no CORS setup is needed locally.
// In production set VITE_API_URL to the deployed backend (e.g. https://rido-api.onrender.com).
const proxy = { "/api": { target: "http://127.0.0.1:8000", changeOrigin: true } };

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy,
  },
  // `npm run build && npm run preview`: the fast production version, same address.
  preview: { port: 5173, proxy },
});
