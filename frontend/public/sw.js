// Concomitant Pascal — Safe Offline-Ready App-Shell Service Worker (v2.55.0)
// Strictly 0% PHI: NEVER caches /api/ requests, POST payloads, or query strings (e.g. /?meds=...).
const CACHE_NAME = "pascal-shell-v2550";
const STATIC_PRECACHE_URLS = [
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
  "/rapido",
  "/interacciones",
  "/combinaciones",
  "/vacunas",
  "/guias",
  "/grafo",
  "/profesionales",
  "/aviso-clinico",
  "/privacidad",
  "/terminos",
]);

function isCacheableNavigationPath(pathname) {
  const normalized = pathname.length > 1 ? pathname.replace(/\/+$/, "") : pathname;
  return CACHEABLE_NAV_EXACT_PATHS.has(normalized);
}

self.addEventListener("install", (event) => {
  self.skipWaiting();
  event.waitUntil(
    caches.open(CACHE_NAME).then(async (cache) => {
      const isWgsSubdomain = self.location.hostname.startsWith("wgs.");
      const urls = isWgsSubdomain ? STATIC_PRECACHE_URLS : ["/", ...STATIC_PRECACHE_URLS];
      await Promise.all(
        urls.map(async (u) => {
          try {
            const res = await fetch(u, { cache: "no-cache" });
            if (res.ok && !res.redirected) {
              await cache.put(u, res);
            }
          } catch {
            // Ignore offline install precache errors
          }
        }),
      );
    }),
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

  // Navigation requests: network-first bypassing HTTP cache so deploys propagate immediately.
  // 0% PHI Guardrail: NEVER cache URLs containing query strings (e.g. /?meds=...)!
  if (req.mode === "navigate") {
    event.respondWith(
      fetch(req, { cache: "no-cache" })
        .then((res) => {
          if (res.ok && !res.redirected && url.search === "" && isCacheableNavigationPath(url.pathname)) {
            const copy = res.clone();
            void caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return res;
        })
        .catch(async () => {
          const hit = (url.search === "" ? await caches.match(req) : undefined) || (await caches.match("/"));
          return (
            hit ||
            new Response("Sin conexión. Recarga cuando vuelvas a tener internet.", {
              status: 503,
              headers: { "Content-Type": "text/plain; charset=utf-8" },
            })
          );
        }),
    );
    return;
  }

  // Immutable content-hashed Next.js chunks: cache-first with safe offline fallback (never returns undefined)
  if (url.pathname.startsWith("/_next/static/")) {
    event.respondWith(
      caches.match(req).then((cached) => {
        if (cached) return cached;
        return fetch(req)
          .then((res) => {
            if (res.ok) {
              const copy = res.clone();
              void caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
            }
            return res;
          })
          .catch(() => new Response("", { status: 504 }));
      }),
    );
    return;
  }

  // Unhashed assets (/icons, /pascal, /wasm, /tesseract, /pdfjs): network-first so updates apply immediately
  if (
    url.pathname.startsWith("/icons/") ||
    url.pathname.startsWith("/pascal/") ||
    url.pathname.startsWith("/wasm/") ||
    url.pathname.startsWith("/tesseract/") ||
    url.pathname.startsWith("/pdfjs/")
  ) {
    event.respondWith(
      fetch(req)
        .then((res) => {
          if (res.ok) {
            const copy = res.clone();
            void caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return res;
        })
        .catch(async () => (await caches.match(req)) || new Response("", { status: 504 })),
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
