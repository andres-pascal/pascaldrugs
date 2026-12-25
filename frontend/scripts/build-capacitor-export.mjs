/**
 * Safe static export helper + Post-Build Store Governance Audit for Capacitor iOS/Android
 * (`npm run build:capacitor` · v2.54.0).
 *
 * 1. Temporarily moves Next.js API route proxy (`src/app/api`) aside during `output: "export"`
 *    because Capacitor native shells call `NEXT_PUBLIC_API_BASE` directly over HTTPS with CORS.
 * 2. Temporarily sets `dynamicParams = false` on SEO ISR pages (`/interacciones/[slug]` and
 *    `/combinaciones/[slug]`) ONLY during static export (Next.js 15 forbids `dynamicParams: true`
 *    under `output: "export"`), restoring the exact web SEO source files unconditionally in `finally`.
 * 3. Runs `next build` with `NEXT_BUILD_TARGET=capacitor` & `NEXT_PUBLIC_NATIVE_SHELL=true`.
 * 4. Removes web-only commercial route `/profesionales` from `frontend/out/` (Apple Guideline 3.1.1).
 * 5. Audits the generated `frontend/out/` bundle automatically (Apple 3.1.1 + 2.1 + 4.2 + `.well-known`).
 * 6. NEVER calls `process.exit()` inside `try` so `finally` ALWAYS restores `src/app/api` on Windows/macOS/Linux!
 */

import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";

const frontendDir = path.resolve(import.meta.dirname, "..");
const apiDir = path.join(frontendDir, "src", "app", "api");
const backupDir = path.join(frontendDir, ".cap-api-route-backup");
const outDir = path.join(frontendDir, "out");

const dynamicParamPages = [
  path.join(frontendDir, "src", "app", "combinaciones", "[slug]", "page.tsx"),
  path.join(frontendDir, "src", "app", "interacciones", "[slug]", "page.tsx"),
];

function stripWebOnlyCommercialRoutes() {
  // Apple Guideline 3.1.1: never ship B2B/Pro web pricing route inside the native iOS/Android bundle
  const toRemove = [
    path.join(outDir, "profesionales"),
    path.join(outDir, "profesionales.html"),
    path.join(outDir, "profesionales.txt"),
  ];
  for (const target of toRemove) {
    if (fs.existsSync(target)) {
      fs.rmSync(target, { recursive: true, force: true });
    }
  }
}

