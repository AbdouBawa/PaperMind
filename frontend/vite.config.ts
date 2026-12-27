import { fileURLToPath } from "node:url";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import type { Plugin } from "vite";
import { defineConfig } from "vitest/config";

// Das Backend läuft in der Entwicklung auf Port 8001. Alle Aufrufe unter /api
// gehen über diesen Proxy, deshalb braucht das Backend keine CORS-Freigaben.
const BACKEND_URL = process.env.PAPERMIND_BACKEND_URL ?? "http://127.0.0.1:8001";

/**
 * Der Entwicklungsserver bleibt auf diesem Rechner. Offen im Netz (vite --host) leitete er fremde Anfragen so weiter,
 * dass das Backend sie für lokale hielte. Fürs Heimnetz liefert das Backend die gebaute Oberfläche selbst (docs/betrieb.md).
 */
const localOnly: Plugin = {
  name: "papermind-nur-lokal",
  configResolved({ server, preview }) {
    for (const { host } of [server, preview]) {
      if (host !== "127.0.0.1") throw new Error("Vite nur auf 127.0.0.1 starten. Fürs Heimnetz: npm start -- heimnetz");
    }
  },
};

export default defineConfig({
  plugins: [react(), tailwindcss(), localOnly],
  resolve: { alias: { "@": fileURLToPath(new URL("src", import.meta.url)) } },
  server: {
    host: "127.0.0.1",
    port: 5174,
    strictPort: true,
    proxy: {
      "/api": { target: BACKEND_URL, changeOrigin: false },
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: "./src/test/setup.ts",
    css: false,
  },
});
