/**
 * Safe static export helper for Capacitor iOS/Android builds (`npm run build:capacitor`).
 * Temporarily moves Next.js API route proxy (`src/app/api`) aside during `output: "export"`
 * because Capacitor native shells call `NEXT_PUBLIC_API_BASE` directly over HTTPS with CORS,
 * then unconditionally restores `src/app/api` in `finally`.
 */

import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";

const frontendDir = path.resolve(import.meta.dirname, "..");
const apiDir = path.join(frontendDir, "src", "app", "api");
const backupDir = path.join(frontendDir, ".cap-api-route-backup");

let moved = false;
try {
  if (fs.existsSync(apiDir)) {
    fs.renameSync(apiDir, backupDir);
    moved = true;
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
    process.exit(res.status ?? 1);
  }
} finally {
  if (moved && fs.existsSync(backupDir) && !fs.existsSync(apiDir)) {
    fs.renameSync(backupDir, apiDir);
  }
}
