/**
 * Pure 0ms client-side Posology Safety Evaluator, Formatters & mg ↔ mL Arithmetic Verifier (v2.8.0).
 *
 * GOVERNANCE & NO-SaMD NOTICE:
 * - Zero network transmission of clinician-authored doses (0% PHI, offline-ready).
 * - Strictly transparent deterministic threshold & arithmetic verification against backend-supplied
 *   Clean-Room SmPC references (`AnalyzeResponse.posology_references`). Never auto-prescribes.
 */

import type {
  AgreedActionPlan,
  AgreedDrugPosology,
  AnalyzeResponse,
  DrugPosologyReference,
  PosologyAlert,
  PosologyFrequencyCode,
  PosologyStatus,
  PosologyUnit,
} from "./types";

export const POSOLOGY_UNITS: PosologyUnit[] = [
  "mg",
  "mcg",
  "g",
  "mL",
  "unidades",
  "UI",
  "gotas",
  "puff",
  "gota_oft",
  "mcg/h",
  "comp.",
  "cáps.",
  "sobre",
  "parche",
  "aplicación",
];

export const POSOLOGY_STATUS_META: Record<
  PosologyStatus,
  { label_es: string; short_es: string; badgeCls: string }
> = {
  keep: {
    label_es: "Mantener",
    short_es: "MANTENER",
    badgeCls: "bg-slate-100 text-slate-800 ring-slate-300",
  },
  adjust: {
    label_es: "Ajustar",
    short_es: "AJUSTADO",
    badgeCls: "bg-indigo-100 text-indigo-950 ring-indigo-300",
  },
  start: {
    label_es: "Iniciar (nuevo)",
    short_es: "NUEVO",
    badgeCls: "bg-teal-100 text-teal-950 ring-teal-300",
  },
  pause: {
    label_es: "Pausar",
    short_es: "PAUSADO",
    badgeCls: "bg-amber-100 text-amber-950 ring-amber-300",
  },
  stop: {
    label_es: "Suspender",
    short_es: "SUSPENDIDO",
    badgeCls: "bg-rose-700 text-white ring-rose-700",
  },
};

export const FREQUENCY_OPTIONS: Array<{
  code: PosologyFrequencyCode;
  label_es: string;
  short_es: string;
  dosesPerDay: number;
}> = [
  { code: "q24h_am", label_es: "1 vez/día (mañana)", short_es: "c/24 h (AM)", dosesPerDay: 1 },
  { code: "q24h_pm", label_es: "1 vez/día (noche)", short_es: "c/24 h (PM)", dosesPerDay: 1 },
  { code: "q24h_fasting", label_es: "1 vez/día (ayunas)", short_es: "c/24 h (ayunas)", dosesPerDay: 1 },
  { code: "q12h", label_es: "Cada 12 horas", short_es: "c/12 h", dosesPerDay: 2 },
  { code: "q8h", label_es: "Cada 8 horas", short_es: "c/8 h", dosesPerDay: 3 },
  { code: "q6h", label_es: "Cada 6 horas", short_es: "c/6 h", dosesPerDay: 4 },
  { code: "q48h", label_es: "Cada 48 horas", short_es: "c/48 h", dosesPerDay: 0.5 },
  { code: "weekly", label_es: "1 vez/semana (día fijo)", short_es: "1×/semana", dosesPerDay: 1 / 7 },
  { code: "q6m", label_es: "Cada 6 meses", short_es: "c/6 meses", dosesPerDay: 1 / 180 },
  { code: "patch_q72h", label_es: "Parche cada 72 h", short_es: "parche c/72 h", dosesPerDay: 1 / 3 },
  { code: "patch_q7d", label_es: "Parche 1×/semana", short_es: "parche c/7 d", dosesPerDay: 1 / 7 },
  { code: "single_dose", label_es: "Dosis única", short_es: "dosis única", dosesPerDay: 1 },
  { code: "prn", label_es: "Según necesidad (PRN)", short_es: "PRN", dosesPerDay: 1 },
  { code: "non_mtx_days", label_es: "Días SIN metotrexato", short_es: "días sin MTX", dosesPerDay: 6 / 7 },
];

export const WEEKDAY_FULL_ES: Record<string, string> = {
  L: "Lunes",
  M: "Martes",
  X: "Miércoles",
  J: "Jueves",
  V: "Viernes",
  S: "Sábado",
  D: "Domingo",
};

const FREQ_BY_CODE = Object.fromEntries(FREQUENCY_OPTIONS.map((f) => [f.code, f]));

const SYSTEMIC_NSAID_INNS = new Set([
  "ibuprofen",
  "naproxen",
  "diclofenac",
  "ketorolac",
  "meloxicam",
  "celecoxib",
  "etoricoxib",
  "indomethacin",
  "ketoprofen",
  "piroxicam",
  "aceclofenac",
  "dexketoprofen",
]);

