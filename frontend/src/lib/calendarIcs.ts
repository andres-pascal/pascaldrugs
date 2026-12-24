import {
  buildDefaultPrintableScheduleConfig,
  parseDoseLinesForRow,
  resolveScheduleRow,
} from "./schedulePrintUtils";
import { SITE_URL } from "./brand";
import { formatProfileClinicalMarkersEs, type DailyTakenDoseMap } from "./mobileUtils";
import { formatNumberClean, WEEKDAY_FULL_ES } from "./posologySafety";
import type {
  AgreedActionPlan,
  AnalyzeResponse,
  DailySchedulePlan,
  PrintableScheduleConfig,
  ProClinicBranding,
  ScheduleSlotId,
} from "./types";

function parseLocalIsoDate(isoDate: string): Date {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(isoDate.trim());
  if (m) {
    return new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]), 9, 0, 0);
  }
  const fallback = new Date();
  return new Date(fallback.getFullYear(), fallback.getMonth(), fallback.getDate(), 9, 0, 0);
}

export function addDaysToIso(isoDate: string, days: number): Date {
  const d = parseLocalIsoDate(isoDate);
  d.setDate(d.getDate() + Math.max(1, Math.round(days)));
  return d;
}

export function formatResumeDateEs(isoDate: string, days: number): string {
  const target = addDaysToIso(isoDate, days);
  return target.toLocaleDateString("es-ES", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function toIcsDateValue(d: Date): string {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}${m}${day}`;
}

function toIcsLocalDateTime(d: Date, hour: number, minute: number): string {
  const hh = String(Math.max(0, Math.min(23, hour))).padStart(2, "0");
  const mm = String(Math.max(0, Math.min(59, minute))).padStart(2, "0");
  return `${toIcsDateValue(d)}T${hh}${mm}00`;
}

function escapeIcsText(raw: string): string {
  return raw
    .replace(/\\/g, "\\\\")
    .replace(/\r?\n/g, "\\n")
    .replace(/,/g, "\\,")
    .replace(/;/g, "\\;");
}

function triggerIcsDownload(icsBody: string, filename: string): void {
  const blob = new Blob([icsBody], { type: "text/calendar;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  setTimeout(() => URL.revokeObjectURL(url), 20_000);
}

const WEEKDAY_ES_TO_ICS: Record<string, string> = {
  lunes: "MO",
  martes: "TU",
  miércoles: "WE",
  miercoles: "WE",
  jueves: "TH",
  viernes: "FR",
  sábado: "SA",
  sabado: "SA",
  domingo: "SU",
};

function parseHourMinute(raw: string): { hour: number; minute: number } {
  const m = /(\d{1,2}):(\d{2})/.exec(raw);
  if (m) {
    return { hour: Number(m[1]) % 24, minute: Number(m[2]) % 60 };
  }
  return { hour: 9, minute: 0 };
}

/** Build a strictly local, zero-PII RFC 5545 .ics calendar payload for agreed posology, paused meds & labs. */
export function buildPlanIcsString(plan: AgreedActionPlan): string | null {
  const stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
  const baseDate = plan.created_date_iso || new Date().toISOString().slice(0, 10);
  const startDate = parseLocalIsoDate(baseDate);
  const events: string[] = [];
  const resumedKeys = new Set<string>();

  const FREQ_TIMES: Record<string, Array<{ hour: number; minute: number }>> = {
    q24h_fasting: [{ hour: 7, minute: 0 }],
    q24h_am: [{ hour: 8, minute: 30 }],
    q24h_pm: [{ hour: 21, minute: 30 }],
    q12h: [
      { hour: 8, minute: 0 },
      { hour: 20, minute: 0 },
    ],
    q8h: [
      { hour: 7, minute: 0 },
      { hour: 15, minute: 0 },
      { hour: 23, minute: 0 },
    ],
    q6h: [
      { hour: 6, minute: 0 },
      { hour: 12, minute: 0 },
      { hour: 18, minute: 0 },
      { hour: 23, minute: 55 },
    ],
    q48h: [{ hour: 8, minute: 30 }],
    q72h: [{ hour: 8, minute: 30 }],
    specific_weekdays: [{ hour: 8, minute: 30 }],
    weekly: [{ hour: 9, minute: 0 }],
    q14d: [{ hour: 9, minute: 0 }],
    monthly: [{ hour: 9, minute: 0 }],
    q6m: [{ hour: 9, minute: 0 }],
    patch_q72h: [{ hour: 9, minute: 0 }],
    patch_q7d: [{ hour: 9, minute: 0 }],
    non_mtx_days: [{ hour: 9, minute: 0 }],
    single_dose: [{ hour: 9, minute: 0 }],
  };
  const WD_TO_ICS: Record<string, string> = {
    L: "MO",
    M: "TU",
    X: "WE",
    J: "TH",
    V: "FR",
    S: "SA",
    D: "SU",
  };
  const ALL_ICS_DAYS = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"];
  const mtxPos = (plan.posologies || []).find(
    (item) =>
      (item.drug_inn_en.toLowerCase() === "methotrexate" ||
        item.drug_display_es.toLowerCase().includes("metotrexato")) &&
      item.status !== "stop",
  );
  const mtxIcsDay = (mtxPos?.weekly_day && WD_TO_ICS[mtxPos.weekly_day]) || "MO";

  // 1. Recurring timed reminders from Agreed Posologies (active scheduled drugs, excluding PRN/stop/pause)
  (plan.posologies || []).forEach((p, idx) => {
    if (p.status === "pause" && p.resume_days && p.resume_days > 0) {
      const k = p.drug_display_es.trim().toLowerCase();
      if (!resumedKeys.has(k)) {
        resumedKeys.add(k);
        const start = addDaysToIso(baseDate, p.resume_days);
        const end = new Date(start.getFullYear(), start.getMonth(), start.getDate() + 1);
        events.push(
          [
            "BEGIN:VEVENT",
            `UID:pascal-pos-resume-${idx}-${toIcsDateValue(start)}@pascal.local`,
            `DTSTAMP:${stamp}`,
            `DTSTART;VALUE=DATE:${toIcsDateValue(start)}`,
            `DTEND;VALUE=DATE:${toIcsDateValue(end)}`,
            `SUMMARY:${escapeIcsText(`Reanudar ${p.drug_display_es} (plan acordado)`)}`,
            `DESCRIPTION:${escapeIcsText("Recordatorio de reanudación generado localmente por Concomitant Pascal (0 % PHI). Confirmar ante cualquier duda.")}`,
            "END:VEVENT",
          ].join("\r\n"),
        );
      }
      return;
    }

    if (p.status === "stop" || !p.frequency_code || p.frequency_code === "prn") return;
    const TOD_TIMES: Record<string, { hour: number; minute: number }> = {
      fasting: { hour: 7, minute: 0 },
      am: { hour: 8, minute: 30 },
      midday: { hour: 13, minute: 0 },
      pm: { hour: 21, minute: 30 },
    };
    const baseTimes = FREQ_TIMES[p.frequency_code];
    if (!baseTimes || baseTimes.length === 0) return;
    const times =
      baseTimes.length === 1 && p.time_of_day && TOD_TIMES[p.time_of_day]
        ? [TOD_TIMES[p.time_of_day]]
        : baseTimes;

    const doseStr =
      typeof p.dose_value === "number" && p.dose_value > 0
        ? `${formatNumberClean(p.dose_value)} ${p.dose_unit || "mg"}`
        : "";
    const concStr =
      p.conc_mg && p.conc_ml
        ? ` (frasco ${formatNumberClean(p.conc_mg)} mg/${formatNumberClean(p.conc_ml)} mL)`
        : "";
    const isLiquid =
      p.dose_unit === "mL" || p.dose_unit === "gotas" || Boolean(p.conc_mg && p.conc_ml);
    const extraSafety =
      p.frequency_code === "weekly"
        ? ` SOLO 1 VEZ POR SEMANA (${p.weekly_day ? WEEKDAY_FULL_ES[p.weekly_day] : "día fijo"}) — NO tomar a diario.`
        : isLiquid
          ? " Medir SIEMPRE con jeringa oral graduada en mL (nunca cuchara de cocina)."
          : "";
    const durNote = p.duration_days ? ` Duración: ${p.duration_days} días.` : "";
    const customNote = p.timing_note_es ? ` ${p.timing_note_es}.` : "";

    let rrule = "";
    let eventStartDate = startDate;
    if (p.frequency_code === "weekly" || p.frequency_code === "patch_q7d") {
      const targetIcsDay = p.weekly_day && WD_TO_ICS[p.weekly_day] ? WD_TO_ICS[p.weekly_day] : null;
      if (targetIcsDay) {
        eventStartDate = alignStartDateToByDays(startDate, [targetIcsDay]);
      }
      const byDay = targetIcsDay ? `;BYDAY=${targetIcsDay}` : "";
      const weeks = p.duration_days ? `;COUNT=${Math.max(1, Math.ceil(p.duration_days / 7))}` : "";
      rrule = `RRULE:FREQ=WEEKLY${byDay}${weeks}`;
    } else if (p.frequency_code === "non_mtx_days") {
      // Strictly EXCLUDE the Methotrexate weekday (6 non-MTX days/week, NEVER daily!) and align DTSTART!
      const allowedList = ALL_ICS_DAYS.filter((d) => d !== mtxIcsDay);
      eventStartDate = alignStartDateToByDays(startDate, allowedList);
      const allowedDays = allowedList.join(",");
      const cnt = p.duration_days ? `;COUNT=${Math.max(1, Math.round((p.duration_days * 6) / 7))}` : "";
      rrule = `RRULE:FREQ=WEEKLY;BYDAY=${allowedDays}${cnt}`;
    } else if (p.frequency_code === "specific_weekdays") {
      const targetDays = (p.weekdays || [])
        .map((d) => WD_TO_ICS[d])
        .filter((d): d is string => Boolean(d));
      const daysList = targetDays.length > 0 ? targetDays : ["MO", "WE", "FR"];
      eventStartDate = alignStartDateToByDays(startDate, daysList);
      const cnt = p.duration_days
        ? `;COUNT=${Math.max(1, Math.round((p.duration_days * daysList.length) / 7))}`
        : "";
      rrule = `RRULE:FREQ=WEEKLY;BYDAY=${daysList.join(",")}${cnt}`;
    } else if (p.frequency_code === "q72h" || p.frequency_code === "patch_q72h") {
      const cnt = p.duration_days ? `;COUNT=${Math.max(1, Math.ceil(p.duration_days / 3))}` : "";
      rrule = `RRULE:FREQ=DAILY;INTERVAL=3${cnt}`;
    } else if (p.frequency_code === "q14d") {
      rrule = "RRULE:FREQ=WEEKLY;INTERVAL=2";
    } else if (p.frequency_code === "monthly") {
      rrule = "RRULE:FREQ=MONTHLY";
    } else if (p.frequency_code === "q6m") {
      rrule = "RRULE:FREQ=MONTHLY;INTERVAL=6";
    } else if (p.frequency_code === "q48h") {
      const cnt = p.duration_days ? `;COUNT=${Math.max(1, Math.ceil(p.duration_days / 2))}` : "";
      rrule = `RRULE:FREQ=DAILY;INTERVAL=2${cnt}`;
    } else if (p.frequency_code !== "single_dose") {
      const cnt = p.duration_days ? `;COUNT=${Math.max(1, p.duration_days)}` : "";
      rrule = `RRULE:FREQ=DAILY${cnt}`;
    }

    times.forEach((tm, tIdx) => {
      const endMinTotal = tm.hour * 60 + tm.minute + 15;
      const endDate =
        endMinTotal >= 1440
          ? new Date(eventStartDate.getFullYear(), eventStartDate.getMonth(), eventStartDate.getDate() + 1)
          : eventStartDate;
      const endHour = Math.floor(endMinTotal / 60) % 24;
      const endMinute = endMinTotal % 60;
      const dtStart = toIcsLocalDateTime(eventStartDate, tm.hour, tm.minute);
      const dtEnd = toIcsLocalDateTime(endDate, endHour, endMinute);
      const summary = `Tomar ${p.drug_display_es}${doseStr ? ` ${doseStr}` : ""}${concStr}`;
      const desc = `Plan acordado en consulta (Concomitant Pascal · 0 % PHI).${extraSafety}${durNote}${customNote} No reemplaza la receta médica oficial vigente.`;
      events.push(
        [
          "BEGIN:VEVENT",
          `UID:pascal-pos-${idx}-${tIdx}-${toIcsDateValue(startDate)}@pascal.local`,
          `DTSTAMP:${stamp}`,
          `DTSTART:${dtStart}`,
          `DTEND:${dtEnd}`,
          ...(rrule ? [rrule] : []),
          `SUMMARY:${escapeIcsText(summary)}`,
          `DESCRIPTION:${escapeIcsText(desc)}`,
          "BEGIN:VALARM",
          "TRIGGER:PT0M",
          "ACTION:DISPLAY",
          `DESCRIPTION:${escapeIcsText(summary)}`,
          "END:VALARM",
          "END:VEVENT",
        ].join("\r\n"),
      );
    });
  });

  plan.decisions.forEach((dec, idx) => {
    if (dec.resume_days && dec.resume_days > 0) {
      const k = dec.target_drug_es.trim().toLowerCase();
      if (resumedKeys.has(k)) return;
      resumedKeys.add(k);
      const start = addDaysToIso(baseDate, dec.resume_days);
      const end = new Date(start.getFullYear(), start.getMonth(), start.getDate() + 1);
      const summary = `Reanudar ${dec.target_drug_es} (plan acordado)`;
      const basisNote = dec.evidence_basis_es ? ` Respaldo clínico: ${dec.evidence_basis_es}.` : "";
      const desc = `${dec.label_es}.${basisNote} Recordatorio generado localmente por Pascal (sin datos personales). Confirmar siempre ante cualquier duda médica.`;
      events.push(
        [
          "BEGIN:VEVENT",
          `UID:pascal-resume-${idx}-${toIcsDateValue(start)}@pascal.local`,
          `DTSTAMP:${stamp}`,
          `DTSTART;VALUE=DATE:${toIcsDateValue(start)}`,
          `DTEND;VALUE=DATE:${toIcsDateValue(end)}`,
          `SUMMARY:${escapeIcsText(summary)}`,
          `DESCRIPTION:${escapeIcsText(desc)}`,
          "END:VEVENT",
        ].join("\r\n"),
      );
    }
  });

  if (plan.follow_up_labs.length > 0) {
    const daysAhead = plan.follow_up_days && plan.follow_up_days > 0 ? plan.follow_up_days : 7;
    const start = addDaysToIso(baseDate, daysAhead);
    const end = new Date(start.getFullYear(), start.getMonth(), start.getDate() + 1);
    const summary = `Control / exámenes acordados: ${plan.follow_up_labs.slice(0, 2).join(", ")}`;
    const desc = `Exámenes pendientes: ${plan.follow_up_labs.join("; ")}.${
      plan.clinician_note_es.trim() ? ` Nota: ${plan.clinician_note_es.trim()}` : ""
    }`;
    events.push(
      [
        "BEGIN:VEVENT",
        `UID:pascal-labs-${toIcsDateValue(start)}@pascal.local`,
        `DTSTAMP:${stamp}`,
        `DTSTART;VALUE=DATE:${toIcsDateValue(start)}`,
        `DTEND;VALUE=DATE:${toIcsDateValue(end)}`,
        `SUMMARY:${escapeIcsText(summary)}`,
        `DESCRIPTION:${escapeIcsText(desc)}`,
        "END:VEVENT",
      ].join("\r\n"),
    );
  }

  if (events.length === 0) return null;

  return [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Concomitant Pascal//Recordatorio Local//ES",
    "CALSCALE:GREGORIAN",
    ...events,
    "END:VCALENDAR",
    "",
  ].join("\r\n");
}

/** Generate and download a strictly local, zero-PII RFC 5545 .ics calendar file for agreed posology, paused meds & labs. */
export function downloadPlanIcs(plan: AgreedActionPlan): void {
  const icsBody = buildPlanIcsString(plan);
  if (!icsBody) return;
  triggerIcsDownload(icsBody, "pascal-recordatorio-plan.ics");
}

const ICS_BYDAY_TO_JS_DAY: Record<string, number> = {
  SU: 0,
  MO: 1,
  TU: 2,
  WE: 3,
  TH: 4,
  FR: 5,
  SA: 6,
};

/** Snap DTSTART to the first date on/after baseDate whose weekday is in `bydays` (eliminates Day-1 phantom weekly events!). */
function alignStartDateToByDays(baseDate: Date, bydays: string[]): Date {
  if (bydays.length === 0) return baseDate;
  const targetJsDays = new Set(
    bydays.map((d) => ICS_BYDAY_TO_JS_DAY[d.toUpperCase()]).filter((n) => n !== undefined),
  );
  if (targetJsDays.size === 0) return baseDate;
  const copy = new Date(baseDate.getFullYear(), baseDate.getMonth(), baseDate.getDate(), 9, 0, 0);
  for (let offset = 0; offset < 7; offset += 1) {
    if (targetJsDays.has(copy.getDay())) return copy;
    copy.setDate(copy.getDate() + 1);
  }
  return baseDate;
}

function buildValarmLines(alarmNowText: string, leadMinutes: 0 | 10): string[] {
  const lines: string[] = [];
  if (leadMinutes > 0) {
    lines.push(
      "BEGIN:VALARM",
      `TRIGGER:-PT${leadMinutes}M`,
      "ACTION:DISPLAY",
      `DESCRIPTION:${escapeIcsText(`En ${leadMinutes} min: ${alarmNowText}`)}`,
      "END:VALARM",
    );
  }
  lines.push(
    "BEGIN:VALARM",
    "TRIGGER:PT0M",
    "ACTION:DISPLAY",
    `DESCRIPTION:${escapeIcsText(alarmNowText)}`,
    "END:VALARM",
  );
  return lines;
}

export interface PillboxIcsBuildOptions {
  discreetMode?: boolean;
  groupedBySlot?: boolean;
  leadMinutes?: 0 | 10;
  enabledDrugKeys?: Set<string> | null;
}

/** Pure RFC 5545 .ics builder for Pillbox & Summary alarms (0% PHI, supports -PT10M + PT0M VALARM, weekly HH:MM & DTSTART alignment). */
export function buildPillboxAlarmsIcsString(
  schedule: DailySchedulePlan,
  config?: PrintableScheduleConfig | null,
  options: PillboxIcsBuildOptions = {},
): { icsBody: string | null; eventCount: number } {
  const discreetMode = Boolean(options.discreetMode);
  const groupedBySlot = options.groupedBySlot !== false;
  const leadMinutes: 0 | 10 = options.leadMinutes === 0 ? 0 : 10;
  const enabledDrugKeys = options.enabledDrugKeys ?? null;

  const effectiveConfig = config || buildDefaultPrintableScheduleConfig(schedule);
  const stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
  const startDate = parseLocalIsoDate(
    effectiveConfig.startDateIso || new Date().toISOString().slice(0, 10),
  );
  const WEEKDAY_CODE_TO_ICS: Record<string, string> = {
    L: "MO",
    M: "TU",
    X: "WE",
    J: "TH",
    V: "FR",
    S: "SA",
    D: "SU",
  };

  interface PendingAlarm {
    groupKey: string;
    eventStartDate: Date;
    hour: number;
    minute: number;
    timeLabel: string;
    bandLabel: string;
    rrule: string;
    drugDisplay: string;
    drugKey: string;
    doseSuffix: string;
    food: string;
    rec: string;
    taper: string;
    freq: string;
    durationLine: string;
    doseIdx: number;
  }

  const pending: PendingAlarm[] = [];

  for (const slot of schedule.slots) {
    if (slot.slot_id === "prn_as_needed" || slot.slot_id === "hold_confirm") continue;

    for (const item of slot.items) {
      const innKey = item.drug_inn_en.trim().toLowerCase();
      if (enabledDrugKeys && !enabledDrugKeys.has(innKey)) continue;

      const row = resolveScheduleRow(item, slot.suggested_time_es, effectiveConfig, slot.slot_id);
      const effectiveSlot = row.slot_override || slot.slot_id;
      if (effectiveSlot === "prn_as_needed" || effectiveSlot === "hold_confirm") continue;

      const doseLines = parseDoseLinesForRow(row, effectiveSlot);
      const isWeekly = effectiveSlot === "weekly_fixed";
      const isSingle = effectiveSlot === "single_dose";
      const finiteDays = row.duration_days && row.duration_days > 0 ? row.duration_days : null;

      doseLines.forEach((dose, doseIdx) => {
        const rawTimeSource =
          isWeekly && row.weekly_time_hhmm ? row.weekly_time_hhmm : dose.suggestedTime_es;
        const { hour, minute } = parseHourMinute(rawTimeSource);
        const hhmm = `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`;
        let rrule = "";
        let eventStartDate = startDate;
        if (row.cadence_mode === "alternate_days" && !isSingle) {
          rrule = finiteDays
            ? `RRULE:FREQ=DAILY;INTERVAL=2;COUNT=${Math.max(1, Math.ceil(finiteDays / 2))}`
            : `RRULE:FREQ=DAILY;INTERVAL=2`;
        } else if (row.cadence_mode === "specific_weekdays" && row.weekdays && row.weekdays.length > 0 && !isSingle) {
          const bydays = row.weekdays
            .map((w) => WEEKDAY_CODE_TO_ICS[w.toUpperCase()])
            .filter(Boolean);
          if (bydays.length > 0) {
            eventStartDate = alignStartDateToByDays(startDate, bydays);
            rrule = finiteDays
              ? `RRULE:FREQ=WEEKLY;BYDAY=${bydays.join(",")};COUNT=${Math.max(1, Math.ceil((finiteDays / 7) * bydays.length))}`
              : `RRULE:FREQ=WEEKLY;BYDAY=${bydays.join(",")}`;
          }
        } else if (isWeekly) {
          const dayKey = (row.weekly_day_es || "Domingo").toLowerCase();
          const byday = WEEKDAY_ES_TO_ICS[dayKey] || "SU";
          eventStartDate = alignStartDateToByDays(startDate, [byday]);
          rrule = finiteDays
            ? `RRULE:FREQ=WEEKLY;BYDAY=${byday};COUNT=${Math.max(1, Math.ceil(finiteDays / 7))}`
            : `RRULE:FREQ=WEEKLY;BYDAY=${byday}`;
        } else if (!isSingle) {
          rrule = finiteDays
            ? `RRULE:FREQ=DAILY;COUNT=${Math.max(1, Math.min(365, finiteDays))}`
            : `RRULE:FREQ=DAILY`;
        }

        const bandLabel =
          hour < 7
            ? "Ayunas"
            : hour < 12
              ? "Mañana"
              : hour < 17
                ? "Mediodía"
                : hour < 21
                  ? "Tarde / Cena"
                  : "Noche";
        const dayTagForLabel =
          row.cadence_mode === "alternate_days" && !isSingle
            ? "c/2 d"
            : row.cadence_mode === "specific_weekdays" && row.weekdays && row.weekdays.length > 0 && row.weekdays.length < 7 && !isSingle
              ? row.weekdays.join("-")
              : "";
        pending.push({
          groupKey: `${toIcsDateValue(eventStartDate)}::${hhmm}::${rrule || "SINGLE"}`,
          eventStartDate,
          hour,
          minute,
          timeLabel: isWeekly
            ? `${row.weekly_day_es || "Semanal"} ${hhmm}`
            : dayTagForLabel
              ? `${dayTagForLabel} ${hhmm}`
              : hhmm,
          bandLabel,
          rrule,
          drugDisplay: `${item.drug_inn_es}${row.dose_text ? ` (${row.dose_text})` : ""}`,
          drugKey: item.drug_inn_en,
          doseSuffix: doseLines.length > 1 ? ` (${dose.label_es})` : "",
          food: row.food_instruction_es,
          rec: row.recommendation_es,
          taper: row.taper_note_es || "",
          freq: row.frequency_label_es,
          durationLine: row.duration_days
            ? `Duración del ciclo: ${row.duration_days} días (${row.duration_label_es})`
            : `Duración: ${row.duration_label_es}`,
          doseIdx,
        });
      });
    }
  }

  const events: string[] = [];

  if (groupedBySlot) {
    const groups = new Map<string, PendingAlarm[]>();
    for (const p of pending) {
      const arr = groups.get(p.groupKey) || [];
      arr.push(p);
      groups.set(p.groupKey, arr);
    }
    let gIdx = 0;
    for (const [, list] of groups.entries()) {
      gIdx += 1;
      const first = list[0];
      const endMinuteTotal = first.hour * 60 + first.minute + 15;
      const endDate =
        endMinuteTotal >= 1440
          ? new Date(
              first.eventStartDate.getFullYear(),
              first.eventStartDate.getMonth(),
              first.eventStartDate.getDate() + 1,
            )
          : first.eventStartDate;
      const endHour = Math.floor(endMinuteTotal / 60) % 24;
      const endMinute = endMinuteTotal % 60;
      const countLabel = list.length === 1 ? "1 medicamento" : `${list.length} medicamentos`;
      const summary = discreetMode
        ? `Toma ${first.bandLabel} · ${first.timeLabel} (${countLabel})`
        : list.length === 1
          ? `Tomar ${first.drugDisplay}${first.doseSuffix}`
          : `Toma ${first.bandLabel} · ${first.timeLabel} (${list.length} remedios)`;
      const descParts = discreetMode
        ? [
            `Recordatorio discreto por franja · Horario: ${first.timeLabel} (${countLabel})`,
            "Alarma privada creada localmente en Concomitant Pascal (nombres ocultos para pantalla bloqueada).",
          ]
        : [
            `Franja ${first.bandLabel} (${first.timeLabel}):`,
            ...list.map(
              (m) =>
                `• ${m.drugDisplay}${m.doseSuffix}${m.food ? ` — ${m.food}` : ""}${m.taper ? ` [${m.taper}]` : ""}`,
            ),
            "Alarma agrupada creada localmente por Concomitant Pascal (sin datos en servidor). Confirmar siempre con tu receta.",
          ];
      const alarmNow = discreetMode
        ? `Toma ${first.bandLabel} (${first.timeLabel})`
        : list.length === 1
          ? `Hora de ${first.drugDisplay}`
          : `Hora de tu franja ${first.bandLabel}: ${list.map((m) => m.drugDisplay.split(" (")[0]).join(", ")}`;

      events.push(
        [
          "BEGIN:VEVENT",
          `UID:pascal-slot-${gIdx}-${first.hour}${first.minute}-${toIcsDateValue(first.eventStartDate)}@pascal.local`,
          `DTSTAMP:${stamp}`,
          `DTSTART:${toIcsLocalDateTime(first.eventStartDate, first.hour, first.minute)}`,
          `DTEND:${toIcsLocalDateTime(endDate, endHour, endMinute)}`,
          ...(first.rrule ? [first.rrule] : []),
          `SUMMARY:${escapeIcsText(summary)}`,
          `DESCRIPTION:${escapeIcsText(descParts.join("\n"))}`,
          ...buildValarmLines(alarmNow, leadMinutes),
          "END:VEVENT",
        ].join("\r\n"),
      );
    }
  } else {
    for (const p of pending) {
      const endMinuteTotal = p.hour * 60 + p.minute + 15;
      const endDate =
        endMinuteTotal >= 1440
          ? new Date(
              p.eventStartDate.getFullYear(),
              p.eventStartDate.getMonth(),
              p.eventStartDate.getDate() + 1,
            )
          : p.eventStartDate;
      const endHour = Math.floor(endMinuteTotal / 60) % 24;
      const endMinute = endMinuteTotal % 60;
      const summary = discreetMode
        ? `Toma ${p.bandLabel} (${p.timeLabel})`
        : `Tomar ${p.drugDisplay}${p.doseSuffix}`;
      const descParts = discreetMode
        ? [
            `Recordatorio discreto · Horario: ${p.timeLabel}`,
            p.food ? `Indicación de comida: ${p.food}` : "",
            "Alarma privada creada localmente en Concomitant Pascal.",
          ].filter(Boolean)
        : [
            `Horario orientativo: ${p.timeLabel} · ${p.freq}`,
            p.taper ? `Pauta variable / descenso: ${p.taper}` : "",
            p.food ? `Comidas: ${p.food}` : "",
            p.rec ? `Indicación práctica: ${p.rec}` : "",
            p.durationLine,
            "Alarma creada localmente por Concomitant Pascal. Confirmar siempre con tu receta.",
          ].filter(Boolean);
      events.push(
        [
          "BEGIN:VEVENT",
          `UID:pascal-pillbox-${p.drugKey.replace(/[^a-z0-9]+/gi, "-")}-${p.doseIdx}-${toIcsDateValue(p.eventStartDate)}@pascal.local`,
          `DTSTAMP:${stamp}`,
          `DTSTART:${toIcsLocalDateTime(p.eventStartDate, p.hour, p.minute)}`,
          `DTEND:${toIcsLocalDateTime(endDate, endHour, endMinute)}`,
          ...(p.rrule ? [p.rrule] : []),
          `SUMMARY:${escapeIcsText(summary)}`,
          `DESCRIPTION:${escapeIcsText(descParts.join("\n"))}`,
          ...buildValarmLines(summary, leadMinutes),
          "END:VEVENT",
        ].join("\r\n"),
      );
    }
  }

  if (events.length === 0) return { icsBody: null, eventCount: 0 };

  const icsBody = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Concomitant Pascal//Pastillero Alarmas//ES",
    "CALSCALE:GREGORIAN",
    "X-WR-CALNAME:Pastillero Pascal",
    ...events,
    "END:VCALENDAR",
    "",
  ].join("\r\n");

  return { icsBody, eventCount: events.length };
}

/** Generate recurring daily/weekly medication alarm events (.ics with VALARM) directly from the Virtual Pillbox (0% PHI). */
export function downloadPillboxAlarmsIcs(
  schedule: DailySchedulePlan,
  config?: PrintableScheduleConfig | null,
  discreetMode = false,
  groupedBySlot = true,
  extraOptions?: { leadMinutes?: 0 | 10; enabledDrugKeys?: Set<string> | null },
): number {
  const { icsBody, eventCount } = buildPillboxAlarmsIcsString(schedule, config, {
    discreetMode,
    groupedBySlot,
    leadMinutes: extraOptions?.leadMinutes ?? 10,
    enabledDrugKeys: extraOptions?.enabledDrugKeys ?? null,
  });
  if (!icsBody || eventCount === 0) return 0;
  triggerIcsDownload(icsBody, "pascal-pastillero-alarmas.ics");
  return eventCount;
}

export interface GoogleCalendarAlarmLink {
  id: string;
  label_es: string;
  time_es: string;
  duration_es?: string;
  url: string;
  isChronic: boolean;
}

/** Build direct Google Calendar template links (essential on Android Chrome where .ics files do not open natively). */
export function buildGoogleCalendarAlarmLinks(
  schedule: DailySchedulePlan,
  config?: PrintableScheduleConfig | null,
  discreetMode = false,
  enabledDrugKeys?: Set<string> | null,
): GoogleCalendarAlarmLink[] {
  const effectiveConfig = config || buildDefaultPrintableScheduleConfig(schedule);
  const startDate = parseLocalIsoDate(
    effectiveConfig.startDateIso || new Date().toISOString().slice(0, 10),
  );
  const links: GoogleCalendarAlarmLink[] = [];

  for (const slot of schedule.slots) {
    if (slot.slot_id === "prn_as_needed" || slot.slot_id === "hold_confirm") continue;
    for (const item of slot.items) {
      if (enabledDrugKeys && !enabledDrugKeys.has(item.drug_inn_en.trim().toLowerCase())) continue;
      const row = resolveScheduleRow(item, slot.suggested_time_es, effectiveConfig, slot.slot_id);
      const effectiveSlot = row.slot_override || slot.slot_id;
      if (effectiveSlot === "prn_as_needed" || effectiveSlot === "hold_confirm") continue;

      const doseLines = parseDoseLinesForRow(row, effectiveSlot);
      const isWeekly = effectiveSlot === "weekly_fixed";
      const isSingle = effectiveSlot === "single_dose";
      const finiteDays = row.duration_days && row.duration_days > 0 ? row.duration_days : null;

      doseLines.forEach((dose, doseIdx) => {
        const rawTimeSource =
          isWeekly && row.weekly_time_hhmm ? row.weekly_time_hhmm : dose.suggestedTime_es;
        const { hour, minute } = parseHourMinute(rawTimeSource);
        const endTotal = hour * 60 + minute + 15;
        const endHour = Math.floor(endTotal / 60) % 24;
        const endMinute = endTotal % 60;
        const WEEKDAY_CODE_TO_GCAL: Record<string, string> = {
          L: "MO",
          M: "TU",
          X: "WE",
          J: "TH",
          V: "FR",
          S: "SA",
          D: "SU",
        };
        let recur = "";
        let eventDate = startDate;
        let gcalDayPrefix = "";
        if (row.cadence_mode === "alternate_days" && !isSingle) {
          recur = finiteDays
            ? `RRULE:FREQ=DAILY;INTERVAL=2;COUNT=${Math.max(1, Math.ceil(finiteDays / 2))}`
            : `RRULE:FREQ=DAILY;INTERVAL=2`;
          gcalDayPrefix = "c/2 d · ";
        } else if (row.cadence_mode === "specific_weekdays" && row.weekdays && row.weekdays.length > 0 && !isSingle) {
          const bydays = row.weekdays
            .map((w) => WEEKDAY_CODE_TO_GCAL[w.toUpperCase()])
            .filter(Boolean);
          if (bydays.length > 0) {
            eventDate = alignStartDateToByDays(startDate, bydays);
            recur = finiteDays
              ? `RRULE:FREQ=WEEKLY;BYDAY=${bydays.join(",")};COUNT=${Math.max(1, Math.ceil((finiteDays / 7) * bydays.length))}`
              : `RRULE:FREQ=WEEKLY;BYDAY=${bydays.join(",")}`;
            gcalDayPrefix = `${row.weekdays.join("-")} · `;
          }
        } else if (isWeekly) {
          const dayKey = (row.weekly_day_es || "Domingo").toLowerCase();
          const byday = WEEKDAY_ES_TO_ICS[dayKey] || "SU";
          eventDate = alignStartDateToByDays(startDate, [byday]);
          recur = finiteDays
            ? `RRULE:FREQ=WEEKLY;BYDAY=${byday};COUNT=${Math.max(1, Math.ceil(finiteDays / 7))}`
            : `RRULE:FREQ=WEEKLY;BYDAY=${byday}`;
          gcalDayPrefix = `${row.weekly_day_es || "Domingo"} · `;
        } else if (!isSingle) {
          recur = finiteDays
            ? `RRULE:FREQ=DAILY;COUNT=${Math.max(1, Math.min(365, finiteDays))}`
            : `RRULE:FREQ=DAILY`;
        }
        const dates = `${toIcsLocalDateTime(eventDate, hour, minute)}/${toIcsLocalDateTime(eventDate, endHour, endMinute)}`;
        const hhmmLabel = `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`;

        const doseSuffix = doseLines.length > 1 ? ` (${dose.label_es})` : "";
        const discreetBandLabel =
          hour < 7
            ? "Ayunas"
            : hour < 12
              ? "Mañana"
              : hour < 17
                ? "Mediodía"
                : hour < 21
                  ? "Tarde / Cena"
                  : "Noche";
        const text = discreetMode
          ? `Toma ${discreetBandLabel} 💊 (${dose.suggestedTime_es})`
          : `Tomar ${item.drug_inn_es}${row.dose_text ? ` ${row.dose_text}` : ""}${doseSuffix}`;
        const details = discreetMode
          ? [
              `Recordatorio discreto · Horario: ${dose.suggestedTime_es}`,
              row.food_instruction_es ? `Indicación de comida: ${row.food_instruction_es}` : "",
              "Alarma privada creada localmente con Pascal (nombres ocultos en pantalla bloqueada).",
            ]
              .filter(Boolean)
              .join("\n")
          : [
              `Horario: ${dose.suggestedTime_es} · ${row.frequency_label_es}`,
              row.food_instruction_es ? `Comidas: ${row.food_instruction_es}` : "",
              row.recommendation_es.trim() ? `Indicación: ${row.recommendation_es.trim()}` : "",
              "Creado localmente con Concomitant Pascal (0% PHI).",
            ]
              .filter(Boolean)
              .join("\n");

        const qParts = [
          "action=TEMPLATE",
          `text=${encodeURIComponent(text)}`,
          `dates=${encodeURIComponent(dates)}`,
          `details=${encodeURIComponent(details)}`,
          ...(recur ? [`recur=${encodeURIComponent(recur)}`] : []),
        ];

        links.push({
          id: `${item.drug_inn_en}-${doseIdx}`,
          label_es: discreetMode
            ? `Toma ${discreetBandLabel} 💊 (modo discreto)`
            : `${item.drug_inn_es.split(" (")[0]}${row.dose_text ? ` · ${row.dose_text}` : ""}${doseSuffix}`,
          time_es: `${gcalDayPrefix}${hhmmLabel}`,
          duration_es: isSingle
            ? "1 día"
            : finiteDays
              ? `${finiteDays} días`
              : "Continuo",
          url: `https://calendar.google.com/calendar/render?${qParts.join("&")}`,
          isChronic: !finiteDays && !isSingle,
        });
      });
    }
  }
  return links;
}

