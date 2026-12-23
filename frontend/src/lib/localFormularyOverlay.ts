/**
 * Browser-persisted Local Formulary Overlay ("Mi petitorio local · 0 % PHI").
 *
 * Allows clinicians & hospital pharmacy teams to mark drugs as unavailable ("No disponible aquí")
 * or confirmed in-stock ("En mi petitorio") strictly in browser localStorage.
 * NEVER stores patient identifiers, names, or diagnoses (0 % PHI · No-SaMD).
 */

export const LOCAL_FORMULARY_STORAGE_KEY = "pascal_local_formulary_overlay_v1";

export interface LocalFormularyOverlayState {
  unavailableInns: string[];
  preferredInns: string[];
}

const EMPTY_OVERLAY: LocalFormularyOverlayState = {
  unavailableInns: [],
  preferredInns: [],
};

function sanitizeList(raw: unknown): string[] {
  if (!Array.isArray(raw)) return [];
  const seen = new Set<string>();
  const out: string[] = [];
  for (const item of raw) {
    if (typeof item !== "string") continue;
    const clean = item.trim().toLowerCase();
    if (!clean || clean.length > 80 || seen.has(clean)) continue;
    seen.add(clean);
    out.push(clean);
    if (out.length >= 40) break;
  }
  return out;
}

export function readLocalFormularyOverlay(): LocalFormularyOverlayState {
  if (typeof window === "undefined") return { ...EMPTY_OVERLAY };
  try {
    const raw = window.localStorage.getItem(LOCAL_FORMULARY_STORAGE_KEY);
    if (!raw) return { ...EMPTY_OVERLAY };
    const parsed = JSON.parse(raw) as Partial<LocalFormularyOverlayState>;
    const unavailableInns = sanitizeList(parsed.unavailableInns);
    const unavailSet = new Set(unavailableInns);
    const preferredInns = sanitizeList(parsed.preferredInns).filter((x) => !unavailSet.has(x));
    return { unavailableInns, preferredInns };
  } catch {
    return { ...EMPTY_OVERLAY };
  }
}

export function saveLocalFormularyOverlay(state: LocalFormularyOverlayState): LocalFormularyOverlayState {
  const unavailableInns = sanitizeList(state.unavailableInns);
  const unavailSet = new Set(unavailableInns);
  const preferredInns = sanitizeList(state.preferredInns).filter((x) => !unavailSet.has(x));
  const clean: LocalFormularyOverlayState = { unavailableInns, preferredInns };
  if (typeof window !== "undefined") {
    try {
      window.localStorage.setItem(LOCAL_FORMULARY_STORAGE_KEY, JSON.stringify(clean));
    } catch {
      // Ignore storage quota/privacy-mode errors gracefully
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
    unavailableInns: current.unavailableInns.includes(clean)
      ? current.unavailableInns
      : [...current.unavailableInns, clean],
    preferredInns: current.preferredInns.filter((x) => x !== clean),
  });
}

export function markDrugPreferredLocally(
  current: LocalFormularyOverlayState,
  innEn: string,
): LocalFormularyOverlayState {
  const clean = (innEn || "").trim().toLowerCase();
  if (!clean) return current;
  return saveLocalFormularyOverlay({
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
    unavailableInns: current.unavailableInns.filter((x) => x !== clean),
    preferredInns: current.preferredInns.filter((x) => x !== clean),
  });
}

export function clearLocalFormularyOverlay(): LocalFormularyOverlayState {
  if (typeof window !== "undefined") {
    try {
      window.localStorage.removeItem(LOCAL_FORMULARY_STORAGE_KEY);
    } catch {
      // Ignore
    }
  }
  return { ...EMPTY_OVERLAY };
}
