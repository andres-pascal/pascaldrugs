/**
 * Durable on-device storage for Concomitant Pascal (v2.2.0 — 0% PHI).
 * Mirrors family profiles & per-profile offline analyses in IndexedDB to resist
 * Safari localStorage eviction, and provides AES-256-GCM PIN-encrypted backup/restore files.
 */

import type {
  AnalyzeResponse,
  KnownGenotypeInput,
  LocalFamilyProfile,
  PatientProfileInput,
  PrintableScheduleConfig,
} from "@/lib/types";

const RAW_GENOMIC_SOURCE_SET = new Set([
  "dtc_raw_array",
  "vcf_wes_local",
  "vcf_wgs_local",
  "vcf_gvcf_local",
]);

/** True when a genotype entry originated from an unconfirmed raw genomic file (RAM-only). */
export function isExploratoryRawGenotype(g: KnownGenotypeInput): boolean {
  return (
    g.evidence_status === "exploratory_raw_unconfirmed" ||
    Boolean(g.source_context && RAW_GENOMIC_SOURCE_SET.has(g.source_context)) ||
    (Boolean(g.assay_modality) && g.assay_modality !== "validated_pgx_report")
  );
}

/**
 * Privacy & IVDR Guardrail: Lane 2 raw genomic findings MUST remain strictly RAM-only
 * and MUST NEVER be persisted to localStorage, IndexedDB, or PIN-encrypted backup files.
 */
export function stripExploratoryGenotypesFromProfile(
  profile: PatientProfileInput,
): PatientProfileInput {
  if (!profile.known_genotypes?.length) return profile;
  const confirmedOnly = profile.known_genotypes.filter((g) => !isExploratoryRawGenotype(g));
  if (confirmedOnly.length === profile.known_genotypes.length) return profile;
  return { ...profile, known_genotypes: confirmedOnly };
}

export function stripExploratoryGenotypesFromFamilyProfiles(
  profiles: LocalFamilyProfile[],
): LocalFamilyProfile[] {
  return profiles.map((item) => ({
    ...item,
    profile: stripExploratoryGenotypesFromProfile(item.profile),
  }));
}

export function stripExploratoryFromAnalyzeResponse(
  result: AnalyzeResponse,
): AnalyzeResponse {
  const hasRaw = (result.profile_echo?.known_genotypes || []).some(isExploratoryRawGenotype);
  if (!hasRaw) return result;
  return {
    ...result,
    profile_echo: stripExploratoryGenotypesFromProfile(result.profile_echo),
  };
}

const DB_NAME = "pascal_durable_v1";
const STORE_NAME = "kv";
const DB_VERSION = 1;

export const IDB_PROFILES_KEY = "family_profiles_v2";
const IDB_PROFILE_RESULT_PREFIX = "profile_result::";

function openDb(): Promise<IDBDatabase | null> {
  if (typeof window === "undefined" || typeof window.indexedDB === "undefined") {
    return Promise.resolve(null);
  }
  return new Promise((resolve) => {
    try {
      const req = window.indexedDB.open(DB_NAME, DB_VERSION);
      req.onupgradeneeded = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains(STORE_NAME)) {
          db.createObjectStore(STORE_NAME);
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => resolve(null);
    } catch {
      resolve(null);
    }
  });
}

export async function idbGet<T>(key: string): Promise<T | null> {
  const db = await openDb();
  if (!db) return null;
  return new Promise((resolve) => {
    try {
      const tx = db.transaction(STORE_NAME, "readonly");
      const req = tx.objectStore(STORE_NAME).get(key);
      req.onsuccess = () => resolve((req.result as T | undefined) ?? null);
      req.onerror = () => resolve(null);
      tx.oncomplete = () => db.close();
    } catch {
      db.close();
      resolve(null);
    }
  });
}

export async function idbSet<T>(key: string, value: T): Promise<void> {
  const db = await openDb();
  if (!db) return;
  return new Promise((resolve) => {
    try {
      const tx = db.transaction(STORE_NAME, "readwrite");
      tx.objectStore(STORE_NAME).put(value, key);
      tx.oncomplete = () => {
        db.close();
        resolve();
      };
      tx.onerror = () => {
        db.close();
        resolve();
      };
    } catch {
      db.close();
      resolve();
    }
  });
}

export async function idbDelete(key: string): Promise<void> {
  const db = await openDb();
  if (!db) return;
  return new Promise((resolve) => {
    try {
      const tx = db.transaction(STORE_NAME, "readwrite");
      tx.objectStore(STORE_NAME).delete(key);
      tx.oncomplete = () => {
        db.close();
        resolve();
      };
      tx.onerror = () => {
        db.close();
        resolve();
      };
    } catch {
      db.close();
      resolve();
    }
  });
}

export async function idbClearAll(): Promise<void> {
  const db = await openDb();
  if (!db) return;
  return new Promise((resolve) => {
    try {
      const tx = db.transaction(STORE_NAME, "readwrite");
      tx.objectStore(STORE_NAME).clear();
      tx.oncomplete = () => {
        db.close();
        resolve();
      };
      tx.onerror = () => {
        db.close();
        resolve();
      };
    } catch {
      db.close();
      resolve();
    }
  });
}

