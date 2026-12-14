export const BRAND_NAME = "Concomitant Pascal";
export const BRAND_SHORT = "Pascal";
export const APP_VERSION = "2.5.10";
export const SITE_URL =
  process.env.NEXT_PUBLIC_SITE_URL?.replace(/\/+$/, "") || "https://drugsconcomitant.com";
/** When true (iOS/Android Capacitor build), suppresses web pricing/external purchase links (Apple 3.1.1). */
export const IS_NATIVE_SHELL = process.env.NEXT_PUBLIC_NATIVE_SHELL === "true";
