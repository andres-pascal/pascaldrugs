export const BRAND_NAME = "Concomitant Pascal";
export const BRAND_SHORT = "Pascal";
export const APP_VERSION = "2.11.0";
export const SITE_URL =
  process.env.NEXT_PUBLIC_SITE_URL?.replace(/\/+$/, "") || "https://drugsconcomitant.com";
/** When true (iOS/Android Capacitor build), suppresses web pricing/external purchase links (Apple 3.1.1). */
export const IS_NATIVE_SHELL = process.env.NEXT_PUBLIC_NATIVE_SHELL === "true";

/** Single source of truth for curated Knowledge Cube coverage metrics across UI, SEO & legal notices. */
export const CATALOG_METRICS = {
  inns: 570,
  medications: 529,
  supplements: 41,
  combos: 166,
  ddis: 572,
  cpicDrugs: 54,
  cpicGenes: 18,
  guidelines: 13,
  vaccines: 15,
  vaccinePrograms: 10,
  labExams: 17,
  posologyCurated: 300,
  countries: 34,
  reviewedIso: "2026-12-15",
} as const;
