/**
 * Anonymous Temporary Hospital Bed Deck (v2.44.0 · 0 % PHI · 24 beds max · 72 h TTL).
 *
 * Solves bedside multi-patient rounding collisions by isolating:
 * - active Kardex medications, doses & stages
 * - categorical 4-axis patient profile (ZERO numeric labs, ZERO raw genomic data)
 * - per-bed `previousRoundContext` (longitudinal shift-to-shift delta never leaks across beds!)
 *
 * Strictly enforces 0 % PHI on bed labels (only anonymous bed/box/unit codes like "Cama 04 · UCI").
 */

import { idbDelete, idbGet, idbSet, stripExploratoryGenotypesFromProfile } from "@/lib/durableStore";
import type { PatientProfileInput, PreviousRoundContextInput, TreatmentStage } from "@/lib/types";

export const HOSPITAL_BEDS_SESSION_KEY = "pascal_hospital_beds_v1";
const IDB_HOSPITAL_BEDS_KEY = "hospital_beds_v1";
export const MAX_HOSPITAL_BEDS = 24;
export const HOSPITAL_BED_TTL_HOURS = 72;

export interface AnonymousHospitalBed {
  bedId: string;
  label: string;
  careSetting: "hospital_ward" | "icu" | "emergency_ed";
  medications: string[];
  doses: Record<string, string>;
  stages: Record<string, TreatmentStage>;
  profile: PatientProfileInput;
  previousRoundContext: PreviousRoundContextInput | null;
  savedAtIso: string;
  expiresAtIso: string;
}

const PHI_BED_FORBIDDEN_RE =
  /([a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}|\b\d{1,2}\.?\d{3}\.?\d{3}-[\dkK]\b|\b\d{7,12}\b|\b(?:paciente|sr\.?|sra\.?|don|do[ñn]a|nombre|rut|dni|curp|cedula|c[eé]dula|ficha|hc)\b)/i;

/**
 * Validate and normalize an anonymous bed label (e.g. "Cama 04 · UCI", "Box 2 · Urgencias").
 * Rejects personal names, national IDs, emails, or clinical record numbers (0 % PHI).
 */
export function sanitizeAnonymousBedLabel(raw: string): string {
  const cleaned = (raw || "").replace(/\s+/g, " ").trim().slice(0, 36);
  if (!cleaned) {
    throw new Error("Ingresa una etiqueta anónima (ej. Cama 04 · UCI o Box 2).");
  }
  if (PHI_BED_FORBIDDEN_RE.test(cleaned)) {
    throw new Error(
      "Etiqueta rechazada por política 0 % PHI: usa solo número de cama/box/unidad (ej. Cama 04 · UCI), sin nombres ni RUT/DNI.",
    );
  }
  return cleaned;
}

export function isBedExpired(bed: AnonymousHospitalBed, nowMs: number = Date.now()): boolean {
  const expMs = Date.parse(bed.expiresAtIso);
  if (!Number.isFinite(expMs)) return false;
  return nowMs >= expMs;
}

export function pruneExpiredHospitalBeds(
  beds: AnonymousHospitalBed[],
  nowMs: number = Date.now(),
): AnonymousHospitalBed[] {
  return beds.filter((b) => b && typeof b.bedId === "string" && !isBedExpired(b, nowMs)).slice(0, MAX_HOSPITAL_BEDS);
}

export function readHospitalBedsSync(nowMs: number = Date.now()): AnonymousHospitalBed[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.sessionStorage.getItem(HOSPITAL_BEDS_SESSION_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return pruneExpiredHospitalBeds(parsed as AnonymousHospitalBed[], nowMs);
  } catch {
    return [];
  }
}

export async function hydrateHospitalBeds(nowMs: number = Date.now()): Promise<AnonymousHospitalBed[]> {
  const sess = readHospitalBedsSync(nowMs);
  if (typeof window === "undefined") return sess;
  try {
    const idbBeds = await idbGet<AnonymousHospitalBed[]>(IDB_HOSPITAL_BEDS_KEY);
    if (Array.isArray(idbBeds)) {
      const pruned = pruneExpiredHospitalBeds(idbBeds, nowMs);
      if (pruned.length !== idbBeds.length) {
        void idbSet(IDB_HOSPITAL_BEDS_KEY, pruned);
      }
      try {
        window.sessionStorage.setItem(HOSPITAL_BEDS_SESSION_KEY, JSON.stringify(pruned));
      } catch {
        // Ignore sessionStorage restrictions
      }
      return pruned;
    }
  } catch {
    // Fall back to sessionStorage
  }
  return sess;
}

export function persistHospitalBeds(
  beds: AnonymousHospitalBed[],
  nowMs: number = Date.now(),
): AnonymousHospitalBed[] {
  const clean = pruneExpiredHospitalBeds(beds, nowMs).map((b) => ({
    ...b,
    profile: stripExploratoryGenotypesFromProfile(b.profile),
  }));
  if (typeof window !== "undefined") {
    void idbSet(IDB_HOSPITAL_BEDS_KEY, clean);
    try {
      window.sessionStorage.setItem(HOSPITAL_BEDS_SESSION_KEY, JSON.stringify(clean));
    } catch {
      // Ignore storage restrictions
    }
  }
  return clean;
}

export function upsertHospitalBed(
  current: AnonymousHospitalBed[],
  input: {
    bedId?: string;
    label: string;
    careSetting: "hospital_ward" | "icu" | "emergency_ed";
    medications: string[];
    doses: Record<string, string>;
    stages: Record<string, TreatmentStage>;
    profile: PatientProfileInput;
    previousRoundContext: PreviousRoundContextInput | null;
  },
  nowMs: number = Date.now(),
): { beds: AnonymousHospitalBed[]; savedBed: AnonymousHospitalBed } {
  const safeLabel = sanitizeAnonymousBedLabel(input.label);
  const pruned = pruneExpiredHospitalBeds(current, nowMs);
  const id =
    input.bedId ||
    `bed_${safeLabel
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "_")
      .replace(/^_|_$/g, "")}_${nowMs.toString(36).slice(-4)}`;

  const savedBed: AnonymousHospitalBed = {
    bedId: id,
    label: safeLabel,
    careSetting: input.careSetting,
    medications: input.medications.slice(0, 40),
    doses: { ...input.doses },
    stages: { ...input.stages },
    profile: stripExploratoryGenotypesFromProfile(input.profile),
    previousRoundContext: input.previousRoundContext,
    savedAtIso: new Date(nowMs).toISOString(),
    expiresAtIso: new Date(nowMs + HOSPITAL_BED_TTL_HOURS * 3_600_000).toISOString(),
  };

  const withoutExisting = pruned.filter(
    (b) => b.bedId !== id && b.label.toLowerCase() !== safeLabel.toLowerCase(),
  );
  const next = persistHospitalBeds([savedBed, ...withoutExisting].slice(0, MAX_HOSPITAL_BEDS), nowMs);
  return { beds: next, savedBed };
}

export function removeHospitalBed(
  current: AnonymousHospitalBed[],
  bedId: string,
): AnonymousHospitalBed[] {
  return persistHospitalBeds(current.filter((b) => b.bedId !== bedId));
}

export function clearAllHospitalBeds(): AnonymousHospitalBed[] {
  if (typeof window !== "undefined") {
    void idbDelete(IDB_HOSPITAL_BEDS_KEY);
    try {
      window.sessionStorage.removeItem(HOSPITAL_BEDS_SESSION_KEY);
    } catch {
      // Ignore
    }
  }
  return [];
}