const ANTICOAG_INNS = new Set([
  "warfarin",
  "acenocoumarol",
  "apixaban",
  "rivaroxaban",
  "dabigatran",
  "edoxaban",
  "enoxaparin",
]);

export function getFrequencyLabel(code?: string | null, short = false): string {
  if (!code) return "Confirmar horario";
  const found = FREQ_BY_CODE[code];
  if (!found) return code;
  return short ? found.short_es : found.label_es;
}

export function getDosesPerDay(code?: string | null): number {
  if (!code) return 1;
  return FREQ_BY_CODE[code]?.dosesPerDay ?? 1;
}

export function formatNumberClean(val: number): string {
  if (!Number.isFinite(val)) return "";
  const rounded = Math.round(val * 1000) / 1000;
  return String(rounded);
}

/** Shared helper across page.tsx, ActionPlanBuilder, AgreedPlanBanner and caseCodec.ts */
export function hasAgreedPlanContent(plan: AgreedActionPlan | null | undefined): boolean {
  if (!plan) return false;
  return (
    plan.decisions.length > 0 ||
    (plan.posologies?.length ?? 0) > 0 ||
    plan.follow_up_labs.length > 0 ||
    (plan.guideline_references_es?.length ?? 0) > 0 ||
    plan.clinician_note_es.trim().length > 0
  );
}

/** Format a single posology row concisely for badges, banners, print tables, and .ics */
export function formatPosologySummary(p: AgreedDrugPosology): string {
  if (p.status === "stop") return "SUSPENDIDO — retirar del pastillero";
  if (p.status === "pause") {
    return p.resume_days && p.resume_days > 0
      ? `PAUSADO — reanudar en ${p.resume_days} días`
      : "PAUSADO — confirmar reanudación en consulta";
  }
  const parts: string[] = [];
  if (typeof p.dose_value === "number" && p.dose_value > 0) {
    parts.push(`${formatNumberClean(p.dose_value)} ${p.dose_unit || "mg"}`);
  }
  if (p.conc_mg && p.conc_ml) {
    parts.push(`(frasco ${formatNumberClean(p.conc_mg)} mg/${formatNumberClean(p.conc_ml)} mL)`);
  }
  if (p.frequency_code) {
    const freqTxt = getFrequencyLabel(p.frequency_code);
    if (p.frequency_code === "weekly" && p.weekly_day) {
      parts.push(`${freqTxt} — ${WEEKDAY_FULL_ES[p.weekly_day] || p.weekly_day}`);
    } else {
      parts.push(freqTxt);
    }
  }
  if (p.duration_days && p.duration_days > 0) {
    parts.push(`${p.duration_days} días`);
  } else if (p.status === "keep" || p.status === "adjust") {
    parts.push("Continuo");
  }
  return parts.join(" · ") || "Confirmar pauta";
}

/** Deterministic transparent mg ↔ mL unit arithmetic (No-SaMD: never prescribes, solely converts entered numbers). */
export function computeLiquidEquivalence(p: AgreedDrugPosology): {
  mgPerDose: number | null;
  mlPerDose: number | null;
  mgPerDay: number | null;
  mgPerMl: number | null;
} {
  if (
    typeof p.dose_value !== "number" ||
    p.dose_value <= 0 ||
    typeof p.conc_mg !== "number" ||
    typeof p.conc_ml !== "number" ||
    p.conc_mg <= 0 ||
    p.conc_ml <= 0
  ) {
    return { mgPerDose: null, mlPerDose: null, mgPerDay: null, mgPerMl: null };
  }
  const mgPerMl = p.conc_mg / p.conc_ml;
  const dpd = getDosesPerDay(p.frequency_code);
  if (p.dose_unit === "mL") {
    const mgPerDose = Math.round(p.dose_value * mgPerMl * 100) / 100;
    return {
      mgPerDose,
      mlPerDose: p.dose_value,
      mgPerDay: Math.round(mgPerDose * dpd * 100) / 100,
      mgPerMl: Math.round(mgPerMl * 100) / 100,
    };
  }
  if (p.dose_unit === "mg") {
    const mlPerDose = Math.round((p.dose_value / mgPerMl) * 100) / 100;
    return {
      mgPerDose: p.dose_value,
      mlPerDose,
      mgPerDay: Math.round(p.dose_value * dpd * 100) / 100,
      mgPerMl: Math.round(mgPerMl * 100) / 100,
    };
  }
  return { mgPerDose: null, mlPerDose: null, mgPerDay: null, mgPerMl: Math.round(mgPerMl * 100) / 100 };
}

