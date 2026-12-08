import {
  buildDefaultPrintableScheduleConfig,
  parseDoseLinesForRow,
  resolveScheduleRow,
} from "./schedulePrintUtils";
import type {
  AgreedActionPlan,
  AnalyzeResponse,
  DailySchedulePlan,
  PrintableScheduleConfig,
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
  setTimeout(() => URL.revokeObjectURL(url), 1000);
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

/** Generate and download a strictly local, zero-PII RFC 5545 .ics calendar file for paused meds & labs. */
export function downloadPlanIcs(plan: AgreedActionPlan): void {
  const stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
  const baseDate = plan.created_date_iso || new Date().toISOString().slice(0, 10);
  const events: string[] = [];

  plan.decisions.forEach((dec, idx) => {
    if (dec.resume_days && dec.resume_days > 0) {
      const start = addDaysToIso(baseDate, dec.resume_days);
      const end = new Date(start.getFullYear(), start.getMonth(), start.getDate() + 1);
      const summary = `Reanudar ${dec.target_drug_es} (plan acordado)`;
      const desc = `${dec.label_es}. Recordatorio generado localmente por Pascal (sin datos personales). Confirmar siempre ante cualquier duda médica.`;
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

  if (events.length === 0) return;

  const icsBody = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Drugs Concomitant Pascal//Recordatorio Local//ES",
    "CALSCALE:GREGORIAN",
    ...events,
    "END:VCALENDAR",
    "",
  ].join("\r\n");

  triggerIcsDownload(icsBody, "pascal-recordatorio-plan.ics");
}

/** Generate recurring daily/weekly medication alarm events (.ics with VALARM) directly from the Virtual Pillbox (0% PHI). */
export function downloadPillboxAlarmsIcs(
  schedule: DailySchedulePlan,
  config?: PrintableScheduleConfig | null,
): number {
  const effectiveConfig = config || buildDefaultPrintableScheduleConfig(schedule);
  const stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
  const startDate = parseLocalIsoDate(
    effectiveConfig.startDateIso || new Date().toISOString().slice(0, 10),
  );
  const events: string[] = [];

  for (const slot of schedule.slots) {
    if (slot.slot_id === "prn_as_needed" || slot.slot_id === "hold_confirm") continue;

    for (const item of slot.items) {
      const row = resolveScheduleRow(item, slot.suggested_time_es, effectiveConfig, slot.slot_id);
      const effectiveSlot = row.slot_override || slot.slot_id;
      if (effectiveSlot === "prn_as_needed" || effectiveSlot === "hold_confirm") continue;

      const doseLines = parseDoseLinesForRow(row, effectiveSlot);
      const isWeekly = effectiveSlot === "weekly_fixed";
      const isSingle = effectiveSlot === "single_dose";
      const repeatDays = row.duration_days && row.duration_days > 0 ? row.duration_days : 30;

      doseLines.forEach((dose, doseIdx) => {
        const { hour, minute } = parseHourMinute(dose.suggestedTime_es);
        const endMinuteTotal = hour * 60 + minute + 15;
        const endHour = Math.floor(endMinuteTotal / 60) % 24;
        const endMinute = endMinuteTotal % 60;

        let rrule = "";
        if (isWeekly) {
          const dayKey = (row.weekly_day_es || "Domingo").toLowerCase();
          const byday = WEEKDAY_ES_TO_ICS[dayKey] || "SU";
          rrule = `RRULE:FREQ=WEEKLY;BYDAY=${byday};COUNT=12`;
        } else if (!isSingle) {
          rrule = `RRULE:FREQ=DAILY;COUNT=${Math.max(1, Math.min(90, repeatDays))}`;
        }

        const doseSuffix = doseLines.length > 1 ? ` (${dose.label_es})` : "";
        const summary = `Tomar ${item.drug_inn_es}${doseSuffix}`;
        const descParts = [
          `Horario orientativo: ${dose.suggestedTime_es} · ${row.frequency_label_es}`,
          row.food_instruction_es ? `Comidas: ${row.food_instruction_es}` : "",
          row.recommendation_es ? `Indicación práctica: ${row.recommendation_es}` : "",
          row.duration_days
            ? `Duración del ciclo: ${row.duration_days} días (${row.duration_label_es})`
            : `Duración: ${row.duration_label_es}`,
          "Alarma creada localmente por Drugs Concomitant Pascal (0% datos en servidor). Confirmar siempre con tu receta.",
        ].filter(Boolean);

        const lines = [
          "BEGIN:VEVENT",
          `UID:pascal-pillbox-${item.drug_inn_en.replace(/[^a-z0-9]+/gi, "-")}-${doseIdx}-${toIcsDateValue(startDate)}@pascal.local`,
          `DTSTAMP:${stamp}`,
          `DTSTART:${toIcsLocalDateTime(startDate, hour, minute)}`,
          `DTEND:${toIcsLocalDateTime(startDate, endHour, endMinute)}`,
          ...(rrule ? [rrule] : []),
          `SUMMARY:${escapeIcsText(summary)}`,
          `DESCRIPTION:${escapeIcsText(descParts.join("\n"))}`,
          "BEGIN:VALARM",
          "TRIGGER:PT0M",
          "ACTION:DISPLAY",
          `DESCRIPTION:${escapeIcsText(`Hora de ${item.drug_inn_es}${doseSuffix}`)}`,
          "END:VALARM",
          "BEGIN:VALARM",
          "TRIGGER:-PT10M",
          "ACTION:DISPLAY",
          `DESCRIPTION:${escapeIcsText(`En 10 min toca ${item.drug_inn_es}${doseSuffix}`)}`,
          "END:VALARM",
          "END:VEVENT",
        ];
        events.push(lines.join("\r\n"));
      });
    }
  }

  if (events.length === 0) return 0;

  const icsBody = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Drugs Concomitant Pascal//Pastillero Alarmas//ES",
    "CALSCALE:GREGORIAN",
    "X-WR-CALNAME:Pastillero Pascal",
    ...events,
    "END:VCALENDAR",
    "",
  ].join("\r\n");

  triggerIcsDownload(icsBody, "pascal-pastillero-alarmas.ics");
  return events.length;
}

/** Build a clean, structured WhatsApp message directly from the personalized Virtual Pillbox. */
export function buildPillboxWhatsappText(
  schedule: DailySchedulePlan,
  config?: PrintableScheduleConfig | null,
  fullData?: AnalyzeResponse | null,
  caregiverShareUrl?: string,
  includeLink = false,
): string {
  const effectiveConfig = config || buildDefaultPrintableScheduleConfig(schedule);
  const lines: string[] = ["💊 *HORARIO DE MEDICAMENTOS (Pascal)*", ""];

  for (const slot of schedule.slots) {
    if (slot.items.length === 0) continue;
    lines.push(`🕒 *${slot.label_es}* (${slot.suggested_time_es})`);
    for (const item of slot.items) {
      const row = resolveScheduleRow(item, slot.suggested_time_es, effectiveConfig, slot.slot_id);
      const effectiveSlot = row.slot_override || slot.slot_id;
      const weeklyTag =
        effectiveSlot === "weekly_fixed"
          ? ` [Día fijo: ${row.weekly_day_es || "Domingo"}]`
          : "";
      const durTag = row.duration_days ? ` · ${row.duration_days} días` : "";
      lines.push(
        `• *${item.drug_inn_es}*${row.dose_text ? ` (${row.dose_text})` : ""}${weeklyTag} — ${row.times_text}${durTag}\n  🍽️ ${row.food_instruction_es}${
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

  if (includeLink && caregiverShareUrl && caregiverShareUrl.length < 1800) {
    lines.push(`📱 Ver pastillero interactivo y descargar alarmas al calendario:\n${caregiverShareUrl}`);
    lines.push("");
  }

  lines.push(
    "ℹ️ Guía informativa generada con Pascal (sin guardar datos personales). Seguir siempre la receta médica.",
  );
  return lines.join("\n").trim();
}

/** Build a warm, clear email payload for a physician sending instructions to family/caregivers (100% browser-side, 0% PHI). */
export function buildCaregiverEmailPayload(
  schedule: DailySchedulePlan,
  config?: PrintableScheduleConfig | null,
  fullData?: AnalyzeResponse | null,
  caregiverShareUrl?: string,
  caregiverGreeting = "Familia / Cuidador/a",
  clinicianNote = "",
  includePrivateLink = false,
): { subject: string; body: string } {
  const effectiveConfig = config || buildDefaultPrintableScheduleConfig(schedule);
  const subject = "Horario de medicamentos e indicaciones de cuidado en casa (Pascal)";

  const lines: string[] = [
    `Estimado/a ${caregiverGreeting.trim() || "Familia / Cuidador/a"},`,
    "",
    "Les comparto el horario ordenado de medicamentos e indicaciones prácticas para facilitar el cuidado en casa:",
    "",
  ];

  if (clinicianNote.trim()) {
    lines.push("INDICACIÓN ESPECIAL DE CONSULTA:");
    lines.push(clinicianNote.trim());
    lines.push("");
  }

  lines.push("PAUTA HORARIA (PASTILLERO):");
  for (const slot of schedule.slots) {
    if (slot.items.length === 0) continue;
    lines.push(`- ${slot.label_es} (${slot.suggested_time_es}):`);
    for (const item of slot.items) {
      const row = resolveScheduleRow(item, slot.suggested_time_es, effectiveConfig, slot.slot_id);
      const effectiveSlot = row.slot_override || slot.slot_id;
      const weeklyTag =
        effectiveSlot === "weekly_fixed"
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

  if (includePrivateLink && caregiverShareUrl && caregiverShareUrl.length < 1800) {
    lines.push("ENLACE PARA ABRIR EL PASTILLERO EN EL CELULAR (incluye alarmas de calendario):");
    lines.push(caregiverShareUrl);
    lines.push("");
  }

  lines.push(
    "Recordatorio: no suspender medicamentos crónicos sin consulta médica previa. Si desean adjuntar la hoja imprimible para la nevera o el archivo de alarmas del calendario (.ics), pueden descargarlos desde el Pastillero de Pascal.",
  );
  lines.push("");
  lines.push("Un saludo cordial.");

  return { subject, body: lines.join("\n") };
}