export async function saveProfileOfflineResult(
  profileId: string,
  result: AnalyzeResponse,
  scheduleConfig?: PrintableScheduleConfig | null,
): Promise<void> {
  if (!profileId) return;
  const sanitized = stripExploratoryFromAnalyzeResponse(result);
  await idbSet(`${IDB_PROFILE_RESULT_PREFIX}${profileId}`, {
    saved_at_iso: new Date().toISOString(),
    result: sanitized,
    scheduleConfig: scheduleConfig ?? null,
  });
}

export async function loadProfileOfflineResult(
  profileId: string,
): Promise<{
  saved_at_iso: string;
  result: AnalyzeResponse;
  scheduleConfig?: PrintableScheduleConfig | null;
} | null> {
  if (!profileId) return null;
  return idbGet<{
    saved_at_iso: string;
    result: AnalyzeResponse;
    scheduleConfig?: PrintableScheduleConfig | null;
  }>(
    `${IDB_PROFILE_RESULT_PREFIX}${profileId}`,
  );
}

// ============================================================================
// PIN-ENCRYPTED LOCAL BACKUP / RESTORE (Web Crypto PBKDF2 + AES-256-GCM, 0% PHI)
// ============================================================================

function bytesToBase64(bytes: Uint8Array): string {
  let binary = "";
  for (let i = 0; i < bytes.length; i += 1) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary);
}

function base64ToBytes(b64: string): Uint8Array {
  const binary = atob(b64);
  const out = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) {
    out[i] = binary.charCodeAt(i);
  }
  return out;
}

async function deriveBackupAesKey(pin: string, salt: Uint8Array): Promise<CryptoKey> {
  const enc = new TextEncoder();
  const baseKey = await window.crypto.subtle.importKey(
    "raw",
    enc.encode(pin.trim()),
    "PBKDF2",
    false,
    ["deriveKey"],
  );
  return window.crypto.subtle.deriveKey(
    {
      name: "PBKDF2",
      salt: salt as BufferSource,
      iterations: 120_000,
      hash: "SHA-256",
    },
    baseKey,
    { name: "AES-GCM", length: 256 },
    false,
    ["encrypt", "decrypt"],
  );
}

export interface EncryptedBackupFile {
  format: "pascal-backup-v1";
  encrypted: true;
  created_at_iso: string;
  profiles_count: number;
  salt_b64: string;
  iv_b64: string;
  ciphertext_b64: string;
}

export async function exportEncryptedProfilesBackup(
  profiles: LocalFamilyProfile[],
  pin: string,
): Promise<string> {
  if (typeof window === "undefined" || !window.crypto?.subtle) {
    throw new Error("Cifrado local no disponible en este navegador.");
  }
  const cleanPin = pin.trim();
  if (cleanPin.length < 4) {
    throw new Error("Ingresa un PIN de al menos 4 caracteres para cifrar el respaldo.");
  }
  const salt = window.crypto.getRandomValues(new Uint8Array(16));
  const iv = window.crypto.getRandomValues(new Uint8Array(12));
  const key = await deriveBackupAesKey(cleanPin, salt);
  const sanitizedProfiles = stripExploratoryGenotypesFromFamilyProfiles(profiles);
  const plaintext = new TextEncoder().encode(JSON.stringify({ v: 1, profiles: sanitizedProfiles }));
  const encryptedBuf = await window.crypto.subtle.encrypt(
    { name: "AES-GCM", iv: iv as BufferSource },
    key,
    plaintext as BufferSource,
  );
  const payload: EncryptedBackupFile = {
    format: "pascal-backup-v1",
    encrypted: true,
    created_at_iso: new Date().toISOString(),
    profiles_count: profiles.length,
    salt_b64: bytesToBase64(salt),
    iv_b64: bytesToBase64(iv),
    ciphertext_b64: bytesToBase64(new Uint8Array(encryptedBuf)),
  };
  return JSON.stringify(payload, null, 2);
}

export async function importEncryptedProfilesBackup(
  rawJson: string,
  pin: string,
): Promise<LocalFamilyProfile[]> {
  if (typeof window === "undefined" || !window.crypto?.subtle) {
    throw new Error("Descifrado local no disponible en este navegador.");
  }
  const parsed = JSON.parse(rawJson) as Partial<EncryptedBackupFile>;
  if (
    parsed.format !== "pascal-backup-v1" ||
    !parsed.salt_b64 ||
    !parsed.iv_b64 ||
    !parsed.ciphertext_b64
  ) {
    throw new Error("Archivo de respaldo no válido.");
  }
  const salt = base64ToBytes(parsed.salt_b64);
  const iv = base64ToBytes(parsed.iv_b64);
  const ciphertext = base64ToBytes(parsed.ciphertext_b64);
  const key = await deriveBackupAesKey(pin.trim(), salt);
  try {
    const plainBuf = await window.crypto.subtle.decrypt(
      { name: "AES-GCM", iv: iv as BufferSource },
      key,
      ciphertext as BufferSource,
    );
    const decoded = JSON.parse(new TextDecoder().decode(plainBuf)) as {
      profiles?: LocalFamilyProfile[];
    };
    if (!Array.isArray(decoded.profiles)) {
      throw new Error("El respaldo no contiene botiquines válidos.");
    }
    return decoded.profiles.slice(0, 5);
  } catch {
    throw new Error("PIN incorrecto o archivo dañado. Verifica tu PIN e intenta nuevamente.");
  }
}
