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
  DailySchedulePlan,
  DrugPosologyReference,
  PosologyAlert,
  PosologyFrequencyCode,
  PosologyStatus,
  PosologyTimeOfDay,
  PosologyUnit,
  PosologyWeekdayCode,
  ScheduleSlotId,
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
  { code: "q48h", label_es: "Cada 48 horas (día por medio)", short_es: "c/48 h", dosesPerDay: 0.5 },
  { code: "q72h", label_es: "Cada 72 horas (cada 3 días)", short_es: "c/72 h", dosesPerDay: 1 / 3 },
  { code: "specific_weekdays", label_es: "Días específicos de la semana (ej. L · X · V)", short_es: "días fijos", dosesPerDay: 3 / 7 },
  { code: "weekly", label_es: "1 vez/semana (día fijo)", short_es: "1×/semana", dosesPerDay: 1 / 7 },
  { code: "q14d", label_es: "Cada 14 días (quincenal)", short_es: "c/14 días", dosesPerDay: 1 / 14 },
  { code: "monthly", label_es: "1 vez/mes (día fijo)", short_es: "1×/mes", dosesPerDay: 1 / 30 },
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

export const TIME_OF_DAY_OPTIONS: Array<{
  code: PosologyTimeOfDay;
  label_es: string;
  short_es: string;
  time_es: string;
  slotId: ScheduleSlotId;
}> = [
  { code: "fasting", label_es: "En ayunas", short_es: "Ayunas", time_es: "07:00", slotId: "fasting_early" },
  { code: "am", label_es: "Mañana (AM)", short_es: "AM", time_es: "08:30", slotId: "with_breakfast" },
  { code: "midday", label_es: "Almuerzo / Mediodía", short_es: "Almuerzo", time_es: "13:00", slotId: "midday" },
  { code: "pm", label_es: "Noche (PM)", short_es: "PM", time_es: "21:30", slotId: "bedtime" },
];

const TIME_OF_DAY_BY_CODE = Object.fromEntries(TIME_OF_DAY_OPTIONS.map((t) => [t.code, t]));

export function getTimeOfDayMeta(code?: PosologyTimeOfDay | null) {
  if (!code) return null;
  return TIME_OF_DAY_BY_CODE[code] ?? null;
}

const WEEKDAY_ORDER: PosologyWeekdayCode[] = ["L", "M", "X", "J", "V", "S", "D"];

export function sortWeekdays(days?: PosologyWeekdayCode[] | null): PosologyWeekdayCode[] {
  if (!days || days.length === 0) return [];
  const uniq = new Set(days.filter((d) => WEEKDAY_ORDER.includes(d)));
  return WEEKDAY_ORDER.filter((d) => uniq.has(d));
}

export function formatWeekdaysShort(days?: PosologyWeekdayCode[] | null): string {
  const sorted = sortWeekdays(days);
  return sorted.join(" · ");
}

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
  "lornoxicam",
  "dexibuprofen",
  "mefenamic acid",
  "loxoprofen",
  "etodolac",
  "nabumetone",
  "sulindac",
  "acemetacin",
]);

const STATIN_INNS = new Set([
  "atorvastatin",
  "rosuvastatin",
  "simvastatin",
  "pravastatin",
  "pitavastatin",
  "fluvastatin",
  "lovastatin",
]);

const PPI_PCAB_INNS = new Set([
  "omeprazole",
  "esomeprazole",
  "pantoprazole",
  "lansoprazole",
  "rabeprazole",
  "dexlansoprazole",
  "ilaprazole",
  "fexuprazan",
  "vonoprazan",
  "tegoprazan",
]);

const ACID_DEPENDENT_CRITICAL_INNS = new Set([
  "dasatinib",
  "erlotinib",
  "gefitinib",
  "ketoconazole",
  "itraconazole",
  "atazanavir",
  "rilpivirine",
  "pazopanib",
  "posaconazole",
  "bosutinib",
  "neratinib",
  "nilotinib",
]);

const RAAS_INNS = new Set([
  "enalapril",
  "lisinopril",
  "ramipril",
  "captopril",
  "perindopril",
  "benazepril",
  "quinapril",
  "trandolapril",
  "losartan",
  "valsartan",
  "candesartan",
  "irbesartan",
  "telmisartan",
  "olmesartan",
  "azilsartan",
  "sacubitril/valsartan",
  "aliskiren",
]);

const ANTICOAG_INNS = new Set([
  "warfarin",
  "acenocoumarol",
  "phenprocoumon",
  "apixaban",
  "rivaroxaban",
  "dabigatran",
  "edoxaban",
  "enoxaparin",
  "bemiparin",
  "nadroparin",
]);

export function getFrequencyLabel(code?: string | null, short = false): string {
  if (!code) return "Confirmar horario";
  const found = FREQ_BY_CODE[code];
  if (!found) return code;
  return short ? found.short_es : found.label_es;
}

export function getDosesPerDay(
  code?: string | null,
  weekdays?: PosologyWeekdayCode[] | null,
): number {
  if (!code) return 1;
  if (code === "specific_weekdays") {
    const count = sortWeekdays(weekdays).length;
    return (count > 0 ? count : 3) / 7;
  }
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
    (plan.pgx_adjustments?.length ?? 0) > 0 ||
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
    const todMeta = getTimeOfDayMeta(p.time_of_day);
    const todSuffix = todMeta ? ` (${todMeta.short_es})` : "";
    if (p.frequency_code === "specific_weekdays") {
      const daysTxt = formatWeekdaysShort(p.weekdays);
      parts.push(daysTxt ? `${daysTxt}${todSuffix}` : `Días específicos${todSuffix}`);
    } else if (p.frequency_code === "weekly" && p.weekly_day) {
      parts.push(`${getFrequencyLabel(p.frequency_code)} — ${WEEKDAY_FULL_ES[p.weekly_day] || p.weekly_day}${todSuffix}`);
    } else {
      parts.push(`${getFrequencyLabel(p.frequency_code)}${todSuffix}`);
    }
  }
  if (p.timing_note_es && p.timing_note_es.trim()) {
    parts.push(p.timing_note_es.trim());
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
  const dpd = getDosesPerDay(p.frequency_code, p.weekdays);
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
  if (unit === "mg" && ref.canonical_unit === "g") return p.dose_value / 1000;
  if (unit === "mcg" && ref.canonical_unit === "mg") return p.dose_value / 1000;
  if (unit === "mg" && ref.canonical_unit === "mcg") return p.dose_value * 1000;
  if (unit === "mL" && ref.canonical_unit === "mg" && p.conc_mg && p.conc_ml && p.conc_ml > 0) {
    return p.dose_value * (p.conc_mg / p.conc_ml);
  }
  // Standard aqueous pediatric dropper approximation: 20 drops = 1 mL (transparent safety guardrail)
  if (unit === "gotas" && ref.canonical_unit === "mg" && p.conc_mg && p.conc_ml && p.conc_ml > 0) {
    const mlApprox = p.dose_value / 20;
    return mlApprox * (p.conc_mg / p.conc_ml);
  }
  return null;
}

