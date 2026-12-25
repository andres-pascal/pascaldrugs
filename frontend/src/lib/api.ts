import { IS_NATIVE_SHELL, LICENSE_ISSUER_URL } from "./brand";
import { getHospitalAccessKeyInSession } from "./hospitalAccess";
import { loadStoredProLicense } from "./proLicense";
import type {
  AnalyzeRequest,
  AnalyzeResponse,
  BiogeogGroupOption,
  BoxTextMatchResponse,
  CatalogContextResponse,
  CimaBarcodeResult,
  CountryOption,
  DrugPosologyReference,
  DrugSearchItem,
  FullResolutionBundle,
  GraphAtlasResponse,
  GuidelineCatalogResponse,
  LabReferenceCatalogResponse,
  PassiveAdrAssessment,
  PassiveAdrCheckRequest,
  PresetRegimen,
  ProLicenseVerifyResponse,
  QuickMonographResponse,
  RegimenOptimizeRequest,
  RegimenOptimizeResponse,
  SupplementsCatalogResponse,
  SupportedGeneOption,
  VaccineGuidancePayload,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "/api/v1";

export class ApiHttpError extends Error {
  status: number;
  retryAfterSec?: number;
  constructor(message: string, status: number, retryAfterSec?: number) {
    super(message);
    this.name = "ApiHttpError";
    this.status = status;
    this.retryAfterSec = retryAfterSec;
  }
}

function mapFriendlyError(status: number, fallbackDetail?: string, retryAfterSec?: number): string {
  if (status === 403) {
    return fallbackDetail || "El módulo Hospitalario está bloqueado temporalmente y requiere contraseña de acceso.";
  }
  if (status === 422) {
    return (
      fallbackDetail ||
      "Revisa los datos ingresados: usa entre 1 y 18 medicamentos válidos (hasta 28 en Polifarmacia compleja o 40 en Hospitalario) sin símbolos extraños."
    );
  }
  if (status === 429) {
    if (retryAfterSec && retryAfterSec > 0) {
      return `Se realizaron demasiadas consultas seguidas. Espera ${retryAfterSec} segundos e intenta nuevamente.`;
    }
    return fallbackDetail || "Se realizaron demasiadas consultas seguidas. Espera unos segundos e intenta nuevamente.";
  }
  if (status === 504) {
    return "Las bases científicas externas tardaron demasiado en responder. Intenta de nuevo en unos segundos.";
  }
  if (status >= 500) {
    return fallbackDetail || "El servicio de análisis no está disponible temporalmente. Intenta nuevamente en un momento.";
  }
  return fallbackDetail || "No fue posible completar la consulta. Verifica tu conexión e intenta nuevamente.";
}

async function fetchJson<T>(
  path: string,
  init?: RequestInit & { timeoutMs?: number },
): Promise<T> {
  const { timeoutMs = 55_000, signal: externalSignal, ...rest } = init || {};
  const controller = new AbortController();
  let timedOut = false;
  const timeout = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);

  const onExternalAbort = () => controller.abort();
  if (externalSignal) {
    if (externalSignal.aborted) {
      clearTimeout(timeout);
      throw new DOMException("Aborted", "AbortError");
    }
    externalSignal.addEventListener("abort", onExternalAbort, { once: true });
  }

  try {
    const res = await fetch(`${API_BASE}${path}`, {
      ...rest,
      signal: controller.signal,
      headers: {
        "Content-Type": "application/json",
        ...(IS_NATIVE_SHELL ? { "X-Pascal-Native-Shell": "1" } : {}),
        ...(rest.headers || {}),
      },
    });
    if (!res.ok) {
      let parsedDetail: string | undefined;
      try {
        const errJson = (await res.json()) as { detail?: unknown };
        if (typeof errJson?.detail === "string") {
          parsedDetail = errJson.detail;
        } else if (Array.isArray(errJson?.detail) && errJson.detail.length > 0) {
          const first = errJson.detail[0] as { msg?: unknown } | undefined;
          if (typeof first?.msg === "string") {
            parsedDetail = first.msg;
          }
        }
      } catch {
        // Ignore non-JSON error pages (never leak raw HTML/stack traces)
      }
      const retryRaw = res.headers.get("retry-after");
      const retrySec = retryRaw ? Number.parseInt(retryRaw, 10) : undefined;
      throw new ApiHttpError(
        mapFriendlyError(res.status, parsedDetail, Number.isFinite(retrySec) ? retrySec : undefined),
        res.status,
        Number.isFinite(retrySec) ? retrySec : undefined,
      );
    }
    return (await res.json()) as T;
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      if (timedOut && !externalSignal?.aborted) {
        throw new ApiHttpError(
          "La consulta tardó demasiado en responder (tiempo agotado). Intenta nuevamente.",
          504,
        );
      }
      throw err;
    }
    if (err instanceof ApiHttpError) {
      throw err;
    }
    if (err instanceof TypeError) {
      throw new Error(
        "No se pudo conectar con el servidor de Concomitant Pascal. Verifica tu conexión a internet e intenta nuevamente.",
      );
    }
    if (err instanceof Error) {
      throw err;
    }
    throw new Error("No se pudo conectar con el servicio de consulta. Intenta nuevamente.");
  } finally {
    clearTimeout(timeout);
    externalSignal?.removeEventListener("abort", onExternalAbort);
  }
}

