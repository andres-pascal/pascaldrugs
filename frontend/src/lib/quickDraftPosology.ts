/**
 * Pure, deterministic Posology Hydration & Schedule Formatter for the Quick Radar Patient Draft (0 % PHI · No-SaMD).
 *
 * Bridges `AnalyzeResponse.posology_references`, `daily_schedule`, and `drugs[*].practical_tips_es`
 * with the same structured posology model used by `PosologyPlanEditor` (`AgreedDrugPosology` +
 * `evaluatePosologyAlerts`), so the 10-second Quick Radar patient sheet pre-fills reference doses,
 * frequencies (including q72h & specific weekdays), multi-slot times, meal instructions, and full
 * non-truncated patient recommendations for explicit clinician confirmation.
 */

import {
  formatPosologySummary,
  formatWeekdaysShort,
  FREQUENCY_OPTIONS,
  getTimeOfDayMeta,
  sortWeekdays,
  WEEKDAY_FULL_ES,
} from "./posologySafety";
import type {
  AgreedDrugPosology,
  AnalyzeResponse,
  DrugPosologyReference,
  DrugVigilanceSummary,
  PosologyFrequencyCode,
  PosologyTimeOfDay,
  PosologyUnit,
  PosologyWeekdayCode,
  TypicalRegimenItem,
} from "./types";

export interface QuickDraftProfileFlags {
  isOlderFrail: boolean;
  hasCkd: boolean;
  hasCirrhosis: boolean;
  isPregnant: boolean;
}

export interface PatientDraftRow {
  id: string;
  drugEs: string;
  drugInnEn: string;
  statusTag: "mantener" | "nuevo_cambio";
  /** Structured numeric dose value (synced with PosologySafety engine) */
  doseValue: number | null;
  rawDoseInput: string;
  doseUnit: PosologyUnit;
  /** Human-readable dose summary kept in sync for printing/sharing */
  doseText: string;
  doseOrigin: "clinician_input" | "smpc_reference" | "manual";
  /** Structured frequency code matching PosologyPlanEditor (`q24h_am`, `q12h`, `q72h`, `specific_weekdays`, etc.) */
  frequencyCode: PosologyFrequencyCode;
  frequencyEs: string;
  weekdays: PosologyWeekdayCode[];
  weeklyDay: PosologyWeekdayCode;
  timeOfDay: PosologyTimeOfDay;
  scheduleSlotEs: string;
  foodInstructionEs: string;
  durationDays: number | null;
  durationEs: string;
  patientNoteEs: string;
  doNotCrush: boolean;
  isHospitalIvOnly: boolean;
  isNarrowTi: boolean;
  selectedRegimenId: string | null;
}

export const FLEXIBLE_TIME_FREQS = new Set<PosologyFrequencyCode>([
  "q48h",
  "q72h",
  "specific_weekdays",
  "weekly",
  "q14d",
  "monthly",
  "q6m",
  "non_mtx_days",
  "single_dose",
  "prn",
]);

export const QUICK_DRAFT_MEAL_CHIPS = [
  "En ayunas (30–60 min antes del desayuno)",
  "Con el desayuno (AM)",
  "Con almuerzo o comida principal",
  "Con la cena",
  "Con o sin comidas (según te resulte más cómodo)",
  "Separar ≥2 h de lácteos, hierro o antiácidos",
];

export const QUICK_DRAFT_DURATION_PILLS: Array<{ days: number | null; label: string; text: string }> = [
  { days: 5, label: "5d", text: "5 días" },
  { days: 7, label: "7d", text: "7 días" },
  { days: 10, label: "10d", text: "10 días" },
  { days: 14, label: "14d", text: "14 días" },
  { days: 30, label: "30d", text: "30 días" },
  { days: null, label: "Continuo", text: "Tratamiento crónico / continuo" },
];

const FREQ_LABEL_BY_CODE: Record<string, string> = Object.fromEntries(
  FREQUENCY_OPTIONS.map((f) => [f.code, f.label_es]),
);

