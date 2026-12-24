/**
 * Hybrid Medication Alarm Scheduler Engine (Web/PWA Foreground + Capacitor Native Seam · 0% PHI).
 *
 * - Builds today's exact alarm occurrences (including weekly_fixed on matching weekday, specific_weekdays,
 *   and alternate_days; NEVER hold_confirm or disabled drugs).
 * - Synthesizes a gentle Web Audio harmonic chime (zero external audio files).
 * - Uses ServiceWorkerRegistration.showNotification() when available (required on Android Chrome)
 *   with safe fallback to `new Notification()` on desktop.
 * - Exposes `getActiveAlarmSchedulerAdapter()` keyed on `IS_NATIVE_SHELL` for future iOS/Android Capacitor apps.
 */

import { IS_NATIVE_SHELL } from "./brand";
import { getTodayLocalYmd } from "./mobileUtils";
import {
  buildDefaultPrintableScheduleConfig,
  parseDoseLinesForRow,
  resolveBandsForRow,
  resolveScheduleRow,
} from "./schedulePrintUtils";
import { parseTimeToMinutes } from "./scheduleSpacingGuard";
import type {
  AlarmPermissionState,
  AlarmSchedulerAdapter,
  AlarmSchedulerCapabilities,
  MedicationAlarmPrefs,
  ScheduledAlarmOccurrence,
} from "./alarmTypes";
import type { DailySchedulePlan, PrintableScheduleConfig } from "./types";

const JS_DAY_TO_CODE_ES = ["D", "L", "M", "X", "J", "V", "S"] as const;
const WEEKDAY_ES_TO_JS_DAY: Record<string, number> = {
  domingo: 0,
  lunes: 1,
  martes: 2,
  miércoles: 3,
  miercoles: 3,
  jueves: 4,
  viernes: 5,
  sábado: 6,
  sabado: 6,
};

function parseIsoYmdLocal(ymd: string): Date {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec((ymd || "").trim());
  if (m) return new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]), 0, 0, 0, 0);
  const now = new Date();
  return new Date(now.getFullYear(), now.getMonth(), now.getDate(), 0, 0, 0, 0);
}

function daysInMonthLocal(year: number, monthIndex: number): number {
  return new Date(year, monthIndex + 1, 0).getDate();
}

/** Check whether a medication row is active on `now` given cadence_mode / weekly_day_es / duration_days. */
export function isRowDueOnDate(
  slotId: string,
  weeklyDayEs: string | undefined,
  cadenceMode: string | undefined,
  weekdays: string[] | undefined,
  startDateIso: string | undefined,
  durationDays: number | null | undefined,
  now: Date,
): { due: boolean; isWeeklyToday: boolean } {
  const todayMidnight = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const start = parseIsoYmdLocal(startDateIso || "");
  const diffDays = Math.floor((todayMidnight.getTime() - start.getTime()) / 86_400_000);
  if (startDateIso && durationDays && durationDays > 0) {
    if (diffDays < 0 || diffDays >= durationDays) {
      return { due: false, isWeeklyToday: false };
    }
  }

  if (slotId === "single_dose") {
    return { due: startDateIso ? diffDays === 0 : true, isWeeklyToday: false };
  }
  if (slotId === "weekly_fixed") {
    const targetDay = WEEKDAY_ES_TO_JS_DAY[(weeklyDayEs || "Domingo").toLowerCase()] ?? 0;
    const match = now.getDay() === targetDay;
    return { due: match, isWeeklyToday: match };
  }
  if (cadenceMode === "specific_weekdays" && weekdays && weekdays.length > 0) {
    const todayCode = JS_DAY_TO_CODE_ES[now.getDay()];
    return { due: weekdays.map((w) => w.toUpperCase()).includes(todayCode), isWeeklyToday: false };
  }
  if (cadenceMode === "alternate_days") {
    return { due: diffDays >= 0 && diffDays % 2 === 0, isWeeklyToday: false };
  }
  if (cadenceMode === "every_3_days") {
    return { due: diffDays >= 0 && diffDays % 3 === 0, isWeeklyToday: false };
  }
  if (cadenceMode === "every_14_days") {
    return { due: diffDays >= 0 && diffDays % 14 === 0, isWeeklyToday: false };
  }
  if (cadenceMode === "monthly") {
    const targetDom = Math.min(start.getDate(), daysInMonthLocal(now.getFullYear(), now.getMonth()));
    return { due: diffDays >= 0 && now.getDate() === targetDom, isWeeklyToday: false };
  }
  if (cadenceMode === "every_6_months") {
    const monthDiff = (now.getFullYear() - start.getFullYear()) * 12 + (now.getMonth() - start.getMonth());
    const targetDom = Math.min(start.getDate(), daysInMonthLocal(now.getFullYear(), now.getMonth()));
    return {
      due: diffDays >= 0 && monthDiff >= 0 && monthDiff % 6 === 0 && now.getDate() === targetDom,
      isWeeklyToday: false,
    };
  }
  return { due: true, isWeeklyToday: false };
}

