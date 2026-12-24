/**
 * Browser-persisted Institutional Stock & Local Formulary Overlay ("Mi petitorio local · 0 % PHI").
 *
 * v2.43.0 Upgrade:
 * - Scales cleanly from 40 -> 1,500 INNs backed by IndexedDB (`durableStore.ts`) with localStorage mirror.
 * - Supports `stockedInns`, `stockMode` ("preferred_overlay" | "strict_arsenal_whitelist"),
 *   `institutionLabelEs`, `formularyVersion`, `stockSnapshotIso`, and TTL freshness tracking.
 * - Provides 1-click JSON Export & Import compatible with `backend/scripts/formulary_cli.py`
 *   (`pascal-formulary-pack-v1`), enforcing 0% PHI validation client-side.
 *
 * NEVER stores patient identifiers, names, or diagnoses (0 % PHI · No-SaMD).
 */

import { idbDelete, idbGet, idbSet } from "@/lib/durableStore";

export const LOCAL_FORMULARY_STORAGE_KEY = "pascal_local_formulary_overlay_v1";
export const IDB_LOCAL_FORMULARY_KEY = "local_formulary_overlay_v2";
export const FORMULARY_PACK_FORMAT = "pascal-formulary-pack-v1";
export const MAX_LOCAL_FORMULARY_ITEMS = 1500;
export const DEFAULT_FORMULARY_TTL_HOURS = 168; // 7 days

export type LocalFormularyStockMode = "preferred_overlay" | "strict_arsenal_whitelist";

export interface LocalFormularyOverlayState {
  unavailableInns: string[];
  preferredInns: string[];
  stockedInns: string[];
  stockMode: LocalFormularyStockMode;
  institutionLabelEs?: string | null;
  formularyVersion?: string | null;
  stockSnapshotIso?: string | null;
  ttlHours?: number | null;
}

export interface FormularyFreshnessInfo {
  status: "fresh" | "expiring" | "stale" | "unset";
  ageHours: number | null;
  labelEs: string;
}

const EMPTY_OVERLAY: LocalFormularyOverlayState = {
  unavailableInns: [],
  preferredInns: [],
  stockedInns: [],
  stockMode: "preferred_overlay",
  institutionLabelEs: null,
  formularyVersion: null,
  stockSnapshotIso: null,
  ttlHours: DEFAULT_FORMULARY_TTL_HOURS,
};

const PHI_FORBIDDEN_KEYS = new Set([
  "paciente",
  "patient",
  "patient_name",
  "nombre_paciente",
  "rut",
  "dni",
  "cedula",
  "historia_clinica",
  "mrn",
  "dob",
  "fecha_nacimiento",
]);

const PHI_VALUE_RE = /([a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}|\b\d{1,2}\.\d{3}\.\d{3}-[\dkK]\b)/i;

function sanitizeList(raw: unknown, maxItems = MAX_LOCAL_FORMULARY_ITEMS): string[] {
  if (!Array.isArray(raw)) return [];
  const seen = new Set<string>();
  const out: string[] = [];
  for (const item of raw) {
    if (typeof item !== "string") continue;
    const clean = item.trim().toLowerCase();
    if (!clean || clean.length > 80 || seen.has(clean)) continue;
    seen.add(clean);
    out.push(clean);
    if (out.length >= maxItems) break;
  }
  return out;
}

function normalizeOverlayState(raw: Partial<LocalFormularyOverlayState> | null | undefined): LocalFormularyOverlayState {
  if (!raw || typeof raw !== "object") return { ...EMPTY_OVERLAY };
  const unavailableInns = sanitizeList(raw.unavailableInns);
  const unavailSet = new Set(unavailableInns);
  const preferredInns = sanitizeList(raw.preferredInns).filter((x) => !unavailSet.has(x));
  const stockedInns = sanitizeList(raw.stockedInns).filter((x) => !unavailSet.has(x));
  const stockMode: LocalFormularyStockMode =
    raw.stockMode === "strict_arsenal_whitelist" ? "strict_arsenal_whitelist" : "preferred_overlay";
  const institutionLabelEs =
    typeof raw.institutionLabelEs === "string" && raw.institutionLabelEs.trim()
      ? raw.institutionLabelEs.trim().slice(0, 120)
      : null;
  const formularyVersion =
    typeof raw.formularyVersion === "string" && raw.formularyVersion.trim()
      ? raw.formularyVersion.trim().slice(0, 48)
      : null;
  const stockSnapshotIso =
    typeof raw.stockSnapshotIso === "string" && raw.stockSnapshotIso.trim()
      ? raw.stockSnapshotIso.trim().slice(0, 40)
      : null;
  const ttlHours =
    typeof raw.ttlHours === "number" && Number.isFinite(raw.ttlHours) && raw.ttlHours >= 1
      ? Math.min(8760, Math.round(raw.ttlHours))
      : DEFAULT_FORMULARY_TTL_HOURS;

  return {
    unavailableInns,
    preferredInns,
    stockedInns,
    stockMode,
    institutionLabelEs,
    formularyVersion,
    stockSnapshotIso,
    ttlHours,
  };
}

