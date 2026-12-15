import type {
  DailySchedulePlan,
  PrintableScheduleConfig,
  PrintableScheduleRowOverride,
  ScheduleSlotId,
  ScheduleSlotItem,
} from "./types";

export type VisualPillboxBandId = "ayunas" | "manana" | "mediodia" | "cena" | "noche";

export interface VisualPillboxBandDef {
  id: VisualPillboxBandId;
  emoji: string;
  label_es: string;
  short_es: string;
  hours_hint_es: string;
}

export const VISUAL_PILLBOX_BANDS: VisualPillboxBandDef[] = [
  { id: "ayunas", emoji: "🌅", label_es: "Al despertar / En ayunas", short_es: "Ayunas", hours_hint_es: "07:00 – 08:00" },
  { id: "manana", emoji: "☀️", label_es: "Mañana / Desayuno", short_es: "Mañana", hours_hint_es: "08:00 – 10:30" },
  { id: "mediodia", emoji: "🌤️", label_es: "Mediodía / Almuerzo", short_es: "Mediodía", hours_hint_es: "12:00 – 16:00" },
  { id: "cena", emoji: "🌆", label_es: "Tarde / Cena", short_es: "Cena", hours_hint_es: "18:00 – 21:30" },
  { id: "noche", emoji: "🌙", label_es: "Noche / Antes de dormir", short_es: "Noche", hours_hint_es: "21:30 – 23:30" },
];

export const WEEKDAY_COLUMNS_ES: Array<{ code: string; name: string }> = [
  { code: "L", name: "Lunes" },
  { code: "M", name: "Martes" },
  { code: "X", name: "Miércoles" },
  { code: "J", name: "Jueves" },
  { code: "V", name: "Viernes" },
  { code: "S", name: "Sábado" },
  { code: "D", name: "Domingo" },
];

export const PILLBOX_SLOT_OPTIONS: Array<{
  id: ScheduleSlotId;
  label_es: string;
  defaultTime: string;
}> = [
  { id: "fasting_early", label_es: "Al despertar (en ayunas)", defaultTime: "07:00" },
  { id: "before_breakfast", label_es: "30–60 min antes del desayuno", defaultTime: "07:30" },
  { id: "with_breakfast", label_es: "Mañana / con el desayuno", defaultTime: "08:30" },
  { id: "midday", label_es: "Mediodía / almuerzo", defaultTime: "13:00" },
  { id: "with_dinner", label_es: "Tarde / con la cena", defaultTime: "19:30" },
  { id: "bedtime", label_es: "Noche / antes de dormir", defaultTime: "22:00" },
  { id: "weekly_fixed", label_es: "1 vez por semana (día fijo)", defaultTime: "1 día fijo/sem" },
  { id: "single_dose", label_es: "Dosis única", defaultTime: "Toma única" },
  { id: "prn_as_needed", label_es: "Solo si hay molestia", defaultTime: "Según necesidad" },
];

export const FOOD_QUICK_CHIPS: Array<{ short: string; full: string }> = [
  {
    short: "En ayunas",
    full: "En ayunas / estómago vacío solo con agua (esperar 30–60 min antes de comer)",
  },
  {
    short: "Antes de comer",
    full: "30–60 min antes de la comida con un vaso de agua",
  },
  {
    short: "Con comida",
    full: "Con comida (desayuno, almuerzo o cena)",
  },
  {
    short: "Lejos de lácteos/hierro",
    full: "Separar ≥2–4 h de lácteos, calcio, hierro o antiácidos",
  },
  {
    short: "Con o sin comida",
    full: "Con o sin comidas (según comodidad)",
  },
];