/** Reconcile decoded #case= QR posologies and backfill blank replacement rows against analyzed canonical INNs & posology_references. */
export function reconcileAgreedPlanPosologies(
  plan: AgreedActionPlan | null,
  data: AnalyzeResponse | null,
): AgreedActionPlan | null {
  if (!plan || !data || !plan.posologies || plan.posologies.length === 0) return plan;
  const refsByInn = new Map<string, DrugPosologyReference>();
  for (const r of data.posology_references || []) {
    if (r?.inn_en) refsByInn.set(r.inn_en.trim().toLowerCase(), r);
  }
  let changed = false;
  const reconciled = plan.posologies.map((p) => {
    const k = p.drug_inn_en.trim().toLowerCase();
    const disp = p.drug_display_es.trim().toLowerCase();
    const matched = data.drugs.find((ds) => {
      const en = ds.drug.inn_en.trim().toLowerCase();
      const es = ds.drug.inn_es.trim().toLowerCase();
      const q = ds.drug.input_query.trim().toLowerCase();
      return en === k || es === k || q === k || es === disp || q === disp;
    });
    const canonKey = matched ? matched.drug.inn_en.trim().toLowerCase() : k;
    let nextP = p;
    if (matched && canonKey !== k) {
      changed = true;
      nextP = {
        ...nextP,
        drug_inn_en: canonKey,
        drug_display_es: matched.drug.inn_es.split(" (")[0].trim() || matched.drug.inn_es,
      };
    }
    // Backfill newly started/adjusted rows whose dose was left blank during Re-analyze handoff
    if ((nextP.status === "start" || nextP.status === "adjust") && nextP.dose_value == null) {
      const ref = refsByInn.get(canonKey);
      const firstTyp = ref?.typical_regimens?.[0] || null;
      if (ref && firstTyp) {
        const nextFreq = (firstTyp.frequency_code ||
          ref.default_frequency_code ||
          nextP.frequency_code ||
          "q24h_am") as PosologyFrequencyCode;
        changed = true;
        nextP = {
          ...nextP,
          dose_value: firstTyp.dose_value,
          dose_unit: (firstTyp.unit || ref.canonical_unit || nextP.dose_unit || "mg") as PosologyUnit,
          frequency_code: nextFreq,
          duration_days: nextP.duration_days ?? firstTyp.duration_days_hint ?? null,
          weekly_day: nextFreq === "weekly" ? nextP.weekly_day || "L" : nextP.weekly_day,
        };
      }
    }
    return nextP;
  });
  return changed ? { ...plan, posologies: reconciled } : plan;
}

function mapFrequencyToSlotId(
  freq?: string | null,
  timeOfDay?: PosologyTimeOfDay | null,
): ScheduleSlotId {
  const todMeta = getTimeOfDayMeta(timeOfDay);
  switch (freq) {
    case "q24h_fasting":
      return "fasting_early";
    case "q24h_pm":
      return "bedtime";
    case "q48h":
    case "q72h":
    case "specific_weekdays":
      return todMeta?.slotId || "with_breakfast";
    case "weekly":
    case "q14d":
    case "monthly":
    case "q6m":
    case "patch_q7d":
      return todMeta?.slotId || "weekly_fixed";
    case "single_dose":
      return "single_dose";
    case "prn":
      return "prn_as_needed";
    default:
      return todMeta?.slotId || "with_breakfast";
  }
}

function mapFrequencyToTimesEs(
  freq?: string | null,
  timeOfDay?: PosologyTimeOfDay | null,
): string[] {
  const todMeta = getTimeOfDayMeta(timeOfDay);
  const baseTime = todMeta?.time_es || "08:30";
  switch (freq) {
    case "q24h_fasting":
      return ["07:00"];
    case "q24h_am":
      return ["08:30"];
    case "q24h_pm":
      return ["22:00"];
    case "q12h":
      return ["08:00", "20:00"];
    case "q8h":
      return ["07:00", "15:00", "23:00"];
    case "q6h":
      return ["06:00", "12:00", "18:00", "00:00"];
    case "q48h":
      return [`${baseTime} (día por medio)`];
    case "q72h":
      return [`${baseTime} (cada 72 h)`];
    case "specific_weekdays":
      return [baseTime];
    case "weekly":
      return [todMeta ? `${todMeta.time_es} (1×/sem)` : "1 día fijo/sem"];
    case "q14d":
      return [todMeta ? `${todMeta.time_es} (c/14 d)` : "Cada 14 días"];
    case "monthly":
      return [todMeta ? `${todMeta.time_es} (1×/mes)` : "1 vez/mes"];
    case "patch_q72h":
      return ["Cada 72 h"];
    case "patch_q7d":
      return ["1 parche/sem"];
    case "non_mtx_days":
      return [baseTime];
    case "single_dose":
      return ["Toma única"];
    case "prn":
      return ["Según necesidad"];
    case "q6m":
      return ["Cada 6 meses"];
    default:
      return [baseTime];
  }
}

function formatAgreedDoseText(pos: AgreedDrugPosology): string | null {
  if (typeof pos.dose_value === "number" && pos.dose_value > 0) {
    return `${formatNumberClean(pos.dose_value)} ${pos.dose_unit || "mg"}`;
  }
  return null;
}

function buildFoodInstructionForAgreedPos(
  pos: AgreedDrugPosology,
  fallbackFood?: string | null,
): string {
  const note = pos.timing_note_es?.trim() || "";
  if (pos.frequency_code === "q24h_fasting") {
    const base = "En ayunas (30–60 min antes del desayuno, solo agua)";
    if (!note || note.toLowerCase().includes("ayuna")) return note || base;
    return `${base} · ${note}`;
  }
  if (pos.frequency_code === "specific_weekdays") {
    const daysFull = sortWeekdays(pos.weekdays).map((d) => WEEKDAY_FULL_ES[d] || d).join(", ");
    const todMeta = getTimeOfDayMeta(pos.time_of_day);
    const base = `Días fijos: ${daysFull || "según indicación"}${todMeta ? ` (${todMeta.label_es})` : ""}`;
    return note ? `${base} · ${note}` : base;
  }
  if (pos.frequency_code === "q72h") {
    const todMeta = getTimeOfDayMeta(pos.time_of_day);
    const base = `Cada 72 horas (cada 3 días)${todMeta ? ` · ${todMeta.label_es}` : ""}`;
    return note ? `${base} · ${note}` : base;
  }
  if (pos.frequency_code === "weekly") {
    const todMeta = getTimeOfDayMeta(pos.time_of_day);
    const dayTxt = pos.weekly_day
      ? `Todos los ${WEEKDAY_FULL_ES[pos.weekly_day]}${todMeta ? ` (${todMeta.label_es})` : ""} (SOLO 1×/semana — nunca diario)`
      : "1 vez por semana (mismo día fijo — nunca diario)";
    return note ? `${dayTxt} · ${note}` : dayTxt;
  }
  if (fallbackFood && fallbackFood !== "Según indicación del Plan Acordado") {
    if (!note || fallbackFood.toLowerCase().includes(note.toLowerCase())) return fallbackFood;
    return `${fallbackFood} · ${note}`;
  }
  return note || "Con o sin comidas (según Plan Acordado)";
}