export function hasActiveLocalFormulary(state: LocalFormularyOverlayState | null | undefined): boolean {
  if (!state) return false;
  return (
    state.unavailableInns.length > 0 ||
    state.preferredInns.length > 0 ||
    state.stockedInns.length > 0
  );
}

export function getFormularyStockFreshness(
  state: LocalFormularyOverlayState,
  nowMs: number = Date.now(),
): FormularyFreshnessInfo {
  if (!state.stockSnapshotIso) {
    return { status: "unset", ageHours: null, labelEs: "Sin marca de fecha de stock" };
  }
  const parsed = Date.parse(state.stockSnapshotIso);
  if (!Number.isFinite(parsed)) {
    return { status: "unset", ageHours: null, labelEs: "Fecha de stock no reconocida" };
  }
  const ttl = state.ttlHours && state.ttlHours >= 1 ? state.ttlHours : DEFAULT_FORMULARY_TTL_HOURS;
  const ageHours = Math.max(0, Math.round(((nowMs - parsed) / 3_600_000) * 10) / 10);
  if (ageHours > ttl) {
    const days = Math.max(1, Math.round(ageHours / 24));
    return {
      status: "stale",
      ageHours,
      labelEs: `Stock desactualizado (hace ${days} d · actualizar JSON)`,
    };
  }
  if (ageHours >= ttl * 0.75) {
    return {
      status: "expiring",
      ageHours,
      labelEs: `Stock próximo a vencer (${Math.round(ageHours)} h / ${ttl} h)`,
    };
  }
  return {
    status: "fresh",
    ageHours,
    labelEs: ageHours < 24 ? `Stock vigente (${Math.max(1, Math.round(ageHours))} h)` : `Stock vigente (${Math.round(ageHours / 24)} d)`,
  };
}

export function readLocalFormularyOverlay(): LocalFormularyOverlayState {
  if (typeof window === "undefined") return { ...EMPTY_OVERLAY };
  try {
    const raw = window.localStorage.getItem(LOCAL_FORMULARY_STORAGE_KEY);
    if (!raw) return { ...EMPTY_OVERLAY };
    const parsed = JSON.parse(raw) as Partial<LocalFormularyOverlayState>;
    return normalizeOverlayState(parsed);
  } catch {
    return { ...EMPTY_OVERLAY };
  }
}

/** Hydrate full institutional formulary (up to 1,500 INNs) from IndexedDB, falling back to localStorage. */
export async function hydrateLocalFormularyOverlay(): Promise<LocalFormularyOverlayState> {
  const lsState = readLocalFormularyOverlay();
  if (typeof window === "undefined") return lsState;
  try {
    const idbState = await idbGet<Partial<LocalFormularyOverlayState>>(IDB_LOCAL_FORMULARY_KEY);
    if (idbState) {
      return normalizeOverlayState(idbState);
    }
  } catch {
    // Fall back gracefully to localStorage
  }
  return lsState;
}

export function saveLocalFormularyOverlay(state: LocalFormularyOverlayState): LocalFormularyOverlayState {
  const clean = normalizeOverlayState(state);
  if (typeof window !== "undefined") {
    void idbSet(IDB_LOCAL_FORMULARY_KEY, clean);
    try {
      window.localStorage.setItem(LOCAL_FORMULARY_STORAGE_KEY, JSON.stringify(clean));
    } catch {
      // If a 1,500-INN pack ever exceeds Safari localStorage quota, IndexedDB already holds the full copy
    }
  }
  return clean;
}

export function markDrugUnavailableLocally(
  current: LocalFormularyOverlayState,
  innEn: string,
): LocalFormularyOverlayState {
  const clean = (innEn || "").trim().toLowerCase();
  if (!clean) return current;
  return saveLocalFormularyOverlay({
    ...current,
    unavailableInns: current.unavailableInns.includes(clean)
      ? current.unavailableInns
      : [...current.unavailableInns, clean],
    preferredInns: current.preferredInns.filter((x) => x !== clean),
    stockedInns: current.stockedInns.filter((x) => x !== clean),
  });
}

export function markDrugPreferredLocally(
  current: LocalFormularyOverlayState,
  innEn: string,
): LocalFormularyOverlayState {
  const clean = (innEn || "").trim().toLowerCase();
  if (!clean) return current;
  return saveLocalFormularyOverlay({
    ...current,
    unavailableInns: current.unavailableInns.filter((x) => x !== clean),
    preferredInns: current.preferredInns.includes(clean)
      ? current.preferredInns
      : [...current.preferredInns, clean],
  });
}