export function getShortFoodTag(
  foodInstruction: string,
  locale: "es" | "en" | "pt" = "es"
): {
  label: string;
  tone: "fasting" | "before" | "with_food" | "separate" | "either";
} {
  const low = foodInstruction.toLowerCase();
  if (
    low.includes("ayunas") ||
    low.includes("estómago vacío") ||
    low.includes("estomago vacio") ||
    low.includes("jejum") ||
    low.includes("empty stomach") ||
    low.includes("fasting")
  ) {
    return {
      label: locale === "en" ? "Fasting" : locale === "pt" ? "Em jejum" : "En ayunas",
      tone: "fasting",
    };
  }
  if (low.includes("antes de") || low.includes("before meal") || low.includes("before food") || low.includes("before breakfast")) {
    return {
      label: locale === "en" ? "Before meals" : locale === "pt" ? "Antes de comer" : "Antes de comer",
      tone: "before",
    };
  }
  if (low.includes("separar") || low.includes("space") || low.includes("separate")) {
    return {
      label: locale === "en" ? "Space from dairy/iron" : locale === "pt" ? "Separar laticínios/ferro" : "Separar lácteos/hierro",
      tone: "separate",
    };
  }
  if (
    low.includes("con comida") ||
    low.includes("después de las comidas") ||
    low.includes("junto a una comida") ||
    low.includes("with food") ||
    low.includes("with a meal") ||
    low.includes("with meals") ||
    low.includes("com alimentos") ||
    low.includes("com comida") ||
    low.includes("com refeição")
  ) {
    return {
      label: locale === "en" ? "With food" : locale === "pt" ? "Com alimentos" : "Con comida",
      tone: "with_food",
    };
  }
  return {
    label: locale === "en" ? "With or without food" : locale === "pt" ? "Com ou sem alimentos" : "Con o sin comida",
    tone: "either",
  };
}

function bandFromHour(hour: number, minute: number, baseSlot: ScheduleSlotId): VisualPillboxBandId {
  const mins = hour * 60 + minute;
  if (mins <= 8 * 60 + 15 && (baseSlot === "fasting_early" || baseSlot === "before_breakfast")) {
    return "ayunas";
  }
  if (mins < 7 * 60 + 30 && baseSlot !== "with_breakfast") return "ayunas";
  if (mins < 11 * 60 + 30) return "manana";
  if (mins < 17 * 60) return "mediodia";
  if (baseSlot === "bedtime" && mins >= 21 * 60) return "noche";
  if (mins < 21 * 60 + 30) return "cena";
  return "noche";
}

function bandFromSlotId(slotId: ScheduleSlotId): VisualPillboxBandId | null {
  switch (slotId) {
    case "fasting_early":
    case "before_breakfast":
      return "ayunas";
    case "with_breakfast":
      return "manana";
    case "midday":
      return "mediodia";
    case "with_dinner":
      return "cena";
    case "bedtime":
      return "noche";
    default:
      return null;
  }
}

/** Resolve all visual pillbox time bands for a row (so q12h appears in Mañana + Cena, q8h in 3 bands, etc.). */
export function resolveBandsForRow(
  originalSlotId: ScheduleSlotId,
  row: PrintableScheduleRowOverride,
): {
  effectiveSlotId: ScheduleSlotId;
  bands: Array<{ bandId: VisualPillboxBandId; timeLabel: string }>;
  isNonDaily: boolean;
} {
  const effectiveSlotId = row.slot_override || originalSlotId;
  if (
    effectiveSlotId === "weekly_fixed" ||
    effectiveSlotId === "single_dose" ||
    effectiveSlotId === "prn_as_needed" ||
    effectiveSlotId === "hold_confirm"
  ) {
    return { effectiveSlotId, bands: [], isNonDaily: true };
  }

  const timeMatches = Array.from(row.times_text.matchAll(/\b(\d{1,2}):(\d{2})\b/g));
  const out: Array<{ bandId: VisualPillboxBandId; timeLabel: string }> = [];
  const seenExact = new Set<string>();

  if (timeMatches.length > 0) {
    for (const m of timeMatches) {
      const hh = Number(m[1]);
      const mm = Number(m[2]);
      if (Number.isNaN(hh) || Number.isNaN(mm) || hh > 23 || mm > 59) continue;
      // Treat 00:00 / 01:00 / 02:00 dosing in q8h/q6h as late-night bedtime compartment
      const bandId: VisualPillboxBandId =
        hh <= 2 ? "noche" : bandFromHour(hh, mm, effectiveSlotId);
      const timeLabel = `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}`;
      const key = `${bandId}::${timeLabel}`;
      if (!seenExact.has(key)) {
        seenExact.add(key);
        out.push({ bandId, timeLabel });
      }
    }
  }

  if (out.length === 0) {
    const fallback = bandFromSlotId(effectiveSlotId) || "manana";
    out.push({ bandId: fallback, timeLabel: row.times_text || "Según pauta" });
  }

  return { effectiveSlotId, bands: out, isNonDaily: false };
}

