import type {
  DailySchedulePlan,
  PrintableScheduleConfig,
  PrintableScheduleRowOverride,
  ScheduleSlotItem,
} from "./types";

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
        rowOverrides[item.drug_inn_en] = defaultRowFromItem(item, slot.suggested_time_es);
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
): PrintableScheduleRowOverride {
  const custom = config?.rowOverrides?.[item.drug_inn_en];
  if (custom) return custom;
  return defaultRowFromItem(item, slotSuggestedTime);
}