export function removeDrugFromLocalOverlay(
  current: LocalFormularyOverlayState,
  innEn: string,
): LocalFormularyOverlayState {
  const clean = (innEn || "").trim().toLowerCase();
  return saveLocalFormularyOverlay({
    ...current,
    unavailableInns: current.unavailableInns.filter((x) => x !== clean),
    preferredInns: current.preferredInns.filter((x) => x !== clean),
    stockedInns: current.stockedInns.filter((x) => x !== clean),
  });
}

export function setLocalFormularyStockMode(
  current: LocalFormularyOverlayState,
  stockMode: LocalFormularyStockMode,
): LocalFormularyOverlayState {
  return saveLocalFormularyOverlay({
    ...current,
    stockMode,
  });
}

export function clearLocalFormularyOverlay(): LocalFormularyOverlayState {
  if (typeof window !== "undefined") {
    void idbDelete(IDB_LOCAL_FORMULARY_KEY);
    try {
      window.localStorage.removeItem(LOCAL_FORMULARY_STORAGE_KEY);
    } catch {
      // Ignore
    }
  }
  return { ...EMPTY_OVERLAY };
}

/** Export current local/institutional formulary as a clean 0%-PHI `pascal-formulary-pack-v1` JSON string. */
export function exportLocalFormularyJson(state: LocalFormularyOverlayState): string {
  const clean = normalizeOverlayState(state);
  const pack = {
    format: FORMULARY_PACK_FORMAT,
    schema_version: 1,
    zero_phi_attested: true,
    institution_label_es: clean.institutionLabelEs || "Petitorio local",
    formulary_version: clean.formularyVersion || `local-${new Date().toISOString().slice(0, 10)}`,
    stock_snapshot_iso: clean.stockSnapshotIso || new Date().toISOString(),
    ttl_hours: clean.ttlHours || DEFAULT_FORMULARY_TTL_HOURS,
    stock_mode: clean.stockMode,
    stocked_inns: clean.stockedInns,
    preferred_inns: clean.preferredInns,
    unavailable_inns: clean.unavailableInns,
  };
  return JSON.stringify(pack, null, 2);
}

/**
 * Parse, validate (0% PHI), and persist an imported `pascal-formulary-pack-v1` or simple overlay JSON.
 * Supports both snake_case (from `formulary_cli.py`) and camelCase keys.
 */
export function parseAndImportLocalFormularyJson(rawJson: string): LocalFormularyOverlayState {
  let parsed: unknown;
  try {
    parsed = JSON.parse(rawJson);
  } catch {
    throw new Error("El archivo no es un JSON válido de petitorio institucional.");
  }
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    throw new Error("Formato de petitorio inválido: se esperaba un objeto JSON.");
  }
  const obj = parsed as Record<string, unknown>;
  for (const key of Object.keys(obj)) {
    if (PHI_FORBIDDEN_KEYS.has(key.trim().toLowerCase())) {
      throw new Error(
        `Campo '${key}' rechazado por política 0 % PHI. El petitorio nunca debe incluir datos de pacientes.`,
      );
    }
  }
  if (PHI_VALUE_RE.test(rawJson)) {
    throw new Error("Se detectó un patrón de dato identificatorio (PHI) en el JSON. Importación bloqueada.");
  }

  const nextState = normalizeOverlayState({
    unavailableInns: (obj.unavailable_inns ?? obj.unavailableInns) as string[] | undefined,
    preferredInns: (obj.preferred_inns ?? obj.preferredInns) as string[] | undefined,
    stockedInns: (obj.stocked_inns ?? obj.stockedInns) as string[] | undefined,
    stockMode: ((obj.stock_mode ?? obj.stockMode) === "strict_arsenal_whitelist"
      ? "strict_arsenal_whitelist"
      : "preferred_overlay") as LocalFormularyStockMode,
    institutionLabelEs:
      typeof (obj.institution_label_es ?? obj.institutionLabelEs) === "string"
        ? String(obj.institution_label_es ?? obj.institutionLabelEs)
        : null,
    formularyVersion:
      typeof (obj.formulary_version ?? obj.formularyVersion) === "string"
        ? String(obj.formulary_version ?? obj.formularyVersion)
        : null,
    stockSnapshotIso:
      typeof (obj.stock_snapshot_iso ?? obj.stockSnapshotIso) === "string"
        ? String(obj.stock_snapshot_iso ?? obj.stockSnapshotIso)
        : new Date().toISOString(),
    ttlHours:
      typeof (obj.ttl_hours ?? obj.ttlHours) === "number"
        ? Number(obj.ttl_hours ?? obj.ttlHours)
        : DEFAULT_FORMULARY_TTL_HOURS,
  });

  if (!hasActiveLocalFormulary(nextState)) {
    throw new Error(
      "El JSON no contiene medicamentos en stocked_inns, preferred_inns ni unavailable_inns.",
    );
  }
  return saveLocalFormularyOverlay(nextState);
}
