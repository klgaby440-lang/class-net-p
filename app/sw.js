/* ClassInk App PWA · application shell only */
"use strict";
const CACHE_PREFIX = "app-pwa-shell-";
const CACHE_NAME = CACHE_PREFIX + "v1";
const APP_BASE = new URL("./", self.location.href);
const SHELL_URL = APP_BASE.href;
const INDEX_URL = new URL("index.html", APP_BASE).href;
const OFFLINE_URL = new URL("offline.html", APP_BASE).href;
const ICON_URL = new URL("pwa-icon.svg", APP_BASE).href;
const BRAND_LOGO_URL = new URL("../assets/classink-logo.svg", APP_BASE).href;
const CRYPT_LOGO_URL = new URL("../assets/crypt-logo.svg", APP_BASE).href;
const STATIC_ASSETS = [SHELL_URL, INDEX_URL, OFFLINE_URL, ICON_URL, BRAND_LOGO_URL, CRYPT_LOGO_URL];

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
        const response = await fetch(request);
        // Cache only the static app entry point; query-string URLs are never stored.
        if (response && response.ok && !url.search) {
          const cache = await caches.open(CACHE_NAME);
          await cache.put(SHELL_URL, response.clone());
        }
        return response;
      } catch (error) {
        const cache = await caches.open(CACHE_NAME);
        return (await cache.match(SHELL_URL)) ||
          (await cache.match(INDEX_URL)) ||
          (await cache.match(OFFLINE_URL)) ||
          new Response("Ouvrez ClassInk App une première fois avec une connexion Internet.", {
            status: 503,
            headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store" }
          });
    })());
    return;
  }

  // Only the two public app shells are allowed to use a shell cache. Private
  // interfaces expose no school data to this worker and do not cache runtime fetches.
  if (true && (url.href === ICON_URL || url.href === BRAND_LOGO_URL || url.href === CRYPT_LOGO_URL)) {
    event.respondWith((async () => {
      const cache = await caches.open(CACHE_NAME);
      const cached = await cache.match(request);
      if (cached) return cached;
      try {
        const response = await fetch(request);
        if (response && response.ok) await cache.put(request, response.clone());
        return response;
      } catch (error) {
        return new Response("", { status: 504 });
      }
    })());
  }
});