/** Compute today's sorted, enabled medication alarm occurrences (strictly excluding hold_confirm & disabled drugs). */
export function buildTodayAlarmOccurrences(
  schedule: DailySchedulePlan | null | undefined,
  config: PrintableScheduleConfig | null | undefined,
  prefs: MedicationAlarmPrefs,
  takenMap: Record<string, string>,
  now = new Date(),
  profileKey = "default",
): ScheduledAlarmOccurrence[] {
  if (!schedule) return [];
  const effectiveConfig = config || buildDefaultPrintableScheduleConfig(schedule);
  const ymd = getTodayLocalYmd();
  const occurrences: ScheduledAlarmOccurrence[] = [];

  for (const slot of schedule.slots) {
    if (slot.slot_id === "hold_confirm" || slot.slot_id === "prn_as_needed") continue;
    for (const item of slot.items) {
      const innKey = item.drug_inn_en.trim().toLowerCase();
      if (prefs.enabledByDrug[innKey] === false) continue;

      const row = resolveScheduleRow(item, slot.suggested_time_es, effectiveConfig, slot.slot_id);
      const effectiveSlot = row.slot_override || slot.slot_id;
      if (effectiveSlot === "hold_confirm" || effectiveSlot === "prn_as_needed") continue;

      const dueCheck = isRowDueOnDate(
        effectiveSlot,
        row.weekly_day_es,
        row.cadence_mode,
        row.weekdays,
        effectiveConfig.startDateIso,
        row.duration_days,
        now,
      );
      if (!dueCheck.due) continue;

      if (effectiveSlot === "weekly_fixed") {
        const mins =
          parseTimeToMinutes(row.weekly_time_hhmm || "") ??
          parseTimeToMinutes(row.times_text || "") ??
          9 * 60;
        const hour = Math.floor(mins / 60);
        const minute = mins % 60;
        const hhmm = `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`;
        const bandId: "morning" | "midday" | "night" =
          hour < 12 ? "morning" : hour < 18 ? "midday" : "night";
        const doseTakenKey = `weekly:${innKey}`;
        const scheduledDate = new Date(now.getFullYear(), now.getMonth(), now.getDate(), hour, minute, 0, 0);
        occurrences.push({
          occurrenceId: `${profileKey}::${ymd}::${innKey}::weekly::${hhmm}`,
          doseTakenKey,
          drugInnEn: innKey,
          drugDisplayEs: item.drug_inn_es,
          doseText: row.dose_text || item.dose_text || "",
          foodInstructionEs: row.food_instruction_es,
          slotId: effectiveSlot,
          bandId,
          hour,
          minute,
          hhmm,
          scheduledEpochMs: scheduledDate.getTime(),
          isWeeklyToday: true,
          alreadyTaken: Boolean(takenMap[doseTakenKey]),
        });
        continue;
      }

      const resolvedBands = resolveBandsForRow(slot.slot_id, row).bands;
      const doseLines = parseDoseLinesForRow(row, effectiveSlot);
      doseLines.forEach((dose, idx) => {
        const mins = parseTimeToMinutes(dose.suggestedTime_es);
        if (mins === null) return;
        const hour = Math.floor(mins / 60);
        const minute = mins % 60;
        const hhmm = `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`;
        const bandId: "morning" | "midday" | "night" =
          hour < 12 ? "morning" : hour < 18 ? "midday" : "night";
        const visualBand =
          resolvedBands.find((b) => b.timeLabel === hhmm) || resolvedBands[idx];
        const doseTakenKey = visualBand
          ? `${item.drug_inn_es.trim().toLowerCase()}::${visualBand.bandId}::${visualBand.timeLabel}`
          : `${item.drug_inn_es.trim().toLowerCase()}::${bandId}::${dose.suggestedTime_es}`;
        const scheduledDate = new Date(now.getFullYear(), now.getMonth(), now.getDate(), hour, minute, 0, 0);
        occurrences.push({
          occurrenceId: `${profileKey}::${ymd}::${innKey}::${idx}::${hhmm}`,
          doseTakenKey,
          drugInnEn: innKey,
          drugDisplayEs: item.drug_inn_es,
          doseText: row.dose_text || item.dose_text || "",
          foodInstructionEs: row.food_instruction_es,
          slotId: effectiveSlot,
          bandId,
          hour,
          minute,
          hhmm,
          scheduledEpochMs: scheduledDate.getTime(),
          isWeeklyToday: false,
          alreadyTaken: Boolean(takenMap[doseTakenKey]),
        });
      });
    }
  }

  return occurrences.sort((a, b) => a.scheduledEpochMs - b.scheduledEpochMs);
}

/** Synthesize a calm two-tone harmonic chime via Web Audio API (zero MP3 files, 100% offline). */
export function playGentleAlarmChime(): boolean {
  if (typeof window === "undefined") return false;
  try {
    const AudioCtx =
      window.AudioContext ||
      (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!AudioCtx) return false;
    const ctx = new AudioCtx();
    const now = ctx.currentTime;

    const notes = [
      { freq: 523.25, start: 0, dur: 0.28 }, // C5
      { freq: 659.25, start: 0.22, dur: 0.36 }, // E5
    ];
    for (const n of notes) {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(n.freq, now + n.start);
      gain.gain.setValueAtTime(0.0001, now + n.start);
      gain.gain.exponentialRampToValueAtTime(0.14, now + n.start + 0.04);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + n.start + n.dur);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now + n.start);
      osc.stop(now + n.start + n.dur + 0.02);
    }
    window.setTimeout(() => {
      void ctx.close().catch(() => undefined);
    }, 900);
    return true;
  } catch {
    return false;
  }
}

