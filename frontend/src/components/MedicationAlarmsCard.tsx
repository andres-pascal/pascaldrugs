"use client";

import { useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  Bell,
  BellOff,
  BellRing,
  BookOpen,
  CalendarDays,
  CalendarPlus,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  Copy,
  ExternalLink,
  EyeOff,
  Lock,
  Pill,
  Plus,
  ShieldAlert,
  Sparkles,
  Trash2,
  Volume2,
} from "lucide-react";
import {
  CalendarImportGuide,
  detectCalendarPlatform,
  detectIosNonSafariBrowser,
  type CalendarPlatform,
} from "./CalendarImportGuide";
import {
  ALARM_DOSE_UNITS,
  buildGoogleCalendarAlarmLinks,
  buildOutlookCalendarAlarmLinks,
  buildPillboxAlarmsIcsString,
  buildPlainAlarmChecklistText,
  composeAlarmDoseText,
  downloadPillboxAlarmsIcs,
  isFractionalPillCode,
  parseAlarmDoseText,
  PILL_FRACTION_OPTIONS,
  type PillFractionCode,
} from "@/lib/calendarIcs";
import { IS_NATIVE_SHELL } from "@/lib/brand";
import { copyTextSafe } from "@/lib/mobileUtils";
import {
  checkNativeAlarmExactCapability,
  openNativeAlarmExactSettings,
} from "@/lib/nativeBridge";
import {
  buildTodayAlarmOccurrences,
  getActiveAlarmSchedulerAdapter,
  isRowDueOnDate,
  playGentleAlarmChime,
  triggerDeviceVibrate,
} from "@/lib/alarmScheduler";
import type { AlarmPermissionState, MedicationAlarmPrefs } from "@/lib/alarmTypes";
import { useLocale } from "@/lib/i18n/LocaleContext";
import {
  buildDefaultPrintableScheduleConfig,
  parseDoseLinesForRow,
  resolveScheduleRow,
} from "@/lib/schedulePrintUtils";
import {
  applyAutoFixForSpacingConflicts,
  evaluateScheduleSpacingGuardrails,
  parseTimeToMinutes,
} from "@/lib/scheduleSpacingGuard";
import type {
  DailySchedulePlan,
  DrugPosologyReference,
  InteractionFinding,
  PrintableScheduleConfig,
  PrintableScheduleRowOverride,
  ScheduleSlotId,
} from "@/lib/types";

interface MedicationAlarmsCardProps {
  schedule: DailySchedulePlan;
  scheduleConfig: PrintableScheduleConfig | null;
  interactions: InteractionFinding[];
  posologyReferences?: DrugPosologyReference[];
  alarmPrefs: MedicationAlarmPrefs;
  takenMap: Record<string, string>;
  profileKey: string;
  isSafetyHoldActive?: boolean;
  onChangeScheduleConfig: (next: PrintableScheduleConfig) => void;
  onChangeAlarmPrefs: (next: MedicationAlarmPrefs) => void;
}

const WEEKDAY_DEFS = [
  { code: "L", nameEs: "Lunes", shortEs: "Lun", letterEs: "L", letterEn: "M", letterPt: "S", shortEn: "Mon", shortPt: "Seg" },
  { code: "M", nameEs: "Martes", shortEs: "Mar", letterEs: "M", letterEn: "T", letterPt: "T", shortEn: "Tue", shortPt: "Ter" },
  { code: "X", nameEs: "Miércoles", shortEs: "Mié", letterEs: "X", letterEn: "W", letterPt: "Q", shortEn: "Wed", shortPt: "Qua" },
  { code: "J", nameEs: "Jueves", shortEs: "Jue", letterEs: "J", letterEn: "T", letterPt: "Q", shortEn: "Thu", shortPt: "Qui" },
  { code: "V", nameEs: "Viernes", shortEs: "Vie", letterEs: "V", letterEn: "F", letterPt: "S", shortEn: "Fri", shortPt: "Sex" },
  { code: "S", nameEs: "Sábado", shortEs: "Sáb", letterEs: "S", letterEn: "S", letterPt: "S", shortEn: "Sat", shortPt: "Sáb" },
  { code: "D", nameEs: "Domingo", shortEs: "Dom", letterEs: "D", letterEn: "S", letterPt: "D", shortEn: "Sun", shortPt: "Dom" },
] as const;

const ALL_WEEKDAY_CODES = WEEKDAY_DEFS.map((d) => d.code);

const ALARM_DURATION_PRESETS: Array<{
  days: number | null;
  labelEs: string;
  labelEn: string;
  labelPt: string;
  textEs: string;
}> = [
  { days: null, labelEs: "Continuo", labelEn: "Ongoing", labelPt: "Contínuo", textEs: "Uso continuo (crónico)" },
  { days: 5, labelEs: "5 d", labelEn: "5 d", labelPt: "5 d", textEs: "5 días" },
  { days: 7, labelEs: "7 d", labelEn: "7 d", labelPt: "7 d", textEs: "7 días" },
  { days: 14, labelEs: "14 d", labelEn: "14 d", labelPt: "14 d", textEs: "14 días" },
  { days: 30, labelEs: "30 d", labelEn: "30 d", labelPt: "30 d", textEs: "30 días (1 mes)" },
  { days: 90, labelEs: "3 meses", labelEn: "3 mo", labelPt: "3 meses", textEs: "90 días (3 meses)" },
  { days: 180, labelEs: "6 meses", labelEn: "6 mo", labelPt: "6 meses", textEs: "180 días (6 meses)" },
];

function computeEndDateLabel(startIso: string, durationDays: number | null): string | null {
  if (!durationDays || durationDays < 1) return null;
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec((startIso || "").trim());
  if (!m) return null;
  const startYear = Number(m[1]);
  const dt = new Date(startYear, Number(m[2]) - 1, Number(m[3]));
  if (Number.isNaN(dt.getTime())) return null;
  dt.setDate(dt.getDate() + Math.max(0, durationDays - 1));
  const dd = String(dt.getDate()).padStart(2, "0");
  const mm = String(dt.getMonth() + 1).padStart(2, "0");
  const yyyy = dt.getFullYear();
  return yyyy !== startYear ? `${dd}/${mm}/${yyyy}` : `${dd}/${mm}`;
}

function formatSelectedDaysSummary(
  row: PrintableScheduleRowOverride,
  isWeekly: boolean,
  locale: "es" | "en" | "pt",
): string {
  const t = (es: string, en: string, pt: string) =>
    locale === "en" ? en : locale === "pt" ? pt : es;

  if (isWeekly) {
    const match =
      WEEKDAY_DEFS.find((d) => d.nameEs.toLowerCase() === (row.weekly_day_es || "Domingo").toLowerCase()) ||
      WEEKDAY_DEFS[6];
    const dayLbl = locale === "en" ? match.shortEn : locale === "pt" ? match.shortPt : match.nameEs;
    return t(`Solo ${dayLbl}`, `${dayLbl} only`, `Só ${dayLbl}`);
  }
  if (row.cadence_mode === "alternate_days") {
    return t("Día por medio (c/2 d)", "Every other day", "Dia sim, dia não");
  }
  if (row.cadence_mode === "specific_weekdays" && row.weekdays && row.weekdays.length > 0 && row.weekdays.length < 7) {
    const set = new Set(row.weekdays.map((w) => w.toUpperCase()));
    const ordered = WEEKDAY_DEFS.filter((d) => set.has(d.code));
    if (ordered.length === 5 && ["L", "M", "X", "J", "V"].every((c) => set.has(c))) {
      return t("Lun a Vie", "Mon–Fri", "Seg a Sex");
    }
    return ordered
      .map((d) => (locale === "en" ? d.shortEn : locale === "pt" ? d.shortPt : d.shortEs))
      .join(" · ");
  }
  return t("Todos los días", "Every day", "Todos os dias");
}

function buildFrequencyLabelWithDays(
  timesCount: number,
  cadenceMode: PrintableScheduleRowOverride["cadence_mode"],
  weekdays: string[] | undefined,
): string {
  const baseCount = timesCount > 1 ? `${timesCount} veces/día` : "1 vez/día";
  if (cadenceMode === "alternate_days") {
    return timesCount > 1 ? `${baseCount} · días alternos (c/2 d)` : "Días alternos (cada 2 días)";
  }
  if (cadenceMode === "specific_weekdays" && weekdays && weekdays.length > 0 && weekdays.length < 7) {
    return timesCount > 1 ? `${baseCount} · ${weekdays.join("-")}` : `Días: ${weekdays.join("-")}`;
  }
  return timesCount === 1 ? "1 vez al día" : `${timesCount} veces al día`;
}

function slotForHour(hhmm: string, fallback: ScheduleSlotId): ScheduleSlotId {
  if (fallback === "weekly_fixed" || fallback === "single_dose") return fallback;
  const mins = parseTimeToMinutes(hhmm);
  if (mins === null) return fallback;
  const h = Math.floor(mins / 60);
  if (h < 7) return "fasting_early";
  if (h < 11) return "with_breakfast";
  if (h < 16) return "midday";
  if (h < 21) return "with_dinner";
  return "bedtime";
}

