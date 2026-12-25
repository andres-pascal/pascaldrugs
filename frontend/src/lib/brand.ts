import catalogMetrics from "@/data/catalogMetrics.json";

export const BRAND_NAME = "Concomitant Pascal";
export const BRAND_SHORT = "Pascal";
export const APP_VERSION = "2.49.0";
export const SITE_URL =
  process.env.NEXT_PUBLIC_SITE_URL?.replace(/\/+$/, "") || "https://drugsconcomitant.com";
/** When true (iOS/Android Capacitor build), suppresses web pricing/external purchase links (Apple 3.1.1). */
export const IS_NATIVE_SHELL = process.env.NEXT_PUBLIC_NATIVE_SHELL === "true";
/** Air-gapped Cloudflare Worker origin for instant 14-day no-card Pro trial issuance (web only · 0% PHI). */
export const LICENSE_ISSUER_URL = IS_NATIVE_SHELL
  ? ""
  : (process.env.NEXT_PUBLIC_LICENSE_ISSUER_URL?.replace(/\/+$/, "") ||
      "https://licencias.drugsconcomitant.com");

/** Single source of truth auto-generated from the backend Knowledge Cube via `wave_cli.py build-artifacts`. */
export const CATALOG_METRICS = catalogMetrics;