const VALID_FREQ_CODES = new Set<string>(FREQUENCY_OPTIONS.map((f) => f.code));

export function isHospitalIvOnlyDrug(
  drugSummary: DrugVigilanceSummary,
  ref?: DrugPosologyReference | null,
): boolean {
  const name = `${drugSummary.drug.inn_es} ${drugSummary.drug.inn_en} ${drugSummary.drug.therapeutic_class_es} ${drugSummary.drug.patient_role_es}`;
  if (/\biv\b|intravenos[oa]|perfusi[oó]n continua|infusi[oó]n iv|uso hospitalario exclusivo/i.test(name)) {
    return true;
  }
  if (ref && /\b(mcg\/kg\/min|mg\/kg\/h|ui\/h)\b/i.test(ref.canonical_unit || "")) {
    return true;
  }
  return false;
}

export function parseRawDose(
  raw: string | null | undefined,
  fallbackUnit: PosologyUnit = "mg",
): { value: number | null; unit: PosologyUnit } {
  if (!raw) return { value: null, unit: fallbackUnit };
  const m = /(\d+(?:[.,]\d+)?)\s*(mcg\/h|mcg|µg|μg|ug|mg|g|ml|ui|unidades|gotas|puff|comp\.?|c[áa]ps\.?|sobre|parche)?/i.exec(
    raw.trim(),
  );
  if (!m) return { value: null, unit: fallbackUnit };
  const val = Number(m[1].replace(",", "."));
  if (!Number.isFinite(val) || val <= 0) return { value: null, unit: fallbackUnit };
  const u = (m[2] || "").toLowerCase();
  const unit: PosologyUnit =
    u === "mcg/h"
      ? "mcg/h"
      : u === "mcg" || u === "µg" || u === "μg" || u === "ug"
        ? "mcg"
        : u === "ml"
          ? "mL"
          : u === "ui"
            ? "UI"
            : u === "unidades"
              ? "unidades"
              : u === "g"
                ? "g"
                : u === "gotas"
                  ? "gotas"
                  : u === "puff"
                    ? "puff"
                    : u.startsWith("comp")
                      ? "comp."
                      : u.startsWith("cáp") || u.startsWith("cap")
                        ? "cáps."
                        : u === "sobre"
                          ? "sobre"
                          : u === "parche"
                            ? "parche"
                            : u === "mg"
                              ? "mg"
                              : fallbackUnit;
  return { value: val, unit };
}

export function selectBestTypicalRegimen(
  ref: DrugPosologyReference | undefined,
  flags: QuickDraftProfileFlags,
): TypicalRegimenItem | null {
  if (!ref || !ref.typical_regimens || ref.typical_regimens.length === 0) return null;
  if (flags.hasCkd) {
    const r = ref.typical_regimens.find((x) => x.population === "renal_ckd");
    if (r) return r;
  }
  if (flags.hasCirrhosis) {
    const r = ref.typical_regimens.find((x) => x.population === "hepatic_child");
    if (r) return r;
  }
  if (flags.isOlderFrail) {
    const r = ref.typical_regimens.find((x) => x.population === "older_adult");
    if (r) return r;
  }
  return ref.typical_regimens.find((x) => x.population === "adult") || ref.typical_regimens[0] || null;
}

