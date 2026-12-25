import { APP_VERSION, IS_NATIVE_SHELL } from "./brand";
import { idbGet, idbSet } from "./durableStore";
import {
  readSecureNativeItem,
  removeSecureNativeItem,
  saveSecureNativeItem,
} from "./nativeBridge";
import type {
  AgreedActionPlan,
  AnalyzeResponse,
  CareSetting,
  CustomClinicalProtocol,
  HceFormatMode,
  ProClinicBranding,
  ProPlanTier,
  StoredProLicense,
} from "./types";

const LICENSE_STORAGE_KEY = "pascal_pro_license_v1";
const BRANDING_STORAGE_KEY = "pascal_pro_branding_v1";
const PROTOCOLS_STORAGE_KEY = "pascal_pro_protocols_v1";
export const OPTIMIZER_METER_STORAGE_KEY = "pascal_optimizer_meter_v1";
const IDB_OPTIMIZER_METER_KEY = "optimizer_meter_v1";
const PRO_CHANGE_EVENT = "pascal-pro-state-changed";

/** Ethical PLG soft quota (Modelo E · v2.53.0): 30 real complex optimizations/month without registration
 *  so clinicians genuinely adopt the Conflict Graph, 5-Lens BAP-Rx & Radar Rápido.
 *  100% of safety alerts, presets, Hospitalario sessions, and <=4-drug simple checks remain FREE and EXEMPT forever! */
export const FREE_ANON_OPTIMIZER_RUNS = 30;

export interface OptimizerQuotaState {
  monthKey: string;
  usedRealRuns: number;
  totalRealRunsEver: number;
  seenRunFingerprints: string[];
}

export function formatProPlanLabelEs(plan: ProPlanTier | null | undefined): string {
  switch (plan) {
    case "pro_trial":
      return "Prueba Pro (14 días)";
    case "residente":
      return "Residente / Becado";
    case "pro_clinico":
      return "Pascal Pro Clínico";
    case "farmacia":
      return "Farmacia Clínica";
    case "campus":
      return "Campus / Cátedra";
    case "hospital_pilot":
      return "Piloto Hospitalario";
    case "hospital_servicio":
      return "Hospital · Servicio";
    case "hospital_institucional":
      return "Hospital Institucional";
    default:
      return "Pascal Pro";
  }
}

export function isProLicenseActive(lic: StoredProLicense | null | undefined): boolean {
  if (!lic?.token || !lic?.verified?.valid) return false;
  if (lic.verified.expires_at_iso) {
    const todayIso = new Date().toISOString().slice(0, 10);
    if (lic.verified.expires_at_iso < todayIso) return false;
  }
  return true;
}

export function hasHospitalLicenseAccess(lic: StoredProLicense | null | undefined): boolean {
  if (!isProLicenseActive(lic)) return false;
  return Boolean(
    lic?.verified?.hospital_enabled ||
      lic?.verified?.plan === "hospital_pilot" ||
      lic?.verified?.plan === "hospital_servicio" ||
      lic?.verified?.plan === "hospital_institucional",
  );
}

/** Extract `#pascal_key=PASCAL-PRO...` from a URL hash fragment (0% server logging; fragment never hits HTTP logs). */
export function extractPascalKeyFromHash(hashString?: string): string | null {
  const raw =
    typeof hashString === "string"
      ? hashString
      : typeof window !== "undefined"
        ? window.location.hash
        : "";
  if (!raw || !raw.includes("pascal_key=")) return null;
  const cleaned = raw.startsWith("#") ? raw.slice(1) : raw;
  const params = new URLSearchParams(cleaned);
  const candidate = (params.get("pascal_key") || "").trim();
  if (!candidate || !candidate.toUpperCase().startsWith("PASCAL-PRO")) return null;
  if (candidate.length < 20 || candidate.length > 1200) return null;
  return candidate;
}

/** Read `#pascal_key=` from `window.location.hash` and immediately scrub the fragment from browser history. */
export function consumePascalKeyFromWindowHash(): string | null {
  if (typeof window === "undefined") return null;
  const token = extractPascalKeyFromHash(window.location.hash);
  if (!token) return null;
  try {
    const cleanUrl = `${window.location.pathname}${window.location.search}`;
    window.history.replaceState(null, "", cleanUrl);
  } catch {
    // Ignore history API restrictions
  }
  return token;
}