/** Convert an entered posology dose into the reference's canonical unit when mathematically unambiguous. */
function convertSingleDoseToCanonical(
  p: AgreedDrugPosology,
  ref: DrugPosologyReference,
): number | null {
  if (typeof p.dose_value !== "number" || p.dose_value <= 0) return null;
  const unit = (p.dose_unit || "").trim();
  if (unit === ref.canonical_unit) return p.dose_value;
  if (unit === "g" && ref.canonical_unit === "mg") return p.dose_value * 1000;
  if (unit === "mcg" && ref.canonical_unit === "mg") return p.dose_value / 1000;
  if (unit === "mL" && ref.canonical_unit === "mg" && p.conc_mg && p.conc_ml && p.conc_ml > 0) {
    return p.dose_value * (p.conc_mg / p.conc_ml);
  }
  return null;
}

/** Build a deterministic fingerprint of all current critical alerts (for clinician override binding). */
export function buildCriticalAlertsFingerprint(alerts: PosologyAlert[]): string {
  const crits = alerts
    .filter((a) => a.severity === "critical")
    .map((a) => `${a.alert_id}|${a.drug_inn_en}|${a.title_es}`)
    .sort();
  return crits.join(";;");
}

/**
 * Run all 10 deterministic prescribing-error detectors on the current clinician posology list.
 * Runs synchronously in <1 ms on every keystroke with 0% PHI leaving the browser.
 */
