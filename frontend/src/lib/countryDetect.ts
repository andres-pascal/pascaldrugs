/**
 * 100% client-side, 0%-PHI passive country inference (IANA timezone + browser locale).
 * Zero geolocation prompts, zero network/IP lookups, zero server storage.
 *
 * Tracks explicit user confirmation (`COUNTRY_CONFIRMED_STORAGE_KEY`) and detects
 * mismatches between a previously saved country and the device's current IANA timezone
 * (e.g., saved "CO" while currently in "America/Santiago" -> "CL") so the UI can clarify
 * location upfront on first visit or country mismatch, while staying silent on regular searches.
 */

export const COUNTRY_PREF_STORAGE_KEY = "pascal_country_pref_v1";
export const COUNTRY_CONFIRMED_STORAGE_KEY = "pascal_country_confirmed_v2";
export const COUNTRY_MISMATCH_ACK_STORAGE_KEY = "pascal_country_mismatch_ack_v1";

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
  "America/Coyhaique": "CL",
  "Pacific/Easter": "CL",
  "America/Punta_Arenas": "CL",
  "Chile/Continental": "CL",
  "Chile/EasterIsland": "CL",
  "America/Mexico_City": "MX",
  "America/Monterrey": "MX",
  "America/Cancun": "MX",
  "America/Merida": "MX",
  "America/Tijuana": "MX",
  "America/Hermosillo": "MX",
  "America/Chihuahua": "MX",
  "America/Mazatlan": "MX",
  "Mexico/General": "MX",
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
  "Brazil/East": "BR",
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
  /** Passive country inferred from the device's current IANA timezone (null if unknown). */
  timezoneIso2: string | null;
  /** True when the user has explicitly confirmed their location on this device (regular searches stay silent). */
  isConfirmedByUser: boolean;
  /** True when a previously saved country differs from the device's current IANA timezone and has not been explicitly kept. */
  hasTimezoneMismatch: boolean;
  /** True when the UI should show a calm upfront location clarification bar before searching. */
  needsUpfrontClarification: boolean;
}

/** Pure helper mapping an IANA timezone string to a supported ISO-2 country code. */
export function resolveIso2FromTimezone(tz: string | null | undefined): string | null {
  if (!tz) return null;
  const clean = tz.trim();
  if (TIMEZONE_TO_ISO2[clean]) {
    return TIMEZONE_TO_ISO2[clean];
  }
  if (clean.startsWith("America/Argentina/")) {
    return "AR";
  }
  if (clean.startsWith("Chile/")) {
    return "CL";
  }
  return null;
}

/** Detect passive country from current browser IANA timezone (zero permissions, zero network). */
export function detectTimezoneCountry(): string | null {
  if (typeof window === "undefined") return null;
  try {
    const tz = Intl.DateTimeFormat().resolvedOptions().timeZone;
    return resolveIso2FromTimezone(tz);
  } catch {
    return null;
  }
}

export function detectInitialCountry(): CountryDetectionResult {
  if (typeof window === "undefined") {
    return {
      iso2: "CL",
      source: "default",
      timezoneIso2: null,
      isConfirmedByUser: false,
      hasTimezoneMismatch: false,
      needsUpfrontClarification: false,
    };
  }

  const timezoneIso2 = detectTimezoneCountry();

  let savedIso: string | null = null;
  let confirmedIso: string | null = null;
  let mismatchAckPair: string | null = null;
  try {
    const rawSaved = window.localStorage.getItem(COUNTRY_PREF_STORAGE_KEY);
    if (rawSaved && SUPPORTED_ISO2.has(rawSaved.toUpperCase())) {
      savedIso = rawSaved.toUpperCase();
    }
    const rawConfirmed = window.localStorage.getItem(COUNTRY_CONFIRMED_STORAGE_KEY);
    if (rawConfirmed && SUPPORTED_ISO2.has(rawConfirmed.toUpperCase())) {
      confirmedIso = rawConfirmed.toUpperCase();
    }
    mismatchAckPair = window.localStorage.getItem(COUNTRY_MISMATCH_ACK_STORAGE_KEY);
  } catch {
    // Ignore storage access errors
  }

  // 1. User's explicit previous choice in localStorage (device-local only)
  if (savedIso) {
    const isConfirmed = confirmedIso === savedIso;
    const rawMismatch = Boolean(timezoneIso2 && timezoneIso2 !== savedIso);
    const ackKey = timezoneIso2 ? `${savedIso}|${timezoneIso2}` : "";
    const hasUnackedMismatch = rawMismatch && mismatchAckPair !== ackKey;

    return {
      iso2: savedIso,
      source: "saved",
      timezoneIso2,
      isConfirmedByUser: isConfirmed,
      hasTimezoneMismatch: hasUnackedMismatch,
      // Prompt upfront if the saved country clashes with the live timezone OR was never explicitly confirmed
      needsUpfrontClarification: hasUnackedMismatch || !isConfirmed,
    };
  }

  // 2. Passive IANA timezone match (zero permissions, zero network)
  if (timezoneIso2) {
    return {
      iso2: timezoneIso2,
      source: "timezone",
      timezoneIso2,
      isConfirmedByUser: false,
      hasTimezoneMismatch: false,
      needsUpfrontClarification: true,
    };
  }

  // 3. Passive browser language region subtag (e.g. es-ES, es-MX, es-CO)
  try {
    const langs =
      Array.isArray(navigator.languages) && navigator.languages.length > 0
        ? navigator.languages
        : navigator.language
          ? [navigator.language]
          : [];
    for (const lang of langs) {
      const match = /[-_]([A-Za-z]{2})\b/.exec(lang);
      if (match) {
        const region = match[1].toUpperCase();
        if (SUPPORTED_ISO2.has(region)) {
          return {
            iso2: region,
            source: "locale",
            timezoneIso2: null,
            isConfirmedByUser: false,
            hasTimezoneMismatch: false,
            needsUpfrontClarification: true,
          };
        }
      }
    }
  } catch {
    // Ignore navigator errors
  }

  return {
    iso2: "CL",
    source: "default",
    timezoneIso2: null,
    isConfirmedByUser: false,
    hasTimezoneMismatch: false,
    needsUpfrontClarification: true,
  };
}

export function saveCountryPreference(iso2: string): void {
  if (typeof window === "undefined") return;
  const clean = iso2.toUpperCase();
  try {
    window.localStorage.setItem(COUNTRY_PREF_STORAGE_KEY, clean);
    window.localStorage.setItem(COUNTRY_CONFIRMED_STORAGE_KEY, clean);
    // If the newly chosen country differs from the live timezone, record that the user chose it intentionally
    const tzIso = detectTimezoneCountry();
    if (tzIso && tzIso !== clean) {
      window.localStorage.setItem(COUNTRY_MISMATCH_ACK_STORAGE_KEY, `${clean}|${tzIso}`);
    } else {
      window.localStorage.removeItem(COUNTRY_MISMATCH_ACK_STORAGE_KEY);
    }
  } catch {
    // Ignore storage errors
  }
}

export function clearCountryPreference(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(COUNTRY_PREF_STORAGE_KEY);
    window.localStorage.removeItem(COUNTRY_CONFIRMED_STORAGE_KEY);
    window.localStorage.removeItem(COUNTRY_MISMATCH_ACK_STORAGE_KEY);
  } catch {
    // Ignore storage errors
  }
}
