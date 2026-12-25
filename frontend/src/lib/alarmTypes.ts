/**
 * Platform-agnostic Alarm & Reminder Types (Web/PWA today + Capacitor iOS/Android ready).
 * Strictly 0% PHI: lives exclusively in browser/device storage, never transmitted to servers.
 */

import type { ScheduleSlotId } from "./types";

export type AlarmPermissionState = "granted" | "denied" | "default" | "unsupported";

export interface MedicationAlarmPrefs {
  /** Master toggle for live in-app reminders while Pascal is open. */
  inAppAlarmsEnabled: boolean;
  /** Play synthesized gentle Web Audio chime when an alarm fires. */
  soundEnabled: boolean;
  /** Vibrate on Android devices when an alarm fires. */
  vibrationEnabled: boolean;
  /** Show browser Notification API banner when permitted. */
  browserNotificationsEnabled: boolean;
  /** Lead-time alert in minutes for .ics export (0 = exact time only, 10 = 10 min before + exact time). */
  leadMinutes: 0 | 10;
  /** Hide drug names on lockscreen notifications and .ics calendar titles. */
  discreetMode: boolean;
  /** Group drugs sharing exact HH:MM into 1 calm calendar event (anti-alarm-fatigue). */
  groupedBySlot: boolean;
  /** Per-drug ON/OFF override keyed by lowercase `drug_inn_en`. Undefined = enabled by default (except PRN). */
  enabledByDrug: Record<string, boolean>;
}

export const DEFAULT_MEDICATION_ALARM_PREFS: MedicationAlarmPrefs = {
  inAppAlarmsEnabled: false,
  soundEnabled: true,
  vibrationEnabled: true,
  browserNotificationsEnabled: true,
  leadMinutes: 10,
  discreetMode: false,
  groupedBySlot: true,
  enabledByDrug: {},
};

export interface ScheduledAlarmOccurrence {
  occurrenceId: string;
  doseTakenKey: string;
  drugInnEn: string;
  drugDisplayEs: string;
  doseText: string;
  foodInstructionEs: string;
  slotId: ScheduleSlotId;
  bandId: "morning" | "midday" | "night";
  hour: number;
  minute: number;
  hhmm: string;
  scheduledEpochMs: number;
  isWeeklyToday: boolean;
  alreadyTaken: boolean;
}

export interface AlarmSchedulerCapabilities {
  mode: "web_foreground" | "capacitor_native";
  supportsBackgroundLockedScreen: boolean;
  supportsWebNotifications: boolean;
  supportsAudioChime: boolean;
  supportsVibration: boolean;
}

/**
 * Clean drop-in adapter seam:
 * - Today (`IS_NATIVE_SHELL === false`): uses `WebAlarmSchedulerAdapter` (in-tab scheduler + Web Audio + Notification API)
 *   bridged with 1-tap `.ics` / Google Calendar native export for locked-screen reliability.
 * - Future Native iOS/Android (`IS_NATIVE_SHELL === true`): plug `@capacitor/local-notifications` here
 *   with zero UI changes in `MedicationAlarmsCard` or `ActiveAlarmToast`.
 */
export interface AlarmSchedulerAdapter {
  readonly capabilities: AlarmSchedulerCapabilities;
  getPermissionStatus(): Promise<AlarmPermissionState>;
  requestPermission(): Promise<AlarmPermissionState>;
  notifyOccurrence(
    occurrence: ScheduledAlarmOccurrence,
    prefs: MedicationAlarmPrefs,
    locale: "es" | "en" | "pt",
  ): Promise<void>;
  syncAtomicNativeSchedule?(params: {
    occurrences: ScheduledAlarmOccurrence[];
    agreedPlan?: import("./types").AgreedActionPlan | null;
    dominoShifts?: Record<string, import("./safeDominoScheduler").DominoShiftEntry>;
    discreetMode?: boolean;
  }): Promise<{ scheduled: number; cancelled: number }>;
  cancelAll(): Promise<void>;
}
