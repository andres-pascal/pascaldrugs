/**
 * Session-scoped access token store for the temporarily locked Hospitalario module (0% PHI).
 * Strictly uses `sessionStorage` so closing the tab/browser automatically re-locks the module.
 * Never embeds the actual password in frontend source code — always validated server-side.
 */

import { hasHospitalLicenseAccess, loadStoredProLicense } from "./proLicense";

const HOSPITAL_SESSION_KEY = "pascal_hospital_access_key_v1";

export function getHospitalAccessKeyInSession(): string | null {
  if (typeof window === "undefined") return null;
  try {
    const val = window.sessionStorage.getItem(HOSPITAL_SESSION_KEY);
    return val && val.trim().length > 0 ? val.trim() : null;
  } catch {
    return null;
  }
}

export function isHospitalUnlockedInSession(): boolean {
  return Boolean(getHospitalAccessKeyInSession()) || hasHospitalLicenseAccess(loadStoredProLicense());
}

export function saveHospitalAccessKeyInSession(code: string): void {
  if (typeof window === "undefined") return;
  const clean = code.trim();
  if (!clean) return;
  try {
    window.sessionStorage.setItem(HOSPITAL_SESSION_KEY, clean);
  } catch {
    // Ignore restricted storage environments
  }
}

export function clearHospitalAccessKeyInSession(): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.removeItem(HOSPITAL_SESSION_KEY);
  } catch {
    // Ignore restricted storage environments
  }
}
