/**
 * Pure <1 ms Real-Time Medication Spacing & Chronobiology Guardrail Engine (0% PHI · No-SaMD).
 *
 * Evaluates user-edited clock times across the active schedule and warns immediately when
 * two drugs with known absorption/chelation/timing conflicts are moved too close together
 * (e.g. Levothyroxine + Calcium/Iron <4h, weekly Methotrexate + Folic Acid same weekday,
 * Bisphosphonates at bedtime, Loop diuretics late evening) — and offers 1-tap safe auto-separation.
 */

import {
  buildDefaultPrintableScheduleConfig,
  parseDoseLinesForRow,
  resolveScheduleRow,
} from "./schedulePrintUtils";
import type {
  DailySchedulePlan,
  InteractionFinding,
  PrintableScheduleConfig,
  PrintableScheduleRowOverride,
  ScheduleSlotId,
} from "./types";

export interface ScheduleSpacingConflict {
  id: string;
  severity: "critical" | "major" | "caution";
  kind: "absorption_spacing" | "weekly_mtx_folate" | "chronobiology_timing";
  drugAInnEn: string;
  drugADisplayEs: string;
  drugBInnEn?: string;
  drugBDisplayEs?: string;
  minGapMinutes?: number;
  actualGapMinutes?: number;
  titleEs: string;
  titleEn: string;
  titlePt: string;
  detailEs: string;
  detailEn: string;
  detailPt: string;
  /** Drug INN that can be safely shifted automatically without moving the anchor drug (e.g. shift Calcium, not Levothyroxine). */
  autoFixTargetInnEn?: string;
  suggestedTimeHhmm?: string;
  suggestedSlot?: ScheduleSlotId;
  suggestedNonMtxWeekdays?: string[];
}

const CATION_CHELATOR_INNS = new Set([
  "calcium carbonate",
  "calcium citrate",
  "calcium",
  "ferrous sulfate",
  "ferrous fumarate",
  "ferrous gluconate",
  "iron",
  "magnesium oxide",
  "magnesium hydroxide",
  "magnesium citrate",
  "magnesium",
  "zinc",
  "sucralfate",
  "almagate",
  "aluminum hydroxide",
  "multivitamin",
]);

const IRON_INNS = new Set(["ferrous sulfate", "ferrous fumarate", "ferrous gluconate", "iron"]);
const CALCIUM_OR_ANTACID_INNS = new Set([
  "calcium carbonate",
  "calcium citrate",
  "calcium",
  "almagate",
  "aluminum hydroxide",
  "magnesium hydroxide",
  "magnesium oxide",
  "sucralfate",
]);
const PPI_INNS = new Set([
  "omeprazole",
  "esomeprazole",
  "pantoprazole",
  "lansoprazole",
  "rabeprazole",
  "dexlansoprazole",
]);
const QUINOLONE_TETRACYCLINE_INNS = new Set([
  "ciprofloxacin",
  "levofloxacin",
  "moxifloxacin",
  "ofloxacin",
  "doxycycline",
  "minocycline",
  "tetracycline",
  "lymecycline",
]);
const BISPHOSPHONATE_INNS = new Set(["alendronate", "risedronate", "ibandronate"]);
const INSTI_HIV_INNS = new Set(["dolutegravir", "bictegravir", "raltegravir"]);
const EVENING_NOCTURIA_DIURETICS = new Set([
  "furosemide",
  "torasemide",
  "hydrochlorothiazide",
  "chlorthalidone",
  "indapamide",
  "bumetanide",
]);
const INSOMNIA_STEROIDS = new Set([
  "prednisone",
  "prednisolone",
  "methylprednisolone",
  "dexamethasone",
  "deflazacort",
]);

const WEEKDAY_ES_TO_CODE: Record<string, string> = {
  lunes: "L",
  martes: "M",
  miércoles: "X",
  miercoles: "X",
  jueves: "J",
  viernes: "V",
  sábado: "S",
  sabado: "S",
  domingo: "D",
};
const ALL_WEEKDAY_CODES = ["L", "M", "X", "J", "V", "S", "D"] as const;

export function parseTimeToMinutes(raw: string): number | null {
  const m = /(\d{1,2}):(\d{2})/.exec(raw || "");
  if (!m) return null;
  const h = Number(m[1]);
  const min = Number(m[2]);
  if (h < 0 || h > 23 || min < 0 || min > 59) return null;
  return h * 60 + min;
}

