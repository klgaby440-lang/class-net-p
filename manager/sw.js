/* ClassInk Manager PWA · cache statique uniquement, aucune donnée d’établissement */
"use strict";
const CACHE_PREFIX = "manager-pwa-shell-";
const CACHE_NAME = CACHE_PREFIX + "v2";
const APP_BASE = new URL("./", self.location.href);
const SHELL_URL = APP_BASE.href;
const INDEX_URL = new URL("index.html", APP_BASE).href;
const OFFLINE_URL = new URL("offline.html", APP_BASE).href;
const ICON_URL = new URL("pwa-icon.svg", APP_BASE).href;
const ICON_192_URL = new URL("pwa-icon-192.png", APP_BASE).href;
const ICON_512_URL = new URL("pwa-icon-512.png", APP_BASE).href;
const BRAND_LOGO_URL = new URL("../assets/classink-logo.svg", APP_BASE).href;
const CRYPT_LOGO_URL = new URL("../assets/crypt-logo.svg", APP_BASE).href;
const STATIC_ASSETS = [SHELL_URL, INDEX_URL, OFFLINE_URL, ICON_URL, ICON_192_URL, ICON_512_URL, BRAND_LOGO_URL, CRYPT_LOGO_URL];

self.addEventListener("install", event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE_NAME);
    await cache.addAll(STATIC_ASSETS);
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys
      .filter(key => key.startsWith(CACHE_PREFIX) && key !== CACHE_NAME)
      .map(key => caches.delete(key)));
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", event => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname === "/api" || url.pathname.startsWith("/api/")) return;
  if (!url.pathname.startsWith(APP_BASE.pathname)) return;

  if (request.mode === "navigate") {
    event.respondWith((async () => {
      try {
        // Les documents sont toujours récupérés frais et ne sont jamais ajoutés au cache runtime.
        return await fetch(request, { cache: "no-store" });
      } catch (error) {
        const cache = await caches.open(CACHE_NAME);
        return (await cache.match(OFFLINE_URL)) || new Response(
          "Connexion Internet requise pour accéder à ClassInk Manager.",
          { status: 503, headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" } }
        );
      }
    })());
    return;
  }

  // Les icônes ont été préchargées à l'installation : lecture seule, sans écriture runtime.
  if ([ICON_URL, ICON_192_URL, ICON_512_URL].includes(url.href)) {
    event.respondWith((async () => {
      const cache = await caches.open(CACHE_NAME);
      return (await cache.match(request)) || fetch(request);
    })());
  }
});