export function inferFrequencyCodeFromLabel(
  labelEs: string | null | undefined,
  slotId?: string | null,
  fallbackCode?: string | null,
): PosologyFrequencyCode {
  if (fallbackCode && VALID_FREQ_CODES.has(fallbackCode)) {
    return fallbackCode as PosologyFrequencyCode;
  }
  const s = (labelEs || "").toLowerCase();
  if (s.includes("72 h") || s.includes("72 horas")) return s.includes("parche") ? "patch_q72h" : "q72h";
  if (s.includes("48 h") || s.includes("día por medio")) return "q48h";
  if (s.includes("semana") || s.includes("semanal")) return s.includes("parche") ? "patch_q7d" : "weekly";
  if (s.includes("14 días") || s.includes("quincenal")) return "q14d";
  if (s.includes("1 vez/mes") || s.includes("mensual")) return "monthly";
  if (s.includes("cada 6") || s.includes("4 veces")) return "q6h";
  if (s.includes("cada 8") || s.includes("3 veces")) return "q8h";
  if (s.includes("cada 12") || s.includes("2 veces")) return "q12h";
  if (s.includes("prn") || s.includes("necesidad") || s.includes("rescate")) return "prn";
  if (s.includes("única")) return "single_dose";
  if (slotId === "fasting_early" || s.includes("ayuna")) return "q24h_fasting";
  if (slotId === "bedtime" || slotId === "with_dinner" || s.includes("noche") || s.includes("dormir")) {
    return "q24h_pm";
  }
  return "q24h_am";
}

export function buildScheduleSlotForFrequency(params: {
  frequencyCode: PosologyFrequencyCode;
  timeOfDay?: PosologyTimeOfDay;
  weekdays?: PosologyWeekdayCode[];
  weeklyDay?: PosologyWeekdayCode;
  backendSlotLabel?: string | null;
  backendTimeHint?: string | null;
  backendAllTimes?: string[];
  isHospitalIvOnly?: boolean;
}): string {
  if (params.isHospitalIvOnly) {
    return "Perfusión / administración IV hospitalaria monitorizada";
  }
  const todMeta = getTimeOfDayMeta(params.timeOfDay || "am");
  const todLabel = todMeta ? `${todMeta.label_es} (${todMeta.time_es})` : "Mañana (08:30)";

  switch (params.frequencyCode) {
    case "q12h": {
      if (params.backendAllTimes && params.backendAllTimes.length >= 2) {
        return `2 tomas/día: ${params.backendAllTimes.slice(0, 2).join(" y ")}`;
      }
      return "Mañana (08:00) y Noche (20:00)";
    }
    case "q8h": {
      if (params.backendAllTimes && params.backendAllTimes.length >= 3) {
        return `3 tomas/día: ${params.backendAllTimes.slice(0, 3).join(" · ")}`;
      }
      return "3 tomas/día: 08:00 · 16:00 · 00:00";
    }
    case "q6h":
      return "4 tomas/día: 06:00 · 12:00 · 18:00 · 00:00";
    case "q24h_fasting":
      return params.backendSlotLabel && /ayun|antes del desayuno/i.test(params.backendSlotLabel)
        ? `${params.backendSlotLabel} (${params.backendTimeHint || "07:00"})`
        : "En ayunas, 30–60 min antes del desayuno (07:00)";
    case "q24h_pm":
      return params.backendSlotLabel && /noche|dormir|cena/i.test(params.backendSlotLabel)
        ? `${params.backendSlotLabel} (${params.backendTimeHint || "21:30"})`
        : "Con la cena o antes de dormir (21:30)";
    case "q24h_am":
      return params.backendSlotLabel && !/noche|dormir/i.test(params.backendSlotLabel)
        ? `${params.backendSlotLabel} (${params.backendTimeHint || "08:30"})`
        : "Con el desayuno / Mañana (08:30)";
    case "q48h":
      return `Día por medio · ${todLabel}`;
    case "q72h":
      return `Cada 72 h (cada 3 días) · ${todLabel}`;
    case "specific_weekdays": {
      const daysText = formatWeekdaysShort(params.weekdays) || "L · X · V";
      return `Días fijos (${daysText}) · ${todLabel}`;
    }
    case "weekly":
      return `Todos los ${WEEKDAY_FULL_ES[params.weeklyDay || "L"]} · ${todLabel}`;
    case "q14d":
      return `Cada 14 días · ${todLabel}`;
    case "monthly":
      return `1 vez al mes (mismo día) · ${todLabel}`;
    case "q6m":
      return "Cada 6 meses (control programado)";
    case "patch_q72h":
      return "Cambiar parche cada 72 horas (rotar zona de piel)";
    case "patch_q7d":
      return "Cambiar parche 1 vez por semana (mismo día)";
    case "single_dose":
      return `Dosis única · ${todLabel}`;
    case "non_mtx_days":
      return `Días SIN metotrexato · ${todLabel}`;
    case "prn":
      return "Solo según síntomas (respetando intervalo y tope diario)";
    default:
      return params.backendSlotLabel
        ? `${params.backendSlotLabel} (${params.backendTimeHint || "08:30"})`
        : "Mañana / Desayuno (08:30)";
  }
}