export function formatMinutesToHhmm(totalMinutes: number): string {
  const norm = ((totalMinutes % 1440) + 1440) % 1440;
  const h = Math.floor(norm / 60);
  const m = norm % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
}

function circularMinuteGap(a: number, b: number): number {
  const diff = Math.abs(a - b);
  return Math.min(diff, 1440 - diff);
}

interface ResolvedDrugTiming {
  innEn: string;
  displayEs: string;
  slotId: ScheduleSlotId;
  minutesList: number[];
  weeklyDayCode: string | null;
  specificWeekdays: string[];
  row: PrintableScheduleRowOverride;
}

function extractResolvedTimings(
  schedule: DailySchedulePlan,
  config?: PrintableScheduleConfig | null,
  enabledDrugKeys?: Set<string> | null,
): ResolvedDrugTiming[] {
  const effectiveConfig = config || buildDefaultPrintableScheduleConfig(schedule);
  const out: ResolvedDrugTiming[] = [];

  for (const slot of schedule.slots) {
    if (slot.slot_id === "hold_confirm" || slot.slot_id === "prn_as_needed") continue;
    for (const item of slot.items) {
      const innKey = item.drug_inn_en.trim().toLowerCase();
      if (enabledDrugKeys && !enabledDrugKeys.has(innKey)) continue;
      const row = resolveScheduleRow(item, slot.suggested_time_es, effectiveConfig, slot.slot_id);
      const effectiveSlot = row.slot_override || slot.slot_id;
      if (effectiveSlot === "hold_confirm" || effectiveSlot === "prn_as_needed") continue;

      const mins: number[] = [];
      if (effectiveSlot === "weekly_fixed") {
        const wMin =
          parseTimeToMinutes(row.weekly_time_hhmm || "") ??
          parseTimeToMinutes(row.times_text || "") ??
          (BISPHOSPHONATE_INNS.has(innKey) ? 7 * 60 : 9 * 60);
        mins.push(wMin);
      } else {
        const lines = parseDoseLinesForRow(row, effectiveSlot);
        for (const ln of lines) {
          const parsed = parseTimeToMinutes(ln.suggestedTime_es);
          if (parsed !== null) mins.push(parsed);
        }
      }

      const weeklyDayCode =
        effectiveSlot === "weekly_fixed"
          ? WEEKDAY_ES_TO_CODE[(row.weekly_day_es || "Domingo").toLowerCase()] || "D"
          : null;
      const specificWeekdays =
        row.cadence_mode === "specific_weekdays" && row.weekdays
          ? row.weekdays.map((w) => w.toUpperCase())
          : [];

      out.push({
        innEn: innKey,
        displayEs: item.drug_inn_es,
        slotId: effectiveSlot,
        minutesList: mins,
        weeklyDayCode,
        specificWeekdays,
        row,
      });
    }
  }
  return out;
}

function minPairGap(a: ResolvedDrugTiming, b: ResolvedDrugTiming): number | null {
  if (a.minutesList.length === 0 || b.minutesList.length === 0) return null;
  let best = 1440;
  for (const ma of a.minutesList) {
    for (const mb of b.minutesList) {
      const g = circularMinuteGap(ma, mb);
      if (g < best) best = g;
    }
  }
  return best;
}

function formatGapShort(mins: number): string {
  if (mins < 60) return `${mins} min`;
  const h = Math.floor(mins / 60);
  const rem = mins % 60;
  return rem === 0 ? `${h} h` : `${h} h ${rem} min`;
}