export function MedicationAlarmsCard({
  schedule,
  scheduleConfig,
  interactions,
  posologyReferences = [],
  alarmPrefs,
  takenMap,
  profileKey,
  isSafetyHoldActive = false,
  onChangeScheduleConfig,
  onChangeAlarmPrefs,
}: MedicationAlarmsCardProps) {
  const { locale } = useLocale();
  const [expanded, setExpanded] = useState(false);
  const [showGcalLinks, setShowGcalLinks] = useState(false);
  const [directCalendarTab, setDirectCalendarTab] = useState<"google" | "outlook">("google");
  const [copiedChecklist, setCopiedChecklist] = useState(false);
  const [showImportGuide, setShowImportGuide] = useState(false);
  const [lastExportCount, setLastExportCount] = useState<number | null>(null);
  const [exportFeedback, setExportFeedback] = useState<string | null>(null);
  const [permState, setPermState] = useState<AlarmPermissionState>("default");
  const [exactAlarmState, setExactAlarmState] = useState<"granted" | "needs_settings" | "not_applicable">("not_applicable");
  const [platform, setPlatform] = useState<CalendarPlatform>("windows");
  const [iosNonSafari, setIosNonSafari] = useState(false);

  const t = (es: string, en: string, pt: string) =>
    locale === "en" ? en : locale === "pt" ? pt : es;

  const adapter = getActiveAlarmSchedulerAdapter();

  useEffect(() => {
    void adapter.getPermissionStatus().then(setPermState);
    if (IS_NATIVE_SHELL) {
      void checkNativeAlarmExactCapability().then(setExactAlarmState);
    }
    setPlatform(detectCalendarPlatform());
    setIosNonSafari(detectIosNonSafariBrowser());
  }, [adapter]);

  const posologyByInn = useMemo(() => {
    const m = new Map<string, DrugPosologyReference>();
    for (const ref of posologyReferences) {
      if (ref?.inn_en) m.set(ref.inn_en.trim().toLowerCase(), ref);
    }
    return m;
  }, [posologyReferences]);

  const effectiveConfig = useMemo(
    () => scheduleConfig || buildDefaultPrintableScheduleConfig(schedule),
    [scheduleConfig, schedule],
  );

  // Separate active schedulable items vs hold_confirm (excluded) & prn_as_needed
  const { schedulableRows, holdConfirmItems } = useMemo(() => {
    const now = new Date();
    const active: Array<{
      innKey: string;
      rowKey: string;
      drugInnEs: string;
      slotId: ScheduleSlotId;
      row: PrintableScheduleRowOverride;
      times: string[];
      isWeekly: boolean;
      dueToday: boolean;
      doNotCrush: boolean;
      swallowingNoteEs: string | null;
      posologyRef: DrugPosologyReference | null;
    }> = [];
    const held: string[] = [];

    for (const slot of schedule.slots) {
      for (const item of slot.items) {
        const innKey = item.drug_inn_en.trim().toLowerCase();
        if (slot.slot_id === "hold_confirm") {
          held.push(item.drug_inn_es);
          continue;
        }
        if (slot.slot_id === "prn_as_needed") continue;

        const row = resolveScheduleRow(item, slot.suggested_time_es, effectiveConfig, slot.slot_id);
        const effSlot = row.slot_override || slot.slot_id;
        if (effSlot === "hold_confirm") {
          held.push(item.drug_inn_es);
          continue;
        }
        if (effSlot === "prn_as_needed") continue;

        const isWeekly = effSlot === "weekly_fixed";
        let times: string[];
        if (isWeekly) {
          const wMin =
            parseTimeToMinutes(row.weekly_time_hhmm || "") ??
            parseTimeToMinutes(row.times_text || "") ??
            9 * 60;
          times = [`${String(Math.floor(wMin / 60)).padStart(2, "0")}:${String(wMin % 60).padStart(2, "0")}`];
        } else {
          const lines = parseDoseLinesForRow(row, effSlot);
          times = lines
            .map((ln) => {
              const m = parseTimeToMinutes(ln.suggestedTime_es);
              return m !== null
                ? `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`
                : "08:30";
            })
            .slice(0, 4);
          if (times.length === 0) times = ["08:30"];
        }

        const dueToday = isRowDueOnDate(
          effSlot,
          row.weekly_day_es,
          row.cadence_mode,
          row.weekdays,
          effectiveConfig.startDateIso,
          row.duration_days,
          now,
        ).due;

        active.push({
          innKey,
          rowKey: item.drug_inn_en,
          drugInnEs: item.drug_inn_es,
          slotId: effSlot,
          row,
          times,
          isWeekly,
          dueToday,
          doNotCrush: Boolean(item.do_not_crush),
          swallowingNoteEs: item.swallowing_note_es || null,
          posologyRef: posologyByInn.get(innKey) ?? null,
        });
      }
    }
    return { schedulableRows: active, holdConfirmItems: held };
  }, [schedule, effectiveConfig, posologyByInn]);

  const enabledDrugKeys = useMemo(() => {
    const s = new Set<string>();
    for (const r of schedulableRows) {
      if (alarmPrefs.enabledByDrug[r.innKey] !== false) s.add(r.innKey);
    }
    return s;
  }, [schedulableRows, alarmPrefs.enabledByDrug]);

  const spacingConflicts = useMemo(
    () =>
      evaluateScheduleSpacingGuardrails(
        schedule,
        effectiveConfig,
        interactions,
        enabledDrugKeys,
      ),
    [schedule, effectiveConfig, interactions, enabledDrugKeys],
  );

  const todayOccurrences = useMemo(
    () =>
      buildTodayAlarmOccurrences(
        schedule,
        effectiveConfig,
        alarmPrefs,
        takenMap,
        new Date(),
        profileKey,
      ),
    [schedule, effectiveConfig, alarmPrefs, takenMap, profileKey],
  );

  const nextUpcoming = useMemo(() => {
    const nowMs = Date.now();
    return (
      todayOccurrences.find((o) => !o.alreadyTaken && o.scheduledEpochMs >= nowMs - 15 * 60_000) ||
      todayOccurrences.find((o) => !o.alreadyTaken) ||
      null
    );
  }, [todayOccurrences]);

  const gcalLinks = useMemo(
    () =>
      showGcalLinks
        ? buildGoogleCalendarAlarmLinks(
            schedule,
            effectiveConfig,
            alarmPrefs.discreetMode,
            enabledDrugKeys,
          )
        : [],
    [showGcalLinks, schedule, effectiveConfig, alarmPrefs.discreetMode, enabledDrugKeys],
  );

  const outlookLinks = useMemo(
    () =>
      showGcalLinks && directCalendarTab === "outlook"
        ? buildOutlookCalendarAlarmLinks(
            schedule,
            effectiveConfig,
            alarmPrefs.discreetMode,
            enabledDrugKeys,
          )
        : [],
    [showGcalLinks, directCalendarTab, schedule, effectiveConfig, alarmPrefs.discreetMode, enabledDrugKeys],
  );

  if (schedulableRows.length === 0 && holdConfirmItems.length === 0) {
    return null;
  }

  const updateRowOverride = (
    rowKey: string,
    patch: Partial<PrintableScheduleRowOverride>,
  ) => {
    const existing = effectiveConfig.rowOverrides[rowKey];
    const baseRow =
      existing ||
      schedulableRows.find((r) => r.rowKey === rowKey || r.innKey === rowKey)?.row;
    if (!baseRow) return;
    onChangeScheduleConfig({
      ...effectiveConfig,
      rowOverrides: {
        ...effectiveConfig.rowOverrides,
        [rowKey]: {
          ...baseRow,
          ...patch,
          user_edited_times: true,
        },
      },
    });
  };

  const handleToggleWeekday = (
    rowKey: string,
    row: PrintableScheduleRowOverride,
    timesCount: number,
    isWeekly: boolean,
    dayCode: (typeof WEEKDAY_DEFS)[number]["code"],
  ) => {
    if (isWeekly) {
      const target = WEEKDAY_DEFS.find((d) => d.code === dayCode);
      if (!target) return;
      updateRowOverride(rowKey, {
        weekly_day_es: target.nameEs,
        times_text: `Todos los ${target.nameEs}`,
        frequency_label_es: `1 vez por semana (${target.nameEs})`,
      });
      return;
    }

    const currentCodes: string[] =
      row.cadence_mode === "specific_weekdays" && row.weekdays && row.weekdays.length > 0
        ? row.weekdays.map((w) => w.toUpperCase())
        : row.cadence_mode === "alternate_days"
          ? []
          : [...ALL_WEEKDAY_CODES];

    const hasCode = currentCodes.includes(dayCode);
    // Keep at least 1 day active (to mute the whole medication, user uses the ON/OFF toggle)
    if (hasCode && currentCodes.length <= 1) return;

    const nextSet = new Set(currentCodes);
    if (hasCode) {
      nextSet.delete(dayCode);
    } else {
      nextSet.add(dayCode);
    }
    const ordered = ALL_WEEKDAY_CODES.filter((c) => nextSet.has(c));

    if (ordered.length === 7) {
      updateRowOverride(rowKey, {
        cadence_mode: "daily",
        weekdays: undefined,
        frequency_label_es: buildFrequencyLabelWithDays(timesCount, "daily", undefined),
      });
    } else {
      updateRowOverride(rowKey, {
        cadence_mode: "specific_weekdays",
        weekdays: ordered,
        frequency_label_es: buildFrequencyLabelWithDays(timesCount, "specific_weekdays", ordered),
      });
    }
  };

  const handleApplyDaysPreset = (
    rowKey: string,
    timesCount: number,
    preset: "daily" | "weekdays_mf" | "mwf" | "alternate_days",
  ) => {
    if (preset === "daily") {
      updateRowOverride(rowKey, {
        cadence_mode: "daily",
        weekdays: undefined,
        frequency_label_es: buildFrequencyLabelWithDays(timesCount, "daily", undefined),
      });
    } else if (preset === "weekdays_mf") {
      const days = ["L", "M", "X", "J", "V"];
      updateRowOverride(rowKey, {
        cadence_mode: "specific_weekdays",
        weekdays: days,
        frequency_label_es: buildFrequencyLabelWithDays(timesCount, "specific_weekdays", days),
      });
    } else if (preset === "mwf") {
      const days = ["L", "X", "V"];
      updateRowOverride(rowKey, {
        cadence_mode: "specific_weekdays",
        weekdays: days,
        frequency_label_es: buildFrequencyLabelWithDays(timesCount, "specific_weekdays", days),
      });
    } else {
      updateRowOverride(rowKey, {
        cadence_mode: "alternate_days",
        weekdays: undefined,
        frequency_label_es: buildFrequencyLabelWithDays(timesCount, "alternate_days", undefined),
      });
    }
  };

  const handleTimeChange = (rowKey: string, currentTimes: string[], idx: number, nextHhmm: string, isWeekly: boolean, currentSlot: ScheduleSlotId) => {
    if (!nextHhmm) return;
    if (isWeekly) {
      updateRowOverride(rowKey, { weekly_time_hhmm: nextHhmm });
      return;
    }
    const nextList = [...currentTimes];
    nextList[idx] = nextHhmm;
    const sorted = [...nextList].sort();
    updateRowOverride(rowKey, {
      times_text: sorted.join(" · "),
      ...(sorted.length === 1 ? { slot_override: slotForHour(sorted[0], currentSlot) } : {}),
    });
  };

  const handleAddDoseTime = (rowKey: string, row: PrintableScheduleRowOverride, currentTimes: string[]) => {
    if (currentTimes.length >= 4) return;
    const lastMins = parseTimeToMinutes(currentTimes[currentTimes.length - 1]) ?? 8 * 60;
    const nextMins = (lastMins + 8 * 60) % 1440;
    const nextHhmm = `${String(Math.floor(nextMins / 60)).padStart(2, "0")}:${String(nextMins % 60).padStart(2, "0")}`;
    const nextList = [...currentTimes, nextHhmm].sort();
    updateRowOverride(rowKey, {
      times_text: nextList.join(" · "),
      frequency_label_es: buildFrequencyLabelWithDays(nextList.length, row.cadence_mode, row.weekdays),
    });
  };

  const handleRemoveDoseTime = (rowKey: string, row: PrintableScheduleRowOverride, currentTimes: string[], idx: number, currentSlot: ScheduleSlotId) => {
    if (currentTimes.length <= 1) return;
    const nextList = currentTimes.filter((_, i) => i !== idx);
    updateRowOverride(rowKey, {
      times_text: nextList.join(" · "),
      frequency_label_es: buildFrequencyLabelWithDays(nextList.length, row.cadence_mode, row.weekdays),
      ...(nextList.length === 1 ? { slot_override: slotForHour(nextList[0], currentSlot) } : {}),
    });
  };

  const handleDurationChange = (
    rowKey: string,
    days: number | null,
    explicitLabelEs?: string,
  ) => {
    if (days === null || Number.isNaN(days)) {
      updateRowOverride(rowKey, {
        duration_days: null,
        duration_label_es: explicitLabelEs || "Uso continuo (crónico)",
      });
      return;
    }
    const clamped = Math.max(1, Math.min(365, Math.round(days)));
    const presetMatch = ALARM_DURATION_PRESETS.find((p) => p.days === clamped);
    updateRowOverride(rowKey, {
      duration_days: clamped,
      duration_label_es:
        explicitLabelEs ||
        presetMatch?.textEs ||
        (clamped === 1 ? "1 día (dosis única)" : `${clamped} días`),
    });
  };

  const handleStartDateChange = (nextIso: string) => {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(nextIso)) return;
    onChangeScheduleConfig({
      ...effectiveConfig,
      startDateIso: nextIso,
    });
  };

  const handleDosePartsChange = (
    rowKey: string,
    amount: string,
    unit: string,
    fraction: PillFractionCode,
  ) => {
    const composed = composeAlarmDoseText(amount, unit, fraction);
    updateRowOverride(rowKey, { dose_text: composed });
  };

  const handleCopyChecklist = async () => {
    const text = buildPlainAlarmChecklistText(schedule, effectiveConfig, enabledDrugKeys);
    const ok = await copyTextSafe(text);
    if (ok) {
      setCopiedChecklist(true);
      window.setTimeout(() => setCopiedChecklist(false), 3200);
    }
  };

  const handleExportIcs = async () => {
    const { icsBody, eventCount } = buildPillboxAlarmsIcsString(schedule, effectiveConfig, {
      discreetMode: alarmPrefs.discreetMode,
      groupedBySlot: alarmPrefs.groupedBySlot,
      leadMinutes: alarmPrefs.leadMinutes,
      enabledDrugKeys,
    });
    if (!icsBody || eventCount === 0) return;

    // IMPORTANT: Never call navigator.share({ files: [.ics] }) on iPhone/iPad!
    // Apple Calendar does NOT appear in the iOS Share Sheet for .ics files, causing "no app can open this".
    // Only offer Web Share on Android when supported; on iOS/Desktop use direct .ics download + guided fallback.
    try {
      const file = new File([icsBody], "pascal-alarmas-medicamentos.ics", {
        type: "text/calendar;charset=utf-8",
      });
      if (
        typeof navigator !== "undefined" &&
        typeof navigator.canShare === "function" &&
        navigator.canShare({ files: [file] }) &&
        /Android/i.test(navigator.userAgent || "")
      ) {
        await navigator.share({
          files: [file],
          title: t("Alarmas de medicamentos (Pascal)", "Medication alarms (Pascal)", "Alarmes de medicamentos (Pascal)"),
        });
        setLastExportCount(eventCount);
        setShowImportGuide(true);
        setExpanded(true);
        setExportFeedback(
          t(
            `Listo: ${eventCount} alarma(s) compartidas con tu calendario.`,
            `Ready: ${eventCount} alarm(s) shared to your calendar.`,
            `Pronto: ${eventCount} alarme(s) compartilhados com sua agenda.`,
          ),
        );
        return;
      }
    } catch {
      // User cancelled share sheet or unsupported -> fallback cleanly to download
    }

    const count = downloadPillboxAlarmsIcs(
      schedule,
      effectiveConfig,
      alarmPrefs.discreetMode,
      alarmPrefs.groupedBySlot,
      { leadMinutes: alarmPrefs.leadMinutes, enabledDrugKeys },
    );
    setLastExportCount(count);
    setShowImportGuide(true);
    setExpanded(true);
    setExportFeedback(
      platform === "ios"
        ? t(
            `Descargamos pascal-alarmas-medicamentos.ics (${count} alarma(s)). En iPhone, si tu navegador dice que no hay app para abrirlo, usa «Google Calendar / Outlook directo (sin archivo)» o revisa los pasos para Safari abajo.`,
            `Downloaded pascal-alarmas-medicamentos.ics (${count} alarm(s)). On iPhone, if your browser says no app can open it, use Direct Google/Outlook Calendar (no file) or check the Safari steps below.`,
            `Baixamos pascal-alarmas-medicamentos.ics (${count} alarme(s)). No iPhone, se aparecer que não há app para abrir, use Google/Outlook Agenda direto (sem arquivo) ou veja os passos do Safari abaixo.`,
          )
        : t(
            `Descargamos pascal-alarmas-medicamentos.ics con ${count} alarma(s). Revisa abajo los 3 pasos para cargarlo en tu calendario sin instalar ninguna app.`,
            `Downloaded pascal-alarmas-medicamentos.ics with ${count} alarm(s). Follow the 3 steps below to load it into your calendar with no extra app.`,
            `Baixamos pascal-alarmas-medicamentos.ics com ${count} alarme(s). Veja abaixo os 3 passos para carregar na sua agenda sem instalar nenhum app.`,
          ),
    );
  };

  const handleToggleInAppAlarms = async (nextOn: boolean) => {
    let nextPerm = permState;
    if (nextOn && permState === "default") {
      nextPerm = await adapter.requestPermission();
      setPermState(nextPerm);
    }
    if (nextOn && alarmPrefs.soundEnabled) {
      playGentleAlarmChime();
    }
    onChangeAlarmPrefs({
      ...alarmPrefs,
      inAppAlarmsEnabled: nextOn,
    });
  };

  const handleAutoSeparate = () => {
    const fixed = applyAutoFixForSpacingConflicts(schedule, effectiveConfig, spacingConflicts);
    onChangeScheduleConfig(fixed);
  };

  const activeCount = enabledDrugKeys.size;

  return (
    <section
      aria-label={t("Módulo de Alarmas y Recordatorios", "Medication Alarms & Reminders", "Módulo de Alarmes e Lembretes")}
      className="no-print rounded-2xl border border-teal-200/90 bg-white shadow-xs"
    >
      {/* Calm 1-row collapsed header bar */}
      <div className="flex flex-wrap items-center justify-between gap-2.5 px-4 py-3">
        <div className="flex min-w-0 items-center gap-2.5">
          <span
            className={`inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${
              spacingConflicts.length > 0
                ? "bg-amber-100 text-amber-800"
                : alarmPrefs.inAppAlarmsEnabled
                  ? "bg-teal-800 text-white"
                  : "bg-teal-50 text-teal-800 ring-1 ring-teal-200"
            }`}
            aria-hidden="true"
          >
            {alarmPrefs.inAppAlarmsEnabled ? (
              <BellRing className="h-4.5 w-4.5" />
            ) : (
              <Bell className="h-4.5 w-4.5" />
            )}
          </span>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-1.5">
              <h3 className="text-sm font-bold text-slate-900">
                {t("Alarmas y recordatorios", "Alarms & reminders", "Alarmes e lembretes")}
              </h3>
              {spacingConflicts.length > 0 ? (
                <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-extrabold text-amber-950 ring-1 ring-amber-300">
                  <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                  {spacingConflicts.length}{" "}
                  {t("choque de horario", "timing clash", "choque de horário")}
                </span>
              ) : nextUpcoming ? (
                <span className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2 py-0.5 text-[10px] font-bold text-teal-900 ring-1 ring-teal-200">
                  <Clock className="h-3 w-3" aria-hidden="true" />
                  {t("Próxima:", "Next:", "Próxima:")} {nextUpcoming.hhmm} · {nextUpcoming.drugDisplayEs}
                </span>
              ) : (
                <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-700">
                  {activeCount} {t("remedio(s) con horario", "scheduled medicine(s)", "remédio(s) agendado(s)")}
                </span>
              )}
              {alarmPrefs.inAppAlarmsEnabled && (
                <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-extrabold text-emerald-950 ring-1 ring-emerald-300">
                  {t("En vivo ON", "Live ON", "Ao vivo ON")}
                </span>
              )}
            </div>
            <p className="text-[11px] text-slate-600">
              {t(
                "Ajusta las horas de tus tomas con guardián de separaciones seguras y llévalas al calendario de tu teléfono (0 % PHI).",
                "Adjust your dose times with safe-spacing guardrails and sync to your phone's native calendar (Zero-PHI).",
                "Ajuste os horários com guardião de separações seguras e leve para a agenda do celular (0% PHI).",
              )}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {activeCount > 0 && !isSafetyHoldActive && (
            IS_NATIVE_SHELL ? (
              <button
                type="button"
                onClick={() => void handleToggleInAppAlarms(!alarmPrefs.inAppAlarmsEnabled)}
                className={`inline-flex min-h-[38px] items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-bold transition ${
                  alarmPrefs.inAppAlarmsEnabled
                    ? "border border-emerald-300 bg-emerald-50 text-emerald-950 hover:bg-emerald-100"
                    : "border border-teal-300 bg-teal-50 text-teal-950 hover:bg-teal-100"
                }`}
              >
                <BellRing className="h-3.5 w-3.5 text-teal-800" aria-hidden="true" />
                {alarmPrefs.inAppAlarmsEnabled
                  ? t("Alarmas del teléfono activas ✓", "Phone alarms active ✓", "Alarmes do celular ativos ✓")
                  : t("Activar alarmas del teléfono", "Enable phone alarms", "Ativar alarmes do celular")}
              </button>
            ) : (
              <button
                type="button"
                onClick={() => void handleExportIcs()}
                className="inline-flex min-h-[38px] items-center gap-1.5 rounded-xl border border-teal-300 bg-teal-50 px-3 py-1.5 text-xs font-bold text-teal-950 transition hover:bg-teal-100"
              >
                <CalendarPlus className="h-3.5 w-3.5 text-teal-800" aria-hidden="true" />
                {t("Guardar en calendario (.ics)", "Save to calendar (.ics)", "Salvar na agenda (.ics)")}
              </button>
            )
          )}
          <button
            type="button"
            aria-expanded={expanded}
            onClick={() => setExpanded((v) => !v)}
            className="inline-flex min-h-[38px] items-center gap-1.5 rounded-xl bg-teal-800 px-3.5 py-1.5 text-xs font-bold text-white shadow-2xs transition hover:bg-teal-900"
          >
            <span>
              {expanded
                ? t("Ocultar alarmas", "Hide alarms", "Ocultar alarmes")
                : t("Personalizar alarmas", "Customize alarms", "Personalizar alarmes")}
            </span>
            {expanded ? (
              <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
            ) : (
              <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
            )}
          </button>
        </div>
      </div>

      {exportFeedback && (
        <div className="mx-4 mb-3 flex items-center gap-1.5 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-950">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
          <span>{exportFeedback}</span>
        </div>
      )}

      {expanded && (
        <div className="space-y-4 border-t border-slate-100 px-4 py-4">
          {/* 1. Safety Hold / Excluded Drugs Banner */}
          {(isSafetyHoldActive || holdConfirmItems.length > 0) && (
            <div className="flex items-start gap-2 rounded-xl border border-rose-300 bg-rose-50/80 px-3.5 py-2.5 text-xs text-rose-950">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
              <div className="space-y-0.5">
                {isSafetyHoldActive && (
                  <p className="font-bold">
                    {t(
                      "Pausa de seguridad activa: confirma primero las alertas prioritarias con tu médico o farmacéutico antes de programar tomas.",
                      "Safety hold active: confirm priority alerts with your doctor or pharmacist before scheduling doses.",
                      "Pausa de segurança ativa: confirme primeiro os alertas prioritários com seu médico ou farmacêutico.",
                    )}
                  </p>
                )}
                {holdConfirmItems.length > 0 && (
                  <p>
                    <strong>{t("Excluidos de alarmas hasta confirmación:", "Excluded from alarms until confirmed:", "Excluídos dos alarmes até confirmação:")}</strong>{" "}
                    {holdConfirmItems.join(", ")}.
                  </p>
                )}
              </div>
            </div>
          )}

          {/* 2. Real-time Spacing-Guardrail Alert Strip */}
          {spacingConflicts.length > 0 && (
            <div className="space-y-2 rounded-xl border-2 border-amber-400 bg-amber-50/90 p-3.5 text-xs text-amber-950">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-1.5 font-extrabold">
                  <AlertTriangle className="h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
                  <span>
                    {t(
                      `Guardián de horarios: ${spacingConflicts.length} choque(s) detectado(s) con las horas actuales`,
                      `Timing guardrail: ${spacingConflicts.length} spacing clash(es) with your current times`,
                      `Guardião de horários: ${spacingConflicts.length} choque(s) com os horários atuais`,
                    )}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={handleAutoSeparate}
                  className="inline-flex min-h-[34px] items-center gap-1 rounded-lg bg-amber-700 px-3 py-1 text-[11px] font-bold text-white shadow-2xs transition hover:bg-amber-800"
                >
                  <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                  {t("Separar automáticamente", "Auto-separate safely", "Separar automaticamente")}
                </button>
              </div>
              <ul className="space-y-1.5">
                {spacingConflicts.map((c) => (
                  <li key={c.id} className="rounded-lg bg-white/90 px-2.5 py-1.5 text-[11px] ring-1 ring-amber-200">
                    <div className="font-bold text-slate-900">
                      {locale === "en" ? c.titleEn : locale === "pt" ? c.titlePt : c.titleEs}
                    </div>
                    <p className="mt-0.5 text-slate-700">
                      {locale === "en" ? c.detailEn : locale === "pt" ? c.detailPt : c.detailEs}
                    </p>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Reminder that metabolic interactions cannot be fixed by shifting clock times */}
          {schedule.cannot_fix_by_spacing_es.length > 0 && (
            <p className="rounded-lg bg-slate-50 px-3 py-2 text-[11px] text-slate-700 ring-1 ring-slate-200">
              <strong>{t("Importante:", "Note:", "Importante:")}</strong>{" "}
              {schedule.cannot_fix_by_spacing_es[0]}
            </p>
          )}

          {/* 3. Per-Medication Editable Alarm Rows */}
          <div className="space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-bold text-slate-800">
              <span>
                {t(
                  "Horarios, días y duración por medicamento",
                  "Times, days & duration per medication",
                  "Horários, dias e duração por medicamento",
                )}
              </span>
              <div className="flex flex-wrap items-center gap-2">
                <label className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] font-semibold text-slate-700">
                  <CalendarDays className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                  <span>{t("Inicio:", "Start:", "Início:")}</span>
                  <input
                    type="date"
                    value={effectiveConfig.startDateIso}
                    onChange={(ev) => handleStartDateChange(ev.target.value)}
                    aria-label={t("Fecha de inicio de las alarmas", "Alarm start date", "Data de início dos alarmes")}
                    className="bg-transparent text-[11px] font-bold text-slate-900 focus:outline-none"
                  />
                </label>
                <span className="text-[11px] font-medium text-slate-500">
                  {activeCount}/{schedulableRows.length} {t("activos", "active", "ativos")}
                </span>
              </div>
            </div>

            {schedulableRows.map((entry) => {
              const isEnabled = alarmPrefs.enabledByDrug[entry.innKey] !== false;
              const daysSummary = formatSelectedDaysSummary(entry.row, entry.isWeekly, locale);
              const isAlternate = !entry.isWeekly && entry.row.cadence_mode === "alternate_days";
              const isCustomWeekdays =
                !entry.isWeekly &&
                entry.row.cadence_mode === "specific_weekdays" &&
                Boolean(entry.row.weekdays && entry.row.weekdays.length > 0 && entry.row.weekdays.length < 7);
              const isDaily = !entry.isWeekly && !isAlternate && !isCustomWeekdays;
              const selectedDaySet = new Set<string>(
                entry.isWeekly
                  ? [
                      (
                        WEEKDAY_DEFS.find(
                          (d) =>
                            d.nameEs.toLowerCase() ===
                            (entry.row.weekly_day_es || "Domingo").toLowerCase(),
                        ) || WEEKDAY_DEFS[6]
                      ).code,
                    ]
                  : isAlternate
                    ? []
                    : isCustomWeekdays && entry.row.weekdays
                      ? entry.row.weekdays.map((w) => w.toUpperCase())
                      : ALL_WEEKDAY_CODES,
              );
              const isMfPreset =
                isCustomWeekdays &&
                selectedDaySet.size === 5 &&
                ["L", "M", "X", "J", "V"].every((c) => selectedDaySet.has(c));
              const isMwfPreset =
                isCustomWeekdays &&
                selectedDaySet.size === 3 &&
                ["L", "X", "V"].every((c) => selectedDaySet.has(c));

              return (
                <div
                  key={`alarm-row-${entry.innKey}`}
                  className={`rounded-xl border p-3 transition ${
                    isEnabled
                      ? "border-slate-200 bg-slate-50/70"
                      : "border-slate-200/70 bg-slate-50/30 opacity-65"
                  }`}
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="flex items-start gap-2.5">
                      <button
                        type="button"
                        role="switch"
                        aria-checked={isEnabled}
                        aria-label={`${t("Activar alarma para", "Toggle alarm for", "Ativar alarme para")} ${entry.drugInnEs}`}
                        onClick={() =>
                          onChangeAlarmPrefs({
                            ...alarmPrefs,
                            enabledByDrug: {
                              ...alarmPrefs.enabledByDrug,
                              [entry.innKey]: !isEnabled,
                            },
                          })
                        }
                        className={`mt-0.5 inline-flex h-6 w-11 shrink-0 items-center rounded-full p-0.5 transition ${
                          isEnabled ? "bg-teal-700 justify-end" : "bg-slate-300 justify-start"
                        }`}
                      >
                        <span className="h-5 w-5 rounded-full bg-white shadow-xs" />
                      </button>
                      <div>
                        <div className="flex flex-wrap items-center gap-1.5 text-xs font-bold text-slate-900">
                          <span>{entry.drugInnEs}</span>
                          {entry.row.dose_text && (
                            <span className="rounded bg-white px-1.5 py-0.5 text-[10px] font-semibold text-teal-900 ring-1 ring-teal-200">
                              {entry.row.dose_text}
                            </span>
                          )}
                          <span
                            className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                              entry.isWeekly
                                ? "bg-indigo-100 text-indigo-900 ring-1 ring-indigo-200"
                                : isCustomWeekdays || isAlternate
                                  ? "bg-teal-100 text-teal-950 ring-1 ring-teal-300"
                                  : "bg-slate-100 text-slate-700"
                            }`}
                          >
                            {daysSummary}
                          </span>
                          <span className="rounded bg-amber-50 px-1.5 py-0.5 text-[10px] font-semibold text-amber-950 ring-1 ring-amber-200">
                            {entry.row.duration_days
                              ? (() => {
                                  const endLbl = computeEndDateLabel(
                                    effectiveConfig.startDateIso,
                                    entry.row.duration_days,
                                  );
                                  return `${entry.row.duration_days} ${t("días", "days", "dias")}${endLbl ? ` · ${t("hasta", "until", "até")} ${endLbl}` : ""}`;
                                })()
                              : t("Continuo", "Ongoing", "Contínuo")}
                          </span>
                          {isEnabled && !entry.dueToday && (
                            <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-500">
                              {t("Hoy no toca", "Not due today", "Hoje não há dose")}
                            </span>
                          )}
                        </div>
                        <p className="mt-0.5 text-[11px] text-slate-600">
                          {entry.row.food_instruction_es}
                        </p>
                      </div>
                    </div>

                    {/* Editable Clock Time Pickers */}
                    {isEnabled && (
                      <div className="flex flex-wrap items-center gap-1.5">
                        {entry.times.map((hhmm, idx) => (
                          <span
                            key={`${entry.innKey}-t-${idx}`}
                            className="inline-flex items-center gap-0.5 rounded-lg border border-teal-300 bg-white px-1.5 py-0.5"
                          >
                            <input
                              type="time"
                              value={hhmm}
                              aria-label={`${t("Hora", "Time", "Hora")} ${idx + 1} ${entry.drugInnEs}`}
                              onChange={(ev) =>
                                handleTimeChange(
                                  entry.rowKey,
                                  entry.times,
                                  idx,
                                  ev.target.value,
                                  entry.isWeekly,
                                  entry.slotId,
                                )
                              }
                              className="bg-transparent text-xs font-bold text-slate-900 focus:outline-none"
                            />
                            {!entry.isWeekly && entry.times.length > 1 && (
                              <button
                                type="button"
                                onClick={() =>
                                  handleRemoveDoseTime(
                                    entry.rowKey,
                                    entry.row,
                                    entry.times,
                                    idx,
                                    entry.slotId,
                                  )
                                }
                                aria-label={t("Quitar toma", "Remove dose time", "Remover horário")}
                                className="rounded p-0.5 text-slate-400 hover:bg-rose-50 hover:text-rose-700"
                              >
                                <Trash2 className="h-3 w-3" aria-hidden="true" />
                              </button>
                            )}
                          </span>
                        ))}
                        {!entry.isWeekly && entry.times.length < 4 && (
                          <button
                            type="button"
                            onClick={() => handleAddDoseTime(entry.rowKey, entry.row, entry.times)}
                            className="inline-flex min-h-[32px] items-center gap-0.5 rounded-lg border border-dashed border-teal-400 bg-white px-2 py-1 text-[11px] font-bold text-teal-900 hover:bg-teal-50"
                          >
                            <Plus className="h-3 w-3" aria-hidden="true" />
                            {t("Toma", "Dose", "Dose")}
                          </button>
                        )}
                      </div>
                    )}
                  </div>

                  {/* Interactive Dose per Intake + Tablet Fraction (½, ⅓, ¼) + Do-Not-Split Safety Guardrail */}
                  {isEnabled && (() => {
                    const parsedDose = parseAlarmDoseText(
                      entry.row.dose_text,
                      entry.posologyRef?.canonical_unit || "mg",
                    );
                    const splitForbidden =
                      entry.doNotCrush || entry.posologyRef?.allow_tablet_split === false;
                    const splitSelected = isFractionalPillCode(parsedDose.fraction);
                    const thirdsSelected =
                      parsedDose.fraction === "1/3" || parsedDose.fraction === "2/3";
                    const quickStrengths: Array<{ val: string; unit: string; label: string }> = [];
                    const seenStrength = new Set<string>();
                    for (const reg of entry.posologyRef?.typical_regimens || []) {
                      if (typeof reg.dose_value === "number" && reg.dose_value > 0 && reg.unit) {
                        const key = `${reg.dose_value} ${reg.unit}`;
                        if (!seenStrength.has(key)) {
                          seenStrength.add(key);
                          quickStrengths.push({
                            val: String(reg.dose_value),
                            unit: reg.unit,
                            label: key,
                          });
                        }
                        if (quickStrengths.length >= 3) break;
                      }
                    }

                    return (
                      <div className="mt-2.5 space-y-1.5 border-t border-slate-200/70 pt-2">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-600">
                              <Pill className="h-3 w-3 text-teal-700" aria-hidden="true" />
                              {t("Dosis por toma:", "Dose per intake:", "Dose por tomada:")}
                            </span>
                            <div className="inline-flex items-center overflow-hidden rounded-lg border border-slate-300 bg-white">
                              <input
                                type="text"
                                inputMode="decimal"
                                value={parsedDose.amount}
                                placeholder={t("Ej. 500", "e.g. 500", "Ex. 500")}
                                aria-label={`${t("Cantidad de dosis para", "Dose amount for", "Quantidade de dose para")} ${entry.drugInnEs}`}
                                onChange={(ev) =>
                                  handleDosePartsChange(
                                    entry.rowKey,
                                    ev.target.value,
                                    parsedDose.unit,
                                    parsedDose.fraction,
                                  )
                                }
                                className="w-20 px-2 py-1 text-xs font-bold text-slate-900 focus:outline-none"
                              />
                              <select
                                value={parsedDose.unit}
                                aria-label={`${t("Unidad de dosis para", "Dose unit for", "Unidade da dose para")} ${entry.drugInnEs}`}
                                onChange={(ev) =>
                                  handleDosePartsChange(
                                    entry.rowKey,
                                    parsedDose.amount,
                                    ev.target.value,
                                    parsedDose.fraction,
                                  )
                                }
                                className="border-l border-slate-200 bg-slate-50 px-1.5 py-1 text-[11px] font-bold text-slate-800 focus:outline-none"
                              >
                                {ALARM_DOSE_UNITS.map((u) => (
                                  <option key={u} value={u}>
                                    {u}
                                  </option>
                                ))}
                              </select>
                            </div>
                            {quickStrengths.length > 0 && (
                              <div className="flex flex-wrap items-center gap-1">
                                {quickStrengths.map((qs) => {
                                  const activeQs =
                                    parsedDose.amount === qs.val &&
                                    parsedDose.unit.toLowerCase() === qs.unit.toLowerCase();
                                  return (
                                    <button
                                      key={`${entry.innKey}-qs-${qs.label}`}
                                      type="button"
                                      onClick={() =>
                                        handleDosePartsChange(
                                          entry.rowKey,
                                          qs.val,
                                          qs.unit,
                                          parsedDose.fraction,
                                        )
                                      }
                                      className={`rounded-md px-1.5 py-0.5 text-[10px] font-bold transition ${
                                        activeQs
                                          ? "bg-teal-800 text-white"
                                          : "border border-teal-200 bg-teal-50/70 text-teal-900 hover:bg-teal-100"
                                      }`}
                                    >
                                      {qs.label}
                                    </button>
                                  );
                                })}
                              </div>
                            )}
                          </div>

                          {/* Tablet / Unit Fraction Pills (1, ½, ⅓, ¼, ⅔, 1½, 2) */}
                          <div className="flex flex-wrap items-center gap-1">
                            <span className="text-[10.5px] font-semibold text-slate-500">
                              {t("Pastilla:", "Tablet:", "Comprimido:")}
                            </span>
                            {PILL_FRACTION_OPTIONS.filter((o) => o.code !== "").map((opt) => {
                              const activeFrac = parsedDose.fraction === opt.code;
                              const label =
                                locale === "en"
                                  ? opt.shortEn
                                  : locale === "pt"
                                    ? opt.shortPt
                                    : opt.shortEs;
                              return (
                                <button
                                  key={`${entry.innKey}-frac-${opt.code}`}
                                  type="button"
                                  aria-pressed={activeFrac}
                                  onClick={() =>
                                    handleDosePartsChange(
                                      entry.rowKey,
                                      parsedDose.amount,
                                      parsedDose.unit,
                                      activeFrac ? "" : opt.code,
                                    )
                                  }
                                  className={`rounded-lg px-2 py-0.5 text-[10px] font-bold transition ${
                                    activeFrac
                                      ? opt.isSplit && splitForbidden
                                        ? "bg-rose-700 text-white shadow-2xs"
                                        : "bg-teal-800 text-white shadow-2xs"
                                      : "border border-slate-200 bg-white text-slate-600 hover:border-teal-300 hover:text-teal-950"
                                  }`}
                                >
                                  {label}
                                </button>
                              );
                            })}
                          </div>
                        </div>

                        {/* Safety Guardrail when splitting a Do-Not-Crush / Soft-Capsule / XR / Enteric drug */}
                        {splitSelected && splitForbidden && (
                          <div className="flex items-start gap-1.5 rounded-lg border border-rose-300 bg-rose-50 px-2.5 py-1.5 text-[11px] text-rose-950">
                            <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-700" aria-hidden="true" />
                            <span>
                              <strong>
                                {t(
                                  "Atención — no partir ni abrir sin confirmar:",
                                  "Caution — do not split or open without confirming:",
                                  "Atenção — não partir nem abrir sem confirmar:",
                                )}
                              </strong>{" "}
                              {entry.swallowingNoteEs ||
                                t(
                                  "Este medicamento suele venir en cápsula blanda o con recubrimiento/liberación especial que no debe partirse ni triturarse. Confirma con tu médico o farmacéutico si tu presentación es divisible.",
                                  "This medicine is commonly supplied as a soft capsule or special-release/coated tablet that must not be split or crushed. Confirm with your doctor or pharmacist first.",
                                  "Este medicamento costuma vir em cápsula mole ou comprimido especial que não deve ser partido nem aberto. Confirme com seu médico ou farmacêutico.",
                                )}
                            </span>
                          </div>
                        )}

                        {/* Practical pharmacy reminder for splitting into thirds (⅓ or ⅔) */}
                        {thirdsSelected && !splitForbidden && (
                          <div className="flex items-start gap-1.5 rounded-lg border border-amber-300 bg-amber-50/90 px-2.5 py-1.5 text-[10.5px] text-amber-950">
                            <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-700" aria-hidden="true" />
                            <span>
                              <strong>
                                {t("División en tercios (⅓ / ⅔):", "Splitting into thirds (⅓ / ⅔):", "Divisão em terços (⅓ / ⅔):")}
                              </strong>{" "}
                              {t(
                                "Solo algunos comprimidos traen doble ranura para partirse en 3 partes iguales. Si tu tableta no tiene ranuras de tercios, consulta en farmacia por una concentración menor o un cortador adecuado.",
                                "Only select double-scored tablets split evenly into thirds. If your tablet is not scored for thirds, ask your pharmacist about a lower strength.",
                                "Apenas alguns comprimidos têm dupla ranhura para dividir em 3 partes iguais. Consulte na farmácia se existe concentração menor.",
                              )}
                            </span>
                          </div>
                        )}
                      </div>
                    );
                  })()}

                  {/* Interactive Day-of-Week Selector Strip (L M X J V S D + Quick Presets) */}
                  {isEnabled && (
                    <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/70 pt-2">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="text-[11px] font-semibold text-slate-600">
                          {entry.isWeekly
                            ? t("Día fijo (1/semana):", "Fixed day (weekly):", "Dia fixo (semanal):")
                            : t("Días de toma:", "Days:", "Dias:")}
                        </span>
                        <div
                          className="inline-flex items-center gap-1"
                          role="group"
                          aria-label={`${t("Días de la semana para", "Days of week for", "Dias da semana para")} ${entry.drugInnEs}`}
                        >
                          {WEEKDAY_DEFS.map((wd) => {
                            const active = selectedDaySet.has(wd.code);
                            const letter =
                              locale === "en"
                                ? wd.letterEn
                                : locale === "pt"
                                  ? wd.letterPt
                                  : wd.letterEs;
                            const dayTitle =
                              locale === "en"
                                ? wd.shortEn
                                : locale === "pt"
                                  ? wd.shortPt
                                  : wd.nameEs;
                            return (
                              <button
                                key={`${entry.innKey}-wd-${wd.code}`}
                                type="button"
                                aria-pressed={active}
                                title={dayTitle}
                                aria-label={`${dayTitle} · ${entry.drugInnEs}`}
                                onClick={() =>
                                  handleToggleWeekday(
                                    entry.rowKey,
                                    entry.row,
                                    entry.times.length,
                                    entry.isWeekly,
                                    wd.code,
                                  )
                                }
                                className={`inline-flex h-7 w-7 items-center justify-center rounded-full text-[11px] font-extrabold transition ${
                                  active
                                    ? entry.isWeekly
                                      ? "bg-indigo-700 text-white shadow-2xs"
                                      : "bg-teal-700 text-white shadow-2xs"
                                    : "border border-slate-300 bg-white text-slate-500 hover:border-teal-400 hover:text-teal-900"
                                }`}
                              >
                                {letter}
                              </button>
                            );
                          })}
                        </div>
                      </div>

                      {entry.isWeekly ? (
                        <span className="text-[10px] font-semibold text-indigo-800">
                          {t(
                            "Pauta semanal protegida (solo 1 día/sem)",
                            "Protected weekly schedule (1 day/wk only)",
                            "Pauta semanal protegida (apenas 1 dia/sem)",
                          )}
                        </span>
                      ) : (
                        <div className="flex flex-wrap items-center gap-1">
                          {(
                            [
                              { id: "daily", active: isDaily, label: t("Todos", "Daily", "Todos") },
                              { id: "weekdays_mf", active: isMfPreset, label: t("L–V", "Mon–Fri", "Seg–Sex") },
                              { id: "mwf", active: isMwfPreset, label: t("L·X·V", "M·W·F", "S·Q·S") },
                              { id: "alternate_days", active: isAlternate, label: t("Día por medio", "Every 2nd day", "Dia sim/não") },
                            ] as const
                          ).map((preset) => (
                            <button
                              key={`${entry.innKey}-preset-${preset.id}`}
                              type="button"
                              aria-pressed={preset.active}
                              onClick={() =>
                                handleApplyDaysPreset(entry.rowKey, entry.times.length, preset.id)
                              }
                              className={`rounded-lg px-2 py-1 text-[10px] font-bold transition ${
                                preset.active
                                  ? "bg-teal-900 text-white"
                                  : "border border-slate-200 bg-white text-slate-600 hover:border-teal-300 hover:text-teal-950"
                              }`}
                            >
                              {preset.label}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Interactive Duration Selector Strip ("Por cuánto tiempo") */}
                  {isEnabled && (
                    <div className="mt-2 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/60 pt-2">
                      <div className="flex flex-wrap items-center gap-1">
                        <span className="mr-0.5 text-[11px] font-semibold text-slate-600">
                          {t("Por cuánto tiempo:", "Duration:", "Por quanto tempo:")}
                        </span>
                        {ALARM_DURATION_PRESETS.map((opt) => {
                          const isSelected =
                            opt.days === null
                              ? !entry.row.duration_days
                              : entry.row.duration_days === opt.days;
                          const lbl =
                            locale === "en"
                              ? opt.labelEn
                              : locale === "pt"
                                ? opt.labelPt
                                : opt.labelEs;
                          return (
                            <button
                              key={`${entry.innKey}-dur-${opt.days ?? "ongoing"}`}
                              type="button"
                              aria-pressed={isSelected}
                              onClick={() =>
                                handleDurationChange(entry.rowKey, opt.days, opt.textEs)
                              }
                              className={`rounded-lg px-2 py-1 text-[10px] font-bold transition ${
                                isSelected
                                  ? "bg-teal-800 text-white shadow-2xs"
                                  : "border border-slate-200 bg-white text-slate-600 hover:border-teal-300 hover:text-teal-950"
                              }`}
                            >
                              {lbl}
                            </button>
                          );
                        })}
                      </div>

                      <div className="flex items-center gap-1.5 text-[11px]">
                        <label className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2 py-0.5">
                          <span className="text-[10px] font-semibold text-slate-500">
                            {t("Exacto:", "Exact:", "Exato:")}
                          </span>
                          <input
                            type="number"
                            min={1}
                            max={365}
                            value={entry.row.duration_days ?? ""}
                            placeholder="∞"
                            aria-label={`${t("Duración en días para", "Duration in days for", "Duração em dias para")} ${entry.drugInnEs}`}
                            onChange={(ev) => {
                              const raw = ev.target.value.trim();
                              if (!raw) {
                                handleDurationChange(entry.rowKey, null);
                              } else {
                                handleDurationChange(entry.rowKey, Number(raw));
                              }
                            }}
                            className="w-12 bg-transparent text-center font-mono-code text-xs font-bold text-slate-900 focus:outline-none"
                          />
                          <span className="text-[10px] font-semibold text-slate-500">
                            {t("días", "days", "dias")}
                          </span>
                        </label>
                        {entry.row.duration_days && (
                          <span className="text-[10px] font-semibold text-teal-900">
                            → {computeEndDateLabel(effectiveConfig.startDateIso, entry.row.duration_days)}
                          </span>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* 4. Honest Dual Activation Strip: Native Locked-Screen Calendar (.ics/Google) vs Live In-App Web Reminders */}
          <div className="grid gap-3 md:grid-cols-2">
            {/* Column A: Guaranteed Locked-Screen Alarms (Phone Calendar .ics / Google Calendar) */}
            <div className="space-y-2.5 rounded-xl border border-teal-200 bg-teal-50/45 p-3.5 text-xs">
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 font-extrabold text-teal-950">
                  <CalendarPlus className="h-4 w-4 text-teal-800" aria-hidden="true" />
                  {t("Alarmas con pantalla bloqueada (Recomendado)", "Locked-screen phone alarms (Recommended)", "Alarmes com tela bloqueada (Recomendado)")}
                </span>
                <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-900">
                  iPhone · Android · Watch
                </span>
              </div>
              <p className="text-[11px] leading-relaxed text-slate-700">
                {t(
                  "Los navegadores bloquean las alarmas web cuando apagas la pantalla. Guardar tus horarios ajustados en tu calendario nativo (.ics o Google Calendar) garantiza que suenen siempre, incluso sin internet y con 0 % PHI.",
                  "Web browsers suspend timers when your phone screen locks. Saving these customized times to your native phone calendar (.ics or Google Calendar) guarantees reliable offline alarms with Zero-PHI.",
                  "Navegadores pausam alarmes web com a tela bloqueada. Salvar seus horários ajustados na agenda do celular (.ics ou Google Agenda) garante que toquem sempre, offline e com 0% PHI.",
                )}
              </p>

              <div className="flex flex-wrap gap-2 text-[11px]">
                <label className="inline-flex cursor-pointer items-center gap-1.5 font-semibold text-slate-800">
                  <input
                    type="checkbox"
                    checked={alarmPrefs.leadMinutes === 10}
                    onChange={(e) =>
                      onChangeAlarmPrefs({
                        ...alarmPrefs,
                        leadMinutes: e.target.checked ? 10 : 0,
                      })
                    }
                    className="h-3.5 w-3.5 rounded border-slate-400 text-teal-800"
                  />
                  {t("Aviso 10 min antes + hora exacta", "10-min advance alert + exact time", "Aviso 10 min antes + hora exata")}
                </label>
                <label className="inline-flex cursor-pointer items-center gap-1.5 font-semibold text-slate-800">
                  <input
                    type="checkbox"
                    checked={alarmPrefs.groupedBySlot}
                    onChange={(e) =>
                      onChangeAlarmPrefs({ ...alarmPrefs, groupedBySlot: e.target.checked })
                    }
                    className="h-3.5 w-3.5 rounded border-slate-400 text-teal-800"
                  />
                  {t("Agrupar misma hora", "Group same clock time", "Agrupar mesmo horário")}
                </label>
                <label className="inline-flex cursor-pointer items-center gap-1.5 font-semibold text-slate-800">
                  <input
                    type="checkbox"
                    checked={alarmPrefs.discreetMode}
                    onChange={(e) =>
                      onChangeAlarmPrefs({ ...alarmPrefs, discreetMode: e.target.checked })
                    }
                    className="h-3.5 w-3.5 rounded border-slate-400 text-teal-800"
                  />
                  <EyeOff className="h-3 w-3 text-slate-600" aria-hidden="true" />
                  {t("Modo discreto (oculta nombres)", "Discreet mode (hide names)", "Modo discreto (oculta nomes)")}
                </label>
              </div>

              <div className="flex flex-wrap gap-2 pt-1">
                {platform === "android" || iosNonSafari ? (
                  <>
                    <button
                      type="button"
                      disabled={activeCount === 0 || isSafetyHoldActive}
                      onClick={() => {
                        setDirectCalendarTab("google");
                        setShowGcalLinks((v) => !v);
                      }}
                      className="inline-flex min-h-[38px] items-center gap-1.5 rounded-xl bg-teal-800 px-3.5 py-2 text-xs font-bold text-white shadow-2xs transition hover:bg-teal-900 disabled:opacity-40"
                    >
                      <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                      {t("Google / Outlook directo (1 toque · sin archivo)", "Direct Google / Outlook (1 tap · no file)", "Google / Outlook direto (1 toque · sem arquivo)")}
                    </button>
                    <button
                      type="button"
                      disabled={activeCount === 0 || isSafetyHoldActive}
                      onClick={() => void handleExportIcs()}
                      className="inline-flex min-h-[38px] items-center gap-1.5 rounded-xl border border-teal-300 bg-white px-3 py-2 text-xs font-bold text-teal-950 transition hover:bg-teal-50 disabled:opacity-40"
                    >
                      <CalendarPlus className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                      {t("Descargar archivo .ics", "Download .ics file", "Baixar arquivo .ics")}
                    </button>
                  </>
                ) : (
                  <>
                    <button
                      type="button"
                      disabled={activeCount === 0 || isSafetyHoldActive}
                      onClick={() => void handleExportIcs()}
                      className="inline-flex min-h-[38px] items-center gap-1.5 rounded-xl bg-teal-800 px-3.5 py-2 text-xs font-bold text-white shadow-2xs transition hover:bg-teal-900 disabled:opacity-40"
                    >
                      <CalendarPlus className="h-3.5 w-3.5" aria-hidden="true" />
                      {t("Exportar alarmas (.ics · Safari / PC)", "Export alarms (.ics · Safari / PC)", "Exportar alarmes (.ics · Safari / PC)")}
                    </button>
                    <button
                      type="button"
                      disabled={activeCount === 0 || isSafetyHoldActive}
                      onClick={() => {
                        setDirectCalendarTab("google");
                        setShowGcalLinks((v) => !v);
                      }}
                      className="inline-flex min-h-[38px] items-center gap-1.5 rounded-xl border border-teal-300 bg-white px-3 py-2 text-xs font-bold text-teal-950 transition hover:bg-teal-50 disabled:opacity-40"
                    >
                      <ExternalLink className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                      {t("Google / Outlook (1 clic · sin archivo)", "Google / Outlook (1 click · no file)", "Google / Outlook (1 clique · sem arquivo)")}
                    </button>
                  </>
                )}
                <button
                  type="button"
                  disabled={activeCount === 0 || isSafetyHoldActive}
                  onClick={() => void handleCopyChecklist()}
                  className="inline-flex min-h-[36px] items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-[11px] font-bold text-slate-800 transition hover:border-teal-400 hover:bg-teal-50/70 disabled:opacity-40"
                >
                  {copiedChecklist ? (
                    <>
                      <Check className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                      {t("Lista copiada ✓", "List copied ✓", "Lista copiada ✓")}
                    </>
                  ) : (
                    <>
                      <Copy className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                      {t("Copiar para Recordatorios / Reloj", "Copy for Reminders / Clock", "Copiar para Lembretes / Relógio")}
                    </>
                  )}
                </button>
                <button
                  type="button"
                  aria-expanded={showImportGuide}
                  onClick={() => setShowImportGuide((v) => !v)}
                  className="inline-flex min-h-[36px] items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-[11px] font-bold text-slate-800 transition hover:border-teal-400 hover:bg-teal-50/70"
                >
                  <BookOpen className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                  {showImportGuide
                    ? t("Ocultar tutorial .ics", "Hide .ics tutorial", "Ocultar tutorial .ics")
                    : t("¿Cómo agregarlo a mi calendario? (Tutorial)", "How do I load the .ics file? (Tutorial)", "Como adicionar à minha agenda? (Tutorial)")}
                </button>
              </div>

              {showGcalLinks && (gcalLinks.length > 0 || outlookLinks.length > 0) && (
                <div className="space-y-2 rounded-lg border border-teal-200 bg-white p-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-1.5">
                    <div className="inline-flex rounded-lg bg-slate-100 p-0.5 text-[10.5px] font-bold">
                      <button
                        type="button"
                        onClick={() => setDirectCalendarTab("google")}
                        className={`rounded-md px-2.5 py-1 transition ${
                          directCalendarTab === "google"
                            ? "bg-teal-800 text-white"
                            : "text-slate-700 hover:text-teal-900"
                        }`}
                      >
                        Google Calendar
                      </button>
                      <button
                        type="button"
                        onClick={() => setDirectCalendarTab("outlook")}
                        className={`rounded-md px-2.5 py-1 transition ${
                          directCalendarTab === "outlook"
                            ? "bg-teal-800 text-white"
                            : "text-slate-700 hover:text-teal-900"
                        }`}
                      >
                        Outlook Calendar
                      </button>
                    </div>
                    <span className="text-[10px] text-slate-500">
                      {t("Sin descargar archivos · 1 toque", "Zero file downloads · 1 tap", "Sem baixar arquivos · 1 toque")}
                    </span>
                  </div>
                  <div className="space-y-1">
                    {(directCalendarTab === "outlook" ? outlookLinks : gcalLinks).map((lnk) => (
                      <a
                        key={lnk.id}
                        href={lnk.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center justify-between gap-2 rounded-md px-2 py-1.5 text-[11px] font-semibold text-teal-900 hover:bg-teal-50"
                      >
                        <span className="truncate">{lnk.label_es}</span>
                        <span className="inline-flex shrink-0 items-center gap-1.5 font-mono-code text-[10px] text-slate-600">
                          {lnk.duration_es && (
                            <span className="rounded bg-amber-50 px-1.5 py-0.5 font-sans font-semibold text-amber-950 ring-1 ring-amber-200">
                              {lnk.duration_es}
                            </span>
                          )}
                          {lnk.time_es}
                          <ExternalLink className="h-3 w-3" aria-hidden="true" />
                        </span>
                      </a>
                    ))}
                  </div>
                </div>
              )}

              {showImportGuide && (
                <CalendarImportGuide
                  justDownloadedCount={lastExportCount}
                  onOpenDirectGoogleCalendar={() => {
                    setDirectCalendarTab("google");
                    setShowGcalLinks(true);
                  }}
                  onOpenDirectOutlookCalendar={() => {
                    setDirectCalendarTab("outlook");
                    setShowGcalLinks(true);
                  }}
                  onCopyChecklist={() => void handleCopyChecklist()}
                  copiedChecklist={copiedChecklist}
                  onClose={() => setShowImportGuide(false)}
                />
              )}
            </div>

            {/* Column B: Live In-App Foreground Web Alarms */}
            <div className="space-y-2.5 rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 text-xs">
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 font-extrabold text-slate-900">
                  {alarmPrefs.inAppAlarmsEnabled ? (
                    <BellRing className="h-4 w-4 text-teal-700" aria-hidden="true" />
                  ) : (
                    <BellOff className="h-4 w-4 text-slate-500" aria-hidden="true" />
                  )}
                  {IS_NATIVE_SHELL
                    ? t("Alarmas locales con pantalla bloqueada (App)", "Locked-screen phone alarms (Native App)", "Alarmes locais com tela bloqueada (App)")
                    : t("Avisos en vivo en esta pestaña (Web)", "Live in-app alerts while open (Web)", "Avisos ao vivo nesta aba (Web)")}
                </span>
                <button
                  type="button"
                  role="switch"
                  aria-checked={alarmPrefs.inAppAlarmsEnabled}
                  onClick={() => void handleToggleInAppAlarms(!alarmPrefs.inAppAlarmsEnabled)}
                  className={`inline-flex h-6 w-11 shrink-0 items-center rounded-full p-0.5 transition ${
                    alarmPrefs.inAppAlarmsEnabled ? "bg-teal-700 justify-end" : "bg-slate-300 justify-start"
                  }`}
                >
                  <span className="h-5 w-5 rounded-full bg-white shadow-xs" />
                </button>
              </div>
              <p className="text-[11px] leading-relaxed text-slate-600">
                {IS_NATIVE_SHELL
                  ? t(
                      "Programación atómica 100 % local en tu teléfono: las notificaciones suenan incluso con pantalla bloqueada y sin internet (iOS Time-Sensitive / Android Exact Alarm · 0 % PHI), sincronizadas con tus tomas y cambios de receta.",
                      "100% local atomic scheduling on your phone: alerts ring even with the screen locked and offline (iOS Time-Sensitive / Android Exact Alarm · Zero-PHI), synced with your dose checkmarks and regimen changes.",
                      "Agendamento atômico 100% local no seu celular: os alertas tocam mesmo com a tela bloqueada e offline (iOS Time-Sensitive / Android Exact Alarm · 0% PHI), sincronizados com suas doses.",
                    )
                  : t(
                      "Mientras tengas Pascal abierto en el computador o celular, sonará un tono suave y aparecerá un aviso para marcar «Tomada ✓» o posponer 10 min. (En la futura app nativa iOS/Android, este mismo ajuste sonará también con pantalla bloqueada).",
                      "While Pascal stays open on desktop or mobile, a gentle chime and alert banner lets you mark 'Taken ✓' or snooze 10 min. (In our upcoming native iOS/Android app, this exact switch will ring on locked screens too.)",
                      "Enquanto o Pascal estiver aberto, tocará um som suave com opção de marcar «Tomado ✓» ou adiar 10 min. (No futuro app nativo iOS/Android, este mesmo botão tocará com a tela bloqueada.)",
                    )}
              </p>

              {IS_NATIVE_SHELL && exactAlarmState === "needs_settings" && (
                <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-[11px] text-amber-950">
                  <span className="font-semibold">
                    {t(
                      "Android 14+: activa «Alarmas y recordatorios exactos» para garantizar la hora exacta con pantalla bloqueada.",
                      "Android 14+: enable 'Alarms & reminders' in system settings for exact-minute locked-screen alerts.",
                      "Android 14+: ative 'Alarmes e lembretes' nas configurações para garantir alertas na hora exata.",
                    )}
                  </span>
                  <button
                    type="button"
                    onClick={() => void openNativeAlarmExactSettings().then(setExactAlarmState)}
                    className="rounded-lg bg-amber-800 px-2.5 py-1 text-[11px] font-bold text-white hover:bg-amber-900"
                  >
                    {t("Abrir ajustes", "Open settings", "Abrir ajustes")}
                  </button>
                </div>
              )}

              <div className="flex flex-wrap items-center gap-2.5 text-[11px]">
                <label className="inline-flex cursor-pointer items-center gap-1.5 font-semibold text-slate-800">
                  <input
                    type="checkbox"
                    checked={alarmPrefs.soundEnabled}
                    onChange={(e) =>
                      onChangeAlarmPrefs({ ...alarmPrefs, soundEnabled: e.target.checked })
                    }
                    className="h-3.5 w-3.5 rounded border-slate-400 text-teal-800"
                  />
                  {t("Sonido suave", "Gentle chime", "Som suave")}
                </label>
                <label className="inline-flex cursor-pointer items-center gap-1.5 font-semibold text-slate-800">
                  <input
                    type="checkbox"
                    checked={alarmPrefs.vibrationEnabled}
                    onChange={(e) =>
                      onChangeAlarmPrefs({ ...alarmPrefs, vibrationEnabled: e.target.checked })
                    }
                    className="h-3.5 w-3.5 rounded border-slate-400 text-teal-800"
                  />
                  {t("Vibración", "Vibrate", "Vibração")}
                </label>
                <button
                  type="button"
                  onClick={() => {
                    playGentleAlarmChime();
                    if (alarmPrefs.vibrationEnabled) triggerDeviceVibrate();
                  }}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-bold text-slate-800 hover:bg-slate-100"
                >
                  <Volume2 className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                  {t("Probar sonido", "Test sound", "Testar som")}
                </button>
              </div>

              {permState === "denied" && (
                <p className="text-[10.5px] font-medium text-amber-900">
                  {t(
                    "Notificaciones del navegador bloqueadas: las alertas igual aparecerán dentro de Pascal y puedes usar el calendario .ics.",
                    "Browser notifications are blocked: alerts will still appear inside Pascal and you can use .ics calendar sync.",
                    "Notificações do navegador bloqueadas: os avisos ainda aparecem no Pascal e você pode usar a agenda .ics.",
                  )}
                </p>
              )}

              <p className="flex items-center gap-1 text-[10px] text-slate-500">
                <Lock className="h-3 w-3 shrink-0 text-teal-700" aria-hidden="true" />
                {t(
                  "100 % local en tu dispositivo · sin cuentas ni servidores push.",
                  "100% local on your device · zero accounts or push servers.",
                  "100% local no seu aparelho · sem contas nem servidores push.",
                )}
              </p>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
