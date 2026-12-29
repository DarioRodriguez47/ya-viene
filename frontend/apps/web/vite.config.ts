import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Same origin in every environment: the edge proxy in production, this one in development.
const proxy = {
  "/api": { target: process.env.API_TARGET ?? "http://localhost:4791", ws: true },
};

export default defineConfig({
  plugins: [react()],
  server: { proxy },
  preview: { proxy },
});