export function formatDoseTextClean(doseValue: number | null, doseUnit: string): string {
  if (doseValue == null || !Number.isFinite(doseValue) || doseValue <= 0) return "";
  const formatted = Number.isInteger(doseValue) ? String(doseValue) : String(Number(doseValue.toFixed(2)));
  return `${formatted} ${doseUnit}`;
}

export function getFrequencyLabelEs(code: PosologyFrequencyCode): string {
  return FREQ_LABEL_BY_CODE[code] || "1 vez/día (mañana)";
}

export function buildFullPatientNote(parts: Array<string | null | undefined>): string {
  const seen = new Set<string>();
  const clean: string[] = [];
  for (const raw of parts) {
    const trimmed = (raw || "").replace(/\s+/g, " ").trim();
    if (!trimmed) continue;
    const norm = trimmed.toLowerCase().slice(0, 48);
    if (seen.has(norm)) continue;
    seen.add(norm);
    clean.push(trimmed.endsWith(".") ? trimmed : `${trimmed}.`);
  }
  return clean.join(" ");
}

/**
 * Hydrate complete editable `PatientDraftRow[]` from `targetAnalysis` (combining `posology_references`,
 * `daily_schedule`, and `drugs[*].practical_tips_es`) for instant clinician confirmation & printing.
 */
