import { describe, expect, it } from "vitest";
import { buildPlanIcsString } from "@/lib/calendarIcs";
import type { AgreedActionPlan } from "@/lib/types";

describe("calendarIcs — RFC 5545 safety rules for Methotrexate, non_mtx_days, patches & stopped drugs", () => {
  it("emits BYDAY excluding the Methotrexate weekday for non_mtx_days (NEVER FREQ=DAILY) and handles patches + q6m + stop/pause", () => {
    const plan: AgreedActionPlan = {
      decisions: [],
      posologies: [
        {
          drug_inn_en: "methotrexate",
          drug_display_es: "Metotrexato",
          status: "keep",
          dose_value: 15,
          dose_unit: "mg",
          frequency_code: "weekly",
          weekly_day: "X", // Wednesday (WE)
        },
        {
          drug_inn_en: "folic acid",
          drug_display_es: "Ácido fólico",
          status: "keep",
          dose_value: 5,
          dose_unit: "mg",
          frequency_code: "non_mtx_days",
        },
        {
          drug_inn_en: "fentanyl",
          drug_display_es: "Fentanilo parche",
          status: "keep",
          dose_value: 25,
          dose_unit: "parche",
          frequency_code: "patch_q72h",
        },
        {
          drug_inn_en: "rivastigmine",
          drug_display_es: "Rivastigmina parche",
          status: "keep",
          dose_value: 1,
          dose_unit: "parche",
          frequency_code: "patch_q7d",
          weekly_day: "L",
        },
        {
          drug_inn_en: "denosumab",
          drug_display_es: "Denosumab",
          status: "keep",
          dose_value: 60,
          dose_unit: "mg",
          frequency_code: "q6m",
        },
        {
          drug_inn_en: "simvastatin",
          drug_display_es: "Simvastatina",
          status: "stop",
          dose_value: 40,
          dose_unit: "mg",
          frequency_code: "q24h_pm",
        },
        {
          drug_inn_en: "atorvastatin",
          drug_display_es: "Atorvastatina",
          status: "pause",
          resume_days: 7,
        },
      ],
      follow_up_labs: ["Hemograma"],
      clinician_note_es: "",
      follow_up_days: 14,
      created_date_iso: "2026-12-14",
    };

    const ics = buildPlanIcsString(plan);
    expect(ics).not.toBeNull();
    const text = ics!;

    // Methotrexate weekly Wednesday only
    expect(text).toContain("SUMMARY:Tomar Metotrexato 15 mg");
    expect(text).toContain("RRULE:FREQ=WEEKLY;BYDAY=WE");
    expect(text).toContain("SOLO 1 VEZ POR SEMANA");

    // Folic acid non_mtx_days strictly excludes WE (never FREQ=DAILY!)
    const folicBlock = text
      .split("BEGIN:VEVENT")
      .find((blk) => blk.includes("Ácido fólico"));
    expect(folicBlock).toBeDefined();
    const folicRrule = folicBlock!
      .split("\r\n")
      .find((line) => line.startsWith("RRULE:"));
    expect(folicRrule).toBe("RRULE:FREQ=WEEKLY;BYDAY=MO,TU,TH,FR,SA,SU");
    expect(folicRrule?.split("BYDAY=")[1]).not.toContain("WE");
    expect(folicBlock).not.toContain("RRULE:FREQ=DAILY");

    // Patch every 72h, weekly patch & semiannual q6m
    expect(text).toContain("RRULE:FREQ=DAILY;INTERVAL=3");
    expect(text).toContain("RRULE:FREQ=WEEKLY;BYDAY=MO");
    expect(text).toContain("RRULE:FREQ=MONTHLY;INTERVAL=6");

    // Stopped drug NEVER emits a reminder
    expect(text).not.toContain("Simvastatina");

    // Paused drug with resume_days emits an all-day resume event
    expect(text).toContain("SUMMARY:Reanudar Atorvastatina (plan acordado)");
  });
});
