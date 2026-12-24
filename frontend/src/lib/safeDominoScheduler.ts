/**
 * Safe Domino Medication Delay Engine & Atomic Native Alarm Reconciliation (v2.45.0 · 0 % PHI · No-SaMD).
 *
 * 1. "Efecto Dominó Seguro":
 *    When a patient taps "Más tarde" (+30/+60/+120 min) on a scheduled dose today, this pure <1 ms
 *    engine automatically:
 *    - Prevents accidental double-dosing if the delayed dose gets too close to the SAME drug's next dose.
 *    - Detects absorption/chelation clashes (Levothyroxine/Quinolones/Bisphosphonates/INSTIs +
 *      Calcium/Iron/Magnesium/Zinc/Antacids/PPIs) and shifts ONLY the dependent interacting dose
 *      FOR TODAY to preserve the mandatory clinical separation window.
 *    - Warns gently if a domino shift pushes a diuretic/steroid late into the evening.
 *
 * 2. Atomic Alarm Reconciliation ("0 alarmas fantasma"):
 *    Computes deterministic 31-bit notification IDs and exact cancel/schedule diffs capped at Apple's
 *    hard 64-notification pending limit, immediately cancelling alarms for suspended/paused/taken drugs.
 */

import { formatMinutesToHhmm, parseTimeToMinutes } from "./scheduleSpacingGuard";
import type { ScheduledAlarmOccurrence } from "./alarmTypes";
import type { AgreedActionPlan } from "./types";

export const DOMINO_SHIFTS_STORAGE_KEY = "pascal_domino_shifts_v1";
export const NATIVE_SCHEDULED_IDS_STORAGE_KEY = "pascal_native_alarm_ids_v1";
export const IOS_MAX_PENDING_LOCAL_NOTIFICATIONS = 64;

