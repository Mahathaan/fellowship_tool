import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { VitePWA } from "vite-plugin-pwa";

// Built assets live under Frappe's /assets; the app itself is served at
// /fellowship by www/fellowship.html (written by postbuild.mjs).
export default defineConfig({
  base: "/assets/fellowship_tool/frontend/",
  plugins: [
    react(),
    tailwindcss(),
    VitePWA({
      // Registered manually in main.tsx through a Frappe endpoint that sets
      // Service-Worker-Allowed, so the SW can control /fellowship.
      injectRegister: null,
      manifest: {
        name: "Nyaaya Samvidhaan Fellowship",
        short_name: "Nyaaya",
        description: "Field companion for Samvidhaan Fellows",
        start_url: "/fellowship",
        scope: "/fellowship",
        display: "standalone",
        background_color: "#f2f7f6",
        theme_color: "#1c806f",
        icons: [
          { src: "/assets/fellowship_tool/frontend/icon-192.png", sizes: "192x192", type: "image/png" },
          { src: "/assets/fellowship_tool/frontend/icon-512.png", sizes: "512x512", type: "image/png" },
          { src: "/assets/fellowship_tool/frontend/icon-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
        ],
      },
      workbox: {
        // The SW is served through /api/method (see pwa.service_worker), so the
        // workbox runtime cannot be a sibling file — inline it.
        inlineWorkboxRuntime: true,
        // App shell HTML carries a per-session CSRF token, so never cache-first it.
        navigateFallback: null,
        globPatterns: ["**/*.{js,css,png,svg,webmanifest}"],
        runtimeCaching: [
          {
            urlPattern: ({ request }) => request.mode === "navigate",
            handler: "NetworkFirst",
            options: { cacheName: "shell", networkTimeoutSeconds: 5 },
          },
        ],
      },
    }),
  ],
  build: {
    outDir: "../fellowship_tool/public/frontend",
    emptyOutDir: true,
  },
  server: {
    proxy: {
      "/api": "http://samvidhaan.localhost:8000",
      "/files": "http://samvidhaan.localhost:8000",
    },
  },
});
