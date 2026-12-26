import { describe, expect, it } from "vitest";
import {
  buildHydratedPatientDraftRows,
  buildScheduleSlotForFrequency,
  draftRowsToAgreedPosologies,
  formatDraftRowPosologyLine,
} from "../quickDraftPosology";
import { evaluatePosologyAlerts } from "../posologySafety";
import type { AnalyzeResponse, DrugPosologyReference, DrugVigilanceSummary } from "../types";

function makeDrugSummary(
  innEn: string,
  innEs: string,
  opts?: Partial<DrugVigilanceSummary["drug"]> & { tips?: string[] },
): DrugVigilanceSummary {
  return {
    drug: {
      input_query: innEs,
      inn_en: innEn,
      inn_es: innEs,
      rxcui: null,
      atc_code: null,
      therapeutic_class_es: opts?.therapeutic_class_es || "Cardiovascular",
      patient_role_es: opts?.patient_role_es || "Control diario",
      matched_brand_or_synonym: null,
      source_combo_brand: null,
      parsed_dose_mg: opts?.parsed_dose_mg ?? null,
      raw_dose_text: opts?.raw_dose_text ?? null,
      purpose_code: null,
      purpose_plain_es: null,
      purpose_clinical_es: null,
      prescriber_tag: null,
      default_indications: [],
      discontinuation_class: "routine",
      discontinuation_label_es: "Estándar",
      discontinuation_note_es: "",
      expected_harmless_es: [],
      is_chronic: opts?.is_chronic ?? true,
      resolved: true,
    },
    vigilance_level: "moderate",
    actionability_tier: "tier_2",
    data_coverage: "full_curated",
    score: 20,
    reasons_patient_es: [],
    reasons_caregiver_es: [],
    reasons_clinical_es: [],
    enzyme_roles: [],
    red_flag_symptoms_es: [],
    common_effects_es: [],
    symptoms_to_watch_es: [],
    practical_tips_es: opts?.tips || ["Tomar siempre a la misma hora."],
    pgx_findings: [],
    pharmacovigilance: null,
  } as unknown as DrugVigilanceSummary;
}

function makePosoRef(overrides: Partial<DrugPosologyReference> & { inn_en: string; inn_es: string }): DrugPosologyReference {
  return {
    coverage_tier: "curated_v1",
    coverage_badge_es: "Ficha técnica curada",
    canonical_unit: "mg",
    allowed_units: ["mg"],
    confusable_units: ["mcg"],
    default_frequency_code: "q24h_am",
    allowed_frequencies: ["q24h_am", "q24h_pm", "q12h"],
    forbidden_frequencies: [],
    typical_regimens: [],
    is_contraindicated_in_profile: false,
    cap_breakdown: [],
    requires_concentration_for_ml: false,
    liquid_concentrations: [],
    allow_tablet_split: true,
    is_narrow_ti: false,
    organ_and_age_cues_es: [],
    official_source: "AEMPS CIMA / FDA DailyMed",
    last_reviewed_iso: "2026-12-24",
    ...overrides,
  };
}