export function evaluatePosologyAlerts(
  posologies: AgreedDrugPosology[],
  data: AnalyzeResponse,
  extraRefs?: Record<string, DrugPosologyReference>,
): PosologyAlert[] {
  const alerts: PosologyAlert[] = [];
  const refByInn: Record<string, DrugPosologyReference> = {};
  for (const r of data.posology_references || []) {
    refByInn[r.inn_en.toLowerCase()] = r;
  }
  if (extraRefs) {
    for (const [k, v] of Object.entries(extraRefs)) {
      refByInn[k.toLowerCase()] = v;
    }
  }

  const majorAllergyInns = new Set(
    (data.allergy_alerts || [])
      .filter((a) => a.severity === "major")
      .map((a) => a.drug_inn_en.toLowerCase()),
  );
  const weightKg =
    data.profile_echo.age_band === "0-17" &&
    typeof data.profile_echo.weight_kg === "number" &&
    data.profile_echo.weight_kg > 0
      ? data.profile_echo.weight_kg
      : null;

  const activeItems = posologies.filter(
    (p) => p.status === "keep" || p.status === "adjust" || p.status === "start",
  );
  const hasActiveMtx = activeItems.some((p) => p.drug_inn_en.toLowerCase() === "methotrexate");

  // Track cumulative daily acetaminophen across standalone + FDC rows
  let totalApapDailyMg = 0;
  const apapSources: string[] = [];
  const activeNsaids: string[] = [];
  const activeAnticoags: string[] = [];

  for (const p of activeItems) {
    const inn = p.drug_inn_en.toLowerCase();
    const ref = refByInn[inn];
    const hasDose = typeof p.dose_value === "number" && p.dose_value > 0;
    const unit = (p.dose_unit || "").trim();
    const freq = (p.frequency_code || "").trim();
    const dpd = getDosesPerDay(freq);

    if (SYSTEMIC_NSAID_INNS.has(inn)) activeNsaids.push(p.drug_display_es);
    if (ANTICOAG_INNS.has(inn)) activeAnticoags.push(p.drug_display_es);

    // 10A. Active dosing on major allergy
    if (majorAllergyInns.has(inn)) {
      alerts.push({
        alert_id: `allergy_${inn}`,
        rule_id: "ALLERGY_OR_CONTRAINDICATION",
        severity: "critical",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: `Dosis activa en fármaco con ALERGIA MAYOR declarada (${p.drug_display_es})`,
        detail_es: `El perfil del paciente reporta alergia compatible con ${p.drug_display_es}. Pautar dosis activa supone riesgo de reacción grave.`,
        suggested_check_es: "Marcar como «Suspender» o sustituir por alternativa sin reactividad cruzada.",
        source: "Perfil de alergias + Ficha técnica",
        quick_fix_label_es: "Marcar como Suspender",
        quick_fix_patch: { status: "stop" },
      });
    }

    // 10B. Profile contraindication (e.g. severe CKD metformin / methotrexate, DDI contra)
    if (ref?.is_contraindicated_in_profile && ref.contraindication_reason_es) {
      alerts.push({
        alert_id: `contra_${inn}`,
        rule_id: "ALLERGY_OR_CONTRAINDICATION",
        severity: "critical",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: `Contraindicación / evitar en este perfil (${p.drug_display_es})`,
        detail_es: ref.contraindication_reason_es,
        suggested_check_es: "Valorar suspensión o alternativa terapéutica compatible con el perfil.",
        source: ref.official_source,
        quick_fix_label_es: "Marcar como Suspender",
        quick_fix_patch: { status: "stop" },
      });
    }

    // 1. Weekly / Non-Daily Fatal-Error Trap
    if (ref && freq && ref.forbidden_frequencies.includes(freq)) {
      const fixFreq = (ref.default_frequency_code || "weekly") as PosologyFrequencyCode;
      alerts.push({
        alert_id: `weekly_trap_${inn}`,
        rule_id: "WEEKLY_AS_DAILY_TRAP",
        severity: "critical",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: `¡ALTO! ${p.drug_display_es} con frecuencia prohibida (${getFrequencyLabel(freq)})`,
        detail_es:
          ref.high_alert_note_es ||
          `${p.drug_display_es} no se administra en pauta diaria habitual; la administración diaria puede causar toxicidad grave.`,
        suggested_check_es: `Cambiar a ${getFrequencyLabel(fixFreq)} y fijar el día exacto.`,
        source: ref.official_source,
        quick_fix_label_es: `Cambiar a ${getFrequencyLabel(fixFreq, true)}`,
        quick_fix_patch: { frequency_code: fixFreq, weekly_day: fixFreq === "weekly" ? "L" : undefined },
      });
    }

    // Special Alendronate 70 mg daily trap (since 10 mg daily is allowed, 70 mg daily is fatal!)
    if (
      inn === "alendronate" &&
      hasDose &&
      (p.dose_value as number) >= 35 &&
      freq !== "weekly"
    ) {
      alerts.push({
        alert_id: `alendronate_70_daily`,
        rule_id: "WEEKLY_AS_DAILY_TRAP",
        severity: "critical",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: `¡ALTO! Alendronato ${formatNumberClean(p.dose_value as number)} mg es SEMANAL (no diario)`,
        detail_es:
          "La presentación de 70 mg (o 35 mg) se administra 1 vez por semana; la toma diaria produce esofagitis erosiva severa.",
        suggested_check_es: "Cambiar frecuencia a 1 vez/semana (día fijo).",
        source: ref?.official_source || "FDA SPL §2 · AEMPS CIMA §4.2",
        quick_fix_label_es: "Cambiar a 1×/semana",
        quick_fix_patch: { frequency_code: "weekly", weekly_day: "L" },
      });
    }

    // Weekly drug missing weekday selection (caution)
    if (freq === "weekly" && !p.weekly_day) {
      alerts.push({
        alert_id: `weekly_day_missing_${inn}`,
        rule_id: "ISMP_NOTATION_OR_HIGH_ALERT",
        severity: "caution",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: `Falta elegir día fijo de la semana para ${p.drug_display_es}`,
        detail_es: "Fijar el día exacto (p. ej. Lunes) reduce drásticamente el riesgo de duplicación semanal en casa.",
        suggested_check_es: "Selecciona un día (L–D) para destacarlo en la hoja impresa y el calendario.",
        source: "OMS Medication Without Harm",
        quick_fix_label_es: "Fijar Lunes",
        quick_fix_patch: { weekly_day: "L" },
      });
    }

    // 2. Unit scale mismatch (mg vs mcg ×1000, etc.)
    if (hasDose && ref && unit && ref.confusable_units.includes(unit)) {
      alerts.push({
        alert_id: `unit_mismatch_${inn}`,
        rule_id: "UNIT_SCALE_MISMATCH",
        severity: "critical",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: `Posible error de unidad (×1000) en ${p.drug_display_es}: «${formatNumberClean(p.dose_value as number)} ${unit}»`,
        detail_es: `${p.drug_display_es} se expresa habitualmente en ${ref.canonical_unit}, no en ${unit}. ${ref.high_alert_note_es || ""}`.trim(),
        suggested_check_es: `Confirmar si corresponde ${formatNumberClean(p.dose_value as number)} ${ref.canonical_unit}.`,
        source: ref.official_source,
        quick_fix_label_es: `Corregir a ${formatNumberClean(p.dose_value as number)} ${ref.canonical_unit}`,
        quick_fix_patch: { dose_unit: ref.canonical_unit as PosologyUnit },
      });
    }

    // 5. Pediatric / Liquid mL or gotas WITHOUT bottle concentration (CRITICAL!)
    if (hasDose && (unit === "mL" || unit === "gotas") && (!p.conc_mg || !p.conc_ml)) {
      const firstLiq = ref?.liquid_concentrations?.[0];
      alerts.push({
        alert_id: `liquid_no_conc_${inn}`,
        rule_id: "PEDIATRIC_MG_KG_AND_LIQUID_TRAP",
        severity: "critical",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: `Falta concentración del frasco (mg/mL) para ${p.drug_display_es} (${formatNumberClean(p.dose_value as number)} ${unit})`,
        detail_es:
          "Indicar volumen en mL o gotas sin especificar la concentración exacta del frasco es una de las causas principales de sobredosis en pediatría (existen frascos de doble fuerza o gotas 10×).",
        suggested_check_es: "Selecciona o escribe la concentración exacta del envase (ej. 250 mg/5 mL).",
        source: ref?.official_source || "OMS / ISMP Seguridad en Líquidos Orales",
        ...(firstLiq
          ? {
              quick_fix_label_es: `Usar ${formatNumberClean(firstLiq.conc_mg)} mg/${formatNumberClean(firstLiq.conc_ml)} mL`,
              quick_fix_patch: { conc_mg: firstLiq.conc_mg, conc_ml: firstLiq.conc_ml },
            }
          : {}),
      });
    }

    // Extreme syringe volume check (caution)
    if (hasDose && unit === "mL" && ((p.dose_value as number) < 0.5 || (p.dose_value as number) > 20)) {
      alerts.push({
        alert_id: `liquid_extreme_vol_${inn}`,
        rule_id: "PEDIATRIC_MG_KG_AND_LIQUID_TRAP",
        severity: "caution",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: `Volumen líquido inusual en ${p.drug_display_es}: ${formatNumberClean(p.dose_value as number)} mL por toma`,
        detail_es: "Verificar la concentración del frasco y confirmar que el volumen sea medible con precisión con jeringa oral.",
        suggested_check_es: "Revisar equivalencia mg ↔ mL antes de entregar la hoja.",
        source: "Verificación aritmética de líquidos",
      });
    }

    // Canonical single & daily dose evaluations (Tier 1 numeric ceilings)
    if (hasDose && ref && ref.coverage_tier === "curated_v1") {
      const singleCanonical = convertSingleDoseToCanonical(p, ref);
      if (singleCanonical !== null) {
        const dailyCanonical = singleCanonical * dpd;
        const weeklyCanonical = freq === "weekly" ? singleCanonical : dailyCanonical * 7;

        // Track cumulative APAP
        if (inn === "acetaminophen") {
          totalApapDailyMg += dailyCanonical;
          apapSources.push(`${p.drug_display_es} (${Math.round(dailyCanonical)} mg/d)`);
        }

        // 2B. 10x / Decimal Outlier
        if (ref.max_single_dose && singleCanonical >= 2.0 * ref.max_single_dose) {
          alerts.push({
            alert_id: `tenfold_${inn}`,
            rule_id: "TENFOLD_DECIMAL_OUTLIER",
            severity: "critical",
            drug_inn_en: inn,
            drug_inn_es: p.drug_display_es,
            title_es: `Posible error decimal / sobredosis en ${p.drug_display_es}: ${formatNumberClean(singleCanonical)} ${ref.canonical_unit}/toma`,
            detail_es: `Ingresado: ${formatNumberClean(singleCanonical)} ${ref.canonical_unit} por toma · Tope habitual por toma en ficha técnica: ${formatNumberClean(ref.max_single_dose)} ${ref.canonical_unit}.`,
            suggested_check_es: "Revisar punto decimal, unidad y presentación antes de continuar.",
            source: ref.official_source,
          });
        } else if (ref.min_plausible_single_dose && singleCanonical < 0.1 * ref.min_plausible_single_dose) {
          alerts.push({
            alert_id: `subtenfold_${inn}`,
            rule_id: "TENFOLD_DECIMAL_OUTLIER",
            severity: "major",
            drug_inn_en: inn,
            drug_inn_es: p.drug_display_es,
            title_es: `Dosis inusualmente baja en ${p.drug_display_es}: ${formatNumberClean(singleCanonical)} ${ref.canonical_unit}`,
            detail_es: `El valor ingresado está más de 10× por debajo del mínimo habitual (${formatNumberClean(ref.min_plausible_single_dose)} ${ref.canonical_unit}). Posible error decimal.`,
            suggested_check_es: "Confirmar cifra y unidad exacta.",
            source: ref.official_source,
          });
        }

        // 3 & 4 & 7. Effective daily cap (adult / renal / hepatic / ≥65 / DDI / alcohol)
        if (
          ref.effective_max_daily_dose &&
          freq !== "weekly" &&
          freq !== "q6m" &&
          freq !== "single_dose" &&
          dailyCanonical > ref.effective_max_daily_dose * 1.001
        ) {
          const tightestCap = (ref.cap_breakdown || []).find(
            (c) => Math.abs(c.max_daily_dose - (ref.effective_max_daily_dose as number)) < 0.01,
          );
          const isDdi = tightestCap?.source_kind === "ddi";
          const isOrganOrAge =
            tightestCap &&
            ["renal", "hepatic", "older_adult", "exposure"].includes(tightestCap.source_kind);
          const isSevereBreach = dailyCanonical >= ref.effective_max_daily_dose * 1.5;

          alerts.push({
            alert_id: `daily_cap_${inn}`,
            rule_id: isDdi
              ? "DDI_DEPENDENT_MAX_DOSE"
              : isOrganOrAge
                ? "ORGAN_OR_AGE_CAP_EXCEEDED"
                : "CEILING_OR_DURATION_EXCEEDED",
            severity: isSevereBreach || (isDdi && tightestCap?.max_daily_dose <= 20) ? "critical" : "major",
            drug_inn_en: inn,
            drug_inn_es: p.drug_display_es,
            title_es: `${p.drug_display_es} (${formatNumberClean(dailyCanonical)} ${ref.canonical_unit}/día) supera el tope de referencia (${formatNumberClean(ref.effective_max_daily_dose)} ${ref.canonical_unit}/día)`,
            detail_es: `${ref.effective_cap_reason_es || "Supera tope diario de ficha técnica."} Cálculo: ${formatNumberClean(singleCanonical)} ${ref.canonical_unit} × ${formatNumberClean(dpd)}/día = ${formatNumberClean(dailyCanonical)} ${ref.canonical_unit}/día.`,
            suggested_check_es: "Ajustar dosis/frecuencia o verificar indicación excepcional bajo criterio clínico.",
            source: tightestCap?.source || ref.official_source,
          });
        }

        // Weekly ceiling (e.g. Methotrexate >25 mg/week or Vitamin D >50,000 UI/week)
        if (ref.max_weekly_dose && freq === "weekly" && weeklyCanonical > ref.max_weekly_dose * 1.001) {
          alerts.push({
            alert_id: `weekly_cap_${inn}`,
            rule_id: "CEILING_OR_DURATION_EXCEEDED",
            severity: "critical",
            drug_inn_en: inn,
            drug_inn_es: p.drug_display_es,
            title_es: `${p.drug_display_es} supera el tope semanal habitual (${formatNumberClean(ref.max_weekly_dose)} ${ref.canonical_unit}/sem)`,
            detail_es: `Dosis semanal ingresada: ${formatNumberClean(weeklyCanonical)} ${ref.canonical_unit}/semana.`,
            suggested_check_es: "Confirmar pauta semanal según ficha técnica.",
            source: ref.official_source,
          });
        }

        // Pediatric transparent mg/kg/day arithmetic verification (when weight_kg is entered)
        if (weightKg && ref.canonical_unit === "mg" && ref.pediatric_mg_kg_day_max) {
          const mgPerKgDay = dailyCanonical / weightKg;
          const mgPerKgSingle = singleCanonical / weightKg;
          const adultCap = ref.pediatric_absolute_max_daily_mg || ref.max_daily_dose;
          if (adultCap && dailyCanonical > adultCap * 1.001) {
            alerts.push({
              alert_id: `ped_adult_cap_${inn}`,
              rule_id: "PEDIATRIC_MG_KG_AND_LIQUID_TRAP",
              severity: "critical",
              drug_inn_en: inn,
              drug_inn_es: p.drug_display_es,
              title_es: `Dosis pediátrica de ${p.drug_display_es} supera el tope máximo adulto (${formatNumberClean(adultCap)} mg/día)`,
              detail_es: `Total ingresado: ${formatNumberClean(dailyCanonical)} mg/día (${formatNumberClean(mgPerKgDay)} mg/kg/día para ${weightKg} kg). Nunca debe superarse el tope adulto de ficha técnica.`,
              suggested_check_es: "Ajustar la dosis para respetar el tope absoluto adulto.",
              source: ref.official_source,
            });
          } else if (mgPerKgDay > ref.pediatric_mg_kg_day_max * 1.05) {
            alerts.push({
              alert_id: `ped_mgkg_${inn}`,
              rule_id: "PEDIATRIC_MG_KG_AND_LIQUID_TRAP",
              severity: mgPerKgDay > ref.pediatric_mg_kg_day_max * 1.25 ? "critical" : "major",
              drug_inn_en: inn,
              drug_inn_es: p.drug_display_es,
              title_es: `Verificación aritmética (${weightKg} kg): ${p.drug_display_es} = ${formatNumberClean(mgPerKgDay)} mg/kg/día (tope ref. ${ref.pediatric_mg_kg_day_max} mg/kg/día)`,
              detail_es: `Cálculo transparente: ${formatNumberClean(dailyCanonical)} mg/día ÷ ${weightKg} kg = ${formatNumberClean(mgPerKgDay)} mg/kg/día (por toma: ${formatNumberClean(mgPerKgSingle)} mg/kg). Rango habitual en ficha técnica: ${ref.pediatric_mg_kg_day_range?.join("–") || ""} mg/kg/día.`,
              suggested_check_es: "Verificar peso actual en kg, concentración del frasco y ficha técnica pediátrica.",
              source: ref.official_source,
            });
          }
        }
      }
    }

    // Course duration exceeded (e.g. Ketorolac >5d, Domperidone >7d)
    if (ref?.max_course_days && p.duration_days && p.duration_days > ref.max_course_days) {
      alerts.push({
        alert_id: `duration_${inn}`,
        rule_id: "CEILING_OR_DURATION_EXCEEDED",
        severity: "major",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: `Duración de ${p.drug_display_es} (${p.duration_days} días) supera el máximo de ficha técnica (${ref.max_course_days} días)`,
        detail_es: ref.high_alert_note_es || `La ficha técnica limita la duración a ≤${ref.max_course_days} días.`,
        suggested_check_es: `Acortar a ≤${ref.max_course_days} días o justificar seguimiento clínico.`,
        source: ref.official_source,
        quick_fix_label_es: `Ajustar a ${ref.max_course_days} días`,
        quick_fix_patch: { duration_days: ref.max_course_days },
      });
    }

    // 8. ISMP Error-Prone Notation & High-Alert Checks
    if (p.raw_dose_input_str) {
      const raw = p.raw_dose_input_str.trim();
      if (/\.\d*0$/.test(raw)) {
        alerts.push({
          alert_id: `ismp_trailing_${inn}`,
          rule_id: "ISMP_NOTATION_OR_HIGH_ALERT",
          severity: "caution",
          drug_inn_en: inn,
          drug_inn_es: p.drug_display_es,
          title_es: `Notación de riesgo (cero final en «${raw}»): riesgo de lectura 10×`,
          detail_es: "Los ceros finales tras el punto decimal (ej. 5.0) pueden leerse erróneamente como 50 en hojas impresas.",
          suggested_check_es: `Escribir como «${formatNumberClean(Number(raw))}» sin cero final.`,
          source: "Principios ISMP / OMS de notación segura",
        });
      }
      if (/^\.\d+/.test(raw)) {
        alerts.push({
          alert_id: `ismp_leading_${inn}`,
          rule_id: "ISMP_NOTATION_OR_HIGH_ALERT",
          severity: "caution",
          drug_inn_en: inn,
          drug_inn_es: p.drug_display_es,
          title_es: `Falta cero inicial en «${raw}» (${p.drug_display_es})`,
          detail_es: "Escribir «.5» sin cero inicial puede leerse como «5» (sobredosis 10×).",
          suggested_check_es: `Escribir con cero inicial («0${raw}»).`,
          source: "Principios ISMP / OMS de notación segura",
        });
      }
    }

    if ((inn === "warfarin" || inn === "acenocoumarol") && unit === "comp.") {
      alerts.push({
        alert_id: `vka_tablet_only_${inn}`,
        rule_id: "ISMP_NOTATION_OR_HIGH_ALERT",
        severity: "major",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: `Expresar ${p.drug_display_es} en mg exactos (no solo «comprimidos»)`,
        detail_es: "Existen comprimidos de distintas potencias (1, 2, 2.5, 4, 5 mg); indicar siempre los mg exactos y la pauta de INR.",
        suggested_check_es: "Cambiar unidad a «mg».",
        source: ref?.official_source || "FDA SPL · AEMPS CIMA",
        quick_fix_label_es: "Cambiar unidad a mg",
        quick_fix_patch: { dose_unit: "mg" },
      });
    }

    // 9. No-crush / tablet split & Folic acid on MTX day
    if (
      ref &&
      !ref.allow_tablet_split &&
      (unit === "comp." || unit === "cáps.") &&
      hasDose &&
      !Number.isInteger(p.dose_value)
    ) {
      alerts.push({
        alert_id: `no_split_${inn}`,
        rule_id: "FORMULATION_SPLIT_OR_TIMING_TRAP",
        severity: "major",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: `No fraccionar ${p.drug_display_es} (liberación prolongada / cubierta entérica)`,
        detail_es: "Partir o triturar esta formulación altera su liberación y puede provocar toxicidad o pérdida de eficacia.",
        suggested_check_es: "Utilizar presentación entera de menor potencia si se requiere ajustar dosis.",
        source: ref.official_source,
      });
    }

    if (inn === "folic acid" && hasActiveMtx && (freq === "q24h_am" || freq === "q24h_pm")) {
      alerts.push({
        alert_id: "folic_mtx_same_day",
        rule_id: "FORMULATION_SPLIT_OR_TIMING_TRAP",
        severity: "caution",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: "Ácido fólico junto a Metotrexato: suele indicarse en días SIN metotrexato",
        detail_es: "Para evitar interferencia competitiva el día de la dosis semanal de Metotrexato, las guías reumatológicas suelen indicar ácido fólico los días sin MTX (o 24–48 h después).",
        suggested_check_es: "Valorar cambiar frecuencia a «Días SIN metotrexato».",
        source: "ACR / EULAR",
        quick_fix_label_es: "Días sin MTX",
        quick_fix_patch: { frequency_code: "non_mtx_days" },
      });
    }

    // Incomplete start/adjust row advisory
    if ((p.status === "start" || p.status === "adjust") && (!hasDose || !freq)) {
      alerts.push({
        alert_id: `incomplete_${inn}`,
        rule_id: "ISMP_NOTATION_OR_HIGH_ALERT",
        severity: "caution",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: `Completa dosis y frecuencia para ${p.drug_display_es} (${POSOLOGY_STATUS_META[p.status].label_es})`,
        detail_es: "Antes de imprimir o entregar el QR, confirma la dosis numérica y la frecuencia acordadas.",
        suggested_check_es: "Elige un rango de referencia o escribe la dosis exacta.",
        source: "Integridad del Plan Acordado",
      });
    }
  }

  // 6. Cumulative Paracetamol / Acetaminophen check (including expanded FDC products!)
  for (const ds of data.drugs || []) {
    if (ds.drug.inn_en === "acetaminophen" && ds.drug.is_paused_by_md === false) {
      const ref = refByInn["acetaminophen"];
      const alreadyCounted = activeItems.some((p) => p.drug_inn_en.toLowerCase() === "acetaminophen");
      if (!alreadyCounted && ref?.fdc_known_acetaminophen_mg) {
        totalApapDailyMg += ref.fdc_known_acetaminophen_mg * 3;
        apapSources.push(`${ds.drug.input_query} (~${ref.fdc_known_acetaminophen_mg * 3} mg/d est.)`);
      }
    }
  }
  const apapRef = refByInn["acetaminophen"];
  const apapCap = apapRef?.effective_max_daily_dose ?? 4000;
  if (apapSources.length >= 2 && totalApapDailyMg > apapCap * 1.001) {
    alerts.push({
      alert_id: "cumulative_apap_sum",
      rule_id: "DUPLICATE_INGREDIENT_DAILY_SUM",
      severity: "critical",
      drug_inn_en: "acetaminophen",
      drug_inn_es: "Paracetamol (acumulado)",
      title_es: `Suma acumulada de Paracetamol (${Math.round(totalApapDailyMg)} mg/día) supera el tope (${apapCap} mg/día)`,
      detail_es: `Fuentes detectadas: ${apapSources.join(" + ")}. El exceso acumulado de paracetamol conlleva riesgo grave de hepatotoxicidad.`,
      suggested_check_es: "Retirar el combinado duplicado o reducir la pauta para mantenerse bajo el tope efectivo.",
      source: apapRef?.official_source || "FDA SPL · AEMPS CIMA",
    });
  }

  // 10C. Duplicate active class posology (Dual NSAIDs or Dual Anticoagulants)
  if (activeNsaids.length >= 2) {
    alerts.push({
      alert_id: "dup_class_nsaids",
      rule_id: "SAME_CLASS_DUPLICATE_POSOLOGY",
      severity: "major",
      drug_inn_en: "nsaids",
      drug_inn_es: activeNsaids.join(" + "),
      title_es: `Doble AINE sistémico activo en el plan (${activeNsaids.join(" + ")})`,
      detail_es: "Pautar dos AINE sistémicos simultáneamente multiplica el riesgo de hemorragia digestiva y daño renal sin beneficio analgésico adicional.",
      suggested_check_es: "Valorar suspender uno de los dos AINE.",
      source: "FDA SPL · AEMPS CIMA",
    });
  }
  if (activeAnticoags.length >= 2) {
    alerts.push({
      alert_id: "dup_class_anticoags",
      rule_id: "SAME_CLASS_DUPLICATE_POSOLOGY",
      severity: "critical",
      drug_inn_en: "anticoagulants",
      drug_inn_es: activeAnticoags.join(" + "),
      title_es: `Doble anticoagulación activa en el plan (${activeAnticoags.join(" + ")})`,
      detail_es: "Confirmar si existe puente terapéutico temporal explícito; de lo contrario, suspender el anticoagulante sustituido para evitar hemorragia mayor.",
      suggested_check_es: "Marcar el anticoagulante anterior como «Suspender» o documentar puente.",
      source: "ESC · FDA SPL · AEMPS CIMA",
    });
  }

  // Sort: critical first, then major, then caution
  const rank = { critical: 0, major: 1, caution: 2 };
  alerts.sort((a, b) => rank[a.severity] - rank[b.severity]);
  return alerts;
}
