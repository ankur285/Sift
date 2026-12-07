import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // The FastAPI backend (later step) serves the built app and the /api routes on one port.
  server: { proxy: { "/api": "http://localhost:8000" } },
});