export type PillFractionCode =
  | ""
  | "1"
  | "1/2"
  | "1/3"
  | "1/4"
  | "2/3"
  | "3/4"
  | "1.5"
  | "2";

export const ALARM_DOSE_UNITS = [
  "mg",
  "mcg",
  "g",
  "mL",
  "UI",
  "gotas",
  "comp.",
  "cáps.",
  "puff",
  "parche",
] as const;

export const PILL_FRACTION_OPTIONS: Array<{
  code: PillFractionCode;
  shortEs: string;
  shortEn: string;
  shortPt: string;
  displayEs: string;
  isSplit: boolean;
  isThirds: boolean;
}> = [
  { code: "", shortEs: "Sin fracción", shortEn: "No split", shortPt: "Sem fração", displayEs: "", isSplit: false, isThirds: false },
  { code: "1", shortEs: "1 entera", shortEn: "1 whole", shortPt: "1 inteira", displayEs: "1 pastilla", isSplit: false, isThirds: false },
  { code: "1/2", shortEs: "½ pastilla", shortEn: "½ tablet", shortPt: "½ comp.", displayEs: "½ pastilla", isSplit: true, isThirds: false },
  { code: "1/3", shortEs: "⅓ pastilla", shortEn: "⅓ tablet", shortPt: "⅓ comp.", displayEs: "⅓ pastilla", isSplit: true, isThirds: true },
  { code: "1/4", shortEs: "¼ pastilla", shortEn: "¼ tablet", shortPt: "¼ comp.", displayEs: "¼ pastilla", isSplit: true, isThirds: false },
  { code: "2/3", shortEs: "⅔ pastilla", shortEn: "⅔ tablet", shortPt: "⅔ comp.", displayEs: "⅔ pastilla", isSplit: true, isThirds: true },
  { code: "1.5", shortEs: "1½ pastillas", shortEn: "1½ tablets", shortPt: "1½ comp.", displayEs: "1½ pastillas", isSplit: true, isThirds: false },
  { code: "2", shortEs: "2 pastillas", shortEn: "2 tablets", shortPt: "2 comp.", displayEs: "2 pastillas", isSplit: false, isThirds: false },
];

