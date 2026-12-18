/**
 * Local 0%-PHI storage for Medication Alarm Preferences, Snooze Timestamps & Daily Fired Dedup.
 * Mirrors preferences into IndexedDB via durableStore so Safari ITP does not evict user choices,
 * and supports complete 1-tap wipe via `purgeAllAlarmStorage()`.
 */

import { idbDelete, idbSet } from "./durableStore";
import { DEFAULT_MEDICATION_ALARM_PREFS, type MedicationAlarmPrefs } from "./alarmTypes";

export const ALARM_PREFS_STORAGE_KEY = "pascal_alarm_prefs_v1";
const ALARM_SNOOZE_STORAGE_KEY = "pascal_alarm_snooze_v1";
const ALARM_FIRED_STORAGE_KEY = "pascal_alarm_fired_v1";
const ALARM_DISMISSED_STORAGE_KEY = "pascal_alarm_dismissed_v1";

function safeReadMap<T>(key: string): Record<string, T> {
  if (typeof window === "undefined") return {};
  try {
    const raw = window.localStorage.getItem(key);
    if (!raw) return {};
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === "object" ? (parsed as Record<string, T>) : {};
  } catch {
    return {};
  }
}

function safeWriteMap<T>(key: string, data: Record<string, T>, mirrorIdb = false): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(key, JSON.stringify(data));
    if (mirrorIdb) {
      void idbSet(key, data);
    }
  } catch {
    // Ignore storage quota errors
  }
}

export function loadAlarmPrefs(profileKey: string): MedicationAlarmPrefs {
  const map = safeReadMap<Partial<MedicationAlarmPrefs>>(ALARM_PREFS_STORAGE_KEY);
  const raw = map[profileKey] || map.default;
  if (!raw) return { ...DEFAULT_MEDICATION_ALARM_PREFS, enabledByDrug: {} };
  return {
    ...DEFAULT_MEDICATION_ALARM_PREFS,
    ...raw,
    leadMinutes: raw.leadMinutes === 0 ? 0 : 10,
    enabledByDrug: raw.enabledByDrug && typeof raw.enabledByDrug === "object" ? { ...raw.enabledByDrug } : {},
  };
}

export function saveAlarmPrefs(profileKey: string, prefs: MedicationAlarmPrefs): void {
  const map = safeReadMap<MedicationAlarmPrefs>(ALARM_PREFS_STORAGE_KEY);
  map[profileKey || "default"] = prefs;
  safeWriteMap(ALARM_PREFS_STORAGE_KEY, map, true);
}

export function getAlarmSnoozeUntil(occurrenceId: string): number | null {
  const map = safeReadMap<number>(ALARM_SNOOZE_STORAGE_KEY);
  const val = map[occurrenceId];
  return typeof val === "number" && Number.isFinite(val) ? val : null;
}

export function setAlarmSnoozeMinutes(occurrenceId: string, minutes = 10, nowMs = Date.now()): number {
  const map = safeReadMap<number>(ALARM_SNOOZE_STORAGE_KEY);
  const target = nowMs + Math.max(1, minutes) * 60_000;
  map[occurrenceId] = target;
  // Prune entries older than 24h
  for (const [k, ts] of Object.entries(map)) {
    if (typeof ts !== "number" || ts < nowMs - 86_400_000) delete map[k];
  }
  safeWriteMap(ALARM_SNOOZE_STORAGE_KEY, map);
  return target;
}

export function clearAlarmSnooze(occurrenceId: string): void {
  const map = safeReadMap<number>(ALARM_SNOOZE_STORAGE_KEY);
  if (occurrenceId in map) {
    delete map[occurrenceId];
    safeWriteMap(ALARM_SNOOZE_STORAGE_KEY, map);
  }
}

export function hasAlarmFiredRecently(occurrenceId: string, snoozeUntil: number | null): boolean {
  const map = safeReadMap<number>(ALARM_FIRED_STORAGE_KEY);
  const firedAt = map[occurrenceId];
  if (typeof firedAt !== "number") return false;
  if (snoozeUntil !== null && firedAt < snoozeUntil) return false;
  return true;
}

export function markAlarmFired(occurrenceId: string, nowMs = Date.now()): void {
  const map = safeReadMap<number>(ALARM_FIRED_STORAGE_KEY);
  map[occurrenceId] = nowMs;
  for (const [k, ts] of Object.entries(map)) {
    if (typeof ts !== "number" || ts < nowMs - 86_400_000) delete map[k];
  }
  safeWriteMap(ALARM_FIRED_STORAGE_KEY, map);
}

export function isAlarmDismissedToday(occurrenceId: string): boolean {
  const map = safeReadMap<number>(ALARM_DISMISSED_STORAGE_KEY);
  return typeof map[occurrenceId] === "number";
}

export function dismissAlarmForToday(occurrenceId: string, nowMs = Date.now()): void {
  const map = safeReadMap<number>(ALARM_DISMISSED_STORAGE_KEY);
  map[occurrenceId] = nowMs;
  for (const [k, ts] of Object.entries(map)) {
    if (typeof ts !== "number" || ts < nowMs - 86_400_000) delete map[k];
  }
  safeWriteMap(ALARM_DISMISSED_STORAGE_KEY, map);
}

export function deleteProfileAlarmStorage(profileKey: string): void {
  if (!profileKey) return;
  const map = safeReadMap<MedicationAlarmPrefs>(ALARM_PREFS_STORAGE_KEY);
  if (profileKey in map) {
    delete map[profileKey];
    safeWriteMap(ALARM_PREFS_STORAGE_KEY, map, true);
  }
}

export function purgeAllAlarmStorage(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(ALARM_PREFS_STORAGE_KEY);
    window.localStorage.removeItem(ALARM_SNOOZE_STORAGE_KEY);
    window.localStorage.removeItem(ALARM_FIRED_STORAGE_KEY);
    window.localStorage.removeItem(ALARM_DISMISSED_STORAGE_KEY);
    void idbDelete(ALARM_PREFS_STORAGE_KEY);
  } catch {
    // Ignore storage cleanup errors
  }
}
