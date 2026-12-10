import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  root: "frontend",
  build: { outDir: "../static/react", emptyOutDir: true, assetsDir: "assets" },
  server: { port: 5173 },
});