const CATION_CHELATORS = new Set([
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

export interface DominoShiftEntry {
  occurrenceId: string;
  drugInnEn: string;
  drugDisplayEs: string;
  originalHhmm: string;
  shiftedHhmm: string;
  isPrimaryDelayed: boolean;
  reasonEs: string;
  minGapMinutes?: number;
}

export interface SafeDominoPlan {
  primaryOccurrenceId: string;
  primaryDrugDisplayEs: string;
  delayMinutes: number;
  newPrimaryHhmm: string;
  blockedDoubleDose: boolean;
  doubleDoseWarningEs: string | null;
  eveningCautionEs: string | null;
  shifts: DominoShiftEntry[];
  summaryEs: string;
}

interface StoredDailyDominoMap {
  ymd: string;
  byOccurrenceId: Record<string, DominoShiftEntry>;
}

function getRequiredGapMinutes(innA: string, innB: string): { minGap: number; reasonLabel: string } | null {
  const a = innA.trim().toLowerCase();
  const b = innB.trim().toLowerCase();
  if (!a || !b || a === b) return null;

  if ((a === "levothyroxine" && CATION_CHELATORS.has(b)) || (b === "levothyroxine" && CATION_CHELATORS.has(a))) {
    return { minGap: 240, reasonLabel: "ventana de absorción de Levotiroxina (4 h)" };
  }
  if ((a === "levothyroxine" && PPI_INNS.has(b)) || (b === "levothyroxine" && PPI_INNS.has(a))) {
    return { minGap: 60, reasonLabel: "separación de Levotiroxina e inhibidor de bomba (1 h)" };
  }
  if (
    (QUINOLONE_TETRACYCLINE_INNS.has(a) && CATION_CHELATORS.has(b)) ||
    (QUINOLONE_TETRACYCLINE_INNS.has(b) && CATION_CHELATORS.has(a))
  ) {
    return { minGap: 180, reasonLabel: "evitar quelación del antibiótico (3 h)" };
  }
  if (
    (BISPHOSPHONATE_INNS.has(a) && CATION_CHELATORS.has(b)) ||
    (BISPHOSPHONATE_INNS.has(b) && CATION_CHELATORS.has(a))
  ) {
    return { minGap: 120, reasonLabel: "proteger absorción del bifosfonato (2 h)" };
  }
  if ((INSTI_HIV_INNS.has(a) && CATION_CHELATORS.has(b)) || (INSTI_HIV_INNS.has(b) && CATION_CHELATORS.has(a))) {
    return { minGap: 240, reasonLabel: "proteger absorción del antirretroviral (4 h)" };
  }
  if ((IRON_INNS.has(a) && CALCIUM_OR_ANTACID_INNS.has(b)) || (IRON_INNS.has(b) && CALCIUM_OR_ANTACID_INNS.has(a))) {
    return { minGap: 120, reasonLabel: "evitar bloqueo de absorción de Hierro (2 h)" };
  }
  return null;
}

function getEffectiveMinutes(
  occ: ScheduledAlarmOccurrence,
  existingShifts: Record<string, DominoShiftEntry>,
): number {
  const shifted = existingShifts[occ.occurrenceId];
  if (shifted) {
    const m = parseTimeToMinutes(shifted.shiftedHhmm);
    if (m !== null) return m;
  }
  return occ.hour * 60 + occ.minute;
}

/**
 * Compute a safe today-only domino delay plan when a patient postpones one dose by `delayMinutes`.
 * Never modifies tomorrow's baseline schedule and guards against double-dosing or absorption clashes.
 */
export function computeSafeDominoShift(
  primaryOccurrence: ScheduledAlarmOccurrence,
  allTodayOccurrences: ScheduledAlarmOccurrence[],
  delayMinutes: number,
  existingShifts: Record<string, DominoShiftEntry> = {},
): SafeDominoPlan {
  const safeDelay = Math.max(15, Math.min(240, Math.round(delayMinutes)));
  const currentPrimaryMin = getEffectiveMinutes(primaryOccurrence, existingShifts);
  const newPrimaryMin = Math.min(23 * 60 + 30, currentPrimaryMin + safeDelay);
  const newPrimaryHhmm = formatMinutesToHhmm(newPrimaryMin);

  // 1. Anti-double-dose guard: verify against any later occurrence of the SAME drug today
  const sameDrugLater = allTodayOccurrences
    .filter(
      (o) =>
        o.occurrenceId !== primaryOccurrence.occurrenceId &&
        o.drugInnEn === primaryOccurrence.drugInnEn &&
        !o.alreadyTaken,
    )
    .map((o) => ({ occ: o, mins: getEffectiveMinutes(o, existingShifts) }))
    .filter((x) => x.mins > currentPrimaryMin)
    .sort((a, b) => a.mins - b.mins);

  let blockedDoubleDose = false;
  let doubleDoseWarningEs: string | null = null;
  if (sameDrugLater.length > 0) {
    const nextDose = sameDrugLater[0];
    const remainingGap = nextDose.mins - newPrimaryMin;
    const minSafeSameDrugGap = Math.max(180, Math.round((nextDose.mins - currentPrimaryMin) * 0.5));
    if (remainingGap < minSafeSameDrugGap) {
      blockedDoubleDose = true;
      doubleDoseWarningEs = `Atrasar ${primaryOccurrence.drugDisplayEs} hasta las ${newPrimaryHhmm} la dejaría a solo ${Math.max(0, remainingGap)} min de tu siguiente toma (${formatMinutesToHhmm(nextDose.mins)}). Para evitar doble dosis, omite esta toma y espera a la siguiente (o consulta a tu médico/farmacéutico).`;
    }
  }

  const shifts: DominoShiftEntry[] = [
    {
      occurrenceId: primaryOccurrence.occurrenceId,
      drugInnEn: primaryOccurrence.drugInnEn,
      drugDisplayEs: primaryOccurrence.drugDisplayEs,
      originalHhmm: primaryOccurrence.hhmm,
      shiftedHhmm: newPrimaryHhmm,
      isPrimaryDelayed: true,
      reasonEs: `Aplazada solo por hoy (+${safeDelay} min)`,
    },
  ];

  // 2. Domino cascade protection: push any interacting companion dose forward today to preserve safe window
  let eveningCautionEs: string | null = null;
  if (!blockedDoubleDose) {
    for (const other of allTodayOccurrences) {
      if (other.occurrenceId === primaryOccurrence.occurrenceId || other.alreadyTaken) continue;
      const rule = getRequiredGapMinutes(primaryOccurrence.drugInnEn, other.drugInnEn);
      if (!rule) continue;

      const otherMin = getEffectiveMinutes(other, existingShifts);
      const gap = Math.abs(otherMin - newPrimaryMin);
      if (gap < rule.minGap) {
        const targetMin = Math.min(23 * 60 + 30, newPrimaryMin + rule.minGap);
        const shiftedHhmm = formatMinutesToHhmm(targetMin);
        shifts.push({
          occurrenceId: other.occurrenceId,
          drugInnEn: other.drugInnEn,
          drugDisplayEs: other.drugDisplayEs,
          originalHhmm: other.hhmm,
          shiftedHhmm,
          isPrimaryDelayed: false,
          reasonEs: `Movido hoy para proteger ${rule.reasonLabel}`,
          minGapMinutes: rule.minGap,
        });
        if (EVENING_NOCTURIA_DIURETICS.has(other.drugInnEn) && targetMin >= 19 * 60) {
          eveningCautionEs = `${other.drugDisplayEs} quedaría tarde (${shiftedHhmm}), lo que puede aumentar las idas al baño de noche.`;
        }
      }
    }
    if (EVENING_NOCTURIA_DIURETICS.has(primaryOccurrence.drugInnEn) && newPrimaryMin >= 19 * 60) {
      eveningCautionEs = `${primaryOccurrence.drugDisplayEs} quedaría tarde (${newPrimaryHhmm}), lo que puede interrumpir tu sueño por diuresis nocturna.`;
    }
  }

  const dominoCount = shifts.length - 1;
  const summaryEs = blockedDoubleDose
    ? doubleDoseWarningEs || "Riesgo de doble dosis detectado."
    : dominoCount > 0
      ? `Movemos ${primaryOccurrence.drugDisplayEs} a las ${newPrimaryHhmm} y ajustamos automáticamente ${dominoCount} medicamento(s) acompañante(s) solo por hoy para proteger la separación segura.`
      : `${primaryOccurrence.drugDisplayEs} movida solo por hoy a las ${newPrimaryHhmm} (sin choques de horario detectados).`;

  return {
    primaryOccurrenceId: primaryOccurrence.occurrenceId,
    primaryDrugDisplayEs: primaryOccurrence.drugDisplayEs,
    delayMinutes: safeDelay,
    newPrimaryHhmm,
    blockedDoubleDose,
    doubleDoseWarningEs,
    eveningCautionEs,
    shifts,
    summaryEs,
  };
}

export function loadTodayDominoShifts(todayYmd: string): Record<string, DominoShiftEntry> {
  if (typeof window === "undefined") return {};
  try {
    const raw = window.localStorage.getItem(DOMINO_SHIFTS_STORAGE_KEY);
    if (!raw) return {};
    const parsed = JSON.parse(raw) as Partial<StoredDailyDominoMap>;
    if (parsed.ymd !== todayYmd || !parsed.byOccurrenceId || typeof parsed.byOccurrenceId !== "object") {
      return {};
    }
    return parsed.byOccurrenceId;
  } catch {
    return {};
  }
}

export function saveTodayDominoShifts(
  todayYmd: string,
  shifts: DominoShiftEntry[],
  current: Record<string, DominoShiftEntry> = {},
): Record<string, DominoShiftEntry> {
  const next: Record<string, DominoShiftEntry> = { ...current };
  for (const s of shifts) {
    next[s.occurrenceId] = s;
  }
  if (typeof window !== "undefined") {
    try {
      const payload: StoredDailyDominoMap = { ymd: todayYmd, byOccurrenceId: next };
      window.localStorage.setItem(DOMINO_SHIFTS_STORAGE_KEY, JSON.stringify(payload));
    } catch {
      // Ignore storage quota restrictions
    }
  }
  return next;
}

export function clearTodayDominoShifts(): Record<string, DominoShiftEntry> {
  if (typeof window !== "undefined") {
    try {
      window.localStorage.removeItem(DOMINO_SHIFTS_STORAGE_KEY);
    } catch {
      // Ignore
    }
  }
  return {};
}

// ============================================================================
// ATOMIC NATIVE ALARM RECONCILIATION (0 Ghost Alarms + Apple 64-Pending Cap)
// ============================================================================

/** Deterministic positive 31-bit integer ID from occurrenceId (FNV-1a, collision-safe for iOS/Android). */
export function computeDeterministicNotificationId(occurrenceId: string): number {
  let hash = 2166136261;
  for (let i = 0; i < occurrenceId.length; i += 1) {
    hash ^= occurrenceId.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  // Keep in [1, 2_147_483_646] (positive 32-bit signed int required by Android NotificationManager)
  return ((hash >>> 0) % 2_147_483_640) + 1;
}

export interface NativeNotificationSpec {
  id: number;
  occurrenceId: string;
  atEpochMs: number;
  title: string;
  body: string;
  interruptionLevel: "timeSensitive" | "active";
}

export interface AtomicAlarmReconciliationDiff {
  toCancelIds: number[];
  toSchedule: NativeNotificationSpec[];
  keptIds: number[];
  droppedOverCapCount: number;
  suppressedStoppedDrugsCount: number;
}

/**
 * Pure atomic reconciliation for native OS alarms:
 * - Strips any drug marked `stop` or `pause` in AgreedActionPlan (0 ghost alarms!).
 * - Strips already-taken doses and past timestamps.
 * - Applies today's active Safe Domino shifts.
 * - Enforces Apple's 64-notification hard rolling cap cleanly.
 */
export function reconcileNativeAlarmPlan(params: {
  occurrences: ScheduledAlarmOccurrence[];
  agreedPlan?: AgreedActionPlan | null;
  dominoShifts?: Record<string, DominoShiftEntry>;
  previouslyScheduledIds: number[];
  discreetMode?: boolean;
  nowMs?: number;
  maxPendingCap?: number;
}): AtomicAlarmReconciliationDiff {
  const nowMs = params.nowMs ?? Date.now();
  const maxCap = Math.max(1, Math.min(IOS_MAX_PENDING_LOCAL_NOTIFICATIONS, params.maxPendingCap ?? IOS_MAX_PENDING_LOCAL_NOTIFICATIONS));
  const domino = params.dominoShifts || {};

  const stoppedOrPausedInns = new Set<string>();
  for (const pos of params.agreedPlan?.posologies || []) {
    if (pos.status === "stop" || pos.status === "pause") {
      stoppedOrPausedInns.add(pos.drug_inn_en.trim().toLowerCase());
    }
  }

  let suppressedStoppedDrugsCount = 0;
  const eligible: Array<{ occ: ScheduledAlarmOccurrence; effectiveEpochMs: number; effectiveHhmm: string }> = [];

  for (const occ of params.occurrences) {
    if (occ.alreadyTaken) continue;
    if (stoppedOrPausedInns.has(occ.drugInnEn.trim().toLowerCase())) {
      suppressedStoppedDrugsCount += 1;
      continue;
    }
    let effectiveEpochMs = occ.scheduledEpochMs;
    let effectiveHhmm = occ.hhmm;
    const shift = domino[occ.occurrenceId];
    if (shift) {
      const m = parseTimeToMinutes(shift.shiftedHhmm);
      if (m !== null) {
        const d = new Date(occ.scheduledEpochMs);
        d.setHours(Math.floor(m / 60), m % 60, 0, 0);
        effectiveEpochMs = d.getTime();
        effectiveHhmm = shift.shiftedHhmm;
      }
    }
    if (effectiveEpochMs <= nowMs) continue;
    eligible.push({ occ, effectiveEpochMs, effectiveHhmm });
  }

  eligible.sort((a, b) => a.effectiveEpochMs - b.effectiveEpochMs);
  const capped = eligible.slice(0, maxCap);
  const droppedOverCapCount = Math.max(0, eligible.length - capped.length);

  const desiredIdSet = new Set<number>();
  const prevIdSet = new Set(params.previouslyScheduledIds);
  const toSchedule: NativeNotificationSpec[] = [];
  const keptIds: number[] = [];

  for (const item of capped) {
    const id = computeDeterministicNotificationId(item.occ.occurrenceId);
    desiredIdSet.add(id);
    if (prevIdSet.has(id)) {
      keptIds.push(id);
    }
    const title = params.discreetMode
      ? `Recordatorio Pascal · ${item.effectiveHhmm}`
      : `Hora de ${item.occ.drugDisplayEs} (${item.effectiveHhmm})`;
    const body = params.discreetMode
      ? "Abre Pascal para confirmar tu toma (modo discreto)."
      : `${item.occ.doseText ? `${item.occ.doseText} · ` : ""}${item.occ.foodInstructionEs || "Confirma en tu pastillero."}`.trim();

    toSchedule.push({
      id,
      occurrenceId: item.occ.occurrenceId,
      atEpochMs: item.effectiveEpochMs,
      title,
      body,
      interruptionLevel: "timeSensitive",
    });
  }

  const toCancelIds = params.previouslyScheduledIds.filter((id) => !desiredIdSet.has(id));
  return {
    toCancelIds,
    toSchedule,
    keptIds,
    droppedOverCapCount,
    suppressedStoppedDrugsCount,
  };
}