export function triggerDeviceVibrate(): void {
  if (typeof navigator !== "undefined" && typeof navigator.vibrate === "function") {
    try {
      navigator.vibrate([180, 90, 180]);
    } catch {
      // Ignore unsupported vibrate calls
    }
  }
}

class WebAlarmSchedulerAdapter implements AlarmSchedulerAdapter {
  readonly capabilities: AlarmSchedulerCapabilities = {
    mode: "web_foreground",
    supportsBackgroundLockedScreen: false,
    supportsWebNotifications: typeof window !== "undefined" && "Notification" in window,
    supportsAudioChime:
      typeof window !== "undefined" &&
      Boolean(
        window.AudioContext ||
          (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext,
      ),
    supportsVibration: typeof navigator !== "undefined" && typeof navigator.vibrate === "function",
  };

  async getPermissionStatus(): Promise<AlarmPermissionState> {
    if (typeof window === "undefined" || !("Notification" in window)) return "unsupported";
    return Notification.permission as AlarmPermissionState;
  }

  async requestPermission(): Promise<AlarmPermissionState> {
    if (typeof window === "undefined" || !("Notification" in window)) return "unsupported";
    try {
      const res = await Notification.requestPermission();
      return res as AlarmPermissionState;
    } catch {
      return "denied";
    }
  }

  async notifyOccurrence(
    occurrence: ScheduledAlarmOccurrence,
    prefs: MedicationAlarmPrefs,
    locale: "es" | "en" | "pt",
  ): Promise<void> {
    if (prefs.soundEnabled) playGentleAlarmChime();
    if (prefs.vibrationEnabled) triggerDeviceVibrate();

    if (!prefs.browserNotificationsEnabled) return;
    const perm = await this.getPermissionStatus();
    if (perm !== "granted") return;

    const title = prefs.discreetMode
      ? locale === "en"
        ? `Pascal reminder · ${occurrence.hhmm}`
        : locale === "pt"
          ? `Lembrete Pascal · ${occurrence.hhmm}`
          : `Recordatorio Pascal · ${occurrence.hhmm}`
      : locale === "en"
        ? `Time for ${occurrence.drugDisplayEs} (${occurrence.hhmm})`
        : locale === "pt"
          ? `Hora de ${occurrence.drugDisplayEs} (${occurrence.hhmm})`
          : `Hora de tu toma: ${occurrence.drugDisplayEs} (${occurrence.hhmm})`;

    const body = prefs.discreetMode
      ? locale === "en"
        ? "Open Pascal to view your scheduled dose (discreet mode)."
        : locale === "pt"
          ? "Abra o Pascal para ver sua dose (modo discreto)."
          : "Abre Pascal para revisar tu toma (modo discreto)."
      : `${occurrence.doseText ? `${occurrence.doseText} · ` : ""}${occurrence.foodInstructionEs || ""}`.trim();

    const options: NotificationOptions = {
      body,
      icon: "/icons/icon-192.png",
      badge: "/icons/icon-192.png",
      tag: occurrence.occurrenceId,
    };

    try {
      // Android Chrome requires ServiceWorkerRegistration.showNotification()
      if (typeof navigator !== "undefined" && "serviceWorker" in navigator) {
        const reg = await navigator.serviceWorker.getRegistration();
        if (reg && typeof reg.showNotification === "function") {
          await reg.showNotification(title, options);
          return;
        }
      }
      new Notification(title, options);
    } catch {
      // In-app ActiveAlarmToast still displays cleanly even if OS notification fails
    }
  }

  async cancelAll(): Promise<void> {
    // Web foreground scheduler cancels timers via React effect cleanup
  }
}

/**
 * Native Capacitor seam (for future iOS/Android App Store packaging with `@capacitor/local-notifications`).
 * Falls back cleanly to WebAlarmSchedulerAdapter until Capacitor plugin is installed.
 */
class CapacitorAlarmSchedulerAdapter extends WebAlarmSchedulerAdapter {
  override readonly capabilities: AlarmSchedulerCapabilities = {
    mode: "capacitor_native",
    supportsBackgroundLockedScreen: true,
    supportsWebNotifications: true,
    supportsAudioChime: true,
    supportsVibration: true,
  };
}

let cachedAdapter: AlarmSchedulerAdapter | null = null;

export function getActiveAlarmSchedulerAdapter(): AlarmSchedulerAdapter {
  if (!cachedAdapter) {
    cachedAdapter = IS_NATIVE_SHELL
      ? new CapacitorAlarmSchedulerAdapter()
      : new WebAlarmSchedulerAdapter();
  }
  return cachedAdapter;
}