export const FREQUENCY_PRESETS: Array<{ label: string; defaultTimes: string }> = [
  { label: "1 vez al día (mañana)", defaultTimes: "08:00" },
  { label: "1 vez al día (noche)", defaultTimes: "22:00" },
  { label: "Cada 12 horas", defaultTimes: "08:00 · 20:00" },
  { label: "Cada 8 horas", defaultTimes: "07:00 · 15:00 · 23:00" },
  { label: "Cada 6 horas", defaultTimes: "06:00 · 12:00 · 18:00 · 00:00" },
  { label: "1 vez por semana", defaultTimes: "1 día fijo/semana" },
  { label: "Dosis única", defaultTimes: "Toma única" },
  { label: "Solo si hay molestia (PRN)", defaultTimes: "Según necesidad" },
];

export const FOOD_PRESETS: string[] = [
  "En ayunas / estómago vacío solo con agua (esperar 30–60 min antes de comer)",
  "30–60 min antes de la comida con un vaso de agua",
  "Con comida (desayuno, almuerzo o cena)",
  "Con o sin comidas (según comodidad)",
  "Separar ≥2–4 h de lácteos, calcio, hierro o antiácidos",
];

export const DURATION_QUICK_OPTIONS: Array<{ label: string; days: number | null; text: string }> = [
  { label: "1 d", days: 1, text: "1 día (dosis única)" },
  { label: "3 d", days: 3, text: "3 días" },
  { label: "5 d", days: 5, text: "5 días" },
  { label: "7 d", days: 7, text: "7 días (completar ciclo)" },
  { label: "10 d", days: 10, text: "10 días (completar ciclo)" },
  { label: "14 d", days: 14, text: "14 días (completar ciclo)" },
  { label: "30 d", days: 30, text: "30 días (control al finalizar)" },
  { label: "Continuo", days: null, text: "Uso continuo (crónico)" },
  { label: "PRN", days: null, text: "Solo si hay molestia (PRN)" },
];