export async function getCountries(
  lang: "es" | "en" | "pt" = "es",
  signal?: AbortSignal,
): Promise<{
  countries: CountryOption[];
  biogeographical_groups: BiogeogGroupOption[];
  supported_genes: SupportedGeneOption[];
}> {
  return fetchJson(`/countries?lang=${encodeURIComponent(lang)}`, { signal, timeoutMs: 15_000 });
}

export async function getRegimens(
  lang: "es" | "en" | "pt" = "es",
  signal?: AbortSignal,
): Promise<PresetRegimen[]> {
  return fetchJson(`/regimens?lang=${encodeURIComponent(lang)}`, { signal, timeoutMs: 15_000 });
}

export async function getCatalogContext(
  lang: "es" | "en" | "pt" = "es",
  signal?: AbortSignal,
): Promise<CatalogContextResponse> {
  return fetchJson(`/catalog/context?lang=${encodeURIComponent(lang)}`, { signal, timeoutMs: 15_000 });
}

export async function searchDrugs(
  query: string,
  countryIso2 = "CL",
  signal?: AbortSignal,
  lang: "es" | "en" | "pt" = "es",
  category: "all" | "medication" | "supplement" = "all",
): Promise<DrugSearchItem[]> {
  const params = new URLSearchParams({
    q: query,
    country_iso2: countryIso2,
    lang,
    category,
    limit: "10",
  });
  return fetchJson(`/drugs/search?${params.toString()}`, {
    headers: buildLicenseHeader(),
    signal,
    timeoutMs: 12_000,
  });
}

export async function getSupplementsCatalog(
  lang: "es" | "en" | "pt" = "es",
  signal?: AbortSignal,
): Promise<SupplementsCatalogResponse> {
  return fetchJson(`/supplements?lang=${encodeURIComponent(lang)}`, { signal, timeoutMs: 15_000 });
}

export async function getDrugQuickMonograph(
  query: string,
  lang: "es" | "en" | "pt" = "es",
  countryIso2 = "CL",
  signal?: AbortSignal,
): Promise<QuickMonographResponse> {
  const params = new URLSearchParams({ q: query.trim(), lang, country_iso2: countryIso2 });
  return fetchJson(`/drugs/monograph?${params.toString()}`, { signal, timeoutMs: 12_000 });
}

export async function resolveCimaBarcode(
  code: string,
  signal?: AbortSignal,
): Promise<CimaBarcodeResult> {
  const params = new URLSearchParams({ code: code.trim() });
  return fetchJson(`/cima/barcode?${params.toString()}`, { signal, timeoutMs: 12_000 });
}

export async function matchMedicationBoxText(
  rawText: string,
  countryIso2 = "CL",
  lang: "es" | "en" | "pt" = "es",
  documentKind: "auto" | "box" | "prescription" | "receipt" = "auto",
  signal?: AbortSignal,
): Promise<BoxTextMatchResponse> {
  return fetchJson("/drugs/match-box-text", {
    method: "POST",
    body: JSON.stringify({
      raw_text: rawText.slice(0, 6000),
      country_iso2: countryIso2.toUpperCase(),
      lang,
      document_kind: documentKind,
    }),
    signal,
    timeoutMs: 12_000,
  });
}

export async function verifyHospitalAccessCode(
  code: string,
  signal?: AbortSignal,
): Promise<{ unlocked: boolean; detail_es: string }> {
  return fetchJson("/hospital/unlock", {
    method: "POST",
    body: JSON.stringify({ code: code.trim() }),
    signal,
    timeoutMs: 12_000,
  });
}

