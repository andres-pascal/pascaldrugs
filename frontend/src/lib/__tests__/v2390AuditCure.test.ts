import { describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import {
  FREE_ANON_OPTIMIZER_RUNS,
  extractPascalKeyFromHash,
  getRemainingFreeOptimizerRuns,
  isExemptFromOptimizerQuota,
  parseBulkMedicationList,
} from "@/lib/proLicense";
import {
  exportLocalFormularyJson,
  getFormularyStockFreshness,
  parseAndImportLocalFormularyJson,
} from "@/lib/localFormularyOverlay";
import {
  MAX_HOSPITAL_BEDS,
  pruneExpiredHospitalBeds,
  sanitizeAnonymousBedLabel,
  upsertHospitalBed,
  type AnonymousHospitalBed,
} from "@/lib/hospitalBedsStore";
import { verifyBoxAgainstCurrentPlan } from "@/lib/boxInHandVerifier";
import { classifyFindingClinicalVerb } from "@/components/HospitalSafetyPanel";
import {
  IOS_MAX_PENDING_LOCAL_NOTIFICATIONS,
  computeDeterministicNotificationId,
  computeSafeDominoShift,
  reconcileNativeAlarmPlan,
} from "@/lib/safeDominoScheduler";
import type { ScheduledAlarmOccurrence } from "@/lib/alarmTypes";
import {
  applyAgreedPlanToScheduleConfig,
  evaluatePosologyAlerts,
  formatPosologySummary,
  getDosesPerDay,
} from "@/lib/posologySafety";
import { matchMedicationBoxTextLocal } from "@/lib/localDrugMatcher";
import { isRowDueOnDate } from "@/lib/alarmScheduler";
import { buildPlanIcsString, buildPillboxAlarmsIcsString } from "@/lib/calendarIcs";
import { decodeCaseHash, encodeCaseHashSync } from "@/lib/caseCodec";
import { applyLocalLabsToProfile } from "@/lib/hospitalLocalLabs";
import { decodePascalDxOrdersHash } from "@/lib/pascalDxBridge";
import type { AgreedActionPlan, AnalyzeResponse, PrintableScheduleConfig } from "@/lib/types";

describe("v2.39.0 Forensic Audit Cure — Frontend P0 & P1 Regression Guards", () => {
  it("P0-1: page.tsx includes confirmedFormulations & declaredConditions in BOTH currentSignature and runQuery sig (never permanently stale)", () => {
    const pageSrc = fs.readFileSync(path.resolve(__dirname, "../../app/page.tsx"), "utf8");
    const curSigMatch = pageSrc.match(/const currentSignature = useMemo\([\s\S]{0,700}\);/);
    const runSigMatch = pageSrc.match(/const sig = JSON\.stringify\(\{[\s\S]{0,600}\}\);/);
    expect(curSigMatch?.[0]).toContain("confirmedFormulations");
    expect(curSigMatch?.[0]).toContain("declaredConditions");
    expect(runSigMatch?.[0]).toContain("confirmedFormulations");
    expect(runSigMatch?.[0]).toContain("declaredConditions");
    // P0-2: reconcileAgreedPlanPosologies must guard with lastReconciledResultRef so typing "0." never gets overwritten
    expect(pageSrc).toContain("lastReconciledResultRef.current === result");
    // P0-4: leaving Hospitalario resets care_goal to "standard" and clears 4-axis flags
    expect(pageSrc).toContain('care_goal: "standard"');
    expect(pageSrc).toContain('onSwitchToPatient={() => handleRequestViewMode("patient")}');
  });

  it("P0-3 (0% PHI & Spanish decimals): parseBulkMedicationList scrubs un-coloned RUT/Paciente/Cama lines and preserves 2,5 mg / 12,5 mcg", () => {
    const kardex = [
      "Paciente Juan Perez",
      "RUT 12.345.678-9",
      "Cama 14B",
      "contacto@clinic.cl",
      "Levotiroxina 12,5 mcg VO ayunas",
      "Bisoprolol 2,5 mg VO c/24h",
      "Warfarina 2,5 mg VO noche",
      "Clonazepam 0,5 mg VO",
    ].join("\n");
    const parsed = parseBulkMedicationList(kardex, 40);
    const names = parsed.map((p) => p.name.toLowerCase());
    expect(names.some((n) => n.includes("juan") || n.includes("rut") || n.includes("12.345") || n.includes("cama"))).toBe(false);
    expect(parsed.length).toBe(4);
    expect(parsed[0]).toEqual({ name: "Levotiroxina", dose: "12.5 mcg" });
    expect(parsed[1]).toEqual({ name: "Bisoprolol", dose: "2.5 mg" });
    expect(parsed[2]).toEqual({ name: "Warfarina", dose: "2.5 mg" });
    expect(parsed[3]).toEqual({ name: "Clonazepam", dose: "0.5 mg" });
  });

  it("P0-3 (q48h): applyAgreedPlanToScheduleConfig sets alternate_days cadence and day-by-day label for q48h", () => {
    const cfg: PrintableScheduleConfig = {
      startDateIso: "2026-12-24",
      checklistMode: "none",
      includeInteractions: true,
      includeRecommendations: true,
      includeUrgentAlarms: true,
      customFooterNote: "",
      rowOverrides: {
        warfarin: {
          drug_inn_en: "warfarin",
          dose_text: "2.5 mg",
          frequency_label_es: "1 vez al día",
          times_text: "08:30",
          duration_days: null,
          duration_label_es: "",
          food_instruction_es: "",
          interaction_note_es: "",
          recommendation_es: "",
          slot_override: "with_breakfast",
          cadence_mode: "daily",
        },
      },
    };
    const plan: AgreedActionPlan = {
      decisions: [],
      posologies: [
        {
          drug_inn_en: "warfarin",
          drug_display_es: "Warfarina",
          status: "adjust",
          dose_value: 2.5,
          dose_unit: "mg",
          frequency_code: "q48h",
        },
      ],
      follow_up_labs: [],
      clinician_note_es: "",
      created_date_iso: "2026-12-24",
    };
    const next = applyAgreedPlanToScheduleConfig(cfg, plan);
    expect(next?.rowOverrides.warfarin.cadence_mode).toBe("alternate_days");
    expect(next?.rowOverrides.warfarin.times_text).toContain("día por medio");
  });

  it("P0-2 (Confort/LET): evaluatePosologyAlerts does NOT block NPO/SNG/AKI preventive rules under comfort_palliative_let", () => {
    const mockRes = {
      drugs: [],
      interactions: [],
      exposure_alerts: [],
      duplicate_alerts: [],
      allergy_alerts: [],
      posology_references: [],
      profile_echo: {
        age_band: "80+",
        country_iso2: "CL",
        sex: "unspecified",
        pregnant: false,
        lactating: false,
        renal_status: "severe_ckd",
        renal_context: "aki_unstable",
        hepatic_status: "normal",
        care_setting: "icu",
        care_goal: "comfort_palliative_let",
        nutritional_flags: ["npo_fasting"],
        metabolic_flags: [],
        treatment_duration: "chronic",
        exposures: [],
        known_genotypes: [],
      },
    } as unknown as AnalyzeResponse;
    const alerts = evaluatePosologyAlerts(
      [
        {
          drug_inn_en: "metformin",
          drug_display_es: "Metformina",
          status: "keep",
          dose_value: 850,
          dose_unit: "mg",
          frequency_code: "q12h",
        },
      ],
      mockRes,
    );
    expect(alerts.some((a) => a.alert_id.startsWith("hosp4_npo_"))).toBe(false);
    expect(alerts.some((a) => a.alert_id.startsWith("hosp4_aki_"))).toBe(false);
  });

  it("P1 (caseCodec): preserves up to 40 meds in emergency_ed, 28 in outpatient_complex, and round-trips care_goal=comfort_palliative_let", async () => {
    const meds24 = Array.from({ length: 24 }, (_, i) => `Med${i + 1}`);
    const token = encodeCaseHashSync({
      medications: meds24,
      chronicMedications: [],
      purposes: {},
      doses: {},
      prescribers: {},
      profile: {
        age_band: "65-79",
        country_iso2: "CL",
        sex: "unspecified",
        pregnant: false,
        lactating: false,
        renal_status: "normal",
        hepatic_status: "normal",
        care_setting: "emergency_ed",
        care_goal: "comfort_palliative_let",
        treatment_duration: "chronic",
        exposures: [],
        known_genotypes: [],
      },
      careContext: { observed_symptoms: [], adherence_barriers: [], dinner_style: "latam" },
      agreedPlan: null,
    });
    const decoded = await decodeCaseHash(`#case=${token}`);
    expect(decoded?.state.medications.length).toBe(24);
    expect(decoded?.state.profile.care_setting).toBe("emergency_ed");
    expect(decoded?.state.profile.care_goal).toBe("comfort_palliative_let");
  });

  it("P1 (calendarIcs): aligns weekly Methotrexate DTSTART to BYDAY and handles midnight DTEND wrap validly", () => {
    // 2026-12-22 is a Tuesday; weekly Methotrexate on Sunday (D -> SU) must align DTSTART to 2026-12-27!
    const ics = buildPlanIcsString({
      decisions: [],
      posologies: [
        {
          drug_inn_en: "methotrexate",
          drug_display_es: "Metotrexato",
          status: "keep",
          dose_value: 15,
          dose_unit: "mg",
          frequency_code: "weekly",
          weekly_day: "D",
        },
      ],
      follow_up_labs: [],
      clinician_note_es: "",
      created_date_iso: "2026-12-22",
    });
    expect(ics).toContain("DTSTART:20261227T");
    expect(ics).toContain("BYDAY=SU");

    // Near-midnight alarm (23:55) must have DTEND on the NEXT day (00:10), NEVER DTEND < DTSTART!
    const lateSchedule: import("@/lib/types").DailySchedulePlan = {
      spacing_conflicts_resolved_es: [],
      pillbox_warnings_es: [],
      cannot_fix_by_spacing_es: [],
      slots: [
        {
          slot_id: "bedtime",
          label_es: "Antes de dormir",
          suggested_time_es: "23:55",
          items: [
            {
              drug_inn_en: "clonazepam",
              drug_inn_es: "Clonazepam",
              is_chronic: true,
              dose_text: "0.5 mg",
              frequency_label_es: "Noche",
              food_instruction_es: "",
              recommendation_es: "",
              do_not_crush: false,
              swallowing_note_es: null,
              badges_es: [],
            },
          ],
        },
      ],
    };
    const lateCfg: PrintableScheduleConfig = {
      startDateIso: "2026-12-22",
      checklistMode: "none",
      includeInteractions: true,
      includeRecommendations: true,
      includeUrgentAlarms: true,
      customFooterNote: "",
      rowOverrides: {
        clonazepam: {
          drug_inn_en: "clonazepam",
          dose_text: "0.5 mg",
          frequency_label_es: "Noche",
          times_text: "23:55",
          duration_days: null,
          duration_label_es: "",
          food_instruction_es: "",
          interaction_note_es: "",
          recommendation_es: "",
          slot_override: "bedtime",
        },
      },
    };
    const lateRes = buildPillboxAlarmsIcsString(lateSchedule, lateCfg, {
      groupedBySlot: false,
      leadMinutes: 0,
      discreetMode: false,
    });
    expect(lateRes.icsBody).toContain("DTSTART:20261222T235500");
    expect(lateRes.icsBody).toContain("DTEND:20261223T001000");
  });

  it("P1 (hospitalLocalLabs & pascalDxBridge): clears normalized metabolic flags and avoids false oncology_fluoropyrimidine", () => {
    const res = applyLocalLabsToProfile(
      { glucose_mg_dl: "110", lactate_mmol_l: "1.1", phosphorus_mg_dl: "3.5", bmi_kg_m2: "24" },
      {
        age_band: "65-79",
        country_iso2: "CL",
        sex: "unspecified",
        pregnant: false,
        lactating: false,
        renal_status: "normal",
        hepatic_status: "normal",
        metabolic_flags: ["hypoglycemia_risk", "hyperglycemia_dka", "metabolic_acidosis", "obesity_severe"],
        nutritional_flags: ["refeeding_risk"],
        treatment_duration: "chronic",
        exposures: [],
        known_genotypes: [],
      },
    );
    expect(res.nextProfile.metabolic_flags).toEqual([]);
    expect(res.nextProfile.nutritional_flags).toEqual([]);

    const b64 = Buffer.from(
      JSON.stringify({
        contract_version: "2.2",
        source: "pascal-dx",
        disease_id: "breast_ca",
        disease_name_es: "Cáncer de mama con tamoxifeno",
        patient_state: { setting: "outpatient_complex", modifiers: { active_cancer: true } },
        orders: Array.from({ length: 20 }, (_, i) => ({ drug_id: `med_${i + 1}` })),
      }),
      "utf8",
    )
      .toString("base64")
      .replace(/\+/g, "-")
      .replace(/\//g, "_")
      .replace(/=+$/g, "");
    const decoded = decodePascalDxOrdersHash(`#pascal_dx_orders=${b64}`, "CL");
    expect(decoded?.profile.care_setting).toBe("outpatient_complex");
    expect(decoded?.declaredConditions.some((c) => c.condition_id === "oncology_fluoropyrimidine")).toBe(false);
  });

  it("P1 (Service Worker): sw.js never caches query strings (?meds=) and ServiceWorkerRegistrar never force-reloads open clinical sessions", () => {
    const swSrc = fs.readFileSync(path.resolve(__dirname, "../../../public/sw.js"), "utf8");
    const regSrc = fs.readFileSync(
      path.resolve(__dirname, "../../components/ServiceWorkerRegistrar.tsx"),
      "utf8",
    );
    expect(swSrc).toContain('url.search === ""');
    expect(swSrc).toContain('startsWith("wgs.")');
    expect(regSrc).not.toContain("window.location.reload()");
  });

  it("v2.40.0: supports q72h, specific_weekdays (L·X·V), time_of_day (AM/Almuerzo/PM/Ayunas), ICS & QR round-trip, and catches Methotrexate multi-day trap", async () => {
    // 1. Daily dose factors
    expect(getDosesPerDay("q72h")).toBeCloseTo(1 / 3, 4);
    expect(getDosesPerDay("specific_weekdays", ["L", "X", "V"])).toBeCloseTo(3 / 7, 4);

    // 2. Summary formatting for Isotretinoin 5 mg every 72h AM with food & L·X·V midday
    const iso72 = formatPosologySummary({
      drug_inn_en: "isotretinoin",
      drug_display_es: "Isotretinoína",
      status: "keep",
      dose_value: 5,
      dose_unit: "mg",
      frequency_code: "q72h",
      time_of_day: "am",
      timing_note_es: "Con comida (AM)",
    });
    expect(iso72).toContain("Cada 72 horas");
    expect(iso72).toContain("(AM)");
    expect(iso72).toContain("Con comida (AM)");

    const isoLxv = formatPosologySummary({
      drug_inn_en: "isotretinoin",
      drug_display_es: "Isotretinoína",
      status: "keep",
      dose_value: 5,
      dose_unit: "mg",
      frequency_code: "specific_weekdays",
      weekdays: ["V", "L", "X"],
      time_of_day: "midday",
      timing_note_es: "Con almuerzo (grasas)",
    });
    expect(isoLxv).toContain("L · X · V (Almuerzo)");
    expect(isoLxv).toContain("Con almuerzo (grasas)");

    // 3. ICS export generates INTERVAL=3 for q72h and aligned BYDAY=MO,WE,FR at 13:00 for midday
    const ics72 = buildPlanIcsString({
      decisions: [],
      posologies: [
        {
          drug_inn_en: "isotretinoin",
          drug_display_es: "Isotretinoína",
          status: "keep",
          dose_value: 5,
          dose_unit: "mg",
          frequency_code: "q72h",
          time_of_day: "am",
          timing_note_es: "Con comida (AM)",
        },
        {
          drug_inn_en: "azithromycin",
          drug_display_es: "Azitromicina",
          status: "keep",
          dose_value: 250,
          dose_unit: "mg",
          frequency_code: "specific_weekdays",
          weekdays: ["L", "X", "V"],
          time_of_day: "midday",
        },
      ],
      follow_up_labs: [],
      clinician_note_es: "",
      created_date_iso: "2026-12-22", // Tuesday -> next MO/WE/FR is Wednesday 2026-12-23
    });
    expect(ics72).toContain("RRULE:FREQ=DAILY;INTERVAL=3");
    expect(ics72).toContain("DTSTART:20261222T083000");
    expect(ics72).toContain("RRULE:FREQ=WEEKLY;BYDAY=MO,WE,FR");
    expect(ics72).toContain("DTSTART:20261223T130000");

    // 4. QR `#case=` round-trip preserves q72h, specific_weekdays, weekdays & time_of_day
    const token = encodeCaseHashSync({
      medications: ["Isotretinoína", "Azitromicina"],
      chronicMedications: ["Isotretinoína"],
      purposes: {},
      doses: {},
      prescribers: {},
      profile: {
        age_band: "18-39",
        country_iso2: "CL",
        sex: "unspecified",
        pregnant: false,
        lactating: false,
        renal_status: "normal",
        hepatic_status: "normal",
        treatment_duration: "chronic",
        exposures: [],
        known_genotypes: [],
      },
      careContext: { observed_symptoms: [], adherence_barriers: [], dinner_style: "latam" },
      agreedPlan: {
        decisions: [],
        posologies: [
          {
            drug_inn_en: "isotretinoin",
            drug_display_es: "Isotretinoína",
            status: "keep",
            dose_value: 5,
            dose_unit: "mg",
            frequency_code: "q72h",
            time_of_day: "am",
            timing_note_es: "Con comida (AM)",
          },
          {
            drug_inn_en: "azithromycin",
            drug_display_es: "Azitromicina",
            status: "keep",
            dose_value: 250,
            dose_unit: "mg",
            frequency_code: "specific_weekdays",
            weekdays: ["L", "X", "V"],
            time_of_day: "midday",
          },
        ],
        follow_up_labs: [],
        clinician_note_es: "",
        created_date_iso: "2026-12-24",
      },
    });
    const decoded = await decodeCaseHash(`#case=${token}`);
    const decPos = decoded?.state.agreedPlan?.posologies || [];
    expect(decPos[0]?.frequency_code).toBe("q72h");
    expect(decPos[0]?.time_of_day).toBe("am");
    expect(decPos[1]?.frequency_code).toBe("specific_weekdays");
    expect(decPos[1]?.weekdays).toEqual(["L", "X", "V"]);
    expect(decPos[1]?.time_of_day).toBe("midday");

    // 5. Clinical safety guard: Methotrexate on multiple weekdays (L·X·V) triggers CRITICAL WEEKLY_AS_DAILY_TRAP!
    const mtxRes = {
      drugs: [],
      interactions: [],
      exposure_alerts: [],
      duplicate_alerts: [],
      allergy_alerts: [],
      posology_references: [
        {
          inn_en: "methotrexate",
          inn_es: "Metotrexato",
          coverage_tier: "curated_v1",
          coverage_badge_es: "Ficha curada",
          canonical_unit: "mg",
          allowed_units: ["mg"],
          confusable_units: [],
          default_frequency_code: "weekly",
          allowed_frequencies: ["weekly"],
          forbidden_frequencies: ["q24h_am", "q24h_pm", "q12h"],
          typical_regimens: [],
          requires_concentration_for_ml: false,
          liquid_concentrations: [],
          allow_tablet_split: true,
          organ_and_age_cues_es: [],
          official_source: "FDA SPL",
        },
      ],
      profile_echo: {
        age_band: "40-64",
        country_iso2: "CL",
        sex: "unspecified",
        pregnant: false,
        lactating: false,
        renal_status: "normal",
        hepatic_status: "normal",
        treatment_duration: "chronic",
        exposures: [],
        known_genotypes: [],
      },
    } as unknown as AnalyzeResponse;
    const mtxAlerts = evaluatePosologyAlerts(
      [
        {
          drug_inn_en: "methotrexate",
          drug_display_es: "Metotrexato",
          status: "keep",
          dose_value: 15,
          dose_unit: "mg",
          frequency_code: "specific_weekdays",
          weekdays: ["L", "X", "V"],
        },
      ],
      mtxRes,
    );
    expect(mtxAlerts.some((a) => a.rule_id === "WEEKLY_AS_DAILY_TRAP" && a.severity === "critical")).toBe(true);
  });

  it("v2.41.0: fixes q72h/q14d/monthly/q6m/single_dose cadences, caseCodec sc.rw cadence round-trip, and institutional/Apple 3.1.1 guards", async () => {
    // 1. q72h maps to every_3_days (NEVER alternate_days c/48h!), q14d -> every_14_days, monthly -> monthly, q6m -> every_6_months
    const baseCfg: PrintableScheduleConfig = {
      startDateIso: "2026-12-24",
      checklistMode: "weekdays",
      includeInteractions: true,
      includeRecommendations: true,
      includeUrgentAlarms: true,
      customFooterNote: "",
      rowOverrides: {
        isotretinoin: {
          drug_inn_en: "isotretinoin",
          dose_text: "5 mg",
          frequency_label_es: "",
          times_text: "",
          duration_days: null,
          duration_label_es: "Uso continuo",
          food_instruction_es: "",
          interaction_note_es: "",
          recommendation_es: "",
        },
        adalimumab: {
          drug_inn_en: "adalimumab",
          dose_text: "40 mg",
          frequency_label_es: "",
          times_text: "",
          duration_days: null,
          duration_label_es: "Uso continuo",
          food_instruction_es: "",
          interaction_note_es: "",
          recommendation_es: "",
        },
      },
    };
    const synced = applyAgreedPlanToScheduleConfig(baseCfg, {
      decisions: [],
      posologies: [
        {
          drug_inn_en: "isotretinoin",
          drug_display_es: "Isotretinoína",
          status: "keep",
          dose_value: 5,
          dose_unit: "mg",
          frequency_code: "q72h",
          time_of_day: "am",
        },
        {
          drug_inn_en: "adalimumab",
          drug_display_es: "Adalimumab",
          status: "keep",
          dose_value: 40,
          dose_unit: "mg",
          frequency_code: "q14d",
        },
      ],
      follow_up_labs: [],
      clinician_note_es: "",
      created_date_iso: "2026-12-24",
    });
    expect(synced).not.toBeNull();
    const syncedCfg = synced!;
    expect(syncedCfg.rowOverrides.isotretinoin.cadence_mode).toBe("every_3_days");
    expect(syncedCfg.rowOverrides.adalimumab.cadence_mode).toBe("every_14_days");

    // 2. isRowDueOnDate respects every_3_days (days 0, 3, 6), every_14_days (0, 14), monthly, every_6_months, single_dose
    expect(isRowDueOnDate("morning", undefined, "every_3_days", undefined, "2026-12-24", null, new Date(2026, 11, 24)).due).toBe(true);
    expect(isRowDueOnDate("morning", undefined, "every_3_days", undefined, "2026-12-24", null, new Date(2026, 11, 26)).due).toBe(false);
    expect(isRowDueOnDate("morning", undefined, "every_3_days", undefined, "2026-12-24", null, new Date(2026, 11, 27)).due).toBe(true);
    expect(isRowDueOnDate("morning", undefined, "every_14_days", undefined, "2026-12-24", null, new Date(2026, 11, 25)).due).toBe(false);
    expect(isRowDueOnDate("morning", undefined, "every_14_days", undefined, "2026-12-24", null, new Date(2027, 0, 7)).due).toBe(true);
    expect(isRowDueOnDate("morning", undefined, "monthly", undefined, "2026-12-24", null, new Date(2027, 0, 24)).due).toBe(true);
    expect(isRowDueOnDate("morning", undefined, "monthly", undefined, "2026-12-24", null, new Date(2027, 0, 25)).due).toBe(false);
    expect(isRowDueOnDate("morning", undefined, "every_6_months", undefined, "2026-12-24", null, new Date(2027, 5, 24)).due).toBe(true);
    expect(isRowDueOnDate("morning", undefined, "every_6_months", undefined, "2026-12-24", null, new Date(2027, 2, 24)).due).toBe(false);
    expect(isRowDueOnDate("single_dose", undefined, undefined, undefined, "2026-12-24", null, new Date(2026, 11, 24)).due).toBe(true);
    expect(isRowDueOnDate("single_dose", undefined, undefined, undefined, "2026-12-24", null, new Date(2026, 11, 25)).due).toBe(false);

    // 3. caseCodec preserves sc.rw cadence_mode, weekdays, weekly_time_hhmm & taper_note_es
    const scToken = encodeCaseHashSync({
      medications: ["Isotretinoína"],
      chronicMedications: ["Isotretinoína"],
      purposes: {},
      doses: {},
      prescribers: {},
      profile: {
        age_band: "18-39",
        country_iso2: "CL",
        sex: "unspecified",
        pregnant: false,
        lactating: false,
        renal_status: "normal",
        hepatic_status: "normal",
        treatment_duration: "chronic",
        exposures: [],
        known_genotypes: [],
      },
      careContext: { observed_symptoms: [], adherence_barriers: [], dinner_style: "latam" },
      agreedPlan: null,
      scheduleConfig: {
        ...syncedCfg,
        rowOverrides: {
          isotretinoin: {
            ...syncedCfg.rowOverrides.isotretinoin,
            cadence_mode: "every_3_days",
            weekdays: ["L", "J"],
            weekly_time_hhmm: "08:30",
            taper_note_es: "Mantener cada 72 h con desayuno",
          },
        },
      },
    });
    const decodedSc = await decodeCaseHash(`#case=${scToken}`);
    const decRow = decodedSc?.state.scheduleConfig?.rowOverrides.isotretinoin;
    expect(decRow?.cadence_mode).toBe("every_3_days");
    expect(decRow?.weekdays).toEqual(["L", "J"]);
    expect(decRow?.weekly_time_hhmm).toBe("08:30");
    expect(decRow?.taper_note_es).toContain("72 h");

    // 4. Institutional bilingual contact notice & Apple 3.1.1 guard in ProBrandingModal
    const hospModalSrc = fs.readFileSync(
      path.resolve(__dirname, "../../components/HospitalAccessModal.tsx"),
      "utf8",
    );
    const proModalSrc = fs.readFileSync(
      path.resolve(__dirname, "../../components/ProBrandingModal.tsx"),
      "utf8",
    );
    expect(hospModalSrc).toContain("soporte@drugsconcomitant.com");
    expect(hospModalSrc).toContain("!IS_NATIVE_SHELL");
    expect(proModalSrc).toContain("!IS_NATIVE_SHELL ? (");
  });

  it("v2.42.0: 100% on-device Rx/Box OCR matcher resolves brands, FDCs, country-scoped Tavor, doses & typos with zero network call + page.tsx uses next/dynamic", () => {
    const rxSample = [
      "LOSARTAN 50 MG CADA 24 HORAS",
      "JANUMET 50/1000 MG CADA 12H",
      "OMEPRASOL 20 MG EN AYUNAS",
      "TAVOR 150 MG",
    ].join("\n");
    const clRes = matchMedicationBoxTextLocal(rxSample, "CL", "es", "prescription");
    const innsCl = clRes.matches.map((m) => m.inn_en);
    expect(innsCl).toContain("losartan");
    expect(innsCl).toContain("omeprazole"); // 1-edit OCR rescue ("omeprasol" -> "omeprazole")
    expect(innsCl).toContain("fluconazole"); // Tavor in Chile = Fluconazole
    expect(clRes.matches.some((m) => m.is_combo && m.display_name.toLowerCase().includes("janumet"))).toBe(true);
    const losMatch = clRes.matches.find((m) => m.inn_en === "losartan");
    expect(losMatch?.detected_dose_text?.toLowerCase()).toContain("50 mg");
    expect(losMatch?.detected_frequency_text?.toLowerCase()).toContain("cada 24 horas");

    const esRes = matchMedicationBoxTextLocal("TAVOR 1 MG CADA 24H", "ES", "es", "box");
    expect(esRes.matches.map((m) => m.inn_en)).toContain("lorazepam"); // Tavor in Spain = Lorazepam

    // Zero-Network Rx OCR guarantee in BoxBarcodeScanner & code-splitting in page.tsx
    const scannerSrc = fs.readFileSync(
      path.resolve(__dirname, "../../components/BoxBarcodeScanner.tsx"),
      "utf8",
    );
    const pageSrc = fs.readFileSync(path.resolve(__dirname, "../../app/page.tsx"), "utf8");
    expect(scannerSrc).toContain("matchMedicationBoxTextLocal");
    expect(scannerSrc).not.toContain("matchMedicationBoxText(");
    expect(pageSrc).toContain('import dynamic from "next/dynamic"');
  });

  it("v2.43.0: institutional stock overlay (1500 items, JSON I/O, 0% PHI, TTL), ethical 3-run optimizer quota, #pascal_key extraction & mode-arbitrage guard", () => {
    // 1. Institutional stock formulary: supports >40 items (up to 1,500), round-trips JSON, blocks PHI, checks TTL freshness
    const bigStock = Array.from({ length: 120 }, (_, i) => `drug_${i + 1}`);
    const packJson = exportLocalFormularyJson({
      unavailableInns: ["rabeprazole"],
      preferredInns: ["pantoprazole"],
      stockedInns: ["famotidine", ...bigStock],
      stockMode: "strict_arsenal_whitelist",
      institutionLabelEs: "Hospital Demo 1500",
      formularyVersion: "stock-2026-12",
      stockSnapshotIso: "2026-12-20T12:00:00Z",
      ttlHours: 168,
    });
    const imported = parseAndImportLocalFormularyJson(packJson);
    expect(imported.stockedInns.length).toBe(121); // proves >40 cap raised to 1,500!
    expect(imported.stockMode).toBe("strict_arsenal_whitelist");
    expect(imported.institutionLabelEs).toBe("Hospital Demo 1500");

    // 0% PHI rejection on imported formulary JSON
    expect(() =>
      parseAndImportLocalFormularyJson(JSON.stringify({ rut: "12.345.678-9", stocked_inns: ["losartan"] })),
    ).toThrow(/PHI/i);

    // TTL freshness classification
    const fresh = getFormularyStockFreshness(imported, Date.parse("2026-12-21T12:00:00Z"));
    const stale = getFormularyStockFreshness(imported, Date.parse("2027-01-10T12:00:00Z"));
    expect(fresh.status).toBe("fresh");
    expect(stale.status).toBe("stale");

    // 2. #pascal_key= fragment extraction
    const fakeKey = "PASCAL-PRO.eyJ2IjoyLCJwbGFuIjoicHJvX3RyaWFsIn0.abcdefghijklmnop123456";
    expect(extractPascalKeyFromHash(`#pascal_key=${encodeURIComponent(fakeKey)}`)).toBe(fakeKey);
    expect(extractPascalKeyFromHash("#case=abc123")).toBeNull();

    // 3. Ethical PLG optimizer soft quota: presets, Hospitalario sessions & <=4-drug simple outpatient cases NEVER burn quota
    expect(FREE_ANON_OPTIMIZER_RUNS).toBe(30);
    expect(
      isExemptFromOptimizerQuota({ medCount: 10, majorConflictCount: 4, isPreset: true, hasActiveLicense: false }),
    ).toBe(true);
    expect(
      isExemptFromOptimizerQuota({ medCount: 15, majorConflictCount: 6, isHospitalUnlocked: true, hasActiveLicense: false }),
    ).toBe(true);
    expect(
      isExemptFromOptimizerQuota({
        medCount: 3,
        majorConflictCount: 1,
        careSetting: "outpatient",
        isPreset: false,
        hasActiveLicense: false,
      }),
    ).toBe(true);
    expect(
      isExemptFromOptimizerQuota({
        medCount: 8,
        majorConflictCount: 2,
        careSetting: "outpatient",
        isPreset: false,
        hasActiveLicense: false,
      }),
    ).toBe(false);
    expect(
      getRemainingFreeOptimizerRuns({
        monthKey: "2026-12",
        usedRealRuns: 2,
        totalRealRunsEver: 2,
        seenRunFingerprints: ["a|b", "c|d"],
      }),
    ).toBe(FREE_ANON_OPTIMIZER_RUNS - 2);

    // 4. UI guards: Bulk Paste restricted to viewMode === "professional", Hospitalario Sandbox 2 demos & ClinicalBriefCard CTA
    const searchSrc = fs.readFileSync(
      path.resolve(__dirname, "../../components/DrugSearchInput.tsx"),
      "utf8",
    );
    const hospSrc = fs.readFileSync(
      path.resolve(__dirname, "../../components/HospitalAccessModal.tsx"),
      "utf8",
    );
    const briefSrc = fs.readFileSync(
      path.resolve(__dirname, "../../components/ClinicalBriefCard.tsx"),
      "utf8",
    );
    expect(searchSrc).toContain('viewMode === "professional" && onBulkAddMedications');
    expect(searchSrc).toContain('viewMode === "professional" && showBulkPaste');
    expect(hospSrc).toContain("uci_sepsis");
    expect(hospSrc).toContain("sala_cirrosis");
    expect(hospSrc).toContain("verifyProLicense");
    expect(briefSrc).toContain("Resolver conflictos + Grafo");
  });

  it("v2.44.0: 24-bed anonymous hospital deck (0% PHI + TTL 72h + per-bed round delta), Box-in-Hand verifier, clinical verbs & 4-tab mobile directional nav", () => {
    // 1. Anonymous Hospital Bed Deck: strict 0% PHI rejection + 24-bed cap + 72h TTL pruning
    expect(sanitizeAnonymousBedLabel("Cama 04 · UCI")).toBe("Cama 04 · UCI");
    expect(() => sanitizeAnonymousBedLabel("Paciente Juan Perez")).toThrow(/PHI/i);
    expect(() => sanitizeAnonymousBedLabel("RUT 12.345.678-9")).toThrow(/PHI/i);
    expect(() => sanitizeAnonymousBedLabel("cama@hospital.cl")).toThrow(/PHI/i);

    const t0 = Date.parse("2026-12-24T12:00:00Z");
    const baseProfile = {
      age_band: "65-79" as const,
      country_iso2: "CL",
      sex: "unspecified" as const,
      pregnant: false,
      lactating: false,
      renal_status: "severe_ckd" as const,
      hepatic_status: "normal" as const,
      care_setting: "icu" as const,
      treatment_duration: "chronic" as const,
      exposures: [],
      known_genotypes: [],
    };
    let beds: AnonymousHospitalBed[] = [];
    for (let i = 1; i <= 26; i += 1) {
      const res = upsertHospitalBed(
        beds,
        {
          label: `Cama ${String(i).padStart(2, "0")} · UCI`,
          careSetting: "icu",
          medications: ["Meropenem", "Vancomicina"],
          doses: {},
          stages: {},
          profile: baseProfile,
          previousRoundContext: {
            previous_round_label: `Ronda ${i}`,
            previous_alert_ids: [`alert_${i}`],
            previous_alert_severities: { [`alert_${i}`]: "critical" },
            held_home_medications: [],
          },
        },
        t0 + i * 1000,
      );
      beds = res.beds;
    }
    expect(beds.length).toBe(MAX_HOSPITAL_BEDS);
    expect(beds[0].previousRoundContext?.previous_alert_ids).toEqual(["alert_26"]);
    // After 73 hours, all 72h beds auto-expire
    expect(pruneExpiredHospitalBeds(beds, t0 + 73 * 3_600_000).length).toBe(0);

    // 2. Box-in-Hand Verifier: catches suspended box, paused box, cross-brand duplicate & safe new box
    const samplePlan: AgreedActionPlan = {
      decisions: [],
      posologies: [
        {
          drug_inn_en: "omeprazole",
          drug_display_es: "Omeprazol",
          status: "stop",
          dose_value: 20,
          dose_unit: "mg",
          frequency_code: "q24h",
        },
        {
          drug_inn_en: "metformin",
          drug_display_es: "Metformina",
          status: "pause",
          dose_value: 850,
          dose_unit: "mg",
          frequency_code: "q12h",
        },
      ],
      follow_up_labs: [],
      clinician_note_es: "",
      created_date_iso: "2026-12-24",
    };
    const vStop = verifyBoxAgainstCurrentPlan(
      { inn_en: "omeprazole", display_name: "Omeprazol 20 mg", ingredients_display: ["Omeprazol"] },
      { existingMedications: ["Pantoprazol", "Clopidogrel"], agreedPlan: samplePlan },
    );
    expect(vStop.kind).toBe("suspended_in_plan");
    expect(vStop.autoUncheck).toBe(true);

    const vPause = verifyBoxAgainstCurrentPlan(
      { inn_en: "metformin", display_name: "Metformina 850 mg", ingredients_display: ["Metformina"] },
      { existingMedications: ["Pantoprazol"], agreedPlan: samplePlan },
    );
    expect(vPause.kind).toBe("paused_in_plan");

    const vDup = verifyBoxAgainstCurrentPlan(
      { inn_en: "atorvastatin", display_name: "Lipitor 20 mg", ingredients_display: ["Atorvastatina"] },
      { existingMedications: ["Atorvastatina"], resolvedDrugInns: ["atorvastatin"], agreedPlan: samplePlan },
    );
    expect(vDup.kind).toBe("duplicate_active");

    const vSafe = verifyBoxAgainstCurrentPlan(
      { inn_en: "paracetamol", display_name: "Paracetamol 500 mg", ingredients_display: ["Paracetamol"] },
      { existingMedications: ["Pantoprazol"], agreedPlan: samplePlan },
    );
    expect(vSafe.kind).toBe("safe_to_test_or_add");
    expect(vSafe.autoUncheck).toBe(false);

    // 3. Hospital Clinical Action Verbs
    expect(
      classifyFindingClinicalVerb({
        finding_id: "f1",
        axis: "nutritional_route",
        severity: "major",
        trigger_flags: ["enteral_tube_sng_peg"],
        involved_drugs_es: ["Levotiroxina"],
        mechanism_code: "enteral_chelation",
        route_tube_status: "hold_feed_or_separate",
        title_es: "Levotiroxina + SNG",
        clinical_detail_es: "",
        patient_summary_es: "",
        action_cue_es: "Pausar NE 1-2 h antes y después",
        monitoring_cues_es: [],
        linked_lab_exam_ids: [],
        source_citation: "ASPEN",
      }),
    ).toBe("space_feed");
    expect(
      classifyFindingClinicalVerb({
        finding_id: "f2",
        axis: "renal",
        severity: "critical",
        trigger_flags: ["aki_unstable"],
        involved_drugs_es: ["Naproxeno"],
        mechanism_code: "aki_nephrotoxin",
        title_es: "Naproxeno en LRA",
        clinical_detail_es: "",
        patient_summary_es: "",
        action_cue_es: "Suspender AINE",
        monitoring_cues_es: [],
        linked_lab_exam_ids: [],
        source_citation: "KDIGO",
      }),
    ).toBe("suspend_avoid");

    // 4. Mobile Directional Nav (4 tabs replaces grid-cols-7) + Apple 3.1.1 trial guard in ProBrandingModal
    const pageSrc = fs.readFileSync(path.resolve(__dirname, "../../app/page.tsx"), "utf8");
    const mobNavSrc = fs.readFileSync(
      path.resolve(__dirname, "../../components/MobileDirectionalNav.tsx"),
      "utf8",
    );
    const proModalSrc = fs.readFileSync(
      path.resolve(__dirname, "../../components/ProBrandingModal.tsx"),
      "utf8",
    );
    expect(pageSrc).toContain("<MobileDirectionalNav");
    expect(pageSrc).not.toContain("grid-cols-7");
    expect(mobNavSrc).toContain("grid-cols-4");
    expect(proModalSrc).toContain("Prueba Pro 14 días gratis");
    expect(proModalSrc).toContain("!IS_NATIVE_SHELL ? (");
  });

  it("v2.45.0: Safe Domino shifts Levothyroxine + Calcium (4h window), blocks accidental double-dosing, and atomic reconciliation enforces <=64 iOS cap & 0 ghost alarms", () => {
    const baseMs = Date.parse("2026-12-24T07:00:00");
    const makeOcc = (
      id: string,
      inn: string,
      disp: string,
      hour: number,
      minute = 0,
      alreadyTaken = false,
    ): ScheduledAlarmOccurrence => ({
      occurrenceId: id,
      doseTakenKey: `${disp.toLowerCase()}::manana::${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`,
      drugInnEn: inn,
      drugDisplayEs: disp,
      doseText: "50 mcg",
      foodInstructionEs: "En ayunas",
      slotId: "fasting_early",
      bandId: hour < 12 ? "morning" : hour < 18 ? "midday" : "night",
      hour,
      minute,
      hhmm: `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`,
      scheduledEpochMs: baseMs + (hour - 7) * 3_600_000 + minute * 60_000,
      isWeeklyToday: false,
      alreadyTaken,
    });

    // 1. Safe Domino: delaying Levothyroxine 07:00 by +2h -> 09:00 MUST cascade Calcium 11:00 -> 13:00 (4h window!)
    const levo = makeOcc("occ-levo", "levothyroxine", "Levotiroxina", 7, 0);
    const calc = makeOcc("occ-calc", "calcium carbonate", "Calcio", 11, 0);
    const losa = makeOcc("occ-losa", "losartan", "Losartán", 9, 0);
    const dominoPlan = computeSafeDominoShift(levo, [levo, calc, losa], 120);
    expect(dominoPlan.blockedDoubleDose).toBe(false);
    expect(dominoPlan.newPrimaryHhmm).toBe("09:00");
    const calcShift = dominoPlan.shifts.find((s) => s.drugInnEn === "calcium carbonate");
    expect(calcShift?.shiftedHhmm).toBe("13:00");
    expect(dominoPlan.shifts.some((s) => s.drugInnEn === "losartan")).toBe(false); // unrelated drug untouched

    // 2. Anti-double-dose guard: delaying Amoxicillin 08:00 by +4h -> 12:00 when next dose is 14:00 (2h gap < 3h) MUST block!
    const amox1 = makeOcc("occ-amox-1", "amoxicillin", "Amoxicilina", 8, 0);
    const amox2 = makeOcc("occ-amox-2", "amoxicillin", "Amoxicilina", 14, 0);
    const blockedPlan = computeSafeDominoShift(amox1, [amox1, amox2], 240);
    expect(blockedPlan.blockedDoubleDose).toBe(true);
    expect(blockedPlan.doubleDoseWarningEs).toContain("doble dosis");

    // 3. Atomic Native Alarm Reconciliation: cancels stopped drugs (0 ghost alarms!) & caps at <=64 iOS limit
    const stoppedPlan: AgreedActionPlan = {
      decisions: [],
      posologies: [
        {
          drug_inn_en: "omeprazole",
          drug_display_es: "Omeprazol",
          status: "stop",
          dose_value: 20,
          dose_unit: "mg",
          frequency_code: "q24h",
        },
      ],
      follow_up_labs: [],
      clinician_note_es: "",
      created_date_iso: "2026-12-24",
    };
    const omepOcc = makeOcc("occ-omep", "omeprazole", "Omeprazol", 10, 0);
    const omepId = computeDeterministicNotificationId(omepOcc.occurrenceId);
    const manyFutureOccs: ScheduledAlarmOccurrence[] = [
      omepOcc,
      ...Array.from({ length: 75 }, (_, i) =>
        makeOcc(`occ-bulk-${i}`, "losartan", "Losartán", 10 + Math.floor(i / 10), (i % 10) * 5),
      ),
    ];
    const diff = reconcileNativeAlarmPlan({
      occurrences: manyFutureOccs,
      agreedPlan: stoppedPlan,
      previouslyScheduledIds: [omepId],
      discreetMode: true,
      nowMs: baseMs,
    });
    expect(diff.suppressedStoppedDrugsCount).toBe(1);
    expect(diff.toCancelIds).toContain(omepId); // Ghost alarm atomically cancelled!
    expect(diff.toSchedule.length).toBe(IOS_MAX_PENDING_LOCAL_NOTIFICATIONS); // Hard Apple 64 cap
    expect(diff.droppedOverCapCount).toBe(11);
    expect(diff.toSchedule[0].title).toContain("Recordatorio Pascal"); // Discreet mode protects lock screen!

    // 4. PatientMyDayCard wired into DailyPillboxSchedule for Patient/Caregiver
    const pillboxSrc = fs.readFileSync(
      path.resolve(__dirname, "../../components/DailyPillboxSchedule.tsx"),
      "utf8",
    );
    const myDaySrc = fs.readFileSync(
      path.resolve(__dirname, "../../components/PatientMyDayCard.tsx"),
      "utf8",
    );
    expect(pillboxSrc).toContain("<PatientMyDayCard");
    expect(myDaySrc).toContain("YA LO TOMÉ");
    expect(myDaySrc).toContain("speechSynthesis");
  });
});
