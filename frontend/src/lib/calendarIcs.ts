import type { AgreedActionPlan } from "./types";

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

function escapeIcsText(raw: string): string {
  return raw
    .replace(/\\/g, "\\\\")
    .replace(/\r?\n/g, "\\n")
    .replace(/,/g, "\\,")
    .replace(/;/g, "\\;");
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

  const blob = new Blob([icsBody], { type: "text/calendar;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "pascal-recordatorio-plan.ics";
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