export function getTodayIsoLocal(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export function formatShortDateEs(isoDate: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(isoDate);
  if (!m) return isoDate;
  return `${m[3]}/${m[2]}/${m[1]}`;
}

export function computeEndDateShortEs(startIso: string, durationDays: number | null): string | null {
  if (!durationDays || durationDays < 1) return null;
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(startIso);
  if (!m) return null;
  const dt = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
  if (Number.isNaN(dt.getTime())) return null;
  // Inclusive count: 1 day -> same day; 7 days starting Dec 3 -> ends Dec 9
  dt.setDate(dt.getDate() + Math.max(0, durationDays - 1));
  const dd = String(dt.getDate()).padStart(2, "0");
  const mm = String(dt.getMonth() + 1).padStart(2, "0");
  return `${dd}/${mm}`;
}

export function defaultRowFromItem(
  item: ScheduleSlotItem,
  slotSuggestedTime: string,
  slotId?: ScheduleSlotId,
): PrintableScheduleRowOverride {
  const timesText =
    item.suggested_times_es && item.suggested_times_es.length > 0
      ? item.suggested_times_es.join(" · ")
      : slotSuggestedTime;
  return {
    drug_inn_en: item.drug_inn_en,
    dose_text: item.dose_text || "",
    frequency_label_es: item.frequency_label_es || "1 vez al día",
    times_text: timesText,
    duration_days: item.duration_days_default ?? null,
    duration_label_es:
      item.duration_label_es || (item.is_chronic ? "Uso continuo (crónico)" : "Según indicación médica"),
    food_instruction_es: item.food_instruction_es,
    interaction_note_es: item.interaction_note_es || "",
    recommendation_es: item.recommendation_es || "",
    slot_override: slotId,
    weekly_day_es: slotId === "weekly_fixed" ? "Domingo" : undefined,
  };
}

export function buildDefaultPrintableScheduleConfig(
  schedule: DailySchedulePlan | null,
): PrintableScheduleConfig {
  const rowOverrides: Record<string, PrintableScheduleRowOverride> = {};
  if (schedule) {
    for (const slot of schedule.slots) {
      if (slot.slot_id === "hold_confirm") continue;
      for (const item of slot.items) {
        rowOverrides[item.drug_inn_en] = defaultRowFromItem(item, slot.suggested_time_es, slot.slot_id);
      }
    }
  }
  const hasFiniteDays = Object.values(rowOverrides).some(
    (r) => typeof r.duration_days === "number" && r.duration_days >= 2 && r.duration_days <= 14,
  );
  return {
    startDateIso: getTodayIsoLocal(),
    checklistMode: hasFiniteDays ? "days_grid" : "weekdays",
    includeInteractions: true,
    includeRecommendations: true,
    includeUrgentAlarms: true,
    customFooterNote: "",
    rowOverrides,
  };
}

export function resolveScheduleRow(
  item: ScheduleSlotItem,
  slotSuggestedTime: string,
  config?: PrintableScheduleConfig | null,
  slotId?: ScheduleSlotId,
): PrintableScheduleRowOverride {
  const custom = config?.rowOverrides?.[item.drug_inn_en];
  if (custom) {
    return slotId && !custom.slot_override ? { ...custom, slot_override: slotId } : custom;
  }
  return defaultRowFromItem(item, slotSuggestedTime, slotId);
}

export interface PrintableDoseLine {
  doseNumber: number;
  label_es: string;
  suggestedTime_es: string;
}

/** Expand a medication row into explicit dose lines (1 line for once-daily, 2-4 lines for BID/TID/QID)
 * so caregivers get a dedicated checkbox + blank write-in hour slot (`☐ __:__`) for EVERY daily dose! */
export function parseDoseLinesForRow(
  row: PrintableScheduleRowOverride,
  effectiveSlotId: ScheduleSlotId,
): PrintableDoseLine[] {
  if (
    effectiveSlotId === "weekly_fixed" ||
    effectiveSlotId === "single_dose" ||
    effectiveSlotId === "prn_as_needed" ||
    effectiveSlotId === "hold_confirm"
  ) {
    return [
      {
        doseNumber: 1,
        label_es:
          effectiveSlotId === "weekly_fixed"
            ? `Semanal (${row.weekly_day_es || "Domingo"})`
            : effectiveSlotId === "single_dose"
              ? "Toma única"
              : "Según necesidad",
        suggestedTime_es: row.times_text || "Según pauta",
      },
    ];
  }

  const timeMatches = Array.from(row.times_text.matchAll(/\b(\d{1,2}:\d{2})\b/g)).map((m) => m[1]);
  if (timeMatches.length >= 2) {
    return timeMatches.slice(0, 4).map((t, idx) => ({
      doseNumber: idx + 1,
      label_es: `Toma ${idx + 1}`,
      suggestedTime_es: t,
    }));
  }

  const freqLow = row.frequency_label_es.toLowerCase();
  let inferredCount = 1;
  if (freqLow.includes("cada 6") || freqLow.includes("4 veces") || freqLow.includes("4×")) {
    inferredCount = 4;
  } else if (freqLow.includes("cada 8") || freqLow.includes("3 veces") || freqLow.includes("3×")) {
    inferredCount = 3;
  } else if (freqLow.includes("cada 12") || freqLow.includes("2 veces") || freqLow.includes("1–2") || freqLow.includes("2×")) {
    inferredCount = 2;
  }

  if (inferredCount >= 2) {
    const defaultsByCount: Record<number, string[]> = {
      2: ["08:00", "20:00"],
      3: ["08:00", "16:00", "00:00"],
      4: ["08:00", "14:00", "20:00", "02:00"],
    };
    const fallbackTimes = defaultsByCount[inferredCount] || [];
    return Array.from({ length: inferredCount }, (_, idx) => ({
      doseNumber: idx + 1,
      label_es: `Toma ${idx + 1}`,
      suggestedTime_es: timeMatches[idx] || fallbackTimes[idx] || "Confirmar",
    }));
  }

  return [
    {
      doseNumber: 1,
      label_es: "Toma diaria",
      suggestedTime_es: timeMatches[0] || row.times_text || "Según pauta",
    },
  ];
}

const CURATED_CLINICIAN_DOSING_SUGGESTIONS_ES: Record<string, string> = {
  levothyroxine:
    "Indicar 1×/día al despertar en ayunas estrictas solo con agua (30–60 min antes del desayuno) y ≥4 h lejos de calcio, hierro, sucralfato, magnesio o IBP para asegurar absorción estable.",
  alendronate:
    "Indicar 1×/semana (mismo día fijo) en ayunas con vaso lleno de agua (200 mL), permanecer erguido ≥30–60 min y evitar alimentos/minerales durante ese lapso (prevención de esofagitis y quelación).",
  omeprazole:
    "Indicar 30–60 min antes del desayuno (o c/12 h antes de desayuno y cena en erradicación H. pylori) para maximizar la inhibición de bombas activadas por la ingesta.",
  esomeprazole:
    "Indicar 30–60 min antes del desayuno (c/12 h en H. pylori); valorar desescalada tras 4–8 semanas si no hay indicación crónica gastroprotectora.",
  pantoprazole:
    "Indicar 30–60 min antes del desayuno (c/12 h en H. pylori); IBP de elección cuando coexiste Clopidogrel por mínimo impacto CYP2C19.",
  rabeprazole:
    "Indicar 30–60 min antes del desayuno (20 mg c/12 h en H. pylori con Clopidogrel); menor dependencia de CYP2C19.",
  lansoprazole:
    "Indicar 30–60 min antes del desayuno; tragar intacto o abrir cápsula sobre alimento blando sin masticar los gránulos.",
  metformin:
    "Indicar 1–2×/día junto a comidas principales (desayuno y cena) para reducir síntomas GI; considerar formulación XR nocturna si hay diarrea o intolerancia.",
  enalapril:
    "Indicar 1–2×/día con o sin alimentos (si pauta c/12 h, repartir mañana y noche; valorar primera dosis o ajuste nocturno si existe riesgo de hipotensión ortostática).",
  losartan:
    "Indicar 1–2×/día a horario constante con o sin comidas; asociar a rutina matutina mejora adherencia crónica.",
  valsartan:
    "Indicar 1–2×/día a horario constante con o sin comidas (en insuficiencia cardíaca suele pautarse c/12 h).",
  "sacubitril/valsartan":
    "Indicar estrictamente cada 12 horas con o sin alimentos (respetar lavado ≥36 h tras suspender IECA).",
  atorvastatin:
    "Indicar 1×/día a cualquier hora fija (mañana o noche, con o sin comidas); elegir el horario que garantice mejor adherencia diaria.",
  simvastatin:
    "Indicar 1×/día preferentemente por la noche (síntesis hepática máxima de colesterol nocturna); respetar topes de dosis ante inhibidores CYP3A4.",
  rosuvastatin:
    "Indicar 1×/día a cualquier hora fija con o sin alimentos (separar ≥2 h de antiácidos con aluminio/magnesio).",
  pravastatin:
    "Indicar 1×/día preferentemente por la noche con o sin comidas; menor perfil de DDI CYP3A4 en polimedicados.",
  prednisone:
    "Indicar toma única matutina (08:00–09:00) con el desayuno para respetar el eje cortisol circadiano, reducir insomnio y proteger la mucosa gástrica.",
  prednisolone:
    "Indicar en la mañana junto con el desayuno; en cursos >2 semanas planificar descenso gradual escrito.",
  betamethasone:
    "Indicar preferentemente de mañana con comida (en pediatría verificar dosis exacta mg/kg y duración breve).",
  furosemide:
    "Indicar en la mañana (si se prescribe 2.ª dosis, administrar antes de las 15:00–16:00 para prevenir nicturia y caídas nocturnas).",
  hydrochlorothiazide:
    "Indicar toma matutina única para evitar diuresis nocturna; vigilar K+/Na+ y fotosensibilidad.",
  spironolactone:
    "Indicar por la mañana con comida (mejora biodisponibilidad y reduce molestia gástrica/nicturia).",
  brexpiprazole:
    "Indicar 1×/día a hora fija (con o sin comidas); ajustar al 50 % de dosis en CYP2D6 PM o con inhibidores fuertes CYP2D6/CYP3A4.",
  vortioxetine:
    "Indicar 1×/día por la mañana (con alimento si produce náuseas iniciales); limitar a ≤10 mg/día en CYP2D6 PM o con bupropión/fluoxetina.",
  lurasidone:
    "Indicar 1×/día OBLIGATORIAMENTE junto a una comida de ≥350 kcal (cena) para duplicar biodisponibilidad; evitar inhibidores/inductores CYP3A4.",
  fexuprazan:
    "Indicar 1×/día con o sin alimentos (P-CAB independiente de ayunas estrictas y de CYP2C19); evitar coadministración con atazanavir o itraconazol en cápsulas.",
  vonoprazan:
    "Indicar 1×/día (o c/12 h en H. pylori) con o sin alimentos; vigilar posible atenuación CYP2C19 de clopidogrel y bloqueo ácido de atazanavir.",
  tegoprazan:
    "Indicar 1×/día con o sin alimentos (P-CAB sin dependencia de CYP2C19); vigilar exposición con inhibidores fuertes CYP3A4/P-gp.",
  finerenone:
    "Indicar 1×/día a hora fija con o sin comida; verificar K+ ≤4,8 mEq/L y TFG ≥25 antes de iniciar; evitar claritromicina/itraconazol y suplementos de potasio.",
  abiraterone:
    "Indicar 1×/día en AYUNAS ESTRICTAS (≥1 h antes o ≥2 h después de comer; el alimento dispara 5–10× la absorción) junto a prednisona indicada.",
  dasatinib:
    "Indicar 1×/día tragar entero sin partir; CONTRAINDICADO con IBP y famotidina (si requiere antiácido, separar ≥2 h).",
  nilotinib:
    "Indicar cada 12 horas en AYUNAS ESTRICTAS (sin comida ≥2 h antes y ≥1 h después de cada dosis) por riesgo de pico QT.",
  rizatriptan:
    "Indicar al inicio de la crisis migrañosa; si coexiste PROPRANOLOL, limitar estrictamente a 5 mg por toma (máx. 15 mg/24 h).",
  dolutegravir:
    "Indicar 1×/día con o sin comida; limitar metformina a ≤1000 mg/día y separar ≥2 h antes o ≥6 h después de calcio, hierro, magnesio o antiácidos.",
  bictegravir:
    "Indicar 1×/día con o sin comida; separar ≥2 h antes o ≥6 h después de antiácidos Al/Mg y suplementos de calcio/hierro.",
  amoxicillin:
    "Indicar cada 8 h (o cada 12 h en formulación Duo 875/125 mg) con o sin alimentos, completando los días exactos de la pauta.",
  "clavulanic acid":
    "Administrar al inicio de las comidas (c/8 h o c/12 h en Duo) para reducir drásticamente la diarrea y náuseas.",
  clarithromycin:
    "Indicar cada 12 h respetando intervalo fijo (con o sin comidas); ajustar al 50 % si TFG <30 mL/min.",
  azithromycin:
    "Indicar 1×/día por 3–5 días a la misma hora (separar ≥2 h de antiácidos con aluminio/magnesio).",
  ciprofloxacin:
    "Indicar cada 12 h respetando separación estricta ≥2 h antes o ≥4–6 h después de lácteos, calcio, hierro, magnesio, zinc o sucralfato.",
  levofloxacin:
    "Indicar 1×/día (ajustar intervalo a c/48 h si ERC moderada/grave) separado ≥2 h de cationes divalentes y sucralfato.",
  doxycycline:
    "Indicar con comida/agua abundante y permanecer erguido ≥30 min (prevención de úlcera esofágica); separar ≥2–3 h de calcio, hierro y lácteos.",
  fosfomycin:
    "Indicar dosis única nocturna (1 sobre de 3 g) disuelta en agua con estómago vacío y tras vaciar la vejiga para maximizar concentración urinaria.",
  "ferrous sulfate":
    "Ideal con estómago vacío o vitamina C (si da gastritis, con comida liviana) y separado ≥2 h de calcio/lácteos/antiácidos y ≥4 h de levotiroxina; pauta en días alternos mejora tolerancia y absorción.",
  "calcium carbonate":
    "Indicar junto con comidas (requiere acidez gástrica para absorberse) y separado ≥2 h de hierro/quinolonas y ≥4 h de levotiroxina.",
  sucralfate:
    "Indicar 2–4×/día con estómago vacío (1 h antes de comidas y/o al acostarse) y separado ≥2 h de otros fármacos (≥4 h de levotiroxina) por quelación con aluminio.",
  methotrexate:
    "CRÍTICO: indicar SOLO 1 día fijo por semana (nunca diario), explicitando el día exacto en la receta, más ácido fólico en días distintos al metotrexato.",
  "folic acid":
    "Con Metotrexato semanal: indicar en días SIN metotrexato (p. ej. 24–48 h después o resto de la semana). En embarazo/anemia: 1×/día a cualquier hora.",
  warfarin:
    "Indicar 1×/día siempre a la misma hora (habitualmente tarde/noche para ajustar tras resultados de INR del día) con ingesta constante de vitamina K.",
  acenocoumarol:
    "Indicar 1×/día siempre a la misma hora (tarde/noche) siguiendo estrictamente la pauta semanal de control INR.",
  apixaban:
    "Indicar estrictamente cada 12 h (mañana y noche) con o sin comidas; no duplicar dosis olvidadas.",
  rivaroxaban:
    "Dosis de 15 mg y 20 mg DEBEN tomarse obligatoriamente con comida principal (la biodisponibilidad cae ~35 % en ayunas).",
  repaglinide:
    "Indicar 15 min antes de cada comida principal (2–3×/día); instruir explícitamente: «si no come, omitir esa dosis» para evitar hipoglucemia.",
  glibenclamide:
    "Indicar junto con el desayuno o comida principal sin saltarse comidas (alto riesgo de hipoglucemia prolongada; valorar alternativas en >65 años o ERC).",
  semaglutide:
    "Pluma SC (Ozempic/Wegovy): 1 vez/semana mismo día fijo a cualquier hora. Oral (Rybelsus): diario en ayunas con máx. 120 mL de agua y esperar ≥30 min.",
  tacrolimus:
    "Indicar estrictamente cada 12 h (o 1×/día matutino si liberación prolongada) con relación constante respecto a comidas y evitando pomelo; guiar ajustes por nivel valle C0.",
  mycophenolate:
    "Indicar cada 12 h (preferentemente constante respecto a comidas; separar ≥2 h de antiácidos/hierro; en intolerancia GI valorar cambio MMF → micofenolato sódico entérico).",
  isotretinoin:
    "Indicar 1–2×/día OBLIGATORIAMENTE con comida rica en grasas (duplica absorción); confirmar mensualmente Plan de Prevención de Embarazos (PPP).",
  teriparatide:
    "Indicar 1 inyección SC diaria refrigerada (ciclo finito máx. 24 meses acumulados en la vida), sin bifosfonato simultáneo y seguida de terapia antirresortiva secuencial.",
  methimazole:
    "Indicar 1×/día (o dividido en hipertiroidismo severo) a horario constante con o sin comidas; educar consulta urgente ante fiebre o faringitis (RAN).",
  tamsulosin:
    "Indicar 1×/día unos 30 min después de la misma comida (habitualmente cena/noche) para reducir hipotensión ortostática; no triturar cápsula de liberación modificada.",
  clopidogrel:
    "Indicar 1×/día a hora fija con o sin comidas; evitar omeprazol/esomeprazol concomitante (usar pantoprazol o rabeprazol si requiere IBP).",
  clozapine:
    "Indicar con pauta nocturna o repartida c/12 h (mayor carga en la noche por sedación); vigilar estrictamente adherencia (pausa >48 h exige retitulación), tabaco y RAN.",
};

/** Clinical prescribing & administration suggestion tailored for the Professional lens. */
export function buildClinicianDosingSuggestionEs(
  item: ScheduleSlotItem,
  slotId: ScheduleSlotId,
  row: PrintableScheduleRowOverride,
): string {
  const curated = CURATED_CLINICIAN_DOSING_SUGGESTIONS_ES[item.drug_inn_en];
  if (curated) return curated;

  const parts: string[] = [];
  if (slotId === "weekly_fixed") {
    parts.push("Pauta semanal estricta (fijar 1 día concreto de la semana en la hoja del paciente)");
  } else if (slotId === "single_dose") {
    parts.push("Dosis única; confirmar momento óptimo con el paciente");
  } else if (slotId === "prn_as_needed") {
    parts.push("Uso puntual a demanda (indicar tope máximo diario y duración breve)");
  } else {
    parts.push(`Pauta sugerida: ${row.frequency_label_es} (${row.times_text})`);
  }

  const foodTag = getShortFoodTag(row.food_instruction_es);
  if (foodTag.tone === "fasting") {
    parts.push("administrar en ayunas solo con agua");
  } else if (foodTag.tone === "before") {
    parts.push("administrar 30–60 min antes de las comidas");
  } else if (foodTag.tone === "with_food") {
    parts.push("administrar junto a una comida para mejorar tolerancia/absorción");
  } else if (foodTag.tone === "separate") {
    parts.push("separar ≥2–4 h de calcio, hierro, lácteos o antiácidos");
  } else {
    parts.push("compatible con o sin alimentos (fijar horario constante)");
  }

  if (item.do_not_crush) {
    parts.push("NO triturar ni abrir");
  }
  if (item.liquid_verify_stamp_es) {
    parts.push(item.liquid_verify_stamp_es);
  }
  return `${parts.join("; ")}.`;
}

/** Non-destructive merge: preserve existing user/clinician Pillbox edits (hours, cadences, food, stock) when re-analyzing a regimen! */
export function mergePrintableScheduleConfigs(
  fresh: PrintableScheduleConfig,
  previous: PrintableScheduleConfig | null | undefined,
): PrintableScheduleConfig {
  if (!previous) return fresh;
  const mergedRows: Record<string, PrintableScheduleRowOverride> = { ...fresh.rowOverrides };
  for (const [drugKey, freshRow] of Object.entries(fresh.rowOverrides)) {
    const prevRow = previous.rowOverrides?.[drugKey];
    if (prevRow) {
      mergedRows[drugKey] = {
        ...freshRow,
        ...prevRow,
        // Keep fresh interaction safety notes from the latest analysis if user didn't customize them
        interaction_note_es: prevRow.interaction_note_es || freshRow.interaction_note_es,
      };
    }
  }
  return {
    ...fresh,
    startDateIso: previous.startDateIso || fresh.startDateIso,
    checklistMode: previous.checklistMode || fresh.checklistMode,
    includeInteractions: previous.includeInteractions,
    includeRecommendations: previous.includeRecommendations,
    includeUrgentAlarms: previous.includeUrgentAlarms,
    customFooterNote: previous.customFooterNote || fresh.customFooterNote,
    rowOverrides: mergedRows,
  };
}