function currentMonthKey(now: Date = new Date()): string {
  return `${now.getUTCFullYear()}-${String(now.getUTCMonth() + 1).padStart(2, "0")}`;
}

function defaultQuotaState(now: Date = new Date()): OptimizerQuotaState {
  return {
    monthKey: currentMonthKey(now),
    usedRealRuns: 0,
    totalRealRunsEver: 0,
    seenRunFingerprints: [],
  };
}

export function readOptimizerQuotaState(now: Date = new Date()): OptimizerQuotaState {
  const mk = currentMonthKey(now);
  if (typeof window === "undefined") return defaultQuotaState(now);
  try {
    const raw = window.localStorage.getItem(OPTIMIZER_METER_STORAGE_KEY);
    if (!raw) return defaultQuotaState(now);
    const parsed = JSON.parse(raw) as Partial<OptimizerQuotaState>;
    const totalEver = typeof parsed.totalRealRunsEver === "number" ? Math.max(0, parsed.totalRealRunsEver) : 0;
    if (parsed.monthKey !== mk) {
      return {
        monthKey: mk,
        usedRealRuns: 0,
        totalRealRunsEver: totalEver,
        seenRunFingerprints: [],
      };
    }
    return {
      monthKey: mk,
      usedRealRuns: typeof parsed.usedRealRuns === "number" ? Math.max(0, parsed.usedRealRuns) : 0,
      totalRealRunsEver: totalEver,
      seenRunFingerprints: Array.isArray(parsed.seenRunFingerprints)
        ? parsed.seenRunFingerprints.filter((x): x is string => typeof x === "string").slice(-30)
        : [],
    };
  } catch {
    return defaultQuotaState(now);
  }
}

export async function hydrateOptimizerQuotaState(now: Date = new Date()): Promise<OptimizerQuotaState> {
  const local = readOptimizerQuotaState(now);
  if (typeof window === "undefined") return local;
  try {
    const idb = await idbGet<Partial<OptimizerQuotaState>>(IDB_OPTIMIZER_METER_KEY);
    const mk = currentMonthKey(now);
    if (idb && idb.monthKey === mk && typeof idb.usedRealRuns === "number") {
      if (idb.usedRealRuns > local.usedRealRuns) {
        const merged: OptimizerQuotaState = {
          monthKey: mk,
          usedRealRuns: idb.usedRealRuns,
          totalRealRunsEver: Math.max(local.totalRealRunsEver, Number(idb.totalRealRunsEver || 0)),
          seenRunFingerprints: Array.from(
            new Set([
              ...local.seenRunFingerprints,
              ...(Array.isArray(idb.seenRunFingerprints) ? idb.seenRunFingerprints : []),
            ]),
          ).slice(-30),
        };
        try {
          window.localStorage.setItem(OPTIMIZER_METER_STORAGE_KEY, JSON.stringify(merged));
        } catch {
          // Ignore
        }
        return merged;
      }
    }
  } catch {
    // Ignore IDB fallback errors
  }
  return local;
}

/**
 * Ethical PLG exemption:
 * - Presets / demos NEVER burn quota.
 * - Simple sanity checks (<= 4 drugs in outpatient with <= 1 major/critical conflict) NEVER burn quota.
 * - Active Pro / Trial / Hospital Ed25519 licenses NEVER burn quota.
 * - Re-running the optimizer on the EXACT same regimen fingerprint never double-counts.
 */
export function isExemptFromOptimizerQuota(params: {
  medCount: number;
  majorConflictCount: number;
  careSetting?: CareSetting;
  isPreset?: boolean;
  hasActiveLicense?: boolean;
  isHospitalUnlocked?: boolean;
  runFingerprint?: string;
  quotaState?: OptimizerQuotaState;
}): boolean {
  if (IS_NATIVE_SHELL) return true;
  if (params.hasActiveLicense || params.isHospitalUnlocked) return true;
  if (params.isPreset) return true;
  if (
    params.medCount <= 4 &&
    params.majorConflictCount <= 1 &&
    (params.careSetting ?? "outpatient") === "outpatient"
  ) {
    return true;
  }
  if (
    params.runFingerprint &&
    params.quotaState?.seenRunFingerprints?.includes(params.runFingerprint)
  ) {
    return true;
  }
  return false;
}