function buildTimesForAgreedPos(pos: AgreedDrugPosology): string[] {
  const todMeta = getTimeOfDayMeta(pos.time_of_day);
  if (pos.frequency_code === "specific_weekdays") {
    const daysTxt = formatWeekdaysShort(pos.weekdays);
    const tm = todMeta?.time_es || "08:30";
    return [daysTxt ? `${tm} (${daysTxt})` : tm];
  }
  if (pos.frequency_code === "weekly" && pos.weekly_day) {
    return [
      todMeta
        ? `${todMeta.time_es} · ${WEEKDAY_FULL_ES[pos.weekly_day]} (1×/sem)`
        : `Todos los ${WEEKDAY_FULL_ES[pos.weekly_day]} (1×/sem)`,
    ];
  }
  return mapFrequencyToTimesEs(pos.frequency_code, pos.time_of_day);
}

function buildLiquidStampForAgreedPos(
  pos: AgreedDrugPosology,
  fallbackStamp?: string | null,
): string | null {
  if (pos.conc_mg && pos.conc_ml) {
    const eq = computeLiquidEquivalence(pos);
    const eqTxt =
      eq.mgPerDose !== null
        ? ` (= ${formatNumberClean(eq.mgPerDose)} mg/toma)`
        : pos.dose_unit === "mg" && eq.mlPerDose !== null
          ? ` (= ${formatNumberClean(eq.mlPerDose)} mL/toma)`
          : "";
    return `FRASCO ${formatNumberClean(pos.conc_mg)} mg/${formatNumberClean(pos.conc_ml)} mL${eqTxt} · jeringa oral mL`;
  }
  return fallbackStamp ?? null;
}

const SLOT_META_FALLBACK: Record<ScheduleSlotId, { label_es: string; time_es: string }> = {
  hold_confirm: { label_es: "Pausados / Suspendidos en Plan Acordado", time_es: "No tomar hoy" },
  fasting_early: { label_es: "Al despertar (en ayunas, solo agua)", time_es: "07:00" },
  before_breakfast: { label_es: "30–60 min antes del desayuno", time_es: "07:30" },
  with_breakfast: { label_es: "Con el desayuno / Mañana", time_es: "08:30" },
  midday: { label_es: "Mediodía / Almuerzo", time_es: "13:00" },
  with_dinner: { label_es: "Con la cena / Tarde", time_es: "19:30" },
  bedtime: { label_es: "Antes de dormir / Noche", time_es: "22:00" },
  weekly_fixed: { label_es: "1 vez por semana (mismo día fijo)", time_es: "1 día fijo/sem" },
  single_dose: { label_es: "Dosis única", time_es: "Toma única" },
  prn_as_needed: { label_es: "Solo si hay molestia (PRN)", time_es: "Según necesidad" },
};

/** Pure merger applying clinician-authored AgreedActionPlan.posologies onto DailySchedulePlan (Pillbox, Fridge PDF, Today). */
export function applyAgreedPlanToSchedule(
  schedule: DailySchedulePlan | null,
  plan: AgreedActionPlan | null | undefined,
): DailySchedulePlan | null {
  if (!schedule || !plan?.posologies || plan.posologies.length === 0) return schedule;
  const posByKey = new Map<string, AgreedDrugPosology>();
  for (const p of plan.posologies) {
    posByKey.set(p.drug_inn_en.trim().toLowerCase(), p);
    posByKey.set(p.drug_display_es.trim().toLowerCase(), p);
  }

  type SlotItem = DailySchedulePlan["slots"][number]["items"][number];
  const movedToHold: SlotItem[] = [];
  const relocatedActive: Array<{ targetSlotId: ScheduleSlotId; item: SlotItem }> = [];
  const matchedPosKeys = new Set<string>();

  const nextSlots = schedule.slots.map((slot) => {
    const keptItems: SlotItem[] = [];
    for (const item of slot.items) {
      const enKey = item.drug_inn_en.trim().toLowerCase();
      const esKey = item.drug_inn_es.trim().toLowerCase();
      const pos = posByKey.get(enKey) || posByKey.get(esKey);
      if (!pos) {
        keptItems.push(item);
        continue;
      }
      matchedPosKeys.add(pos.drug_inn_en.trim().toLowerCase());

      if (pos.status === "stop" || pos.status === "pause") {
        const holdBadge = pos.status === "stop" ? "SUSPENDIDO (Plan acordado)" : "PAUSADO (Plan acordado)";
        const holdReason =
          pos.status === "stop"
            ? `SUSPENDIDO EN PLAN ACORDADO — retirar del pastillero${pos.timing_note_es ? ` (${pos.timing_note_es})` : ""}.`
            : `PAUSADO EN PLAN ACORDADO${pos.resume_days ? ` — reanudar tras ${pos.resume_days} días` : " — confirmar reanudación"}.`;
        const heldItem: SlotItem = {
          ...item,
          food_instruction_es: holdReason,
          recommendation_es: holdReason,
          badges_es: [holdBadge, ...item.badges_es.filter((b) => !b.includes("Plan acordado"))],
        };
        if (slot.slot_id === "hold_confirm") {
          keptItems.push(heldItem);
        } else {
          movedToHold.push(heldItem);
        }
        continue;
      }

      // Active drug with agreed posology: enrich dose, frequency, food rule, liquid stamp & re-route slot if frequency changed!
      const summary = formatPosologySummary(pos);
      const agreedDose = formatAgreedDoseText(pos);
      const agreedTimes = pos.frequency_code ? buildTimesForAgreedPos(pos) : item.suggested_times_es;
      const liquidStamp = buildLiquidStampForAgreedPos(pos, item.liquid_verify_stamp_es);
      const statusBadge =
        pos.status === "adjust"
          ? "Dosis ajustada (Plan)"
          : pos.status === "start"
            ? "Nuevo (Plan)"
            : "Confirmado (Plan)";
      const updatedItem: SlotItem = {
        ...item,
        dose_text: agreedDose ?? item.dose_text,
        food_instruction_es: buildFoodInstructionForAgreedPos(pos, item.food_instruction_es),
        frequency_label_es: pos.frequency_code ? getFrequencyLabel(pos.frequency_code) : item.frequency_label_es,
        suggested_times_es: agreedTimes,
        duration_days_default: pos.duration_days ?? item.duration_days_default,
        duration_label_es:
          pos.duration_days && pos.duration_days > 0
            ? `${pos.duration_days} días (Plan acordado)`
            : item.duration_label_es,
        recommendation_es: `Plan acordado: ${summary}${pos.timing_note_es ? ` · ${pos.timing_note_es}` : ""}`,
        liquid_verify_stamp_es: liquidStamp,
        badges_es: [statusBadge, ...item.badges_es.filter((b) => !b.includes("(Plan)"))],
      };

      const desiredSlotId = pos.frequency_code ? mapFrequencyToSlotId(pos.frequency_code, pos.time_of_day) : slot.slot_id;
      const mustRelocate =
        (slot.slot_id === "hold_confirm" && (pos.status === "start" || pos.status === "adjust")) ||
        (Boolean(pos.frequency_code) &&
          desiredSlotId !== slot.slot_id &&
          !(desiredSlotId === "fasting_early" && slot.slot_id === "before_breakfast"));

      if (mustRelocate) {
        relocatedActive.push({ targetSlotId: desiredSlotId, item: updatedItem });
      } else {
        keptItems.push(updatedItem);
      }
    }
    return { ...slot, items: keptItems };
  });

  const appendToSlot = (targetSlotId: ScheduleSlotId, item: SlotItem) => {
    const slotIdx = nextSlots.findIndex((s) => s.slot_id === targetSlotId);
    if (slotIdx >= 0) {
      const exists = nextSlots[slotIdx].items.some(
        (i) => i.drug_inn_en.toLowerCase() === item.drug_inn_en.toLowerCase(),
      );
      if (!exists) {
        nextSlots[slotIdx] = { ...nextSlots[slotIdx], items: [...nextSlots[slotIdx].items, item] };
      }
    } else {
      const meta = SLOT_META_FALLBACK[targetSlotId];
      const newSlot = {
        slot_id: targetSlotId,
        label_es: meta.label_es,
        suggested_time_es: item.suggested_times_es?.[0] || meta.time_es,
        items: [item],
      };
      if (targetSlotId === "hold_confirm") {
        nextSlots.unshift(newSlot);
      } else {
        nextSlots.push(newSlot);
      }
    }
  };

  for (const rel of relocatedActive) {
    appendToSlot(rel.targetSlotId, rel.item);
  }
  for (const h of movedToHold) {
    appendToSlot("hold_confirm", h);
  }

  // Append newly started replacement drugs AND swapped-out stopped/paused drugs not currently in schedule.slots!
  for (const pos of plan.posologies) {
    const k = pos.drug_inn_en.trim().toLowerCase();
    if (matchedPosKeys.has(k)) continue;
    matchedPosKeys.add(k);

    if (pos.status === "stop" || pos.status === "pause") {
      const holdBadge = pos.status === "stop" ? "SUSPENDIDO (Plan acordado)" : "PAUSADO (Plan acordado)";
      const holdReason =
        pos.status === "stop"
          ? `SUSPENDIDO EN PLAN ACORDADO — retirar del pastillero${pos.timing_note_es ? ` (${pos.timing_note_es})` : ""}.`
          : `PAUSADO EN PLAN ACORDADO${pos.resume_days ? ` — reanudar tras ${pos.resume_days} días` : " — confirmar reanudación"}.`;
      appendToSlot("hold_confirm", {
        drug_inn_en: k,
        drug_inn_es: pos.drug_display_es,
        is_chronic: false,
        dose_text: null,
        food_instruction_es: holdReason,
        frequency_label_es: pos.status === "stop" ? "Suspendido" : "En pausa",
        suggested_times_es: ["No tomar hoy"],
        duration_days_default: null,
        duration_label_es: pos.status === "stop" ? "Retirar del pastillero" : "En pausa temporal",
        recommendation_es: holdReason,
        badges_es: [holdBadge],
        do_not_crush: false,
        swallowing_note_es: null,
        liquid_verify_stamp_es: null,
      });
      continue;
    }

    const targetSlotId = mapFrequencyToSlotId(pos.frequency_code, pos.time_of_day);
    const agreedTimes = buildTimesForAgreedPos(pos);
    appendToSlot(targetSlotId, {
      drug_inn_en: k,
      drug_inn_es: pos.drug_display_es,
      is_chronic: !pos.duration_days,
      dose_text: formatAgreedDoseText(pos),
      food_instruction_es: buildFoodInstructionForAgreedPos(pos),
      frequency_label_es: pos.frequency_code ? getFrequencyLabel(pos.frequency_code) : "Según plan acordado",
      suggested_times_es: agreedTimes,
      duration_days_default: pos.duration_days ?? null,
      duration_label_es:
        pos.duration_days && pos.duration_days > 0
          ? `${pos.duration_days} días (Plan acordado)`
          : "Uso continuo (Plan acordado)",
      recommendation_es: `${pos.status === "start" ? "NUEVO" : "Plan acordado"}: ${formatPosologySummary(pos)}${pos.timing_note_es ? ` · ${pos.timing_note_es}` : ""}`,
      badges_es: [pos.status === "start" ? "Nuevo en Plan Acordado" : "Confirmado (Plan)"],
      do_not_crush: false,
      swallowing_note_es: null,
      liquid_verify_stamp_es: buildLiquidStampForAgreedPos(pos),
    });
  }

  return {
    ...schedule,
    slots: nextSlots.filter((s) => s.items.length > 0),
  };
}