export function evaluateScheduleSpacingGuardrails(
  schedule: DailySchedulePlan | null | undefined,
  config?: PrintableScheduleConfig | null,
  interactions: InteractionFinding[] = [],
  enabledDrugKeys?: Set<string> | null,
): ScheduleSpacingConflict[] {
  if (!schedule) return [];
  const timings = extractResolvedTimings(schedule, config, enabledDrugKeys);
  if (timings.length === 0) return [];

  const conflicts: ScheduleSpacingConflict[] = [];
  const seenPairIds = new Set<string>();

  const pushPair = (c: ScheduleSpacingConflict) => {
    const pairKey = [c.drugAInnEn, c.drugBInnEn || ""].sort().join("::") + "::" + c.kind;
    if (seenPairIds.has(pairKey)) return;
    seenPairIds.add(pairKey);
    conflicts.push(c);
  };

  // 1. Pairwise absorption, chelation & weekly MTX/Folate guardrails
  for (let i = 0; i < timings.length; i += 1) {
    for (let j = i + 1; j < timings.length; j += 1) {
      const a = timings[i];
      const b = timings[j];

      // 1a. Weekly Methotrexate + Folic Acid on the SAME weekday (critical folate antagonism trap!)
      const isMtxFolate =
        (a.innEn === "methotrexate" && b.innEn === "folic acid") ||
        (b.innEn === "methotrexate" && a.innEn === "folic acid");
      if (isMtxFolate) {
        const mtx = a.innEn === "methotrexate" ? a : b;
        const fol = a.innEn === "folic acid" ? a : b;
        const mtxDay = mtx.weeklyDayCode;
        const folDays =
          fol.slotId === "weekly_fixed" && fol.weeklyDayCode
            ? [fol.weeklyDayCode]
            : fol.specificWeekdays.length > 0
              ? fol.specificWeekdays
              : [...ALL_WEEKDAY_CODES];
        if (mtxDay && folDays.includes(mtxDay)) {
          const safeDays = ALL_WEEKDAY_CODES.filter((d) => d !== mtxDay);
          pushPair({
            id: `mtx-folate-${mtxDay}`,
            severity: "critical",
            kind: "weekly_mtx_folate",
            drugAInnEn: mtx.innEn,
            drugADisplayEs: mtx.displayEs,
            drugBInnEn: fol.innEn,
            drugBDisplayEs: fol.displayEs,
            titleEs: `${fol.displayEs} coincide el mismo día que ${mtx.displayEs} semanal`,
            titleEn: `${fol.displayEs} falls on the same weekday as weekly ${mtx.displayEs}`,
            titlePt: `${fol.displayEs} cai no mesmo dia que ${mtx.displayEs} semanal`,
            detailEs:
              "El ácido fólico debe tomarse en días distintos al metotrexato semanal (ej. los otros 6 días o 24 h después) para no interferir con su efecto.",
            detailEn:
              "Folic acid should be taken on non-methotrexate days (e.g. the other 6 days or 24h after) so it does not blunt methotrexate.",
            detailPt:
              "O ácido fólico deve ser tomado em dias diferentes do metotrexato semanal para não reduzir o efeito.",
            autoFixTargetInnEn: fol.innEn,
            suggestedNonMtxWeekdays: safeDays,
          });
        }
        continue;
      }

      const gap = minPairGap(a, b);
      if (gap === null) continue;

      // 1b. Levothyroxine + Calcium / Iron / Magnesium / Zinc / Sucralfate / Antacids (>= 4 hours = 240 min)
      const isLevoCation =
        (a.innEn === "levothyroxine" && CATION_CHELATOR_INNS.has(b.innEn)) ||
        (b.innEn === "levothyroxine" && CATION_CHELATOR_INNS.has(a.innEn));
      if (isLevoCation && gap < 240) {
        const levo = a.innEn === "levothyroxine" ? a : b;
        const other = a.innEn === "levothyroxine" ? b : a;
        const levoMin = levo.minutesList[0] ?? 7 * 60;
        const suggestedMin = levoMin <= 10 * 60 ? Math.max(13 * 60, levoMin + 240) : Math.max(7 * 60, levoMin - 240);
        pushPair({
          id: `levo-cation-${other.innEn}`,
          severity: "major",
          kind: "absorption_spacing",
          drugAInnEn: levo.innEn,
          drugADisplayEs: levo.displayEs,
          drugBInnEn: other.innEn,
          drugBDisplayEs: other.displayEs,
          minGapMinutes: 240,
          actualGapMinutes: gap,
          titleEs: `${levo.displayEs} y ${other.displayEs} están demasiado cerca (${formatGapShort(gap)})`,
          titleEn: `${levo.displayEs} and ${other.displayEs} are too close (${formatGapShort(gap)})`,
          titlePt: `${levo.displayEs} e ${other.displayEs} estão próximos demais (${formatGapShort(gap)})`,
          detailEs:
            "Separar al menos 4 horas: el calcio, hierro, magnesio, zinc o antiácidos bloquean la absorción de la levotiroxina.",
          detailEn:
            "Separate by at least 4 hours: calcium, iron, magnesium, zinc, or antacids block levothyroxine absorption.",
          detailPt:
            "Separe por pelo menos 4 horas: cálcio, ferro, magnésio, zinco ou antiácidos reduzem a absorção da levotiroxina.",
          autoFixTargetInnEn: other.innEn,
          suggestedTimeHhmm: formatMinutesToHhmm(suggestedMin),
          suggestedSlot: suggestedMin >= 12 * 60 && suggestedMin < 17 * 60 ? "midday" : "with_dinner",
        });
        continue;
      }

      // 1c. Levothyroxine + PPI or Bisphosphonate (prefer >= 30–60 min apart)
      const isLevoPpi =
        (a.innEn === "levothyroxine" && (PPI_INNS.has(b.innEn) || BISPHOSPHONATE_INNS.has(b.innEn))) ||
        (b.innEn === "levothyroxine" && (PPI_INNS.has(a.innEn) || BISPHOSPHONATE_INNS.has(a.innEn)));
      if (isLevoPpi && gap < 30) {
        const levo = a.innEn === "levothyroxine" ? a : b;
        const other = a.innEn === "levothyroxine" ? b : a;
        const levoMin = levo.minutesList[0] ?? 7 * 60;
        pushPair({
          id: `levo-ppi-${other.innEn}`,
          severity: "caution",
          kind: "absorption_spacing",
          drugAInnEn: levo.innEn,
          drugADisplayEs: levo.displayEs,
          drugBInnEn: other.innEn,
          drugBDisplayEs: other.displayEs,
          minGapMinutes: 30,
          actualGapMinutes: gap,
          titleEs: `Separar ${levo.displayEs} y ${other.displayEs} al menos 30–60 min`,
          titleEn: `Space ${levo.displayEs} and ${other.displayEs} by at least 30–60 min`,
          titlePt: `Separe ${levo.displayEs} e ${other.displayEs} por pelo menos 30–60 min`,
          detailEs:
            "Tomar levotiroxina primero en ayunas con agua sola y esperar 30–60 min antes del protector gástrico o desayuno.",
          detailEn:
            "Take levothyroxine first on an empty stomach with plain water and wait 30–60 min before acid reducer or food.",
          detailPt:
            "Tome a levotiroxina primeiro em jejum com água pura e aguarde 30–60 min antes do protetor gástrico ou café.",
          autoFixTargetInnEn: other.innEn,
          suggestedTimeHhmm: formatMinutesToHhmm(levoMin + 45),
          suggestedSlot: "before_breakfast",
        });
        continue;
      }

      // 1d. Iron + Calcium / Antacids / Sucralfate (>= 2h = 120 min)
      const isIronCalc =
        (IRON_INNS.has(a.innEn) && CALCIUM_OR_ANTACID_INNS.has(b.innEn) && !IRON_INNS.has(b.innEn)) ||
        (IRON_INNS.has(b.innEn) && CALCIUM_OR_ANTACID_INNS.has(a.innEn) && !IRON_INNS.has(a.innEn));
      if (isIronCalc && gap < 120) {
        const iron = IRON_INNS.has(a.innEn) ? a : b;
        const calc = IRON_INNS.has(a.innEn) ? b : a;
        const ironMin = iron.minutesList[0] ?? 8 * 60;
        pushPair({
          id: `iron-calc-${calc.innEn}`,
          severity: "major",
          kind: "absorption_spacing",
          drugAInnEn: iron.innEn,
          drugADisplayEs: iron.displayEs,
          drugBInnEn: calc.innEn,
          drugBDisplayEs: calc.displayEs,
          minGapMinutes: 120,
          actualGapMinutes: gap,
          titleEs: `${iron.displayEs} y ${calc.displayEs} están muy juntos (${formatGapShort(gap)})`,
          titleEn: `${iron.displayEs} and ${calc.displayEs} are too close (${formatGapShort(gap)})`,
          titlePt: `${iron.displayEs} e ${calc.displayEs} estão muito próximos (${formatGapShort(gap)})`,
          detailEs: "Separar al menos 2 horas para que el calcio o antiácido no reduzca la absorción del hierro.",
          detailEn: "Separate by at least 2 hours so calcium or antacids do not block iron absorption.",
          detailPt: "Separe por pelo menos 2 horas para que cálcio ou antiácidos não bloqueiem a absorção de ferro.",
          autoFixTargetInnEn: calc.innEn,
          suggestedTimeHhmm: formatMinutesToHhmm(ironMin + 180),
        });
        continue;
      }

      // 1e. Quinolones / Tetracyclines / Bisphosphonates / Mycophenolate + Cations (>= 2h = 120 min)
      const isChelatedAntibiotic =
        ((QUINOLONE_TETRACYCLINE_INNS.has(a.innEn) ||
          BISPHOSPHONATE_INNS.has(a.innEn) ||
          a.innEn === "mycophenolate") &&
          CATION_CHELATOR_INNS.has(b.innEn)) ||
        ((QUINOLONE_TETRACYCLINE_INNS.has(b.innEn) ||
          BISPHOSPHONATE_INNS.has(b.innEn) ||
          b.innEn === "mycophenolate") &&
          CATION_CHELATOR_INNS.has(a.innEn));
      if (isChelatedAntibiotic && gap < 120) {
        const anchor = CATION_CHELATOR_INNS.has(a.innEn) ? b : a;
        const cation = CATION_CHELATOR_INNS.has(a.innEn) ? a : b;
        const anchorMin = anchor.minutesList[0] ?? 8 * 60;
        pushPair({
          id: `chelation-${anchor.innEn}-${cation.innEn}`,
          severity: "major",
          kind: "absorption_spacing",
          drugAInnEn: anchor.innEn,
          drugADisplayEs: anchor.displayEs,
          drugBInnEn: cation.innEn,
          drugBDisplayEs: cation.displayEs,
          minGapMinutes: 120,
          actualGapMinutes: gap,
          titleEs: `${anchor.displayEs} y ${cation.displayEs} se bloquean al tomarse juntos (${formatGapShort(gap)})`,
          titleEn: `${anchor.displayEs} and ${cation.displayEs} block each other when taken together (${formatGapShort(gap)})`,
          titlePt: `${anchor.displayEs} e ${cation.displayEs} se bloqueiam quando tomados juntos (${formatGapShort(gap)})`,
          detailEs:
            "Separar al menos 2 horas (idealmente 2–4 h) para evitar pérdida de eficacia del antibiótico/medicamento por quelación.",
          detailEn:
            "Separate by at least 2 hours (ideally 2–4 h) to avoid chelation and loss of drug efficacy.",
          detailPt:
            "Separe por pelo menos 2 horas (ideal 2–4 h) para evitar quelação e perda de eficácia.",
          autoFixTargetInnEn: cation.innEn,
          suggestedTimeHhmm: formatMinutesToHhmm(anchorMin + 180),
        });
        continue;
      }

      // 1f. HIV Integrase inhibitors (Dolutegravir / Bictegravir) + Cations (>= 4h safe buffer)
      const isInstiCation =
        (INSTI_HIV_INNS.has(a.innEn) && CATION_CHELATOR_INNS.has(b.innEn)) ||
        (INSTI_HIV_INNS.has(b.innEn) && CATION_CHELATOR_INNS.has(a.innEn));
      if (isInstiCation && gap < 240) {
        const insti = INSTI_HIV_INNS.has(a.innEn) ? a : b;
        const cation = INSTI_HIV_INNS.has(a.innEn) ? b : a;
        const instiMin = insti.minutesList[0] ?? 8 * 60;
        pushPair({
          id: `insti-cation-${insti.innEn}-${cation.innEn}`,
          severity: "critical",
          kind: "absorption_spacing",
          drugAInnEn: insti.innEn,
          drugADisplayEs: insti.displayEs,
          drugBInnEn: cation.innEn,
          drugBDisplayEs: cation.displayEs,
          minGapMinutes: 240,
          actualGapMinutes: gap,
          titleEs: `${insti.displayEs} + ${cation.displayEs}: separación insuficiente (${formatGapShort(gap)})`,
          titleEn: `${insti.displayEs} + ${cation.displayEs}: insufficient spacing (${formatGapShort(gap)})`,
          titlePt: `${insti.displayEs} + ${cation.displayEs}: separação insuficiente (${formatGapShort(gap)})`,
          detailEs:
            "Los minerales (Ca/Fe/Mg/Al/Zn) reducen drásticamente los niveles del antirretroviral: separar al menos 2 h antes o 6 h después.",
          detailEn:
            "Minerals (Ca/Fe/Mg/Al/Zn) sharply cut antiretroviral levels: take at least 2 h before or 6 h after.",
          detailPt:
            "Minerais (Ca/Fe/Mg/Al/Zn) reduzem drasticamente os níveis do antirretroviral: separe 2 h antes ou 6 h depois.",
          autoFixTargetInnEn: cation.innEn,
          suggestedTimeHhmm: formatMinutesToHhmm(instiMin + 360),
        });
        continue;
      }

      // 1g. Dynamic Knowledge Cube spacing_solvable interactions (>= 2h = 120 min)
      const matchedSpacingDdi = interactions.find(
        (inter) =>
          inter.spacing_solvable &&
          ((inter.drug_a_en === a.innEn && inter.drug_b_en === b.innEn) ||
            (inter.drug_a_en === b.innEn && inter.drug_b_en === a.innEn)),
      );
      if (matchedSpacingDdi && gap < 120) {
        const baseMin = a.minutesList[0] ?? 8 * 60;
        pushPair({
          id: `ddi-spacing-${a.innEn}-${b.innEn}`,
          severity: "major",
          kind: "absorption_spacing",
          drugAInnEn: a.innEn,
          drugADisplayEs: a.displayEs,
          drugBInnEn: b.innEn,
          drugBDisplayEs: b.displayEs,
          minGapMinutes: 120,
          actualGapMinutes: gap,
          titleEs: `${a.displayEs} y ${b.displayEs} requieren separación horaria (${formatGapShort(gap)} actual)`,
          titleEn: `${a.displayEs} and ${b.displayEs} require time separation (currently ${formatGapShort(gap)})`,
          titlePt: `${a.displayEs} e ${b.displayEs} exigem separação de horário (${formatGapShort(gap)} atual)`,
          detailEs:
            matchedSpacingDdi.spacing_note_es ||
            "Separar al menos 2 horas para mantener una absorción segura.",
          detailEn:
            matchedSpacingDdi.spacing_note_es ||
            "Separate by at least 2 hours to preserve safe absorption.",
          detailPt:
            matchedSpacingDdi.spacing_note_es ||
            "Separe por pelo menos 2 horas para manter boa absorção.",
          autoFixTargetInnEn: b.innEn,
          suggestedTimeHhmm: formatMinutesToHhmm(baseMin + 180),
        });
      }
    }
  }

  // 2. Single-drug chronobiology & posture guardrails
  for (const t of timings) {
    if ((BISPHOSPHONATE_INNS.has(t.innEn) || t.innEn === "doxycycline") && t.minutesList.some((m) => m >= 20 * 60 + 30)) {
      pushPair({
        id: `chrono-esoph-${t.innEn}`,
        severity: "major",
        kind: "chronobiology_timing",
        drugAInnEn: t.innEn,
        drugADisplayEs: t.displayEs,
        titleEs: `Evitar ${t.displayEs} de noche antes de acostarse`,
        titleEn: `Avoid taking ${t.displayEs} late at night before lying down`,
        titlePt: `Evite tomar ${t.displayEs} à noite antes de deitar`,
        detailEs:
          "Tomarlo antes de acostarse aumenta el riesgo de irritación o úlcera esofágica. Preferir en la mañana permaneciendo erguido 30–60 min.",
        detailEn:
          "Taking this right before lying down increases esophageal irritation/ulcer risk. Prefer morning upright for 30–60 min.",
        detailPt:
          "Tomar antes de deitar aumenta o risco de irritação esofágica. Prefira pela manhã ficando ereto por 30–60 min.",
        autoFixTargetInnEn: t.innEn,
        suggestedTimeHhmm: BISPHOSPHONATE_INNS.has(t.innEn) ? "07:00" : "08:30",
        suggestedSlot: BISPHOSPHONATE_INNS.has(t.innEn) ? (t.slotId === "weekly_fixed" ? "weekly_fixed" : "fasting_early") : "with_breakfast",
      });
    } else if (EVENING_NOCTURIA_DIURETICS.has(t.innEn) && t.minutesList.some((m) => m >= 17 * 60)) {
      pushPair({
        id: `chrono-diuretic-${t.innEn}`,
        severity: "caution",
        kind: "chronobiology_timing",
        drugAInnEn: t.innEn,
        drugADisplayEs: t.displayEs,
        titleEs: `${t.displayEs} programado tarde (después de las 17:00)`,
        titleEn: `${t.displayEs} scheduled late (after 17:00)`,
        titlePt: `${t.displayEs} agendado tarde (após 17:00)`,
        detailEs:
          "Los diuréticos en la tarde/noche aumentan los despertares para orinar y el riesgo de caídas nocturnas; suele ser preferible en la mañana.",
        detailEn:
          "Evening diuretics increase nighttime bathroom trips and fall risk; morning dosing is usually preferred.",
        detailPt:
          "Diuréticos à tarde/noite aumentam idas ao banheiro e risco de quedas; geralmente prefere-se pela manhã.",
        autoFixTargetInnEn: t.innEn,
        suggestedTimeHhmm: "08:30",
        suggestedSlot: "with_breakfast",
      });
    } else if (INSOMNIA_STEROIDS.has(t.innEn) && t.minutesList.some((m) => m >= 16 * 60)) {
      pushPair({
        id: `chrono-steroid-${t.innEn}`,
        severity: "caution",
        kind: "chronobiology_timing",
        drugAInnEn: t.innEn,
        drugADisplayEs: t.displayEs,
        titleEs: `${t.displayEs} programado tarde (puede provocar insomnio)`,
        titleEn: `${t.displayEs} scheduled late (may trigger insomnia)`,
        titlePt: `${t.displayEs} agendado tarde (pode causar insônia)`,
        detailEs:
          "Los corticoides orales suelen tomarse por la mañana con el desayuno para respetar el ritmo natural del cortisol y evitar insomnio.",
        detailEn:
          "Oral corticosteroids are usually taken in the morning with breakfast to match natural cortisol rhythm and prevent insomnia.",
        detailPt:
          "Corticoides orais costumam ser tomados pela manhã com o café para respeitar o ritmo do cortisol e evitar insônia.",
        autoFixTargetInnEn: t.innEn,
        suggestedTimeHhmm: "08:30",
        suggestedSlot: "with_breakfast",
      });
    }
  }

  return conflicts.sort((x, y) => {
    const rank = { critical: 0, major: 1, caution: 2 };
    return rank[x.severity] - rank[y.severity];
  });
}