export function getRemainingFreeOptimizerRuns(state: OptimizerQuotaState): number {
  return Math.max(0, FREE_ANON_OPTIMIZER_RUNS - state.usedRealRuns);
}

/** Build an ephemeral, 0%-PHI regimen fingerprint from sorted normalized drug INNs. */
export function buildRegimenFingerprint(inns: string[]): string {
  return inns
    .map((s) => s.trim().toLowerCase())
    .filter(Boolean)
    .sort()
    .join("|")
    .slice(0, 320);
}

export function recordRealOptimizerRun(
  runFingerprint: string,
  now: Date = new Date(),
): OptimizerQuotaState {
  const cur = readOptimizerQuotaState(now);
  if (runFingerprint && cur.seenRunFingerprints.includes(runFingerprint)) {
    return cur;
  }
  const next: OptimizerQuotaState = {
    monthKey: cur.monthKey,
    usedRealRuns: cur.usedRealRuns + 1,
    totalRealRunsEver: cur.totalRealRunsEver + 1,
    seenRunFingerprints: runFingerprint
      ? [...cur.seenRunFingerprints, runFingerprint].slice(-30)
      : cur.seenRunFingerprints,
  };
  if (typeof window !== "undefined") {
    void idbSet(IDB_OPTIMIZER_METER_KEY, next);
    try {
      window.localStorage.setItem(OPTIMIZER_METER_STORAGE_KEY, JSON.stringify(next));
      emitProStateChanged();
    } catch {
      // Ignore storage restrictions
    }
  }
  return next;
}

export const EMPTY_PRO_BRANDING: ProClinicBranding = {
  clinician_name: "",
  specialty_or_role: "",
  registration_number: "",
  clinic_or_pharmacy: "",
  contact_line: "",
  footer_signature: "",
  logo_data_url: null,
};

export const STARTER_CLINICAL_PROTOCOLS: CustomClinicalProtocol[] = [
  {
    id: "proto-post-iam",
    name: "Post-IAM / Stent (DAPT + Estatina + IBP)",
    medications: ["Aspirina", "Clopidogrel", "Atorvastatina", "Bisoprolol", "Pantoprazol"],
    chronic_medications: ["Aspirina", "Clopidogrel", "Atorvastatina", "Bisoprolol", "Pantoprazol"],
    doses: {
      aspirina: "100 mg",
      clopidogrel: "75 mg",
      atorvastatina: "80 mg",
      bisoprolol: "2.5 mg",
      pantoprazol: "40 mg",
    },
    age_band: "65-79",
    created_at_iso: "2026-12-12",
  },
  {
    id: "proto-dm2-hta",
    name: "DM2 + HTA + Dislipidemia (APS)",
    medications: ["Metformina", "Empagliflozina", "Losartán", "Atorvastatina"],
    chronic_medications: ["Metformina", "Empagliflozina", "Losartán", "Atorvastatina"],
    doses: {
      metformina: "850 mg",
      empagliflozina: "10 mg",
      "losartán": "50 mg",
      atorvastatina: "20 mg",
    },
    age_band: "40-64",
    created_at_iso: "2026-12-12",
  },
  {
    id: "proto-hpylori",
    name: "Erradicación H. pylori (Cuádruple con Bismuto)",
    medications: ["Pylera", "Esomeprazol"],
    chronic_medications: [],
    doses: { esomeprazol: "40 mg" },
    age_band: "40-64",
    created_at_iso: "2026-12-12",
  },
];

function emitProStateChanged(): void {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new CustomEvent(PRO_CHANGE_EVENT));
  }
}

export function subscribeProStateChanges(cb: () => void): () => void {
  if (typeof window === "undefined") return () => {};
  window.addEventListener(PRO_CHANGE_EVENT, cb);
  window.addEventListener("storage", cb);
  return () => {
    window.removeEventListener(PRO_CHANGE_EVENT, cb);
    window.removeEventListener("storage", cb);
  };
}

export function loadStoredProLicense(): StoredProLicense | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(LICENSE_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as StoredProLicense;
    if (!parsed?.token || !parsed?.verified?.valid) return null;
    if (parsed.verified.expires_at_iso) {
      const todayIso = new Date().toISOString().slice(0, 10);
      if (parsed.verified.expires_at_iso < todayIso) {
        return null;
      }
    }
    return parsed;
  } catch {
    return null;
  }
}