function verifyCapacitorOutBundle() {
  const requiredFiles = [
    path.join(outDir, "index.html"),
    path.join(outDir, "rapido", "index.html"),
    path.join(outDir, "terminos", "index.html"),
    path.join(outDir, "privacidad", "index.html"),
    path.join(outDir, "aviso-clinico", "index.html"),
    path.join(outDir, ".well-known", "apple-app-site-association"),
    path.join(outDir, ".well-known", "assetlinks.json"),
  ];
  for (const rf of requiredFiles) {
    if (!fs.existsSync(rf)) {
      throw new Error(`Capacitor export audit FAILED: missing required artifact ${rf}`);
    }
  }
  if (fs.existsSync(path.join(outDir, "api"))) {
    throw new Error("Capacitor export audit FAILED: server-only /api directory leaked into out/");
  }
  if (fs.existsSync(path.join(outDir, "profesionales"))) {
    throw new Error("Capacitor export audit FAILED (Apple 3.1.1): web-only /profesionales leaked into out/");
  }

  // Verify AASA & assetlinks parse as valid JSON
  const aasa = JSON.parse(
    fs.readFileSync(path.join(outDir, ".well-known", "apple-app-site-association"), "utf-8"),
  );
  if (!aasa?.applinks?.details?.length) {
    throw new Error("Capacitor export audit FAILED: invalid apple-app-site-association JSON");
  }
  const assetlinks = JSON.parse(
    fs.readFileSync(path.join(outDir, ".well-known", "assetlinks.json"), "utf-8"),
  );
  if (!Array.isArray(assetlinks) || assetlinks.length === 0) {
    throw new Error("Capacitor export audit FAILED: invalid assetlinks.json");
  }

  // Strict Apple Guideline 3.1.1 + 2.1 HTML scan across all core & legal native routes
  const pagesToAudit = [
    "index.html",
    path.join("rapido", "index.html"),
    path.join("terminos", "index.html"),
    path.join("privacidad", "index.html"),
    path.join("aviso-clinico", "index.html"),
  ];
  const forbiddenNativePatterns = [
    /Activar prueba gratis de 14 d/i,
    /Solicitar licencia Pro/i,
    /Solicitar Prueba Pro/i,
    /Ver planes Fundador/i,
    /mailto:soporte@drugsconcomitant\.com/i,
    /mailto:contacto@drugsconcomitant\.com/i,
    /licencias\.drugsconcomitant\.com/i,
    /Las suscripciones profesionales en dispositivos m/i,
  ];
  for (const rel of pagesToAudit) {
    const htmlPath = path.join(outDir, rel);
    const html = fs.readFileSync(htmlPath, "utf-8");
    for (const pat of forbiddenNativePatterns) {
      if (pat.test(html)) {
        throw new Error(
          `Capacitor export audit FAILED (Apple 3.1.1/2.1): pattern ${pat} found in out/${rel}`,
        );
      }
    }
  }

  const htmlCount = fs
    .readdirSync(outDir, { recursive: true })
    .filter((f) => typeof f === "string" && f.endsWith(".html")).length;
  console.log(
    `[build:capacitor] Audit PASSED 100% (Apple 3.1.1 + 2.1 + 4.2 + Deep Links .well-known · ${htmlCount} static HTML files in frontend/out/)`,
  );
}

// Auto-recover if a previous interrupted run left `.cap-api-route-backup` behind
if (fs.existsSync(backupDir) && !fs.existsSync(apiDir)) {
  fs.renameSync(backupDir, apiDir);
}

let movedApi = false;
let failedExitCode = 0;
const originalPageContents = new Map();

try {
  if (fs.existsSync(apiDir)) {
    fs.renameSync(apiDir, backupDir);
    movedApi = true;
  }
  for (const pagePath of dynamicParamPages) {
    if (fs.existsSync(pagePath)) {
      const orig = fs.readFileSync(pagePath, "utf-8");
      if (orig.includes("export const dynamicParams = true;")) {
        originalPageContents.set(pagePath, orig);
        fs.writeFileSync(
          pagePath,
          orig.replace("export const dynamicParams = true;", "export const dynamicParams = false;"),
          "utf-8",
        );
      }
    }
  }

  const res = spawnSync("npx", ["next", "build"], {
    cwd: frontendDir,
    stdio: "inherit",
    shell: true,
    env: {
      ...process.env,
      NEXT_BUILD_TARGET: "capacitor",
      NEXT_PUBLIC_NATIVE_SHELL: "true",
      NEXT_PUBLIC_API_BASE:
        process.env.NEXT_PUBLIC_API_BASE || "https://drugsconcomitant.com/api/v1",
      NEXT_PUBLIC_SITE_URL:
        process.env.NEXT_PUBLIC_SITE_URL || "https://drugsconcomitant.com",
    },
  });
  if (res.status !== 0) {
    failedExitCode = res.status ?? 1;
  } else {
    stripWebOnlyCommercialRoutes();
    verifyCapacitorOutBundle();
  }
} catch (err) {
  console.error(err);
  failedExitCode = 1;
} finally {
  for (const [pagePath, orig] of originalPageContents.entries()) {
    fs.writeFileSync(pagePath, orig, "utf-8");
  }
  if (movedApi && fs.existsSync(backupDir) && !fs.existsSync(apiDir)) {
    fs.renameSync(backupDir, apiDir);
  }
}

if (failedExitCode !== 0) {
  process.exit(failedExitCode);
}