/**
 * 1-tap safe auto-separation solver: shifts ONLY the flexible target medication to a conflict-free time/weekday.
 */
export function applyAutoFixForSpacingConflicts(
  schedule: DailySchedulePlan,
  config: PrintableScheduleConfig | null,
  conflicts: ScheduleSpacingConflict[],
): PrintableScheduleConfig {
  const base = config || buildDefaultPrintableScheduleConfig(schedule);
  const nextOverrides: Record<string, PrintableScheduleRowOverride> = { ...base.rowOverrides };

  for (const c of conflicts) {
    if (!c.autoFixTargetInnEn) continue;
    const targetKey = Object.keys(nextOverrides).find(
      (k) => k.toLowerCase() === c.autoFixTargetInnEn!.toLowerCase(),
    );
    if (!targetKey) continue;
    const prev = nextOverrides[targetKey];

    if (c.kind === "weekly_mtx_folate" && c.suggestedNonMtxWeekdays) {
      nextOverrides[targetKey] = {
        ...prev,
        cadence_mode: "specific_weekdays",
        weekdays: c.suggestedNonMtxWeekdays,
        slot_override: prev.slot_override === "weekly_fixed" ? "with_breakfast" : prev.slot_override,
        user_edited_times: true,
      };
    } else if (c.suggestedTimeHhmm) {
      const isWeekly = prev.slot_override === "weekly_fixed";
      nextOverrides[targetKey] = {
        ...prev,
        ...(isWeekly
          ? { weekly_time_hhmm: c.suggestedTimeHhmm }
          : {
              times_text: c.suggestedTimeHhmm,
              ...(c.suggestedSlot ? { slot_override: c.suggestedSlot } : {}),
            }),
        user_edited_times: true,
      };
    }
  }

  return {
    ...base,
    rowOverrides: nextOverrides,
  };
}
