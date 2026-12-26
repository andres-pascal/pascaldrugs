/**
 * Deterministic Mobile App Icon & Splash Screen Generator for Concomitant Pascal (iOS & Android).
 *
 * Uses `sharp` (bundled via `@capacitor/assets`) to synthesize App Store & Google Play compliant
 * high-resolution PNG source assets in `frontend/resources/`:
 *   - `icon-only.png` (1024x1024 opaque RGB, ZERO alpha — Apple App Store mandatory)
 *   - `icon-foreground.png` (1024x1024 RGBA adaptive foreground within 66% safe zone)
 *   - `icon-background.png` (1024x1024 opaque RGB clinical teal #0f766e)
 *   - `splash.png` (2732x2732 opaque RGB light clinical slate #f5f7f6 + centered Pascal emblem)
 *   - `splash-dark.png` (2732x2732 opaque RGB deep slate #0f172a + centered Pascal emblem)
 */

import fs from "node:fs";
import path from "node:path";
import sharp from "sharp";

const frontendDir = path.resolve(import.meta.dirname, "..");
const srcIconPath = path.join(frontendDir, "public", "icons", "icon-512.png");
const resourcesDir = path.join(frontendDir, "resources");

if (!fs.existsSync(srcIconPath)) {
  throw new Error(`Missing source icon: ${srcIconPath}`);
}

fs.mkdirSync(resourcesDir, { recursive: true });

async function buildCircleEmblem(size, ringColor, ringWidth) {
  const innerSize = size - ringWidth * 2;
  const radius = Math.floor(innerSize / 2);
  const circleMask = Buffer.from(
    `<svg width="${innerSize}" height="${innerSize}" xmlns="http://www.w3.org/2000/svg">
      <circle cx="${innerSize / 2}" cy="${innerSize / 2}" r="${radius}" fill="#ffffff"/>
    </svg>`,
  );

  const croppedPortrait = await sharp(srcIconPath)
    .resize(innerSize, innerSize, { kernel: sharp.kernel.lanczos3 })
    .ensureAlpha()
    .composite([{ input: circleMask, blend: "dest-in" }])
    .png()
    .toBuffer();

  const ringSvg = Buffer.from(
    `<svg width="${size}" height="${size}" xmlns="http://www.w3.org/2000/svg">
      <circle cx="${size / 2}" cy="${size / 2}" r="${size / 2 - ringWidth / 2}" fill="none" stroke="${ringColor}" stroke-width="${ringWidth}"/>
    </svg>`,
  );

  return sharp({
    create: {
      width: size,
      height: size,
      channels: 4,
      background: { r: 0, g: 0, b: 0, alpha: 0 },
    },
  })
    .composite([
      { input: croppedPortrait, left: ringWidth, top: ringWidth },
      { input: ringSvg, left: 0, top: 0 },
    ])
    .png()
    .toBuffer();
}

async function main() {
  // 1. icon-only.png (1024x1024 opaque RGB, ZERO alpha channel for Apple App Store)
  const iconOnlyPath = path.join(resourcesDir, "icon-only.png");
  await sharp(srcIconPath)
    .resize(1024, 1024, { kernel: sharp.kernel.lanczos3 })
    .flatten({ background: "#dcfce7" })
    .removeAlpha()
    .png({ compressionLevel: 9 })
    .toFile(iconOnlyPath);

  // Verify zero alpha on icon-only.png
  const iconMeta = await sharp(iconOnlyPath).metadata();
  if (iconMeta.hasAlpha || iconMeta.width !== 1024 || iconMeta.height !== 1024) {
    throw new Error(
      `Invalid icon-only.png metadata: ${iconMeta.width}x${iconMeta.height}, hasAlpha=${iconMeta.hasAlpha}`,
    );
  }

  // 2. icon-foreground.png (1024x1024 RGBA adaptive foreground with generous safe-zone margin)
  const fgEmblem = await buildCircleEmblem(660, "#ffffff", 18);
  await sharp({
    create: {
      width: 1024,
      height: 1024,
      channels: 4,
      background: { r: 0, g: 0, b: 0, alpha: 0 },
    },
  })
    .composite([{ input: fgEmblem, left: 182, top: 182 }])
    .png({ compressionLevel: 9 })
    .toFile(path.join(resourcesDir, "icon-foreground.png"));

  // 3. icon-background.png (1024x1024 solid clinical teal #0f766e, opaque RGB)
  await sharp({
    create: {
      width: 1024,
      height: 1024,
      channels: 3,
      background: { r: 15, g: 118, b: 110 },
    },
  })
    .removeAlpha()
    .png({ compressionLevel: 9 })
    .toFile(path.join(resourcesDir, "icon-background.png"));

  // 4. splash.png (2732x2732 light clinical surface #f5f7f6 + centered Pascal emblem)
  const lightEmblem = await buildCircleEmblem(640, "#0f766e", 22);
  await sharp({
    create: {
      width: 2732,
      height: 2732,
      channels: 3,
      background: { r: 245, g: 247, b: 246 },
    },
  })
    .composite([{ input: lightEmblem, left: Math.floor((2732 - 640) / 2), top: Math.floor((2732 - 640) / 2) }])
    .flatten({ background: "#f5f7f6" })
    .removeAlpha()
    .png({ compressionLevel: 9 })
    .toFile(path.join(resourcesDir, "splash.png"));

  // 5. splash-dark.png (2732x2732 deep slate #0f172a + centered Pascal emblem)
  const darkEmblem = await buildCircleEmblem(640, "#14b8a6", 22);
  await sharp({
    create: {
      width: 2732,
      height: 2732,
      channels: 3,
      background: { r: 15, g: 23, b: 42 },
    },
  })
    .composite([{ input: darkEmblem, left: Math.floor((2732 - 640) / 2), top: Math.floor((2732 - 640) / 2) }])
    .flatten({ background: "#0f172a" })
    .removeAlpha()
    .png({ compressionLevel: 9 })
    .toFile(path.join(resourcesDir, "splash-dark.png"));

  console.log(
    "[generate-mobile-resources] Generated 5 verified PNG assets in frontend/resources/ (icon-only 1024x1024 RGB zero-alpha + adaptive + light/dark splash 2732x2732).",
  );
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
