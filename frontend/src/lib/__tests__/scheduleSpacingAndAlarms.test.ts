import { describe, expect, it } from "vitest";
import {
  buildGoogleCalendarAlarmLinks,
  buildOutlookCalendarAlarmLinks,
  buildPillboxAlarmsIcsString,
  buildPlainAlarmChecklistText,
  composeAlarmDoseText,
  isFractionalPillCode,
  parseAlarmDoseText,
} from "../calendarIcs";
import { buildTodayAlarmOccurrences } from "../alarmScheduler";
import { DEFAULT_MEDICATION_ALARM_PREFS } from "../alarmTypes";
import {
  applyAutoFixForSpacingConflicts,
  evaluateScheduleSpacingGuardrails,
} from "../scheduleSpacingGuard";
import { buildDefaultPrintableScheduleConfig } from "../schedulePrintUtils";
import type { DailySchedulePlan } from "../types";

const SAMPLE_SCHEDULE: DailySchedulePlan = {
  slots: [
    {
      slot_id: "fasting_early",
      label_es: "Ayunas",
      suggested_time_es: "07:00",
      items: [
        {
          drug_inn_es: "Levotiroxina",
          drug_inn_en: "levothyroxine",
          is_chronic: true,
          dose_text: "50 mcg",
          food_instruction_es: "En ayunas con agua sola",
          frequency_label_es: "1 vez al día",
          suggested_times_es: ["07:00"],
          badges_es: [],
          do_not_crush: false,
          swallowing_note_es: null,
        },
      ],
    },
    {
      slot_id: "with_breakfast",
      label_es: "Con desayuno",
      suggested_time_es: "08:30",
      items: [
        {
          drug_inn_es: "Carbonato de calcio",
          drug_inn_en: "calcium carbonate",
          is_chronic: true,
          dose_text: "500 mg",
          food_instruction_es: "Con comida",
          frequency_label_es: "1 vez al día",
          suggested_times_es: ["08:30"],
          badges_es: [],
          do_not_crush: false,
          swallowing_note_es: null,
        },
      ],
    },
    {
      slot_id: "weekly_fixed",
      label_es: "1 vez por semana",
      suggested_time_es: "09:00",
      items: [
        {
          drug_inn_es: "Metotrexato",
          drug_inn_en: "methotrexate",
          is_chronic: true,
          dose_text: "10 mg",
          food_instruction_es: "Día fijo semanal",
          frequency_label_es: "1 vez por semana",
          suggested_times_es: ["09:00"],
          badges_es: [],
          do_not_crush: false,
          swallowing_note_es: null,
        },
      ],
    },
    {
      slot_id: "hold_confirm",
      label_es: "Confirmar antes de tomar",
      suggested_time_es: "—",
      items: [
        {
          drug_inn_es: "Amoxicilina",
          drug_inn_en: "amoxicillin",
          is_chronic: false,
          dose_text: "500 mg",
          food_instruction_es: "Confirmar alergia antes de tomar",
          frequency_label_es: "Cada 8 horas",
          suggested_times_es: ["08:00", "16:00", "23:00"],
          badges_es: [],
          do_not_crush: false,
          swallowing_note_es: null,
        },
      ],
    },
  ],
  spacing_conflicts_resolved_es: [],
  pillbox_warnings_es: [],
  cannot_fix_by_spacing_es: [],
};