function buildLicenseHeader(): Record<string, string> {
  const lic = loadStoredProLicense();
  return lic?.token ? { "X-Pascal-License": lic.token } : {};
}

function buildHospitalHeaders(careSetting?: string): Record<string, string> {
  const headers: Record<string, string> = buildLicenseHeader();
  if (careSetting !== "emergency_ed" && careSetting !== "hospital_ward" && careSetting !== "icu") return headers;
  const key = getHospitalAccessKeyInSession();
  if (key) headers["X-Hospital-Access-Key"] = key;
  return headers;
}

export async function analyzeMedications(
  payload: AnalyzeRequest,
  signal?: AbortSignal,
): Promise<AnalyzeResponse> {
  return fetchJson("/analyze", {
    method: "POST",
    headers: buildHospitalHeaders(payload.profile?.care_setting),
    body: JSON.stringify(payload),
    signal,
    timeoutMs: 60_000,
  });
}

export async function optimizeRegimen(
  payload: RegimenOptimizeRequest,
  signal?: AbortSignal,
): Promise<RegimenOptimizeResponse> {
  return fetchJson("/optimize-regimen", {
    method: "POST",
    headers: buildHospitalHeaders(payload.profile?.care_setting),
    body: JSON.stringify(payload),
    signal,
    timeoutMs: 25_000,
  });
}

export async function verifyOptimizerBundle(
  payload: RegimenOptimizeRequest,
  signal?: AbortSignal,
): Promise<FullResolutionBundle> {
  return fetchJson("/optimize-regimen/verify-bundle", {
    method: "POST",
    headers: buildHospitalHeaders(payload.profile?.care_setting),
    body: JSON.stringify(payload),
    signal,
    timeoutMs: 20_000,
  });
}

export async function checkPassiveAdr(
  payload: PassiveAdrCheckRequest,
  signal?: AbortSignal,
): Promise<PassiveAdrAssessment> {
  return fetchJson("/passive-adr-check", {
    method: "POST",
    headers: buildHospitalHeaders(payload.profile?.care_setting),
    body: JSON.stringify(payload),
    signal,
    timeoutMs: 15_000,
  });
}

export async function suggestMissingDrug(
  term: string,
  signal?: AbortSignal,
): Promise<{ status: string; message_es: string }> {
  return fetchJson("/cube/suggest-term", {
    method: "POST",
    body: JSON.stringify({ term: term.trim() }),
    signal,
    timeoutMs: 10_000,
  });
}

export async function submitPilotFeedback(
  payload: {
    role: "patient" | "caregiver" | "clinician" | "pharmacist";
    country_iso2: string;
    helpfulness: number;
    category: "very_clear" | "missing_brand" | "interaction_helpful" | "schedule_helpful" | "confusing_ui" | "other";
  },
  signal?: AbortSignal,
): Promise<{ status: string; message_es: string }> {
  return fetchJson("/pilot/feedback", {
    method: "POST",
    body: JSON.stringify(payload),
    signal,
    timeoutMs: 10_000,
  });
}

export async function verifyProLicense(
  token: string,
  signal?: AbortSignal,
): Promise<ProLicenseVerifyResponse> {
  return fetchJson("/license/verify", {
    method: "POST",
    body: JSON.stringify({ token: token.trim() }),
    signal,
    timeoutMs: 12_000,
  });
}

export interface ProTrialRequestResponse {
  ok: boolean;
  plan?: string;
  token?: string;
  activation_url?: string;
  expires_at_iso?: string;
  days_valid?: number;
  already_issued?: boolean;
  detail_es: string;
}

/** Request an instant 14-day no-card Pro trial token from the air-gapped Cloudflare Worker (0% PHI). */
export async function requestProTrialLicense(
  email: string,
  roleLabel: string,
  signal?: AbortSignal,
): Promise<ProTrialRequestResponse> {
  if (!LICENSE_ISSUER_URL) {
    throw new Error(
      "El emisor automático aún no está conectado; solicita tu prueba gratis de 14 días a soporte@drugsconcomitant.com.",
    );
  }
  const res = await fetch(`${LICENSE_ISSUER_URL}/v1/trial/request`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      email: email.trim(),
      role_label: roleLabel.trim() || "Profesional Clínico",
    }),
    signal,
  });
  const data = (await res.json().catch(() => ({}))) as Partial<ProTrialRequestResponse>;
  if (!res.ok || !data.ok) {
    throw new Error(
      data.detail_es || "No se pudo emitir la prueba gratuita en este momento. Intenta nuevamente.",
    );
  }
  return {
    ok: true,
    plan: data.plan,
    token: data.token,
    activation_url: data.activation_url,
    expires_at_iso: data.expires_at_iso,
    days_valid: data.days_valid,
    detail_es: data.detail_es || "Prueba Pro de 14 días activada.",
  };
}

