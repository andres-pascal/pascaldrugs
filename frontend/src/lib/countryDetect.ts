/**
 * 100% client-side, 0%-PHI passive country inference (IANA timezone + browser locale).
 * Zero geolocation prompts, zero network/IP lookups, zero server storage.
 */

export const COUNTRY_PREF_STORAGE_KEY = "pascal_country_pref_v1";

const SUPPORTED_ISO2 = new Set([
  "ES", "CL", "MX", "CO", "AR", "PE", "EC", "UY", "BO", "PY", "VE",
  "CR", "PA", "DO", "GT", "SV", "HN", "NI", "CU", "PR", "BR", "US",
  "PT", "GB", "CA", "AU", "FR", "DE", "IT", "IN", "PH", "ZA", "JP", "CN",
]);

const TIMEZONE_TO_ISO2: Record<string, string> = {
  "Europe/Madrid": "ES",
  "Atlantic/Canary": "ES",
  "Africa/Ceuta": "ES",
  "Europe/Lisbon": "PT",
  "Atlantic/Madeira": "PT",
  "Atlantic/Azores": "PT",
  "Europe/London": "GB",
  "Europe/Paris": "FR",
  "Europe/Berlin": "DE",
  "Europe/Rome": "IT",
  "America/Santiago": "CL",
  "Pacific/Easter": "CL",
  "America/Punta_Arenas": "CL",
  "America/Mexico_City": "MX",
  "America/Monterrey": "MX",
  "America/Cancun": "MX",
  "America/Merida": "MX",
  "America/Tijuana": "MX",
  "America/Hermosillo": "MX",
  "America/Chihuahua": "MX",
  "America/Mazatlan": "MX",
  "America/Bogota": "CO",
  "America/Buenos_Aires": "AR",
  "America/Argentina/Buenos_Aires": "AR",
  "America/Argentina/Cordoba": "AR",
  "America/Argentina/Mendoza": "AR",
  "America/Argentina/Salta": "AR",
  "America/Argentina/Tucuman": "AR",
  "America/Argentina/Rosario": "AR",
  "America/Lima": "PE",
  "America/Guayaquil": "EC",
  "Pacific/Galapagos": "EC",
  "America/Montevideo": "UY",
  "America/La_Paz": "BO",
  "America/Asuncion": "PY",
  "America/Caracas": "VE",
  "America/Costa_Rica": "CR",
  "America/Panama": "PA",
  "America/Santo_Domingo": "DO",
  "America/Guatemala": "GT",
  "America/El_Salvador": "SV",
  "America/Tegucigalpa": "HN",
  "America/Managua": "NI",
  "America/Havana": "CU",
  "America/Puerto_Rico": "PR",
  "America/Sao_Paulo": "BR",
  "America/Fortaleza": "BR",
  "America/Recife": "BR",
  "America/Bahia": "BR",
  "America/Manaus": "BR",
  "America/Belem": "BR",
  "America/New_York": "US",
  "America/Chicago": "US",
  "America/Denver": "US",
  "America/Los_Angeles": "US",
  "America/Phoenix": "US",
  "America/Toronto": "CA",
  "America/Vancouver": "CA",
  "America/Edmonton": "CA",
  "America/Montreal": "CA",
  "Australia/Sydney": "AU",
  "Australia/Melbourne": "AU",
  "Australia/Brisbane": "AU",
  "Australia/Perth": "AU",
  "Asia/Kolkata": "IN",
  "Asia/Calcutta": "IN",
  "Asia/Manila": "PH",
  "Africa/Johannesburg": "ZA",
  "Asia/Tokyo": "JP",
  "Asia/Shanghai": "CN",
};

export interface CountryDetectionResult {
  iso2: string;
  source: "saved" | "timezone" | "locale" | "default";
}

export function detectInitialCountry(): CountryDetectionResult {
  if (typeof window === "undefined") {
    return { iso2: "CL", source: "default" };
  }

  // 1. User's explicit previous choice in localStorage (device-local only)
  try {
    const saved = window.localStorage.getItem(COUNTRY_PREF_STORAGE_KEY);
    if (saved && SUPPORTED_ISO2.has(saved.toUpperCase())) {
      return { iso2: saved.toUpperCase(), source: "saved" };
    }
  } catch {
    // Ignore storage access errors
  }

  // 2. Passive IANA timezone match (zero permissions, zero network)
  try {
    const tz = Intl.DateTimeFormat().resolvedOptions().timeZone;
    if (tz) {
      if (TIMEZONE_TO_ISO2[tz]) {
        return { iso2: TIMEZONE_TO_ISO2[tz], source: "timezone" };
      }
      if (tz.startsWith("America/Argentina/")) {
        return { iso2: "AR", source: "timezone" };
      }
    }
  } catch {
    // Ignore Intl errors
  }

  // 3. Passive browser language region subtag (e.g. es-ES, es-MX, es-CO)
  try {
    const langs = Array.isArray(navigator.languages) && navigator.languages.length > 0
      ? navigator.languages
      : navigator.language
        ? [navigator.language]
        : [];
    for (const lang of langs) {
      const match = /[-_]([A-Za-z]{2})\b/.exec(lang);
      if (match) {
        const region = match[1].toUpperCase();
        if (SUPPORTED_ISO2.has(region)) {
          return { iso2: region, source: "locale" };
        }
      }
    }
  } catch {
    // Ignore navigator errors
  }

  return { iso2: "CL", source: "default" };
}

export function saveCountryPreference(iso2: string): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(COUNTRY_PREF_STORAGE_KEY, iso2.toUpperCase());
  } catch {
    // Ignore storage errors
  }
}

export function clearCountryPreference(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(COUNTRY_PREF_STORAGE_KEY);
  } catch {
    // Ignore storage errors
  }
}