export function saveStoredProLicense(stored: StoredProLicense): void {
  if (typeof window === "undefined") return;
  try {
    const serialized = JSON.stringify(stored);
    window.localStorage.setItem(LICENSE_STORAGE_KEY, serialized);
    void saveSecureNativeItem(LICENSE_STORAGE_KEY, serialized);
    emitProStateChanged();
  } catch {
    // Ignore restricted storage
  }
}

export async function hydrateStoredProLicenseFromNative(): Promise<StoredProLicense | null> {
  const local = loadStoredProLicense();
  if (local) return local;
  if (typeof window === "undefined") return null;
  try {
    const raw = await readSecureNativeItem(LICENSE_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as StoredProLicense;
    if (!parsed?.token || !parsed?.verified?.valid) return null;
    if (parsed.verified.expires_at_iso) {
      const todayIso = new Date().toISOString().slice(0, 10);
      if (parsed.verified.expires_at_iso < todayIso) return null;
    }
    window.localStorage.setItem(LICENSE_STORAGE_KEY, raw);
    emitProStateChanged();
    return parsed;
  } catch {
    return null;
  }
}

export function clearStoredProLicense(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(LICENSE_STORAGE_KEY);
    void removeSecureNativeItem(LICENSE_STORAGE_KEY);
    emitProStateChanged();
  } catch {
    // Ignore
  }
}

export function loadProBranding(): ProClinicBranding {
  if (typeof window === "undefined") return { ...EMPTY_PRO_BRANDING };
  try {
    const raw = window.localStorage.getItem(BRANDING_STORAGE_KEY);
    if (!raw) return { ...EMPTY_PRO_BRANDING };
    const parsed = JSON.parse(raw) as Partial<ProClinicBranding>;
    return {
      clinician_name: parsed.clinician_name || "",
      specialty_or_role: parsed.specialty_or_role || "",
      registration_number: parsed.registration_number || "",
      clinic_or_pharmacy: parsed.clinic_or_pharmacy || "",
      contact_line: parsed.contact_line || "",
      footer_signature: parsed.footer_signature || "",
      logo_data_url: typeof parsed.logo_data_url === "string" ? parsed.logo_data_url : null,
    };
  } catch {
    return { ...EMPTY_PRO_BRANDING };
  }
}

export function saveProBranding(branding: ProClinicBranding): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(BRANDING_STORAGE_KEY, JSON.stringify(branding));
    emitProStateChanged();
  } catch {
    // Ignore quota errors
  }
}

export function hasActiveBrandingContent(branding: ProClinicBranding | null | undefined): boolean {
  if (!branding) return false;
  return Boolean(
    branding.clinician_name.trim() ||
      branding.clinic_or_pharmacy.trim() ||
      branding.logo_data_url,
  );
}

/** Resize an uploaded logo image locally to <= 220px PNG so localStorage stays fast & tiny (0% server upload). */
export async function compressLogoFileToDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error("No se pudo leer el archivo de imagen."));
    reader.onload = () => {
      const img = new Image();
      img.onerror = () => reject(new Error("Formato de imagen no compatible (usa PNG, JPG o WebP)."));
      img.onload = () => {
        const maxSide = 220;
        const scale = Math.min(1, maxSide / Math.max(img.width || 1, img.height || 1));
        const w = Math.max(1, Math.round(img.width * scale));
        const h = Math.max(1, Math.round(img.height * scale));
        const canvas = document.createElement("canvas");
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext("2d");
        if (!ctx) {
          reject(new Error("Canvas no disponible en este navegador."));
          return;
        }
        ctx.clearRect(0, 0, w, h);
        ctx.drawImage(img, 0, 0, w, h);
        resolve(canvas.toDataURL("image/png"));
      };
      img.src = String(reader.result || "");
    };
    reader.readAsDataURL(file);
  });
}

export function loadCustomProtocols(): CustomClinicalProtocol[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(PROTOCOLS_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as CustomClinicalProtocol[]) : [];
  } catch {
    return [];
  }
}

export function saveCustomProtocols(list: CustomClinicalProtocol[]): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(PROTOCOLS_STORAGE_KEY, JSON.stringify(list.slice(0, 40)));
    emitProStateChanged();
  } catch {
    // Ignore
  }
}