export async function getGuidelinesCatalog(
  countryIso2 = "CL",
  includeLocalDelta = true,
  domain?: string,
  signal?: AbortSignal,
  lang: "es" | "en" | "pt" = "es",
): Promise<GuidelineCatalogResponse> {
  const params = new URLSearchParams({
    country_iso2: countryIso2.toUpperCase(),
    include_local_delta: includeLocalDelta ? "true" : "false",
    lang,
  });
  if (domain) {
    params.set("domain", domain);
  }
  return fetchJson(`/guidelines?${params.toString()}`, { signal, timeoutMs: 12_000 });
}

export async function getLabReferenceCatalog(
  drugsCsv?: string,
  signal?: AbortSignal,
  lang: "es" | "en" | "pt" = "es",
): Promise<LabReferenceCatalogResponse> {
  const params = new URLSearchParams({ lang });
  if (drugsCsv && drugsCsv.trim()) {
    params.set("drugs", drugsCsv.trim());
  }
  return fetchJson(`/labs/reference?${params.toString()}`, { signal, timeoutMs: 12_000 });
}

export async function getVaccinesCatalog(
  options: {
    countryIso2?: string;
    ageBand?: string;
    pediatricSubBand?: string | null;
    pregnant?: boolean;
    immunosuppressed?: boolean;
    anticoagulated?: boolean;
    latexAllergy?: boolean;
    lang?: "es" | "en" | "pt";
  } = {},
  signal?: AbortSignal,
): Promise<VaccineGuidancePayload> {
  const params = new URLSearchParams({
    country_iso2: (options.countryIso2 || "CL").toUpperCase(),
    age_band: options.ageBand || "40-64",
    lang: options.lang || "es",
  });
  if (options.pediatricSubBand) {
    params.set("pediatric_sub_band", options.pediatricSubBand);
  }
  if (options.pregnant) params.set("pregnant", "true");
  if (options.immunosuppressed) params.set("immunosuppressed", "true");
  if (options.anticoagulated) params.set("anticoagulated", "true");
  if (options.latexAllergy) params.set("latex_allergy", "true");
  return fetchJson(`/vaccines/catalog?${params.toString()}`, { signal, timeoutMs: 12_000 });
}

export async function getPharmacologicalGraphAtlas(
  signal?: AbortSignal,
): Promise<GraphAtlasResponse> {
  return fetchJson("/graph/atlas", { signal, timeoutMs: 15_000 });
}

export async function getDrugPosologyReference(
  query: string,
  options: {
    ageBand?: string;
    renalStatus?: string;
    renalContext?: string;
    hepaticStatus?: string;
    hepaticChildPugh?: string;
    pediatricSubBand?: string | null;
    isFrailOlderAdult?: boolean;
    pregnant?: boolean;
    lactating?: boolean;
    weightKg?: number | null;
    activeInns?: string[];
    lang?: "es" | "en" | "pt";
  } = {},
  signal?: AbortSignal,
): Promise<DrugPosologyReference> {
  const params = new URLSearchParams({
    q: query.trim(),
    age_band: options.ageBand || "40-64",
    renal_status: options.renalStatus || "normal",
    hepatic_status: options.hepaticStatus || "normal",
    lang: options.lang || "es",
  });
  if (options.renalContext && options.renalContext !== "none") params.set("renal_context", options.renalContext);
  if (options.hepaticChildPugh && options.hepaticChildPugh !== "none") {
    params.set("hepatic_child_pugh", options.hepaticChildPugh);
  }
  if (options.pediatricSubBand) params.set("pediatric_sub_band", options.pediatricSubBand);
  if (options.isFrailOlderAdult) params.set("is_frail_older_adult", "true");
  if (options.pregnant) params.set("pregnant", "true");
  if (options.lactating) params.set("lactating", "true");
  if (typeof options.weightKg === "number" && options.weightKg >= 2 && options.weightKg <= 250) {
    params.set("weight_kg", String(options.weightKg));
  }
  if (options.activeInns && options.activeInns.length > 0) {
    params.set("active_inns", options.activeInns.join(","));
  }
  return fetchJson(`/posology/reference?${params.toString()}`, { signal, timeoutMs: 10_000 });
}