export function buildHydratedPatientDraftRows(params: {
  targetAnalysis: AnalyzeResponse;
  newSwapInns: Set<string>;
  flags: QuickDraftProfileFlags;
}): {
  rows: PatientDraftRow[];
  refsByInn: Record<string, DrugPosologyReference>;
} {
  const { targetAnalysis, newSwapInns, flags } = params;

  const refsByInn: Record<string, DrugPosologyReference> = {};
  for (const r of targetAnalysis.posology_references || []) {
    refsByInn[r.inn_en.toLowerCase()] = r;
  }

  const tipsByInn = new Map<string, string[]>();
  for (const d of targetAnalysis.drugs || []) {
    tipsByInn.set(d.drug.inn_en.toLowerCase(), d.practical_tips_es || []);
  }

  const slotByInn = new Map<
    string,
    {
      slotId: string;
      slotLabel: string;
      timeHint: string;
      allTimes: string[];
      foodEs: string;
      freqEs: string;
      durEs: string;
      isChronic: boolean;
      recEs: string;
      doNotCrush: boolean;
    }
  >();

  for (const slot of targetAnalysis.daily_schedule?.slots || []) {
    for (const it of slot.items || []) {
      const key = it.drug_inn_en.toLowerCase();
      if (!slotByInn.has(key)) {
        slotByInn.set(key, {
          slotId: slot.slot_id,
          slotLabel: slot.label_es,
          timeHint: (it.suggested_times_es && it.suggested_times_es[0]) || slot.suggested_time_es,
          allTimes: it.suggested_times_es || [slot.suggested_time_es],
          foodEs: it.food_instruction_es || "Con o sin comidas (según te resulte más cómodo)",
          freqEs: it.frequency_label_es || "1 vez/día (mañana)",
          durEs: it.duration_label_es || "",
          isChronic: Boolean(it.is_chronic),
          recEs: it.recommendation_es || "",
          doNotCrush: Boolean(it.do_not_crush),
        });
      }
    }
  }

  const rows: PatientDraftRow[] = [];
  const seen = new Set<string>();

  for (const d of targetAnalysis.drugs || []) {
    const innLow = d.drug.inn_en.toLowerCase();
    if (seen.has(innLow)) continue;
    seen.add(innLow);

    const ref = refsByInn[innLow];
    const sInfo = slotByInn.get(innLow);
    const isIvOnly = isHospitalIvOnlyDrug(d, ref);
    const bestReg = selectBestTypicalRegimen(ref, flags);

    // 1. Dose & Unit hydration: clinician input > SmPC typical_regimens (unless IV-only or contraindicated)
    const fallbackUnit = ((bestReg?.unit || ref?.canonical_unit || "mg") as PosologyUnit);
    const parsedInput = parseRawDose(d.drug.raw_dose_text, fallbackUnit);

    let doseValue: number | null = parsedInput.value;
    let doseUnit: PosologyUnit = parsedInput.unit;
    let doseOrigin: PatientDraftRow["doseOrigin"] = "manual";
    let selectedRegimenId: string | null = null;

    if (parsedInput.value != null) {
      doseOrigin = "clinician_input";
    } else if (bestReg && !isIvOnly && !ref?.is_contraindicated_in_profile) {
      doseValue = bestReg.dose_value;
      doseUnit = (bestReg.unit as PosologyUnit) || fallbackUnit;
      doseOrigin = "smpc_reference";
      selectedRegimenId = bestReg.regimen_id;
    }

    // 2. Frequency hydration: SmPC regimen > schedule frequency > SmPC default
    const frequencyCode = inferFrequencyCodeFromLabel(
      sInfo?.freqEs,
      sInfo?.slotId,
      bestReg?.frequency_code || ref?.default_frequency_code || null,
    );
    const frequencyEs = getFrequencyLabelEs(frequencyCode);
    const timeOfDay: PosologyTimeOfDay =
      frequencyCode === "q24h_fasting"
        ? "fasting"
        : frequencyCode === "q24h_pm"
          ? "pm"
          : "am";

    // 3. Multi-time schedule slot synced to actual frequency (fixes q12h showing single morning slot!)
    const scheduleSlotEs = buildScheduleSlotForFrequency({
      frequencyCode,
      timeOfDay,
      weekdays: ["L", "X", "V"],
      weeklyDay: "L",
      backendSlotLabel: sInfo?.slotLabel,
      backendTimeHint: sInfo?.timeHint,
      backendAllTimes: sInfo?.allTimes,
      isHospitalIvOnly: isIvOnly,
    });

    // 4. Smart Duration: SmPC regimen hint > chronic drug detection > backend schedule label
    let durationDays: number | null = bestReg?.duration_days_hint ?? null;
    let durationEs: string;
    if (isIvOnly) {
      durationDays = null;
      durationEs = "Uso hospitalario / perfusión monitorizada";
    } else if (durationDays != null && durationDays > 0) {
      durationEs = `${durationDays} días`;
    } else if (d.drug.is_chronic || sInfo?.isChronic) {
      durationDays = null;
      durationEs = "Tratamiento crónico / continuo";
    } else if (sInfo?.durEs && !/7[–-]14 días/i.test(sInfo.durEs)) {
      durationEs = sInfo.durEs;
    } else if (ref?.max_course_days) {
      durationDays = ref.max_course_days;
      durationEs = `${ref.max_course_days} días (máximo sugerido)`;
    } else {
      durationEs = "Hasta próximo control médico";
    }

    // 5. Meal / administration instruction
    const foodInstructionEs = isIvOnly
      ? "Vía intravenosa exclusiva (no vía oral)"
      : sInfo?.foodEs ||
        (frequencyCode === "q24h_fasting"
          ? "En ayunas (30–60 min antes del desayuno con agua)"
          : "Con o sin comidas (según te resulte más cómodo)");

    // 6. Full non-truncated patient recommendation combining practical tips + SmPC regimen/organ cues
    const tipFallback =
      tipsByInn.get(innLow)?.[0] ||
      "Tomar siempre a la misma hora y no suspender ni modificar la dosis sin indicación médica.";
    const organCue =
      (flags.hasCkd || flags.hasCirrhosis || flags.isOlderFrail) && ref?.organ_and_age_cues_es?.[0]
        ? ref.organ_and_age_cues_es[0]
        : null;
    const narrowTiCue = ref?.is_narrow_ti ? ref.high_alert_note_es : null;
    const ivCue = isIvOnly
      ? "Medicamento de perfusión IV en ámbito hospitalario/UCI; retirar de la hoja ambulatoria salvo indicación específica."
      : null;

    const patientNoteEs = buildFullPatientNote([
      ivCue,
      sInfo?.recEs || tipFallback,
      bestReg?.note_es,
      narrowTiCue,
      organCue,
    ]);

    const doNotCrush = Boolean(sInfo?.doNotCrush || (ref && ref.allow_tablet_split === false));

    rows.push({
      id: `row:${innLow}`,
      drugEs: d.drug.inn_es,
      drugInnEn: innLow,
      statusTag: newSwapInns.has(innLow) ? "nuevo_cambio" : "mantener",
      doseValue,
      rawDoseInput: doseValue != null ? String(doseValue) : "",
      doseUnit,
      doseText: formatDoseTextClean(doseValue, doseUnit),
      doseOrigin,
      frequencyCode,
      frequencyEs,
      weekdays: ["L", "X", "V"],
      weeklyDay: "L",
      timeOfDay,
      scheduleSlotEs,
      foodInstructionEs,
      durationDays,
      durationEs,
      patientNoteEs,
      doNotCrush,
      isHospitalIvOnly: isIvOnly,
      isNarrowTi: Boolean(ref?.is_narrow_ti),
      selectedRegimenId,
    });
  }

  return { rows, refsByInn };
}