/** Overlay active clinician-agreed posology fields onto PrintableScheduleConfig rows so pillbox edits reflect agreed doses/frequencies immediately. */
export function applyAgreedPlanToScheduleConfig(
  config: import("./types").PrintableScheduleConfig | null,
  plan: AgreedActionPlan | null | undefined,
): import("./types").PrintableScheduleConfig | null {
  if (!config || !plan?.posologies || plan.posologies.length === 0) return config;
  let touched = false;
  const nextRows = { ...config.rowOverrides };

  for (const pos of plan.posologies) {
    const key = pos.drug_inn_en.trim().toLowerCase();
    const matchedKey = Object.keys(nextRows).find((rk) => rk.toLowerCase() === key);
    if (!matchedKey) continue;
    if (pos.status === "stop" || pos.status === "pause") {
      delete nextRows[matchedKey];
      touched = true;
      continue;
    }
    const existing = nextRows[matchedKey];
    const agreedDose = formatAgreedDoseText(pos);
    const agreedFreq = pos.frequency_code ? getFrequencyLabel(pos.frequency_code) : existing.frequency_label_es;
    const preserveCustomTimes = Boolean(existing.user_edited_times);
    const agreedTimes =
      preserveCustomTimes && existing.times_text
        ? existing.times_text
        : pos.frequency_code
          ? buildTimesForAgreedPos(pos).join(" · ")
          : existing.times_text;
    const agreedSlot =
      preserveCustomTimes && existing.slot_override
        ? existing.slot_override
        : pos.frequency_code
          ? mapFrequencyToSlotId(pos.frequency_code, pos.time_of_day)
          : existing.slot_override;
    const agreedWeekly = pos.weekly_day ? WEEKDAY_FULL_ES[pos.weekly_day] : existing.weekly_day_es;
    const agreedFood = buildFoodInstructionForAgreedPos(pos, existing.food_instruction_es);
    const agreedWeekdays =
      pos.frequency_code === "specific_weekdays" && pos.weekdays?.length
        ? sortWeekdays(pos.weekdays)
        : existing.weekdays;
    const agreedCadence =
      pos.frequency_code === "q48h"
        ? ("alternate_days" as const)
        : pos.frequency_code === "q72h" || pos.frequency_code === "patch_q72h"
          ? ("every_3_days" as const)
          : pos.frequency_code === "q14d"
            ? ("every_14_days" as const)
            : pos.frequency_code === "monthly"
              ? ("monthly" as const)
              : pos.frequency_code === "q6m"
                ? ("every_6_months" as const)
                : pos.frequency_code === "specific_weekdays" ||
                    pos.frequency_code === "weekly" ||
                    pos.frequency_code === "patch_q7d" ||
                    pos.frequency_code === "non_mtx_days"
                  ? ("specific_weekdays" as const)
                  : pos.frequency_code
                    ? ("daily" as const)
                    : existing.cadence_mode;
    nextRows[matchedKey] = {
      ...existing,
      dose_text: agreedDose ?? existing.dose_text,
      frequency_label_es:
        pos.frequency_code === "specific_weekdays" && pos.weekdays?.length
          ? `Días fijos (${formatWeekdaysShort(pos.weekdays)})`
          : agreedFreq,
      times_text: agreedTimes,
      slot_override: agreedSlot,
      weekly_day_es: agreedWeekly,
      weekdays: agreedWeekdays,
      cadence_mode: agreedCadence,
      food_instruction_es: agreedFood,
      duration_days: pos.duration_days ?? existing.duration_days,
      duration_label_es:
        pos.duration_days && pos.duration_days > 0
          ? `${pos.duration_days} días`
          : existing.duration_label_es,
      recommendation_es: `Plan acordado: ${formatPosologySummary(pos)}${pos.timing_note_es ? ` · ${pos.timing_note_es}` : ""}`,
    };
    touched = true;
  }

  return touched ? { ...config, rowOverrides: nextRows } : config;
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
    const dpd = getDosesPerDay(freq, p.weekdays);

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

    // 10B. Profile contraindication (e.g. severe CKD metformin / methotrexate, DDI contra, or confirmed PGx avoid)
    if (ref?.is_contraindicated_in_profile && ref.contraindication_reason_es) {
      const isPgxContra = /farmacogen|pharmacogenom|\bpgx\b/i.test(ref.contraindication_reason_es);
      alerts.push({
        alert_id: `${isPgxContra ? "pgx_contra" : "contra"}_${inn}`,
        rule_id: isPgxContra ? "PGX_DOSE_OR_CONTRAINDICATION" : "ALLERGY_OR_CONTRAINDICATION",
        severity: "critical",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: isPgxContra
          ? `Alerta farmacogenética crítica: evitar / sustituir ${p.drug_display_es}`
          : `Contraindicación / evitar en este perfil (${p.drug_display_es})`,
        detail_es: ref.contraindication_reason_es,
        suggested_check_es: isPgxContra
          ? "Registrar constancia PGx (Suspender / Cambiar por alternativa compatible) antes de emitir el plan."
          : "Valorar suspensión o alternativa terapéutica compatible con el perfil.",
        source: ref.official_source,
        quick_fix_label_es: "Marcar como Suspender",
        quick_fix_patch: { status: "stop" },
      });
    }

    // 10C. Lane 2 Exploratory Raw Genomic Signal (NEVER critical, NEVER blocks QR or auto-stops drug!)
    const drugSummaryForPos = data.drugs.find((d) => d.drug.inn_en.toLowerCase() === inn);
    const expPgxHits = (drugSummaryForPos?.pgx_findings || []).filter(
      (pf) =>
        pf.evidence_status === "exploratory_raw_unconfirmed" &&
        pf.recommended_action_code === "exploratory_confirm_in_clinical_lab",
    );
    for (const ep of expPgxHits) {
      const behaviorPart =
        ep.dose_guidance_summary_es ||
        ep.clinical_detail_es ||
        `Posible impacto farmacogenético ${ep.gene} (${ep.known_phenotype || ""}) en ${p.drug_display_es}.`;
      const limitPart = ep.technique_limitations_es ? ` Límite técnico: ${ep.technique_limitations_es}` : "";
      alerts.push({
        alert_id: `pgx_exp_${inn}_${ep.gene}`,
        rule_id: "PGX_EXPLORATORY_CONFIRM_REQUIRED",
        severity: ep.clinical_severity === "fatal_toxicity" ? "major" : "caution",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: `Señal PGx exploratoria SIN CONFIRMAR (${ep.gene} ${ep.known_phenotype || ""}) en ${p.drug_display_es}`,
        detail_es: `${behaviorPart}${limitPart}`,
        suggested_check_es: `Confirmar con ensayo PGx clínico ${ep.gene} y dejar constancia en «Constancia PGx» del Plan Acordado.`,
        source: `Datos crudos locales · Referencia CPIC Nivel ${ep.cpic_level} (No-SaMD)`,
      });
    }

    // 1. Weekly / Non-Daily Fatal-Error Trap (also catches multi-day specific_weekdays on strictly weekly drugs like Methotrexate!)
    const isWeeklyOnlyForbiddenMultiDay =
      Boolean(
        ref &&
          freq === "specific_weekdays" &&
          ref.forbidden_frequencies.includes("q24h_am") &&
          sortWeekdays(p.weekdays).length > 1,
      );
    if (ref && freq && (ref.forbidden_frequencies.includes(freq) || isWeeklyOnlyForbiddenMultiDay)) {
      const fixFreq = (ref.default_frequency_code || "weekly") as PosologyFrequencyCode;
      alerts.push({
        alert_id: `weekly_trap_${inn}`,
        rule_id: "WEEKLY_AS_DAILY_TRAP",
        severity: "critical",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: isWeeklyOnlyForbiddenMultiDay
          ? `¡ALTO! ${p.drug_display_es} con múltiples días/semana (${formatWeekdaysShort(p.weekdays)})`
          : `¡ALTO! ${p.drug_display_es} con frecuencia prohibida (${getFrequencyLabel(freq)})`,
        detail_es:
          ref.high_alert_note_es ||
          `${p.drug_display_es} no se administra varios días por semana; la administración repetida puede causar toxicidad grave.`,
        suggested_check_es: `Cambiar a ${getFrequencyLabel(fixFreq)} y fijar 1 solo día exacto.`,
        source: ref.official_source,
        quick_fix_label_es: `Cambiar a ${getFrequencyLabel(fixFreq, true)}`,
        quick_fix_patch: {
          frequency_code: fixFreq,
          weekly_day: fixFreq === "weekly" ? "L" : undefined,
          weekdays: null,
        },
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

    // Canonical single & daily dose evaluations (Tier 1 numeric ceilings + Tier 2 drugs with active 4-axis stratum caps!)
    const hasActiveStratumCap =
      ref?.effective_max_daily_dose != null && (ref.cap_breakdown?.length || 0) > 0;
    if (hasDose && ref && (ref.coverage_tier === "curated_v1" || hasActiveStratumCap)) {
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
          freq !== "q14d" &&
          freq !== "monthly" &&
          freq !== "q6m" &&
          freq !== "single_dose" &&
          dailyCanonical > ref.effective_max_daily_dose * 1.001
        ) {
          const tightestCap = (ref.cap_breakdown || []).find(
            (c) => Math.abs(c.max_daily_dose - (ref.effective_max_daily_dose as number)) < 0.01,
          );
          const isPgxCap = tightestCap?.source_kind === "pgx";
          const isDdi = tightestCap?.source_kind === "ddi";
          const isOrganOrAge =
            tightestCap &&
            ["renal", "hepatic", "older_adult", "exposure", "nutrition", "metabolic"].includes(
              tightestCap.source_kind,
            );
          const isSevereBreach = dailyCanonical >= ref.effective_max_daily_dose * 1.5;

          alerts.push({
            alert_id: `daily_cap_${inn}`,
            rule_id: isPgxCap
              ? "PGX_DOSE_OR_CONTRAINDICATION"
              : isDdi
                ? "DDI_DEPENDENT_MAX_DOSE"
                : isOrganOrAge
                  ? "ORGAN_OR_AGE_CAP_EXCEEDED"
                  : "CEILING_OR_DURATION_EXCEEDED",
            severity: isPgxCap || isSevereBreach || (isDdi && tightestCap?.max_daily_dose <= 20) ? "critical" : "major",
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

    const DAILY_FREQS_FOR_MTX = new Set([
      "q24h_am",
      "q24h_pm",
      "q24h_fasting",
      "q12h",
      "q8h",
      "q6h",
    ]);
    if (inn === "folic acid" && hasActiveMtx && DAILY_FREQS_FOR_MTX.has(freq)) {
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

    // 9B. Real-Time 4-Axis Hospital Posology Guardrails (v2.29.0 · <1 ms · 0% PHI · No-SaMD)
    const prof = data.profile_echo;
    const isComfortLet = prof.care_goal === "comfort_palliative_let";
    const nutrFlags = new Set(prof.nutritional_flags || []);
    const metFlags = new Set(prof.metabolic_flags || []);
    const noteLow = (p.timing_note_es || "").toLowerCase();

    // (a) Enteral tube (SNG/PEG) + DO-NOT-CRUSH drug lacking liquid/dispersible/IV route note (respect LET attenuation!)
    if (nutrFlags.has("enteral_tube_sng_peg") && !isComfortLet) {
      const isFlaggedDnc =
        (data.hospital_safety?.findings || []).some(
          (f) => !f.attenuated_by_care_goal && f.mechanism_code === "tube_do_not_crush" && f.drug_inn_en?.toLowerCase() === inn,
        ) ||
        (data.hospital_safety?.do_not_crush_drugs_es || []).some(
          (nm) => nm.toLowerCase() === p.drug_display_es.toLowerCase(),
        );
      const hasTubeSafeUnit = unit === "mL" || unit === "gotas" || unit === "mcg/h" || unit === "parche";
      const hasTubeSafeNote =
        /l[ií]quid|soluc|jarab|susp|dispers|\biv\b|intraven|parche|transd|sonda|sng|alternat|lib\.?\s*inmed|\bli\b/.test(
          noteLow,
        );
      if (isFlaggedDnc && !hasTubeSafeUnit && !hasTubeSafeNote) {
        alerts.push({
          alert_id: `hosp4_sng_dnc_${inn}`,
          rule_id: "HOSPITAL_4AXIS_SAFETY",
          severity: "major",
          drug_inn_en: inn,
          drug_inn_es: p.drug_display_es,
          title_es: `Sonda enteral (SNG/PEG): ${p.drug_display_es} figura como NO TRITURAR`,
          detail_es:
            "Formulación de liberación modificada, cubierta entérica o alto riesgo por sonda; documentar presentación líquida/dispersable, vía IV o sustitución apta para SNG.",
          suggested_check_es: "Confirmar presentación apta para sonda o aplicar sustitución sugerida en el Plan Acordado.",
          source: "ASPEN Enteral · FDA SPL · ISMP",
          quick_fix_label_es: "Anotar vía líquida/IV SNG",
          quick_fix_patch: { timing_note_es: "Vía líquida / dispersable o IV apta para SNG (NO triturar)" },
        });
      }
    }

    // (b) NPO / Fasting + Sulfonylurea / SGLT2i / Metformin still active
    const NPO_HOLD_ANTIDIABETIC_INNS = new Set([
      "empagliflozin",
      "dapagliflozin",
      "canagliflozin",
      "ertugliflozin",
      "glibenclamide",
      "glyburide",
      "glimepiride",
      "gliclazide",
      "glipizide",
      "metformin",
      "repaglinide",
    ]);
    if (nutrFlags.has("npo_fasting") && !isComfortLet && NPO_HOLD_ANTIDIABETIC_INNS.has(inn)) {
      alerts.push({
        alert_id: `hosp4_npo_antidiab_${inn}`,
        rule_id: "HOSPITAL_4AXIS_SAFETY",
        severity: "critical",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: `Ayuno / NPO activo con ${p.drug_display_es}: riesgo de hipoglucemia o CAD euglucémica`,
        detail_es:
          "En ayuno NPO o perioperatorio, las guías ADA/FDA describen pausar sulfonilureas, metformina e iSGLT2 y monitorizar glucemia capilar c/4–6 h.",
        suggested_check_es: "Valorar marcar como «Pausar» durante el ayuno NPO.",
        source: "ADA Standards · FDA SPL · EMA",
        quick_fix_label_es: "Marcar como Pausar (NPO)",
        quick_fix_patch: { status: "pause", resume_days: 3, timing_note_es: "Pausado durante ayuno NPO" },
      });
    }

    // (c) Unstable AKI or Metabolic Acidosis + active Metformin, or Unstable AKI + active systemic NSAID
    if (
      !isComfortLet &&
      ((inn === "metformin" && (prof.renal_context === "aki_unstable" || metFlags.has("metabolic_acidosis"))) ||
        (prof.renal_context === "aki_unstable" && SYSTEMIC_NSAID_INNS.has(inn)))
    ) {
      alerts.push({
        alert_id: `hosp4_aki_acid_${inn}`,
        rule_id: "HOSPITAL_4AXIS_SAFETY",
        severity: "critical",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es:
          inn === "metformin"
            ? `Metformina activa en LRA / acidosis metabólica: riesgo de acidosis láctica (MALA)`
            : `${p.drug_display_es} (AINE sistémico) activo durante LRA inestable`,
        detail_es:
          inn === "metformin"
            ? "FDA Boxed Warning / KDIGO: pausar metformina en lesión renal aguda o acidosis metabólica hasta estabilización de TFGe ≥30 mL/min."
            : "KDIGO AKI: evitar AINEs sistémicos en lesión renal aguda por vasoconstricción arteriolar aferente.",
        suggested_check_es: "Valorar marcar como «Pausar» mientras persista LRA o acidosis.",
        source: "KDIGO AKI · FDA SPL · AEMPS CIMA",
        quick_fix_label_es: "Marcar como Pausar",
        quick_fix_patch: {
          status: "pause",
          resume_days: 7,
          timing_note_es: inn === "metformin" ? "Pausado por LRA / acidosis" : "Pausado durante LRA inestable",
        },
      });
    }

    // (d) Hyperkalemia + K-sparing agent or KCl supplement active
    const HYPERK_PAUSE_INNS = new Set([
      "spironolactone",
      "eplerenone",
      "amiloride",
      "triamterene",
      "potassium chloride",
    ]);
    if (metFlags.has("hyperkalemia") && HYPERK_PAUSE_INNS.has(inn)) {
      alerts.push({
        alert_id: `hosp4_hyperk_${inn}`,
        rule_id: "HOSPITAL_4AXIS_SAFETY",
        severity: "critical",
        drug_inn_en: inn,
        drug_inn_es: p.drug_display_es,
        title_es: `Hiperkalemia (K+ >5,0 mEq/L) con ${p.drug_display_es} activo`,
        detail_es:
          "Suplementos de potasio y ahorradores de K+ en hiperkalemia elevan el riesgo de arritmia grave; fichas técnicas indican pausar y monitorizar K+ / ECG.",
        suggested_check_es: "Valorar marcar como «Pausar» hasta normalización de potasio sérico.",
        source: "FDA SPL §4 · KDIGO",
        quick_fix_label_es: "Marcar como Pausar (K+)",
        quick_fix_patch: {
          status: "pause",
          resume_days: 5,
          timing_note_es: "Pausado por hiperkalemia (K+ >5,0)",
        },
      });
    }

    // (e) Parenteral Nutrition (TPN) + active Ceftriaxone lacking dedicated lumen note
    if (nutrFlags.has("parenteral_nutrition_tpn") && inn === "ceftriaxone") {
      const hasLumenNote = /lumen|npt|tpn|separad|calcio|ca2|exclusiv/.test(noteLow);
      if (!hasLumenNote) {
        alerts.push({
          alert_id: "hosp4_tpn_ceftriaxone",
          rule_id: "HOSPITAL_4AXIS_SAFETY",
          severity: "critical",
          drug_inn_en: inn,
          drug_inn_es: p.drug_display_es,
          title_es: "Ceftriaxona + NPT con calcio: falta anotar lumen exclusivo separado (precipitación fatal en Y)",
          detail_es:
            "Advertencia mayor FDA/EMA: jamás infundir ceftriaxona en Y con soluciones cálcicas (NPT/Ringer). Documentar lumen exclusivo o lavado secuencial exhaustivo.",
          suggested_check_es: "Confirmar acceso IV separado y anotarlo en la pauta.",
          source: "FDA SPL Boxed/§4 · EMA EPAR · ASPEN TPN",
          quick_fix_label_es: "Anotar lumen exclusivo (sin Ca²⁺)",
          quick_fix_patch: { timing_note_es: "Lumen exclusivo separado de NPT/Ca²⁺ (nunca en Y)" },
        });
      }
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

  // 6. Cumulative Paracetamol / Acetaminophen check (ALWAYS include expanded FDC products alongside standalone rows!)
  for (const ds of data.drugs || []) {
    if (ds.drug.inn_en === "acetaminophen" && ds.drug.is_paused_by_md === false) {
      const ref = refByInn["acetaminophen"];
      const queryLower = (ds.drug.input_query || "").trim().toLowerCase();
      const isFdcCombo =
        Boolean(ref?.fdc_known_acetaminophen_mg) ||
        (queryLower.length > 0 &&
          !queryLower.includes("paracetamol") &&
          !queryLower.includes("acetaminophen") &&
          !queryLower.includes("acetaminofen") &&
          !queryLower.includes("tylenol"));
      const activeApapPos = activeItems.find((p) => p.drug_inn_en.toLowerCase() === "acetaminophen");
      if (isFdcCombo) {
        const fdcMgPerUnit = ref?.fdc_known_acetaminophen_mg || 500;
        // Estimate 3 doses/day for FDC unless already reflected as the sole acetaminophen row
        if (activeApapPos) {
          totalApapDailyMg += fdcMgPerUnit * 3;
          apapSources.push(`${ds.drug.input_query} (~${fdcMgPerUnit * 3} mg/d FDC est.)`);
        }
      }
    }
  }
  const apapRef = refByInn["acetaminophen"];
  const hasStrictApapStratum =
    (data.profile_echo.nutritional_flags || []).includes("hypoalbuminemia_malnutrition") ||
    data.profile_echo.hepatic_child_pugh === "child_b" ||
    data.profile_echo.hepatic_child_pugh === "child_c";
  const rawApapCap = apapRef?.effective_max_daily_dose ?? 4000;
  const apapCap = hasStrictApapStratum ? Math.min(rawApapCap, 2000) : rawApapCap;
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

  // 10C. MANDATORY DUPLICATION SAFETY GATE (v2.15.1):
  // Leaving ANY major therapeutic duplication unresolved (e.g. Atorvastatin + Rosuvastatin)
  // triggers a CRITICAL alert blocking Return QR & Printed Pillbox until 1 single drug is chosen!
  const posByInnLower = new Map(posologies.map((p) => [p.drug_inn_en.toLowerCase(), p]));
  const alertedDupClassIds = new Set<string>();

  for (const dup of data.duplicate_alerts || []) {
    if (dup.duplication_kind !== "same_class" || dup.severity !== "major") continue;
    const involved = dup.involved_inns_en || [];
    if (involved.length < 2) continue;

    const stillActiveEs: string[] = [];
    for (let i = 0; i < involved.length; i += 1) {
      const innLow = involved[i].toLowerCase();
      const row = posByInnLower.get(innLow);
      if (row && (row.status === "stop" || row.status === "pause")) {
        continue;
      }
      stillActiveEs.push(dup.involved_inns_es?.[i] || row?.drug_display_es || involved[i]);
    }

    if (stillActiveEs.length >= 2) {
      const cid = dup.class_id || dup.inn_en.toLowerCase();
      alertedDupClassIds.add(cid);
      const classShort = (dup.class_label_es || dup.inn_es).split(" (")[0].trim();
      alerts.push({
        alert_id: `dup_unresolved_${cid}`,
        rule_id: "SAME_CLASS_DUPLICATE_POSOLOGY",
        severity: "critical",
        drug_inn_en: involved[0],
        drug_inn_es: stillActiveEs.join(" + "),
        title_es: `¡ALTO! Duplicidad terapéutica sin resolver (${classShort}): ${stillActiveEs.join(" + ")}`,
        detail_es:
          "Dejar dos medicamentos de la misma clase activos en el plan acordado o en el pastillero es un error evitable. Usa el comparador cabeza-a-cabeza arriba para elegir cuál único medicamento mantener según guías, perfil clínico y disponibilidad local.",
        suggested_check_es:
          "Seleccionar el medicamento más adecuado arriba (marca automáticamente el duplicado como «Suspender»).",
        source: "Conciliación Terapéutica · Cero Duplicados (No-SaMD)",
      });
    }
  }

  // Also check clinician-authored Step 2 posologies directly (in case clinician manually added a duplicate in Step 2)
  const activeStatins = activeItems
    .filter((p) => STATIN_INNS.has(p.drug_inn_en.toLowerCase()))
    .map((p) => p.drug_display_es);
  if (activeStatins.length >= 2 && !alertedDupClassIds.has("statins")) {
    alerts.push({
      alert_id: "dup_class_statins",
      rule_id: "SAME_CLASS_DUPLICATE_POSOLOGY",
      severity: "critical",
      drug_inn_en: "statins",
      drug_inn_es: activeStatins.join(" + "),
      title_es: `¡ALTO! Doble estatina activa en el plan (${activeStatins.join(" + ")})`,
      detail_es:
        "Mantener dos estatinas simultáneamente no aumenta protección cardiovascular y multiplica el riesgo de miopatía/rabdomiólisis y toxicidad hepática.",
      suggested_check_es: "Dejar una única estatina y marcar la otra como «Suspender».",
      source: "ESC/EAS · AHA/ACC · FDA SPL",
    });
  }
  const activePpis = activeItems
    .filter((p) => PPI_PCAB_INNS.has(p.drug_inn_en.toLowerCase()))
    .map((p) => p.drug_display_es);
  if (activePpis.length >= 2 && !alertedDupClassIds.has("acid_suppressants_ppi_pcab")) {
    alerts.push({
      alert_id: "dup_class_ppis",
      rule_id: "SAME_CLASS_DUPLICATE_POSOLOGY",
      severity: "critical",
      drug_inn_en: "ppis",
      drug_inn_es: activePpis.join(" + "),
      title_es: `¡ALTO! Doble protector gástrico IBP/P-CAB activo (${activePpis.join(" + ")})`,
      detail_es:
        "Pautar dos supresores ácidos potentes simultáneamente es redundante y eleva efectos adversos. Consolidar a un único agente.",
      suggested_check_es: "Mantener solo un protector gástrico y suspender el duplicado.",
      source: "ACG · AGA · AEMPS CIMA",
    });
  }
  const activeRaas = activeItems
    .filter((p) => RAAS_INNS.has(p.drug_inn_en.toLowerCase()))
    .map((p) => p.drug_display_es);
  if (activeRaas.length >= 2 && !alertedDupClassIds.has("raas_blockers")) {
    alerts.push({
      alert_id: "dup_class_raas",
      rule_id: "SAME_CLASS_DUPLICATE_POSOLOGY",
      severity: "critical",
      drug_inn_en: "raas",
      drug_inn_es: activeRaas.join(" + "),
      title_es: `¡ALTO! Doble bloqueo RAAS activo (${activeRaas.join(" + ")})`,
      detail_es:
        "Combinar dos IECA/ARA-II/ARNI está contraindicado/desaconsejado por riesgo de lesión renal aguda, hiperkalemia e hipotensión (y angioedema con ARNI+IECA).",
      suggested_check_es: "Mantener un único agente RAAS y marcar el otro como «Suspender».",
      source: "ESC 2024 · KDIGO 2024",
    });
  }
  if (activeNsaids.length >= 2 && !alertedDupClassIds.has("systemic_nsaids")) {
    alerts.push({
      alert_id: "dup_class_nsaids",
      rule_id: "SAME_CLASS_DUPLICATE_POSOLOGY",
      severity: "critical",
      drug_inn_en: "nsaids",
      drug_inn_es: activeNsaids.join(" + "),
      title_es: `¡ALTO! Doble AINE sistémico activo en el plan (${activeNsaids.join(" + ")})`,
      detail_es: "Pautar dos AINE sistémicos simultáneamente multiplica el riesgo de hemorragia digestiva y daño renal sin beneficio analgésico adicional.",
      suggested_check_es: "Valorar suspender uno de los dos AINE.",
      source: "FDA SPL · AEMPS CIMA",
    });
  }
  if (activeAnticoags.length >= 2 && !alertedDupClassIds.has("anticoagulants")) {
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

  // 10D. MANDATORY GASTRIC-pH CLASS SAFETY GATE (v2.30.2):
  // Catches ANY active PPI or P-CAB (e.g. Fexuprazan, Vonoprazan, Tegoprazan, Omeprazole, Pantoprazole...)
  // left active alongside Mycophenolate mofetil (unless EC-MPS / Myfortic® is explicitly documented)
  // OR alongside critical acid-dependent oncology/antifungal/HIV drugs!
  const activeMmfRow = activeItems.find((p) => p.drug_inn_en.toLowerCase() === "mycophenolate");
  if (activeMmfRow) {
    const mmfNoteCombined = `${activeMmfRow.drug_display_es} ${activeMmfRow.timing_note_es || ""}`.toLowerCase();
    const isEcMpsDocumented = /myfortic|ec-?mps|s[oó]dico\s+ent|cubierta\s+ent[eé]rica/.test(mmfNoteCombined);
    if (!isEcMpsDocumented) {
      for (const acidRow of activeItems) {
        const acidInn = acidRow.drug_inn_en.toLowerCase();
        if (!PPI_PCAB_INNS.has(acidInn)) continue;
        const isPcab = acidInn === "fexuprazan" || acidInn === "vonoprazan" || acidInn === "tegoprazan";
        alerts.push({
          alert_id: `mmf_acid_ph_clash_${acidInn}`,
          rule_id: "DDI_DEPENDENT_MAX_DOSE",
          severity: "critical",
          drug_inn_en: acidInn,
          drug_inn_es: acidRow.drug_display_es,
          title_es: `¡ALTO! ${acidRow.drug_display_es} (${isPcab ? "P-CAB" : "IBP"}) reduce 30–50 % la absorción de Micofenolato mofetilo`,
          detail_es: `${acidRow.drug_display_es} mantiene elevado el pH gástrico y reduce la disolución de Micofenolato mofetilo (MMF · riesgo de rechazo o brote). Separar horarios NO evita el choque. Solo es compatible si el paciente usa Micofenolato sódico entérico (Myfortic® / EC-MPS).`,
          suggested_check_es:
            "Pausar/sustituir este supresor ácido por Famotidina (ajustada a TFGe) o documentar «Myfortic® / EC-MPS» en la nota de Micofenolato.",
          source: "FDA CellCept & Myfortic SPL §7 · EMA EPAR · Guías AST Trasplante",
          quick_fix_label_es: `Pausar ${acidRow.drug_display_es.split(" (")[0]}`,
          quick_fix_patch: {
            status: "pause",
            resume_days: 7,
            timing_note_es: "Pausado por choque de pH con Micofenolato mofetilo (valorar Famotidina o Myfortic®/EC-MPS)",
          },
        });
      }
    }
  }

  for (const depRow of activeItems) {
    const depInn = depRow.drug_inn_en.toLowerCase();
    if (!ACID_DEPENDENT_CRITICAL_INNS.has(depInn)) continue;
    for (const acidRow of activeItems) {
      const acidInn = acidRow.drug_inn_en.toLowerCase();
      if (!PPI_PCAB_INNS.has(acidInn) && acidInn !== "famotidine") continue;
      alerts.push({
        alert_id: `acid_dep_clash_${depInn}_${acidInn}`,
        rule_id: "DDI_DEPENDENT_MAX_DOSE",
        severity: "critical",
        drug_inn_en: acidInn,
        drug_inn_es: acidRow.drug_display_es,
        title_es: `¡ALTO! ${acidRow.drug_display_es} bloquea la absorción ácida de ${depRow.drug_display_es}`,
        detail_es: `La supresión ácida sostenida reduce drásticamente la absorción de ${depRow.drug_display_es} con riesgo de fracaso terapéutico. Valorar suspender/pausar ${acidRow.drug_display_es} y usar antiácido local separado ≥2 h si es necesario.`,
        suggested_check_es: `Marcar ${acidRow.drug_display_es} como «Suspender» o «Pausar» antes de emitir el plan.`,
        source: "FDA SPL §7 · EMA EPAR · AEMPS CIMA",
        quick_fix_label_es: `Suspender ${acidRow.drug_display_es.split(" (")[0]}`,
        quick_fix_patch: {
          status: "stop",
          timing_note_es: `Suspendido por choque crítico de pH gástrico con ${depRow.drug_display_es.split(" (")[0]}`,
        },
      });
    }
  }

  // Sort: critical first, then major, then caution
  const rank = { critical: 0, major: 1, caution: 2 };
  alerts.sort((a, b) => rank[a.severity] - rank[b.severity]);
  return alerts;
}
