import type { NextConfig } from "next";

const isCapacitorBuild = process.env.NEXT_BUILD_TARGET === "capacitor";

const nextConfig: NextConfig = {
  // Dual output target:
  // - Default (Web / Docker VPS): "standalone" with full Edge CDN & security headers.
  // - Native Capacitor (iOS / Android): "export" static bundle inside `frontend/out` (Apple Guideline 4.2).
  output: isCapacitorBuild ? "export" : "standalone",
  ...(isCapacitorBuild ? { trailingSlash: true } : { cacheMaxMemorySize: 20 * 1024 * 1024 }),
  images: {
    unoptimized: true,
  },
  webpack: (config) => {
    config.resolve = config.resolve || {};
    config.resolve.alias = {
      ...(config.resolve.alias || {}),
      canvas: false,
    };
    return config;
  },
  ...(!isCapacitorBuild
    ? {
        async headers() {
          const seoEdgeCache = [
            {
              key: "Cache-Control",
              value: "public, max-age=3600, s-maxage=86400, stale-while-revalidate=604800",
            },
          ];
          const staticAssetCache = [
            {
              key: "Cache-Control",
              value: "public, max-age=604800, s-maxage=2592000, stale-while-revalidate=86400",
            },
          ];
          return [
            // Base security headers + safe default cache (placed FIRST so specific routes below override Cache-Control)
            {
              source: "/(.*)",
              headers: [
                { key: "Cache-Control", value: "public, max-age=0, must-revalidate" },
                { key: "X-Content-Type-Options", value: "nosniff" },
                { key: "X-Frame-Options", value: "DENY" },
                { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
                { key: "Permissions-Policy", value: "camera=(self), microphone=(), geolocation=()" },
              ],
            },
            // Static / ISR SEO & institutional pages: offload traffic to Cloudflare Edge CDN
            { source: "/interacciones/:path*", headers: seoEdgeCache },
            { source: "/combinaciones/:path*", headers: seoEdgeCache },
            { source: "/guias/:path*", headers: seoEdgeCache },
            { source: "/en/guidelines/:path*", headers: seoEdgeCache },
            { source: "/pt/diretrizes/:path*", headers: seoEdgeCache },
            { source: "/vacunas", headers: seoEdgeCache },
            { source: "/grafo", headers: seoEdgeCache },
            { source: "/profesionales", headers: seoEdgeCache },
            { source: "/aviso-clinico", headers: seoEdgeCache },
            { source: "/privacidad", headers: seoEdgeCache },
            { source: "/terminos", headers: seoEdgeCache },
            // Heavy client-side OCR/WASM/PDF binaries & images: cache aggressively at edge & browser
            { source: "/tesseract/:path*", headers: staticAssetCache },
            { source: "/pdfjs/:path*", headers: staticAssetCache },
            { source: "/wasm/:path*", headers: staticAssetCache },
            { source: "/icons/:path*", headers: staticAssetCache },
            { source: "/pascal/:path*", headers: staticAssetCache },
            // Hashed Next.js chunks: immutable 1 year
            {
              source: "/_next/static/:path*",
              headers: [
                { key: "Cache-Control", value: "public, max-age=31536000, immutable" },
              ],
            },
            // Service Worker, PWA manifest & Universal Links AASA: always fresh + strict JSON MIME for Apple
            {
              source: "/.well-known/apple-app-site-association",
              headers: [
                { key: "Content-Type", value: "application/json" },
                { key: "Cache-Control", value: "public, max-age=3600" },
              ],
            },
            {
              source: "/sw.js",
              headers: [
                { key: "Cache-Control", value: "no-cache, no-store, must-revalidate" },
                { key: "Service-Worker-Allowed", value: "/" },
              ],
            },
            {
              source: "/manifest.webmanifest",
              headers: [
                { key: "Cache-Control", value: "no-cache, no-store, must-revalidate" },
              ],
            },
          ];
        },
      }
    : {}),
};

export default nextConfig;
