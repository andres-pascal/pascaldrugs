// Concomitant Pascal — Safe Offline-Ready App-Shell Service Worker (v2.24.3)
// Strictly 0% PHI: NEVER caches /api/ requests or POST payloads.
const CACHE_NAME = "pascal-shell-v2243";
const PRECACHE_URLS = [
  "/",
  "/manifest.webmanifest",
  "/icons/icon-192.png",
  "/icons/icon-512.png",
  "/icons/apple-touch-icon.png",
  "/pascal/pascal-welcome.jpg",
];

// Core static shell paths only (unbounded /interacciones/<slug> & /combinaciones/<slug> detail pages
// stay network-first without filling client CacheStorage as the cube scales past 1,000+ drugs).
const CACHEABLE_NAV_EXACT_PATHS = new Set([
  "/",
  "/interacciones",
  "/combinaciones",
  "/vacunas",
  "/guias",
  "/profesionales",
  "/aviso-clinico",
  "/privacidad",
]);

function isCacheableNavigationPath(pathname) {
  const normalized = pathname.length > 1 ? pathname.replace(/\/+$/, "") : pathname;
  return CACHEABLE_NAV_EXACT_PATHS.has(normalized);
}

self.addEventListener("install", (event) => {
  self.skipWaiting();
  event.waitUntil(
    caches
      .open(CACHE_NAME)
      .then((cache) => cache.addAll(PRECACHE_URLS).catch(() => undefined)),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((k) => k.startsWith("pascal-shell-") && k !== CACHE_NAME)
            .map((k) => caches.delete(k)),
        ),
      )
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith("/api/")) return;
  if (url.pathname === "/sw.js") return;

  // Navigation requests: network-first bypassing HTTP cache so deploys propagate immediately,
  // with offline cached shell fallback for pillbox & core educational pages.
  if (req.mode === "navigate") {
    event.respondWith(
      fetch(req, { cache: "no-cache" })
        .then((res) => {
          if (res.ok && isCacheableNavigationPath(url.pathname)) {
            const copy = res.clone();
            void caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return res;
        })
        .catch(() => caches.match(req).then((hit) => hit || caches.match("/"))),
    );
    return;
  }

  // Static Next.js immutable chunks, icons & self-hosted WASM/OCR/PDF binaries: stale-while-revalidate
  if (
    url.pathname.startsWith("/_next/static/") ||
    url.pathname.startsWith("/icons/") ||
    url.pathname.startsWith("/pascal/") ||
    url.pathname.startsWith("/wasm/") ||
    url.pathname.startsWith("/tesseract/") ||
    url.pathname.startsWith("/pdfjs/")
  ) {
    event.respondWith(
      caches.match(req).then((cached) => {
        const net = fetch(req)
          .then((res) => {
            if (res.ok) {
              const copy = res.clone();
              void caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
            }
            return res;
          })
          .catch(() => cached);
        return cached || net;
      }),
    );
  }
});

// Focus or reopen Pascal cleanly when the user taps a local medication reminder notification
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((clients) => {
      for (const client of clients) {
        if ("focus" in client) {
          return client.focus();
        }
      }
      if (self.clients.openWindow) {
        return self.clients.openWindow("/");
      }
      return undefined;
    }),
  );
});