/** Parse quick pasted prescription / hospital Kardex lists cleanly (100% local, scrubs EHR headers & PHI · 0% PHI). */
const EHR_HEADER_LINE_RE =
  /^(?:paciente|nombre|apellidos?|rut|run|dni|cpf|curp|c[eé]dula|ficha|historia(?:\s+cl[ií]nica)?|cama|box|habitaci[oó]n|pabell[oó]n|servicio|unidad|diagn[oó]stico|dx|edad|sexo|fecha|ingreso|egreso|alergias?|indicaciones?\s+m[eé]dicas?|kardex|epicrisis|m[eé]dico|dr\.?|dra\.?)(?:\s*[:#-]|(?:\s+(?:n[°ºo.]?\s*)?\S))/i;

const PHI_STANDALONE_RE =
  /(?:\b\d{1,2}\.?\d{3}\.?\d{3}-[\dkK]\b|[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}|\+?\d[\d\s()-]{7,}\d)/;

export function parseBulkMedicationList(
  rawText: string,
  maxItems = 18,
): Array<{ name: string; dose: string }> {
  const safeMax = Math.max(1, Math.min(40, Math.floor(maxItems)));
  // 1. Scrub PHI/EHR header lines BEFORE splitting on commas, and preserve Spanish decimal commas (e.g. "2,5 mg", "12,5 mcg")!
  const preCleanedLines = rawText
    .replace(/\r/g, "\n")
    .split("\n")
    .map((line) => line.replace(/^\s*(?:\d+[.)]\s*|[-*▪▸]\s*)/, "").trim())
    .filter((line) => line.length >= 2 && !EHR_HEADER_LINE_RE.test(line) && !PHI_STANDALONE_RE.test(line))
    .map((line) => line.replace(/(\d),(\d)/g, "$1.$2"));

  const tokens = preCleanedLines
    .join("\n")
    .split(/[\n,;•·]+/)
    .map((s) =>
      s
        .replace(/^\s*(?:\d+[.)]\s*|[-*▪▸]\s*)/, "")
        .replace(/\s+/g, " ")
        .trim(),
    )
    .filter((s) => s.length >= 2 && !EHR_HEADER_LINE_RE.test(s) && !PHI_STANDALONE_RE.test(s));

  const seen = new Set<string>();
  const out: Array<{ name: string; dose: string }> = [];
  const doseRe =
    /\b(\d+(?:[.,]\d+)?\s*(?:mg|mcg|ug|g|ui|mEq|mmol)\s*\/\s*(?:\d+(?:[.,]\d+)?\s*)?(?:ml|m2|m²|kg|h|min|d[ií]a)|\d+(?:[.,]\d+)?\s*\/\s*\d+(?:[.,]\d+)?(?:\s*\/\s*\d+(?:[.,]\d+)?)?\s*(?:mg|mcg|g)?|\d+(?:[.,]\d+)?\s*(?:mg|mcg|ug|g|ml|ui|mEq|mmol))\b/i;

  for (const tok of tokens) {
    if (out.length >= safeMax) break;
    // Skip pure date/numeric/vital-sign lines (e.g. "PA 120/80", "22/12/2026")
    if (/^(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|pa\s+\d+|fc\s+\d+|sat\s+\d+|temp\s+\d+)/i.test(tok)) {
      continue;
    }
    const m = doseRe.exec(tok);
    const dose = m ? m[1].trim() : "";
    const cleanName = (m ? tok.replace(m[0], " ") : tok)
      .replace(
        /\s+(?:c\/\d+\s*h|cada\s+\d+\s*h|q\d+h|vo|v\.?o\.?|iv|e\.?v\.?|sc|s\.?c\.?|im|sng|peg|bic|perfusi[oó]n|infusi[oó]n|en\s+\d+\s*ml.*|oral|diario|d[ií]a|dia|noche|ma[ñn]ana|ayunas|sos|prn|stat|bolo)\b.*$/i,
        "",
      )
      .replace(/\s+\((?:iv|ev|vo|sc|im|sng|peg|bic|oral)\)\s*$/i, "")
      .replace(/[^\p{L}\p{N}\s().+\-/]/gu, " ")
      .replace(/\s+/g, " ")
      .trim()
      .slice(0, 120);
    const finalName = cleanName.length >= 2 ? cleanName : tok.replace(/[^\p{L}\p{N}\s().+\-/]/gu, " ").trim().slice(0, 120);
    if (finalName.length < 2) continue;
    const key = finalName.toLowerCase();
    if (!seen.has(key)) {
      seen.add(key);
      out.push({ name: finalName, dose });
    }
  }
  return out;
}

