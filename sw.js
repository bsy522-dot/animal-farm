/* 동물농장 타이쿤 — Service Worker (cache-first) */
const CACHE_NAME = 'animal-farm-v4';   // 2026-09-26 머리글 잔손질 (v3: 09-24 폰 화면 수선) — HTML 까지 캐시 우선이라 번호를 올려야 폰이 새 화면을 받음

const PRECACHE_URLS = [
  './',
  './animal-farm.html',
  './hub-back.js',
  './manifest.json',
  './_assets/icons/icon-192.png',
  './_assets/icons/icon-512.png'
];

// Install: precache critical assets, then activate immediately
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => {
        // addAll fails atomically if any URL is missing — use individual add()
        // so an absent icon does not block install.
        return Promise.all(
          PRECACHE_URLS.map((url) =>
            cache.add(url).catch((err) => {
              console.warn('[SW] precache skip:', url, err.message);
            })
          )
        );
      })
      .then(() => self.skipWaiting())
  );
});

// Activate: drop old caches, take control of open clients
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) =>
        Promise.all(
          keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))
        )
      )
      .then(() => self.clients.claim())
  );
});

// Fetch: cache-first; fall back to network and cache same-origin GETs.
self.addEventListener('fetch', (event) => {
  const req = event.request;

  // Only handle GET requests
  if (req.method !== 'GET') return;

  const url = new URL(req.url);

  // Bypass cross-origin (CDN, analytics, etc.)
  if (url.origin !== self.location.origin) return;

  // Match sprites, html, json, css, js, png, webp, etc. — anything same-origin.
  event.respondWith(
    caches.match(req).then((cached) => {
      if (cached) return cached;

      return fetch(req)
        .then((response) => {
          // Only cache successful, basic responses
          if (
            !response ||
            response.status !== 200 ||
            response.type !== 'basic'
          ) {
            return response;
          }

          const clone = response.clone();
          caches.open(CACHE_NAME).then((cache) => {
            // Cache animal-farm.html, manifest, sprites/icons folder, etc.
            const path = url.pathname;
            const shouldCache =
              path.endsWith('.html') ||
              path.endsWith('.json') ||
              path.endsWith('.js') ||
              path.endsWith('.css') ||
              path.includes('/_assets/sprites/') ||
              path.includes('/_assets/icons/') ||
              path.endsWith('.png') ||
              path.endsWith('.webp') ||
              path.endsWith('.jpg');
            if (shouldCache) cache.put(req, clone);
          });

          return response;
        })
        .catch(() => {
          // Offline fallback: serve the main HTML if available
          if (req.mode === 'navigate') {
            return caches.match('./animal-farm.html');
          }
        });
    })
  );
});