export function isFractionalPillCode(code: PillFractionCode): boolean {
  return Boolean(PILL_FRACTION_OPTIONS.find((o) => o.code === code)?.isSplit);
}

/** Parse a free-form `dose_text` into structured `{ amount, unit, fraction }` for clean UI editing. */
export function parseAlarmDoseText(
  rawDose: string | null | undefined,
  fallbackUnit = "mg",
): { amount: string; unit: string; fraction: PillFractionCode } {
  const clean = (rawDose || "").trim();
  const normalizedFallback = ALARM_DOSE_UNITS.includes(fallbackUnit as (typeof ALARM_DOSE_UNITS)[number])
    ? fallbackUnit
    : "mg";
  if (!clean) {
    return { amount: "", unit: normalizedFallback, fraction: "" };
  }

  let fraction: PillFractionCode = "";
  let rest = clean;

  const fracPatterns: Array<[RegExp, PillFractionCode]> = [
    [/\b(?:1\s*½|1½|1\.5|1,5)\s*(?:pastillas?|comp(?:rimidos?)?\.?|tablets?|comprimidos?)\b/i, "1.5"],
    [/(?:^|[\s·(])(?:½|1\/2)\s*(?:pastillas?|comp(?:rimidos?)?\.?|tablets?)?/i, "1/2"],
    [/(?:^|[\s·(])(?:⅓|1\/3)\s*(?:pastillas?|comp(?:rimidos?)?\.?|tablets?)?/i, "1/3"],
    [/(?:^|[\s·(])(?:¼|1\/4)\s*(?:pastillas?|comp(?:rimidos?)?\.?|tablets?)?/i, "1/4"],
    [/(?:^|[\s·(])(?:⅔|2\/3)\s*(?:pastillas?|comp(?:rimidos?)?\.?|tablets?)?/i, "2/3"],
    [/(?:^|[\s·(])(?:¾|3\/4)\s*(?:pastillas?|comp(?:rimidos?)?\.?|tablets?)?/i, "3/4"],
    [/\b2\s*(?:pastillas?|comprimidos?)\b/i, "2"],
    [/\b1\s*(?:pastilla|comprimido)\b/i, "1"],
  ];
  for (const [rx, code] of fracPatterns) {
    if (rx.test(rest)) {
      fraction = code;
      rest = rest.replace(rx, " ").replace(/[·()]/g, " ").trim();
      break;
    }
  }

  const strengthRe = /(\d+(?:[.,]\d+)?(?:\s*\/\s*\d+(?:[.,]\d+)?)?)\s*(mcg|µg|ug|mg|g|ml|ui|iu|gotas|comp\.?|cáps\.?|caps\.?|puff|parche)\b/i;
  const m = strengthRe.exec(rest);
  if (m) {
    const rawAmt = m[1].replace(/\s+/g, "");
    const rawUnit = m[2].toLowerCase();
    const mappedUnit =
      rawUnit === "µg" || rawUnit === "ug"
        ? "mcg"
        : rawUnit === "ml"
          ? "mL"
          : rawUnit === "ui" || rawUnit === "iu"
            ? "UI"
            : rawUnit.startsWith("comp")
              ? "comp."
              : rawUnit.startsWith("cáps") || rawUnit.startsWith("caps")
                ? "cáps."
                : rawUnit;
    return { amount: rawAmt, unit: mappedUnit, fraction };
  }

  // Fallback bare number
  const bareNum = /^(\d+(?:[.,]\d+)?)$/.exec(rest);
  if (bareNum) {
    return { amount: bareNum[1], unit: normalizedFallback, fraction };
  }

  return { amount: "", unit: normalizedFallback, fraction };
}

/** Compose structured dose amount, unit, and optional tablet fraction into canonical `dose_text`. */
export function composeAlarmDoseText(
  amount: string,
  unit: string,
  fraction: PillFractionCode,
): string {
  const cleanAmt = amount.trim().replace(/\s+/g, "");
  const strength = cleanAmt ? `${cleanAmt} ${unit || "mg"}` : "";
  const fracDisplay = PILL_FRACTION_OPTIONS.find((o) => o.code === fraction)?.displayEs || "";
  if (strength && fracDisplay) {
    return `${strength} · ${fracDisplay}`;
  }
  return strength || fracDisplay;
}

/** Build 1-tap Outlook Calendar web deeplinks (works on iPhone/Android/PC with zero .ics file downloads). */
export function buildOutlookCalendarAlarmLinks(
  schedule: DailySchedulePlan,
  config?: PrintableScheduleConfig | null,
  discreetMode = false,
  enabledDrugKeys?: Set<string> | null,
): GoogleCalendarAlarmLink[] {
  const effectiveConfig = config || buildDefaultPrintableScheduleConfig(schedule);
  const startDate = parseLocalIsoDate(
    effectiveConfig.startDateIso || new Date().toISOString().slice(0, 10),
  );
  const links: GoogleCalendarAlarmLink[] = [];
  const WEEKDAY_CODE_TO_ICS_LOCAL: Record<string, string> = {
    L: "MO",
    M: "TU",
    X: "WE",
    J: "TH",
    V: "FR",
    S: "SA",
    D: "SU",
  };

  for (const slot of schedule.slots) {
    if (slot.slot_id === "prn_as_needed" || slot.slot_id === "hold_confirm") continue;
    for (const item of slot.items) {
      if (enabledDrugKeys && !enabledDrugKeys.has(item.drug_inn_en.trim().toLowerCase())) continue;
      const row = resolveScheduleRow(item, slot.suggested_time_es, effectiveConfig, slot.slot_id);
      const effectiveSlot = row.slot_override || slot.slot_id;
      if (effectiveSlot === "prn_as_needed" || effectiveSlot === "hold_confirm") continue;

      const doseLines = parseDoseLinesForRow(row, effectiveSlot);
      const isWeekly = effectiveSlot === "weekly_fixed";
      const isSingle = effectiveSlot === "single_dose";
      const finiteDays = row.duration_days && row.duration_days > 0 ? row.duration_days : null;

      doseLines.forEach((dose, doseIdx) => {
        const rawTimeSource =
          isWeekly && row.weekly_time_hhmm ? row.weekly_time_hhmm : dose.suggestedTime_es;
        const { hour, minute } = parseHourMinute(rawTimeSource);
        const endTotal = hour * 60 + minute + 15;
        const endHour = Math.floor(endTotal / 60) % 24;
        const endMinute = endTotal % 60;

        let eventDate = startDate;
        let dayPrefix = "";
        if (row.cadence_mode === "alternate_days" && !isSingle) {
          dayPrefix = "c/2 d · ";
        } else if (row.cadence_mode === "specific_weekdays" && row.weekdays && row.weekdays.length > 0 && !isSingle) {
          const bydays = row.weekdays.map((w) => WEEKDAY_CODE_TO_ICS_LOCAL[w.toUpperCase()]).filter(Boolean);
          if (bydays.length > 0) eventDate = alignStartDateToByDays(startDate, bydays);
          dayPrefix = `${row.weekdays.join("-")} · `;
        } else if (isWeekly) {
          const byday = WEEKDAY_ES_TO_ICS[(row.weekly_day_es || "Domingo").toLowerCase()] || "SU";
          eventDate = alignStartDateToByDays(startDate, [byday]);
          dayPrefix = `${row.weekly_day_es || "Domingo"} · `;
        }

        const isoDay = `${eventDate.getFullYear()}-${String(eventDate.getMonth() + 1).padStart(2, "0")}-${String(eventDate.getDate()).padStart(2, "0")}`;
        const hhmmLabel = `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`;
        const endHhmm = `${String(endHour).padStart(2, "0")}:${String(endMinute).padStart(2, "0")}`;
        const doseSuffix = doseLines.length > 1 ? ` (${dose.label_es})` : "";
        const bandLabel =
          hour < 7 ? "Ayunas" : hour < 12 ? "Mañana" : hour < 17 ? "Mediodía" : hour < 21 ? "Tarde / Cena" : "Noche";

        const subject = discreetMode
          ? `Toma ${bandLabel} (${hhmmLabel})`
          : `Tomar ${item.drug_inn_es}${row.dose_text ? ` (${row.dose_text})` : ""}${doseSuffix}`;
        const body = discreetMode
          ? `Recordatorio discreto · ${dayPrefix}${hhmmLabel} · ${finiteDays ? `${finiteDays} días` : "Continuo"}. Activa repetición en Outlook.`
          : [
              `Horario: ${dayPrefix}${hhmmLabel} · ${row.frequency_label_es}`,
              row.dose_text ? `Dosis por toma: ${row.dose_text}` : "",
              `Duración: ${finiteDays ? `${finiteDays} días` : "Uso continuo"}`,
              row.food_instruction_es ? `Comidas: ${row.food_instruction_es}` : "",
              "Activa la opción «Repetir» en Outlook según los días indicados. Creado localmente con Concomitant Pascal (0 % PHI).",
            ]
              .filter(Boolean)
              .join("\n");

        const params = [
          "path=/calendar/action/compose",
          "rru=addevent",
          `subject=${encodeURIComponent(subject)}`,
          `startdt=${encodeURIComponent(`${isoDay}T${hhmmLabel}:00`)}`,
          `enddt=${encodeURIComponent(`${isoDay}T${endHhmm}:00`)}`,
          `body=${encodeURIComponent(body)}`,
        ];

        links.push({
          id: `outlook-${item.drug_inn_en}-${doseIdx}`,
          label_es: discreetMode
            ? `Toma ${bandLabel} (modo discreto)`
            : `${item.drug_inn_es.split(" (")[0]}${row.dose_text ? ` · ${row.dose_text}` : ""}${doseSuffix}`,
          time_es: `${dayPrefix}${hhmmLabel}`,
          duration_es: isSingle ? "1 día" : finiteDays ? `${finiteDays} días` : "Continuo",
          url: `https://outlook.live.com/calendar/0/deeplink/compose?${params.join("&")}`,
          isChronic: !finiteDays && !isSingle,
        });
      });
    }
  }
  return links;
}

/** Build a clean plain-text alarm checklist for copying straight into Apple Reminders, Notes, or Clock alarms (0% PHI). */
export function buildPlainAlarmChecklistText(
  schedule: DailySchedulePlan,
  config?: PrintableScheduleConfig | null,
  enabledDrugKeys?: Set<string> | null,
): string {
  const effectiveConfig = config || buildDefaultPrintableScheduleConfig(schedule);
  const lines: string[] = [
    `⏰ Mis alarmas de medicamentos (desde ${effectiveConfig.startDateIso})`,
  ];

  for (const slot of schedule.slots) {
    if (slot.slot_id === "hold_confirm" || slot.slot_id === "prn_as_needed") continue;
    for (const item of slot.items) {
      const innKey = item.drug_inn_en.trim().toLowerCase();
      if (enabledDrugKeys && !enabledDrugKeys.has(innKey)) continue;
      const row = resolveScheduleRow(item, slot.suggested_time_es, effectiveConfig, slot.slot_id);
      const effectiveSlot = row.slot_override || slot.slot_id;
      if (effectiveSlot === "hold_confirm" || effectiveSlot === "prn_as_needed") continue;

      const isWeekly = effectiveSlot === "weekly_fixed";
      const times = isWeekly
        ? [row.weekly_time_hhmm || "09:00"]
        : parseDoseLinesForRow(row, effectiveSlot).map((d) => d.suggestedTime_es);
      const daysLabel = isWeekly
        ? `Solo ${row.weekly_day_es || "Domingo"}`
        : row.cadence_mode === "alternate_days"
          ? "Día por medio (c/2 d)"
          : row.cadence_mode === "specific_weekdays" && row.weekdays && row.weekdays.length > 0 && row.weekdays.length < 7
            ? `Días ${row.weekdays.join("-")}`
            : "Todos los días";
      const durLabel = row.duration_days ? `${row.duration_days} días` : "Continuo";
      const dosePart = row.dose_text ? ` — ${row.dose_text}` : "";
      lines.push(`• ${item.drug_inn_es}${dosePart} | ${times.join(", ")} | ${daysLabel} | ${durLabel}`);
    }
  }
  lines.push("— Generado localmente en Concomitant Pascal (0 % PHI)");
  return lines.join("\n");
}

const SLOT_LABELS_ORDERED: Array<{ id: ScheduleSlotId; label: string }> = [
  { id: "fasting_early", label: "Al despertar (en ayunas)" },
  { id: "before_breakfast", label: "Antes del desayuno" },
  { id: "with_breakfast", label: "Con el desayuno (Mañana)" },
  { id: "midday", label: "Mediodía / Almuerzo" },
  { id: "with_dinner", label: "Cena" },
  { id: "bedtime", label: "Antes de dormir (Noche)" },
  { id: "weekly_fixed", label: "1 vez por semana" },
  { id: "single_dose", label: "Dosis única" },
  { id: "prn_as_needed", label: "Solo si hay molestia" },
];

function groupEffectiveScheduleRows(
  schedule: DailySchedulePlan,
  effectiveConfig: PrintableScheduleConfig,
) {
  const bySlot = new Map<
    ScheduleSlotId,
    Array<{ item: DailySchedulePlan["slots"][number]["items"][number]; row: ReturnType<typeof resolveScheduleRow> }>
  >();
  const holdItems: Array<{ item: DailySchedulePlan["slots"][number]["items"][number]; row: ReturnType<typeof resolveScheduleRow> }> = [];

  for (const slot of schedule.slots) {
    for (const item of slot.items) {
      const row = resolveScheduleRow(item, slot.suggested_time_es, effectiveConfig, slot.slot_id);
      const effSlot = row.slot_override || slot.slot_id;
      if (effSlot === "hold_confirm") {
        holdItems.push({ item, row });
        continue;
      }
      const arr = bySlot.get(effSlot) || [];
      arr.push({ item, row });
      bySlot.set(effSlot, arr);
    }
  }
  return { bySlot, holdItems };
}

/** Build a clean, structured WhatsApp message directly from the personalized Virtual Pillbox (with optional today's taken checkmarks). */
export function buildPillboxWhatsappText(
  schedule: DailySchedulePlan,
  config?: PrintableScheduleConfig | null,
  fullData?: AnalyzeResponse | null,
  caregiverShareUrl?: string,
  includeLink = false,
  pinProtected = false,
  takenToday?: DailyTakenDoseMap | null,
): string {
  // Privacy guard (RGPD Art. 9): when PIN AES-256-GCM is active, NEVER leak medications in plaintext!
  if (pinProtected && includeLink && caregiverShareUrl) {
    return [
      "🔐 *HORARIO DE MEDICAMENTOS PROTEGIDO CON PIN (Pascal)*",
      "",
      "Para cuidar la privacidad, los medicamentos y horarios viajan cifrados (AES-256-GCM) dentro de este enlace. Te envío el PIN por separado.",
      "",
      caregiverShareUrl,
      "",
      "ℹ️ Guía informativa sin registro ni datos en servidor (drugsconcomitant.com).",
    ].join("\n");
  }

  const effectiveConfig = config || buildDefaultPrintableScheduleConfig(schedule);
  const markers = formatProfileClinicalMarkersEs(fullData?.profile_echo);
  const { bySlot, holdItems } = groupEffectiveScheduleRows(schedule, effectiveConfig);

  const lines: string[] = ["💊 *HORARIO DE MEDICAMENTOS (Pascal)*"];
  if (markers.summaryTokens.length > 0) {
    lines.push(`👤 ${markers.summaryTokens.join(" · ")}`);
  }
  if (fullData?.country_context?.emergency_number_es) {
    lines.push(`🚨 Urgencias locales: ${fullData.country_context.emergency_number_es}`);
  }
  lines.push("");

  if (holdItems.length > 0) {
    lines.push("⛔ *RETENIDO — NO TOMAR SIN CONFIRMAR CON MÉDICO/FARMACÉUTICO:*");
    for (const { item, row } of holdItems) {
      lines.push(
        `• *${item.drug_inn_es}*${row.dose_text ? ` (${row.dose_text})` : ""}${
          row.recommendation_es.trim() ? ` — ${row.recommendation_es.trim()}` : " — Revisar alerta de seguridad antes de tomar"
        }`,
      );
    }
    lines.push("");
  }

  for (const slotMeta of SLOT_LABELS_ORDERED) {
    const rows = bySlot.get(slotMeta.id);
    if (!rows || rows.length === 0) continue;
    lines.push(`🕒 *${slotMeta.label}*`);
    for (const { item, row } of rows) {
      const weeklyTag =
        slotMeta.id === "weekly_fixed"
          ? ` [Día fijo: ${row.weekly_day_es || "Domingo"}]`
          : "";
      const durTag = row.duration_days ? ` · ${row.duration_days} días` : "";
      const drugPrefix = `${item.drug_inn_es.trim().toLowerCase()}::`;
      const takenEntries = takenToday
        ? Object.entries(takenToday)
            .filter(([k]) => k.startsWith(drugPrefix))
            .map(([, v]) => v)
        : [];
      const takenBadge =
        takenEntries.length > 0 ? ` ✅ *[Tomado hoy: ${takenEntries.join(", ")}]*` : "";
      lines.push(
        `• *${item.drug_inn_es}*${row.dose_text ? ` (${row.dose_text})` : ""}${weeklyTag} — ${row.times_text}${durTag}${takenBadge}\n  🍽️ ${row.food_instruction_es}${
          row.recommendation_es.trim() ? `\n  📝 ${row.recommendation_es.trim()}` : ""
        }`,
      );
    }
    lines.push("");
  }

  const urgentNotes = (fullData?.interactions || [])
    .filter((i) => i.actionability_tier === "avoid_modify")
    .slice(0, 2);
  if (urgentNotes.length > 0) {
    lines.push("⚠️ *Puntos importantes a confirmar con el médico/farmacéutico:*");
    for (const u of urgentNotes) {
      lines.push(`• ${u.patient_title_es || u.title_es}`);
    }
    lines.push("");
  }

  if (includeLink && caregiverShareUrl) {
    if (caregiverShareUrl.length <= 2400) {
      lines.push(`📱 Abrir pastillero interactivo y alarmas en el celular:\n${caregiverShareUrl}`);
      lines.push("");
    } else {
      lines.push("ℹ️ (Esquema extenso: usa el botón 'Copiar enlace' o el código QR en pantalla para abrirlo en otro celular.)");
      lines.push("");
    }
  }

  const takenTotal = takenToday ? Object.keys(takenToday).length : 0;
  if (takenTotal > 0) {
    lines.push(`✅ *Relevo del día:* ${takenTotal} toma(s) ya marcada(s) como administrada(s) hoy.`);
    lines.push("");
  }

  lines.push(
    `ℹ️ Guía informativa gratuita generada con Concomitant Pascal (0 % PHI): ${SITE_URL} — Seguir siempre la receta médica.`,
  );
  return lines.join("\n").trim();
}

/** Build a warm, clear email payload for a physician/caregiver sending instructions to family (100% browser-side, 0% PHI). */
export function buildCaregiverEmailPayload(
  schedule: DailySchedulePlan,
  config?: PrintableScheduleConfig | null,
  fullData?: AnalyzeResponse | null,
  caregiverShareUrl?: string,
  caregiverGreeting = "Familia / Cuidador/a",
  clinicianNote = "",
  includePrivateLink = false,
  proBranding?: ProClinicBranding | null,
): { subject: string; body: string } {
  const effectiveConfig = config || buildDefaultPrintableScheduleConfig(schedule);
  const markers = formatProfileClinicalMarkersEs(fullData?.profile_echo);
  const { bySlot, holdItems } = groupEffectiveScheduleRows(schedule, effectiveConfig);
  const subject = proBranding?.clinic_or_pharmacy?.trim()
    ? `Horario de medicamentos e indicaciones · ${proBranding.clinic_or_pharmacy.trim()}`
    : "Horario de medicamentos e indicaciones de cuidado en casa (Pascal)";

  const lines: string[] = [
    `Estimado/a ${caregiverGreeting.trim() || "Familia / Cuidador/a"},`,
    "",
    "Les comparto el horario ordenado de medicamentos e indicaciones prácticas para facilitar el cuidado en casa:",
    "",
  ];

  if (markers.summaryTokens.length > 0) {
    lines.push(`PERFIL ORIENTATIVO: ${markers.summaryTokens.join(" · ")}`);
    lines.push("");
  }

  if (clinicianNote.trim()) {
    lines.push("INDICACIÓN ESPECIAL DE CONSULTA:");
    lines.push(clinicianNote.trim());
    lines.push("");
  }

  if (holdItems.length > 0) {
    lines.push("RETENIDO — NO ADMINISTRAR SIN CONFIRMACIÓN MÉDICA:");
    for (const { item, row } of holdItems) {
      lines.push(
        `  * ${item.drug_inn_es}${row.dose_text ? ` (${row.dose_text})` : ""}: ${
          row.recommendation_es.trim() || "Revisar alerta de seguridad antes de tomar."
        }`,
      );
    }
    lines.push("");
  }

  lines.push("PAUTA HORARIA ACTIVA (PASTILLERO):");
  for (const slotMeta of SLOT_LABELS_ORDERED) {
    const rows = bySlot.get(slotMeta.id);
    if (!rows || rows.length === 0) continue;
    lines.push(`- ${slotMeta.label}:`);
    for (const { item, row } of rows) {
      const weeklyTag =
        slotMeta.id === "weekly_fixed"
          ? ` [1 vez por semana: ${row.weekly_day_es || "Domingo"}]`
          : "";
      const durTag = row.duration_days
        ? ` (${row.duration_days} días)`
        : ` (${row.duration_label_es})`;
      lines.push(
        `  * ${item.drug_inn_es}${row.dose_text ? ` (${row.dose_text})` : ""}${weeklyTag}: ${row.times_text}${durTag}`,
      );
      lines.push(`    Comidas / forma de toma: ${row.food_instruction_es}`);
      if (row.recommendation_es.trim()) {
        lines.push(`    Nota clínica: ${row.recommendation_es.trim()}`);
      }
    }
    lines.push("");
  }

  const keyAlerts = (fullData?.interactions || [])
    .filter((i) => i.actionability_tier === "avoid_modify" || i.spacing_solvable)
    .slice(0, 3);
  if (keyAlerts.length > 0) {
    lines.push("PRECAUCIONES Y SEÑALES A VIGILAR EN CASA:");
    for (const a of keyAlerts) {
      lines.push(`- ${a.caregiver_summary_es || a.patient_summary_es}`);
    }
    lines.push("");
  }

  if (schedule.spacing_conflicts_resolved_es.length > 0) {
    lines.push("SEPARACIONES DE HORARIO IMPORTANTES:");
    for (const rule of schedule.spacing_conflicts_resolved_es) {
      lines.push(`- ${rule}`);
    }
    lines.push("");
  }

  if (effectiveConfig.customFooterNote.trim()) {
    lines.push("NOTA ADICIONAL DEL PASTILLERO:");
    lines.push(effectiveConfig.customFooterNote.trim());
    lines.push("");
  }

  if (includePrivateLink && caregiverShareUrl && caregiverShareUrl.length <= 2400) {
    lines.push("ENLACE PARA ABRIR EL PASTILLERO EN EL CELULAR (incluye alarmas de calendario):");
    lines.push(caregiverShareUrl);
    lines.push("");
  }

  lines.push(
    "Recordatorio: no suspender medicamentos crónicos sin consulta médica previa. Si desean adjuntar la hoja imprimible para la nevera o el archivo de alarmas del calendario (.ics), pueden descargarlos desde el Pastillero de Pascal.",
  );
  lines.push("");
  if (proBranding && (proBranding.clinician_name.trim() || proBranding.clinic_or_pharmacy.trim())) {
    lines.push("Atentamente,");
    const sigParts = [
      proBranding.clinician_name.trim(),
      proBranding.specialty_or_role.trim(),
      proBranding.registration_number.trim(),
    ].filter(Boolean);
    if (sigParts.length > 0) lines.push(sigParts.join(" · "));
    if (proBranding.clinic_or_pharmacy.trim()) lines.push(proBranding.clinic_or_pharmacy.trim());
    if (proBranding.contact_line.trim()) lines.push(proBranding.contact_line.trim());
    if (proBranding.footer_signature.trim()) lines.push(proBranding.footer_signature.trim());
  } else {
    lines.push("Un saludo cordial.");
  }
  lines.push("");
  lines.push(`Plan horario generado gratis (0 % PHI) con Concomitant Pascal · ${SITE_URL}`);

  return { subject, body: lines.join("\n") };
}