/** Convert `PatientDraftRow[]` into `AgreedDrugPosology[]` for live 0ms `evaluatePosologyAlerts()`. */
export function draftRowsToAgreedPosologies(rows: PatientDraftRow[]): AgreedDrugPosology[] {
  return rows
    .filter((r) => !r.isHospitalIvOnly)
    .map((r) => ({
      drug_inn_en: r.drugInnEn,
      drug_display_es: r.drugEs,
      status: r.statusTag === "nuevo_cambio" ? "start" : "keep",
      dose_value: r.doseValue,
      raw_dose_input_str: r.rawDoseInput,
      dose_unit: r.doseUnit,
      frequency_code: r.frequencyCode,
      duration_days: r.durationDays,
      weekly_day: r.frequencyCode === "weekly" ? r.weeklyDay : null,
      weekdays: r.frequencyCode === "specific_weekdays" ? sortWeekdays(r.weekdays) : null,
      time_of_day: FLEXIBLE_TIME_FREQS.has(r.frequencyCode) ? r.timeOfDay : null,
      timing_note_es: r.foodInstructionEs.slice(0, 60),
    }));
}

/** Format a clean human-readable posology line for UI badges, print sheet, and native Share text. */
export function formatDraftRowPosologyLine(row: PatientDraftRow): string {
  if (row.isHospitalIvOnly) {
    return row.doseText ? `${row.doseText} · Perfusión IV hospitalaria` : "Perfusión IV hospitalaria";
  }
  const asPoso: AgreedDrugPosology = {
    drug_inn_en: row.drugInnEn,
    drug_display_es: row.drugEs,
    status: row.statusTag === "nuevo_cambio" ? "start" : "keep",
    dose_value: row.doseValue,
    dose_unit: row.doseUnit,
    frequency_code: row.frequencyCode,
    duration_days: row.durationDays,
    weekly_day: row.frequencyCode === "weekly" ? row.weeklyDay : null,
    weekdays: row.frequencyCode === "specific_weekdays" ? row.weekdays : null,
    time_of_day: FLEXIBLE_TIME_FREQS.has(row.frequencyCode) ? row.timeOfDay : null,
  };
  return formatPosologySummary(asPoso);
}