describe("Quick Radar Draft Posology Hydration & Real-Time Safety (v2.58.1)", () => {
  it("hydrates SmPC doses, q12h dual times, chronic durations, narrow-TI flags, IV-only flags, and full recommendations", () => {
    const mockAnalysis = {
      profile_echo: {
        age_band: "40-64",
        country_iso2: "CO",
        sex: "unspecified",
        pregnant: false,
        lactating: false,
        renal_status: "moderate_ckd",
        hepatic_status: "normal",
        care_setting: "outpatient",
        treatment_duration: "chronic",
        exposures: [],
        known_genotypes: [],
      },
      drugs: [
        makeDrugSummary("labetalol", "Labetalol", {
          is_chronic: true,
          tips: ["No suspender bruscamente; evitar combinar con verapamilo o diltiazem por riesgo de bradicardia."],
        }),
        makeDrugSummary("pantoprazole", "Pantoprazol", {
          is_chronic: false,
          tips: ["Tragar entero sin partir ni triturar."],
        }),
        makeDrugSummary("warfarin", "Warfarina", {
          is_chronic: true,
          tips: ["Mantener consumo estable de verduras ricas en vitamina K."],
        }),
        makeDrugSummary("amantadine", "Amantadina", {
          is_chronic: true,
          tips: ["Eliminación 90 % renal inalterada; vigilar toxicidad neurológica en ERC."],
        }),
        makeDrugSummary("dobutamine", "Dobutamina IV", {
          therapeutic_class_es: "Inótropo intravenoso UCI",
          is_chronic: false,
          tips: ["Perfusión IV continua bajo monitorización hemodinámica."],
        }),
      ],
      posology_references: [
        makePosoRef({
          inn_en: "labetalol",
          inn_es: "Labetalol",
          default_frequency_code: "q12h",
          max_daily_dose: 2400,
          typical_regimens: [
            {
              regimen_id: "lab_100_q12",
              label_es: "100 mg c/12 h (inicio HTA)",
              indication_es: "Hipertensión arterial",
              dose_value: 100,
              unit: "mg",
              frequency_code: "q12h",
              population: "adult",
              note_es: "Tomar junto con alimentos para mejorar tolerancia",
            },
          ],
        }),
        makePosoRef({
          inn_en: "pantoprazole",
          inn_es: "Pantoprazol",
          default_frequency_code: "q24h_fasting",
          max_daily_dose: 80,
          allow_tablet_split: false,
          typical_regimens: [
            {
              regimen_id: "panto_40_qd",
              label_es: "40 mg c/24 h (ayunas · 4–8 sem)",
              indication_es: "Gastroprotección / ERGE",
              dose_value: 40,
              unit: "mg",
              frequency_code: "q24h_fasting",
              duration_days_hint: 30,
              population: "adult",
            },
          ],
        }),
        makePosoRef({
          inn_en: "warfarin",
          inn_es: "Warfarina",
          default_frequency_code: "q24h_pm",
          max_daily_dose: 15,
          is_narrow_ti: true,
          high_alert_note_es: "Titular estrictamente según INR objetivo (2.0–3.0)",
          typical_regimens: [
            {
              regimen_id: "warf_5_pm",
              label_es: "5 mg c/24 h (noche · según INR)",
              indication_es: "Anticoagulación oral",
              dose_value: 5,
              unit: "mg",
              frequency_code: "q24h_pm",
              population: "adult",
            },
          ],
        }),
        makePosoRef({
          inn_en: "amantadine",
          inn_es: "Amantadina",
          default_frequency_code: "q24h_am",
          max_daily_dose: 200,
          effective_max_daily_dose: 100,
          effective_cap_reason_es: "ERC moderada",
          organ_and_age_cues_es: ["ERC: espaciar a 100 mg cada 48–72 h según TFG"],
          typical_regimens: [
            {
              regimen_id: "aman_adult",
              label_es: "100 mg c/12 h (adulto normal)",
              indication_es: "Parkinson",
              dose_value: 100,
              unit: "mg",
              frequency_code: "q12h",
              population: "adult",
            },
            {
              regimen_id: "aman_ckd",
              label_es: "100 mg c/48 h (ajuste ERC)",
              indication_es: "Parkinson en ERC",
              dose_value: 100,
              unit: "mg",
              frequency_code: "q48h",
              population: "renal_ckd",
              note_es: "Espaciar intervalo por eliminación renal inalterada",
            },
          ],
        }),
      ],
      daily_schedule: {
        slots: [
          {
            slot_id: "with_breakfast",
            label_es: "Con el desayuno / Mañana",
            suggested_time_es: "08:00",
            items: [
              {
                drug_inn_en: "labetalol",
                drug_inn_es: "Labetalol",
                frequency_label_es: "Cada 12 horas",
                duration_label_es: "7–14 días (confirmar días en receta)",
                is_chronic: true,
                food_instruction_es: "Mejor junto a una comida",
                recommendation_es: "No suspender bruscamente; evitar verapamilo o diltiazem.",
                do_not_crush: false,
                suggested_times_es: ["08:00", "20:00"],
              },
            ],
          },
        ],
        spacing_conflicts_resolved_es: [],
        pillbox_warnings_es: [],
      },
    } as unknown as AnalyzeResponse;

    const { rows, refsByInn } = buildHydratedPatientDraftRows({
      targetAnalysis: mockAnalysis,
      newSwapInns: new Set(["pantoprazole"]),
      flags: { isOlderFrail: false, hasCkd: true, hasCirrhosis: false, isPregnant: false },
    });

    const lab = rows.find((r) => r.drugInnEn === "labetalol")!;
    expect(lab.doseValue).toBe(100);
    expect(lab.doseUnit).toBe("mg");
    expect(lab.frequencyCode).toBe("q12h");
    expect(lab.scheduleSlotEs).toContain("08:00");
    expect(lab.scheduleSlotEs).toContain("20:00");
    // Chronic labetalol must NOT default to "7–14 días"!
    expect(lab.durationEs).toContain("crónico");
    expect(lab.patientNoteEs).toContain("Tomar junto con alimentos");

    const panto = rows.find((r) => r.drugInnEn === "pantoprazole")!;
    expect(panto.statusTag).toBe("nuevo_cambio");
    expect(panto.doseValue).toBe(40);
    expect(panto.frequencyCode).toBe("q24h_fasting");
    expect(panto.durationDays).toBe(30);
    expect(panto.doNotCrush).toBe(true);
    expect(formatDraftRowPosologyLine(panto)).toContain("40 mg");

    const warf = rows.find((r) => r.drugInnEn === "warfarin")!;
    expect(warf.isNarrowTi).toBe(true);
    expect(warf.doseValue).toBe(5);
    expect(warf.patientNoteEs).toContain("INR");

    // Profile-aware ERC selection picks renal_ckd regimen (100 mg q48h instead of adult q12h!)
    const aman = rows.find((r) => r.drugInnEn === "amantadine")!;
    expect(aman.doseValue).toBe(100);
    expect(aman.frequencyCode).toBe("q48h");
    expect(aman.scheduleSlotEs).toContain("Día por medio");
    expect(aman.patientNoteEs).toContain("ERC");

    // Dobutamina IV is flagged cleanly as hospital IV-only (never auto-filled as oral tablets!)
    const dobu = rows.find((r) => r.drugInnEn === "dobutamine")!;
    expect(dobu.isHospitalIvOnly).toBe(true);
    expect(dobu.doseValue).toBeNull();
    expect(dobu.durationEs).toContain("hospitalario");

    // Live 0ms posology safety check triggers when exceeding renal cap on amantadine
    const overdosed = rows.map((r) =>
      r.drugInnEn === "amantadine" ? { ...r, doseValue: 200, frequencyCode: "q12h" as const } : r,
    );
    const alerts = evaluatePosologyAlerts(draftRowsToAgreedPosologies(overdosed), mockAnalysis, refsByInn);
    expect(alerts.some((a) => a.drug_inn_en === "amantadine")).toBe(true);
  });

  it("formats q72h and specific_weekdays schedules cleanly with jornada", () => {
    expect(
      buildScheduleSlotForFrequency({
        frequencyCode: "q72h",
        timeOfDay: "am",
      }),
    ).toContain("Cada 72 h");

    expect(
      buildScheduleSlotForFrequency({
        frequencyCode: "specific_weekdays",
        weekdays: ["L", "X", "V"],
        timeOfDay: "pm",
      }),
    ).toContain("L · X · V");
  });
});