describe("scheduleSpacingGuard, calendarIcs & alarmScheduler (v2.24.0)", () => {
  it("detects Levothyroxine + Calcium <4h spacing clash and resolves it cleanly in 1 tap", () => {
    const baseCfg = buildDefaultPrintableScheduleConfig(SAMPLE_SCHEDULE);
    const conflicts = evaluateScheduleSpacingGuardrails(SAMPLE_SCHEDULE, baseCfg, []);
    expect(conflicts.length).toBeGreaterThanOrEqual(1);
    const levoClash = conflicts.find((c) => c.drugAInnEn === "levothyroxine");
    expect(levoClash).toBeDefined();
    expect(levoClash?.severity).toBe("major");
    expect(levoClash?.autoFixTargetInnEn).toBe("calcium carbonate");

    const fixedCfg = applyAutoFixForSpacingConflicts(SAMPLE_SCHEDULE, baseCfg, conflicts);
    const afterFix = evaluateScheduleSpacingGuardrails(SAMPLE_SCHEDULE, fixedCfg, []);
    expect(afterFix.filter((c) => c.drugAInnEn === "levothyroxine")).toHaveLength(0);
    expect(fixedCfg.rowOverrides["calcium carbonate"]?.user_edited_times).toBe(true);
  });

  it("flags weekly Methotrexate + daily Folic Acid same-weekday trap as critical and auto-fixes to non-MTX weekdays", () => {
    const mtxSchedule: DailySchedulePlan = {
      ...SAMPLE_SCHEDULE,
      slots: [
        ...SAMPLE_SCHEDULE.slots.filter((s) => s.slot_id === "weekly_fixed"),
        {
          slot_id: "with_breakfast",
          label_es: "Desayuno",
          suggested_time_es: "08:30",
          items: [
            {
              drug_inn_es: "Ácido fólico",
              drug_inn_en: "folic acid",
              is_chronic: true,
              dose_text: "5 mg",
              food_instruction_es: "Con comida",
              frequency_label_es: "1 vez al día",
              suggested_times_es: ["08:30"],
              badges_es: [],
              do_not_crush: false,
              swallowing_note_es: null,
            },
          ],
        },
      ],
    };
    const cfg = buildDefaultPrintableScheduleConfig(mtxSchedule);
    cfg.rowOverrides.methotrexate.weekly_day_es = "Miércoles";
    const conflicts = evaluateScheduleSpacingGuardrails(mtxSchedule, cfg, []);
    const trap = conflicts.find((c) => c.kind === "weekly_mtx_folate");
    expect(trap?.severity).toBe("critical");
    const fixed = applyAutoFixForSpacingConflicts(mtxSchedule, cfg, conflicts);
    expect(fixed.rowOverrides["folic acid"]?.cadence_mode).toBe("specific_weekdays");
    expect(fixed.rowOverrides["folic acid"]?.weekdays).not.toContain("X");
    expect(evaluateScheduleSpacingGuardrails(mtxSchedule, fixed, [])).toHaveLength(0);
  });

  it("emits -PT10M + PT0M VALARMs, honors weekly_time_hhmm, snaps weekly DTSTART to matching weekday, and excludes hold_confirm & disabled drugs", () => {
    const cfg = buildDefaultPrintableScheduleConfig(SAMPLE_SCHEDULE);
    // 2026-12-18 is a Friday; setting Methotrexate weekly_day_es to "Domingo" (SU) should snap DTSTART to 20261220!
    cfg.startDateIso = "2026-12-18";
    cfg.rowOverrides.methotrexate.weekly_day_es = "Domingo";
    cfg.rowOverrides.methotrexate.weekly_time_hhmm = "07:30";

    const enabled = new Set(["levothyroxine", "methotrexate"]); // calcium disabled!
    const { icsBody, eventCount } = buildPillboxAlarmsIcsString(SAMPLE_SCHEDULE, cfg, {
      leadMinutes: 10,
      groupedBySlot: false,
      enabledDrugKeys: enabled,
    });
    expect(icsBody).not.toBeNull();
    expect(eventCount).toBe(2);
    expect(icsBody).toContain("TRIGGER:-PT10M");
    expect(icsBody).toContain("TRIGGER:PT0M");
    expect(icsBody).toContain("DTSTART:20261220T073000"); // Snapped to Sunday at 07:30!
    expect(icsBody).not.toContain("Carbonato de calcio"); // Disabled drug excluded!
    expect(icsBody).not.toContain("Amoxicilina"); // hold_confirm NEVER exported!
  });

  it("builds today's alarm occurrences including weekly_fixed ONLY on matching weekday and never hold_confirm", () => {
    const cfg = buildDefaultPrintableScheduleConfig(SAMPLE_SCHEDULE);
    cfg.startDateIso = "2026-12-18";
    cfg.rowOverrides.methotrexate.weekly_day_es = "Domingo";
    cfg.rowOverrides.methotrexate.weekly_time_hhmm = "09:15";

    const friday = new Date(2026, 11, 18, 8, 0, 0); // Friday Dec 18, 2026
    const sunday = new Date(2026, 11, 20, 8, 0, 0); // Sunday Dec 20, 2026
    const occFri = buildTodayAlarmOccurrences(SAMPLE_SCHEDULE, cfg, DEFAULT_MEDICATION_ALARM_PREFS, {}, friday);
    const occSun = buildTodayAlarmOccurrences(SAMPLE_SCHEDULE, cfg, DEFAULT_MEDICATION_ALARM_PREFS, {}, sunday);

    expect(occFri.map((o) => o.drugInnEn)).not.toContain("methotrexate");
    expect(occFri.map((o) => o.drugInnEn)).not.toContain("amoxicillin");
    expect(occSun.map((o) => o.drugInnEn)).toContain("methotrexate");
    expect(occSun.find((o) => o.drugInnEn === "methotrexate")?.hhmm).toBe("09:15");
  });

  it("honors specific_weekdays (L·X·V) across .ics BYDAY + DTSTART alignment, Google Calendar links, and today's alarm occurrences", () => {
    const isoSchedule: DailySchedulePlan = {
      slots: [
        {
          slot_id: "with_dinner",
          label_es: "Con la cena",
          suggested_time_es: "19:30",
          items: [
            {
              drug_inn_es: "Isotretinoína (Acné severo)",
              drug_inn_en: "isotretinoin",
              is_chronic: true,
              dose_text: "20 mg",
              food_instruction_es: "Obligatorio con comida",
              frequency_label_es: "Días: L-X-V",
              suggested_times_es: ["19:30"],
              badges_es: [],
              do_not_crush: false,
              swallowing_note_es: null,
            },
          ],
        },
      ],
      spacing_conflicts_resolved_es: [],
      pillbox_warnings_es: [],
      cannot_fix_by_spacing_es: [],
    };
    const cfg = buildDefaultPrintableScheduleConfig(isoSchedule);
    // 2026-12-19 is a Saturday -> next matching weekday for L-X-V (MO,WE,FR) MUST snap to Monday 2026-12-21!
    cfg.startDateIso = "2026-12-19";
    cfg.rowOverrides.isotretinoin.cadence_mode = "specific_weekdays";
    cfg.rowOverrides.isotretinoin.weekdays = ["L", "X", "V"];

    const { icsBody, eventCount } = buildPillboxAlarmsIcsString(isoSchedule, cfg, {
      leadMinutes: 10,
      groupedBySlot: false,
    });
    expect(eventCount).toBe(1);
    expect(icsBody).toContain("RRULE:FREQ=WEEKLY;BYDAY=MO,WE,FR");
    expect(icsBody).toContain("DTSTART:20261221T193000");

    const gcal = buildGoogleCalendarAlarmLinks(isoSchedule, cfg, false);
    expect(gcal).toHaveLength(1);
    expect(gcal[0].time_es).toBe("L-X-V · 19:30");
    expect(decodeURIComponent(gcal[0].url)).toContain("RRULE:FREQ=WEEKLY;BYDAY=MO,WE,FR");
    expect(decodeURIComponent(gcal[0].url)).toContain("dates=20261221T193000/");

    const monday = new Date(2026, 11, 21, 9, 0, 0);
    const tuesday = new Date(2026, 11, 22, 9, 0, 0);
    const wednesday = new Date(2026, 11, 23, 9, 0, 0);
    expect(buildTodayAlarmOccurrences(isoSchedule, cfg, DEFAULT_MEDICATION_ALARM_PREFS, {}, monday)).toHaveLength(1);
    expect(buildTodayAlarmOccurrences(isoSchedule, cfg, DEFAULT_MEDICATION_ALARM_PREFS, {}, tuesday)).toHaveLength(0);
    expect(buildTodayAlarmOccurrences(isoSchedule, cfg, DEFAULT_MEDICATION_ALARM_PREFS, {}, wednesday)).toHaveLength(1);
  });

  it("honors alternate_days (every 2nd day) in .ics, Google Calendar, and daily occurrence parity", () => {
    const altSchedule: DailySchedulePlan = {
      slots: [
        {
          slot_id: "with_dinner",
          label_es: "Con la cena",
          suggested_time_es: "19:30",
          items: [
            {
              drug_inn_es: "Isotretinoína (Acné severo)",
              drug_inn_en: "isotretinoin",
              is_chronic: true,
              dose_text: "20 mg",
              food_instruction_es: "Obligatorio con comida",
              frequency_label_es: "Días alternos (cada 2 días)",
              suggested_times_es: ["19:30"],
              badges_es: [],
              do_not_crush: false,
              swallowing_note_es: null,
            },
          ],
        },
      ],
      spacing_conflicts_resolved_es: [],
      pillbox_warnings_es: [],
      cannot_fix_by_spacing_es: [],
    };
    const cfg = buildDefaultPrintableScheduleConfig(altSchedule);
    cfg.startDateIso = "2026-12-18";
    cfg.rowOverrides.isotretinoin.cadence_mode = "alternate_days";

    const { icsBody } = buildPillboxAlarmsIcsString(altSchedule, cfg, { groupedBySlot: false });
    expect(icsBody).toContain("RRULE:FREQ=DAILY;INTERVAL=2");

    const gcal = buildGoogleCalendarAlarmLinks(altSchedule, cfg, false);
    expect(gcal[0].time_es).toBe("c/2 d · 19:30");
    expect(decodeURIComponent(gcal[0].url)).toContain("RRULE:FREQ=DAILY;INTERVAL=2");

    const day0 = new Date(2026, 11, 18, 9, 0, 0);
    const day1 = new Date(2026, 11, 19, 9, 0, 0);
    const day2 = new Date(2026, 11, 20, 9, 0, 0);
    expect(buildTodayAlarmOccurrences(altSchedule, cfg, DEFAULT_MEDICATION_ALARM_PREFS, {}, day0)).toHaveLength(1);
    expect(buildTodayAlarmOccurrences(altSchedule, cfg, DEFAULT_MEDICATION_ALARM_PREFS, {}, day1)).toHaveLength(0);
    expect(buildTodayAlarmOccurrences(altSchedule, cfg, DEFAULT_MEDICATION_ALARM_PREFS, {}, day2)).toHaveLength(1);
  });

  it("honors edited duration_days (7d, 180d L·X·V, and ongoing null) in .ics COUNT, Google Calendar duration_es, and end-date cutoff", () => {
    const durSchedule: DailySchedulePlan = {
      slots: [
        {
          slot_id: "with_dinner",
          label_es: "Con la cena",
          suggested_time_es: "19:30",
          items: [
            {
              drug_inn_es: "Isotretinoína (Acné severo)",
              drug_inn_en: "isotretinoin",
              is_chronic: true,
              dose_text: "20 mg",
              food_instruction_es: "Con comida",
              frequency_label_es: "Días: L-X-V",
              suggested_times_es: ["19:30"],
              badges_es: [],
              do_not_crush: false,
              swallowing_note_es: null,
            },
            {
              drug_inn_es: "Ácido tranexámico",
              drug_inn_en: "tranexamic acid",
              is_chronic: false,
              dose_text: "500 mg",
              food_instruction_es: "Con o sin comidas",
              frequency_label_es: "1 vez al día",
              suggested_times_es: ["08:00"],
              badges_es: [],
              do_not_crush: false,
              swallowing_note_es: null,
            },
          ],
        },
      ],
      spacing_conflicts_resolved_es: [],
      pillbox_warnings_es: [],
      cannot_fix_by_spacing_es: [],
    };
    const cfg = buildDefaultPrintableScheduleConfig(durSchedule);
    cfg.startDateIso = "2026-12-18";
    // Isotretinoin: L·X·V for 180 days (~6 months -> ceil(180/7 * 3) = 78 occurrences)
    cfg.rowOverrides.isotretinoin.cadence_mode = "specific_weekdays";
    cfg.rowOverrides.isotretinoin.weekdays = ["L", "X", "V"];
    cfg.rowOverrides.isotretinoin.duration_days = 180;
    // Tranexamic acid: 7 days daily -> COUNT=7, stops firing on day 8 (Dec 25)
    cfg.rowOverrides["tranexamic acid"].duration_days = 7;

    const { icsBody } = buildPillboxAlarmsIcsString(durSchedule, cfg, { groupedBySlot: false });
    expect(icsBody).toContain("RRULE:FREQ=WEEKLY;BYDAY=MO,WE,FR;COUNT=78");
    expect(icsBody).toContain("RRULE:FREQ=DAILY;COUNT=7");

    const gcal = buildGoogleCalendarAlarmLinks(durSchedule, cfg, false);
    expect(gcal.find((l) => l.id.startsWith("isotretinoin"))?.duration_es).toBe("180 días");
    expect(gcal.find((l) => l.id.startsWith("tranexamic acid"))?.duration_es).toBe("7 días");

    const day7 = new Date(2026, 11, 24, 7, 0, 0); // diffDays = 6 (< 7 -> still due!)
    const day8 = new Date(2026, 11, 25, 7, 0, 0); // diffDays = 7 (>= 7 -> finished!)
    expect(
      buildTodayAlarmOccurrences(durSchedule, cfg, DEFAULT_MEDICATION_ALARM_PREFS, {}, day7).map(
        (o) => o.drugInnEn,
      ),
    ).toContain("tranexamic acid");
    expect(
      buildTodayAlarmOccurrences(durSchedule, cfg, DEFAULT_MEDICATION_ALARM_PREFS, {}, day8).map(
        (o) => o.drugInnEn,
      ),
    ).not.toContain("tranexamic acid");

    // Ongoing (null) omits COUNT completely
    cfg.rowOverrides["tranexamic acid"].duration_days = null;
    const { icsBody: ongoingIcs } = buildPillboxAlarmsIcsString(durSchedule, cfg, { groupedBySlot: false });
    expect(ongoingIcs).toContain("RRULE:FREQ=DAILY\r\n");
  });

  it("parses and composes mg/unit doses with tablet fractions (½, ⅓, ¼, ⅔) and exports them to .ics, Google, Outlook & plain checklist", () => {
    const composedHalf = composeAlarmDoseText("500", "mg", "1/2");
    expect(composedHalf).toBe("500 mg · ½ pastilla");
    expect(parseAlarmDoseText(composedHalf)).toEqual({
      amount: "500",
      unit: "mg",
      fraction: "1/2",
    });

    const composedThird = composeAlarmDoseText("150", "mg", "1/3");
    expect(composedThird).toBe("150 mg · ⅓ pastilla");
    expect(parseAlarmDoseText(composedThird)).toEqual({
      amount: "150",
      unit: "mg",
      fraction: "1/3",
    });
    expect(isFractionalPillCode("1/3")).toBe(true);
    expect(isFractionalPillCode("1/2")).toBe(true);
    expect(isFractionalPillCode("1")).toBe(false);
    expect(composeAlarmDoseText("", "mg", "1/3")).toBe("⅓ pastilla");

    const fracSchedule: DailySchedulePlan = {
      slots: [
        {
          slot_id: "bedtime",
          label_es: "Antes de dormir",
          suggested_time_es: "22:00",
          items: [
            {
              drug_inn_es: "Trazodona",
              drug_inn_en: "trazodone",
              is_chronic: true,
              dose_text: composedThird,
              food_instruction_es: "Antes de dormir",
              frequency_label_es: "1 vez al día",
              suggested_times_es: ["22:00"],
              badges_es: [],
              do_not_crush: false,
              swallowing_note_es: null,
            },
          ],
        },
      ],
      spacing_conflicts_resolved_es: [],
      pillbox_warnings_es: [],
      cannot_fix_by_spacing_es: [],
    };
    const cfg = buildDefaultPrintableScheduleConfig(fracSchedule);
    cfg.startDateIso = "2026-12-19";

    const { icsBody } = buildPillboxAlarmsIcsString(fracSchedule, cfg, { groupedBySlot: false });
    expect(icsBody).toContain("150 mg · ⅓ pastilla");

    const gcal = buildGoogleCalendarAlarmLinks(fracSchedule, cfg, false);
    expect(gcal[0].label_es).toContain("150 mg · ⅓ pastilla");

    const outlook = buildOutlookCalendarAlarmLinks(fracSchedule, cfg, false);
    expect(outlook).toHaveLength(1);
    expect(outlook[0].url).toContain("outlook.live.com/calendar/0/deeplink/compose");
    expect(decodeURIComponent(outlook[0].url)).toContain("150 mg · ⅓ pastilla");

    const checklist = buildPlainAlarmChecklistText(fracSchedule, cfg);
    expect(checklist).toContain("Trazodona — 150 mg · ⅓ pastilla");
    expect(checklist).toContain("22:00");
  });
});