/** Format EHR / HCE clinical note for common LATAM & Spain Electronic Health Record systems. */
export function formatHceClinicalNote(
  data: AnalyzeResponse,
  mode: HceFormatMode,
  branding?: ProClinicBranding | null,
  agreedPlan?: AgreedActionPlan | null,
): string {
  const brief = data.clinical_brief_30s;
  if (!brief) return "";

  const headerSign =
    branding && branding.clinician_name.trim()
      ? `${branding.clinician_name.trim()}${branding.registration_number.trim() ? ` (${branding.registration_number.trim()})` : ""}${branding.clinic_or_pharmacy.trim() ? ` · ${branding.clinic_or_pharmacy.trim()}` : ""}`
      : null;

  const declaredGenos = data.profile_echo.known_genotypes || [];
  const confirmedGenos = declaredGenos.filter(
    (g) => g.evidence_status !== "exploratory_raw_unconfirmed",
  );
  const exploratoryGenos = declaredGenos.filter(
    (g) => g.evidence_status === "exploratory_raw_unconfirmed",
  );
  const pgxAdj = agreedPlan?.pgx_adjustments || [];
  const pgxSummaryLine =
    declaredGenos.length > 0 || pgxAdj.length > 0
      ? [
          confirmedGenos.length > 0
            ? `Genotipos clínicos confirmados: ${confirmedGenos.map((g) => `${g.gene}${g.diplotype ? ` ${g.diplotype}` : ""} (${g.phenotype})`).join(", ")}`
            : null,
          exploratoryGenos.length > 0
            ? `Señales exploratorias en datos crudos SIN CONFIRMAR (requieren ensayo PGx clínico): ${exploratoryGenos.map((g) => `${g.gene}${g.diplotype ? ` ${g.diplotype}` : ""} (${g.phenotype})`).join(", ")}`
            : null,
          pgxAdj.length > 0
            ? `Constancia PGx: ${pgxAdj.map((a) => `${a.summary_es} [${a.evidence_basis_es}${a.certainty_band ? ` · ${a.certainty_band}` : ""}]${a.targeted_test_name_es ? ` {Prueba dirigida: ${a.targeted_test_name_es}}` : ""}${a.technique_limitations_es ? ` {Límite: ${a.technique_limitations_es.slice(0, 120)}}` : ""}`).join(" ; ")}`
            : null,
        ]
          .filter(Boolean)
          .join(" | ")
      : "";

  const confidenceNoteLine =
    data.data_confidence && data.data_confidence.overall_band !== "high_complete"
      ? `${data.data_confidence.headline_pro_es}${data.data_confidence.global_testing_strategy_es ? ` — ${data.data_confidence.global_testing_strategy_es}` : ""}`
      : "";

  if (mode === "standard") {
    return [
      brief.ehr_copy_text_es,
      pgxSummaryLine ? `- Farmacogenética (PGx): ${pgxSummaryLine}.` : "",
      confidenceNoteLine ? `- Certeza/cobertura de datos: ${confidenceNoteLine}` : "",
      headerSign ? `- Revisado por: ${headerSign}` : "",
    ]
      .filter(Boolean)
      .join("\n");
  }

  if (mode === "sbar_sefac") {
    return [
      brief.pharmacist_referral_sbar_es,
      pgxSummaryLine ? `PGx: ${pgxSummaryLine}.` : "",
      confidenceNoteLine ? `Certeza de datos: ${confidenceNoteLine}` : "",
      headerSign ? `Firma profesional: ${headerSign}` : "",
    ]
      .filter(Boolean)
      .join("\n");
  }

  const medsList = data.drugs
    .map(
      (d) =>
        `${d.drug.inn_es}${d.drug.raw_dose_text ? ` ${d.drug.raw_dose_text}` : ""}${d.drug.is_paused_by_md ? " [PAUSADO]" : ""}`,
    )
    .join(" · ");
  const tier1 = data.interactions.filter((i) => i.actionability_tier === "avoid_modify");
  const tier2 = data.interactions.filter((i) => i.actionability_tier === "adjust_monitor");
  const labs = data.monitoring_orders.slice(0, 6).map((m) => `${m.test_name_es} (${m.timing_es})`);

  const allergiesArr = data.profile_echo.allergies || [];
  const renalTag =
    data.profile_echo.renal_status === "moderate_ckd" || data.profile_echo.renal_status === "severe_ckd"
      ? ` · Renal:${data.profile_echo.renal_status}`
      : data.profile_echo.renal_status === "unspecified"
        ? " · Renal:no_verificado"
        : "";
  if (mode === "rayen_trakcare") {
    // Compact single-block APS / Hospital Chile-LATAM format (RAYEN / TrakCare)
    const lines = [
      `CONCILIACIÓN FARMACOLÓGICA (${data.profile_echo.age_band} · ${data.profile_echo.country_iso2}${renalTag}${allergiesArr.length > 0 ? ` · Alergias:${allergiesArr.join(",")}` : ""})`,
      `FÁRMACOS (${data.drugs.length}): ${medsList}.`,
      pgxSummaryLine ? `FARMACOGENÉTICA (PGx): ${pgxSummaryLine}.` : "",
      confidenceNoteLine ? `CERTEZA DE DATOS: ${confidenceNoteLine}` : "",
      tier1.length > 0
        ? `ALERTAS TIER 1 (${tier1.length}): ${tier1.map((i) => `${i.drug_a_es}+${i.drug_b_es} [${i.title_es}]`).join(" | ")}.`
        : "ALERTAS TIER 1: Sin contraindicaciones mayores detectadas.",
      tier2.length > 0
        ? `VIGILAR/AJUSTAR (${tier2.length}): ${tier2.slice(0, 5).map((i) => `${i.drug_a_es}+${i.drug_b_es}`).join(", ")}.`
        : "",
      data.anticholinergic_burden && data.anticholinergic_burden.total_acb_score >= 2
        ? `CARGA ANTICOLINÉRGICA/SEDANTE: ACB=${data.anticholinergic_burden.total_acb_score} (${data.anticholinergic_burden.sedative_count} sedantes).`
        : "",
      labs.length > 0 ? `PLAN MONITOREO: ${labs.join("; ")}.` : "",
      headerSign ? `PROFESIONAL: ${headerSign}.` : "",
      `Ref: Concomitant Pascal v${APP_VERSION} (CPIC/FDA/AEMPS · No-SaMD).`,
    ].filter(Boolean);
    return lines.join("\n");
  }

  // "selene_diraya" — Spain SNS / Hospital structured SOAP-like conciliation block
  const prmSafety = brief.prm_safety_bullets_es || [];
  const prmEff = brief.prm_effectiveness_bullets_es || [];
  const prmNeed = brief.prm_need_bullets_es || [];
  const lines = [
    `[REVISIÓN DE CONCILIACIÓN FARMACOTERAPÉUTICA · SNS / HCE]`,
    `Perfil: ${data.profile_echo.age_band} | País: ${data.country_context.country_name_es} | Renal: ${data.profile_echo.renal_status} | Hepático: ${data.profile_echo.hepatic_status}${allergiesArr.length > 0 ? ` | RAM/Alergias: ${allergiesArr.join(", ")}` : ""}`,
    `Tratamiento evaluado (${data.drugs.length}): ${medsList}`,
    pgxSummaryLine ? `Farmacogenómica (PGx · AEMPS MUH 16/2024 / CPIC): ${pgxSummaryLine}` : "",
    confidenceNoteLine ? `Certeza y cobertura del análisis: ${confidenceNoteLine}` : "",
    `PRM Seguridad: ${prmSafety.length > 0 ? prmSafety.join(" ; ") : "Sin PRM críticos"}`,
    prmEff.length > 0 ? `PRM Efectividad: ${prmEff.join(" ; ")}` : "",
    prmNeed.length > 0 ? `PRM Necesidad: ${prmNeed.join(" ; ")}` : "",
    tier1.length > 0
      ? `Interacciones prioritarias (${tier1.length}): ${tier1.map((i) => `${i.drug_a_es}+${i.drug_b_es} (${i.source})`).join(" ; ")}`
      : "",
    labs.length > 0 ? `Seguimiento analítico sugerido: ${labs.join(" ; ")}` : "",
    headerSign ? `Validación clínica: ${headerSign}` : "",
    `Fuente de apoyo informativo: Concomitant Pascal (AEMPS CIMA / EMA / FDA / CPIC CC0).`,
  ].filter(Boolean);
  return lines.join("\n");
}
