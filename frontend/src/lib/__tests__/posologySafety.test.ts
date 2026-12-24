import { describe, expect, it } from "vitest";
import {
  applyAgreedPlanToSchedule,
  applyAgreedPlanToScheduleConfig,
  evaluatePosologyAlerts,
  reconcileAgreedPlanPosologies,
} from "@/lib/posologySafety";
import { applyDuplicationResolutionToPosologies } from "@/lib/planSwitchSync";
import { defaultRowFromItem, resolveBandsForRow } from "@/lib/schedulePrintUtils";
import type {
  AgreedActionPlan,
  AgreedDrugPosology,
  AnalyzeResponse,
  DailySchedulePlan,
  DrugPosologyReference,
  DuplicateIngredientAlert,
  PrintableScheduleConfig,
} from "@/lib/types";

function makeBaseAnalyzeResponse(overrides?: Partial<AnalyzeResponse>): AnalyzeResponse {
  return {
    drugs: [],
    interactions: [],
    exposure_alerts: [],
    duplicate_alerts: [],
    allergy_alerts: [],
    posology_references: [],
    profile_echo: {
      age_band: "40-64",
      country_iso2: "CL",
      sex: "unspecified",
      pregnant: false,
      lactating: false,
      pregnant_or_lactating: false,
      renal_status: "normal",
      hepatic_status: "normal",
      treatment_duration: "chronic",
      exposures: [],
      known_genotypes: [],
    },
    ...(overrides || {}),
  } as AnalyzeResponse;
}

function makePosologyRef(overrides: Partial<DrugPosologyReference> & { inn_en: string; inn_es: string }): DrugPosologyReference {
  return {
    coverage_tier: "curated_v1",
    coverage_badge_es: "Ficha curada",
    canonical_unit: "mg",
    allowed_units: ["mg"],
    confusable_units: [],
    default_frequency_code: "q24h_am",
    allowed_frequencies: ["q24h_am", "q24h_pm", "q12h", "q8h", "q6h"],
    forbidden_frequencies: [],
    typical_regimens: [],
    min_plausible_single_dose: 1,
    max_single_dose: 1000,
    max_daily_dose: 4000,
    max_weekly_dose: null,
    max_course_days: null,
    effective_max_daily_dose: 4000,
    effective_cap_reason_es: null,
    is_contraindicated_in_profile: false,
    contraindication_reason_es: null,
    cap_breakdown: [],
    requires_concentration_for_ml: false,
    liquid_concentrations: [],
    pediatric_mg_kg_day_range: null,
    pediatric_mg_kg_day_max: null,
    pediatric_max_single_mg_kg: null,
    pediatric_absolute_max_daily_mg: null,
    pediatric_contra_note_es: null,
    allow_tablet_split: true,
    is_narrow_ti: false,
    high_alert_note_es: null,
    organ_and_age_cues_es: [],
    fdc_known_acetaminophen_mg: null,
    official_source: "FDA SPL · AEMPS CIMA",
    official_reference_url: null,
    last_reviewed_iso: "2026-12-14",
    ...overrides,
  };
}

describe("posologySafety — P0 prescribing-error guardrails", () => {
  it("flags Methotrexate daily frequency as critical WEEKLY_AS_DAILY_TRAP and Folic acid daily frequencies (q24h_fasting/q12h/q8h) as folic_mtx_same_day", () => {
    const mtxRef = makePosologyRef({
      inn_en: "methotrexate",
      inn_es: "Metotrexato",
      allowed_units: ["mg", "comp."],
      confusable_units: ["mcg"],
      default_frequency_code: "weekly",
      allowed_frequencies: ["weekly"],
      forbidden_frequencies: ["q24h_am", "q24h_pm", "q24h_fasting", "q12h", "q8h", "q6h"],
      max_single_dose: 25,
      max_daily_dose: null,
      max_weekly_dose: 25,
      min_plausible_single_dose: 2.5,
      effective_max_daily_dose: null,
      is_narrow_ti: true,
      high_alert_note_es: "Solo 1 vez por semana.",
    });

    const data = makeBaseAnalyzeResponse({ posology_references: [mtxRef] });
    const posologies: AgreedDrugPosology[] = [
      {
        drug_inn_en: "methotrexate",
        drug_display_es: "Metotrexato",
        status: "keep",
        dose_value: 15,
        dose_unit: "mg",
        frequency_code: "q24h_am",
      },
      {
        drug_inn_en: "folic acid",
        drug_display_es: "Ácido fólico",
        status: "keep",
        dose_value: 5,
        dose_unit: "mg",
        frequency_code: "q24h_fasting",
      },
    ];

    const alerts = evaluatePosologyAlerts(posologies, data);
    expect(alerts.some((a) => a.rule_id === "WEEKLY_AS_DAILY_TRAP" && a.severity === "critical")).toBe(true);
    expect(alerts.some((a) => a.alert_id === "folic_mtx_same_day")).toBe(true);

    // Also verify q12h triggers folic_mtx_same_day
    const alertsQ12 = evaluatePosologyAlerts(
      [
        posologies[0],
        { ...posologies[1], frequency_code: "q12h" },
      ],
      data,
    );
    expect(alertsQ12.some((a) => a.alert_id === "folic_mtx_same_day")).toBe(true);
  });

  it("flags Levothyroxine mg vs mcg (1000x unit mismatch) as critical", () => {
    const levoRef = makePosologyRef({
      inn_en: "levothyroxine",
      inn_es: "Levotiroxina",
      canonical_unit: "mcg",
      allowed_units: ["mcg"],
      confusable_units: ["mg"],
      default_frequency_code: "q24h_fasting",
      max_single_dose: 300,
      max_daily_dose: 300,
      min_plausible_single_dose: 12.5,
      effective_max_daily_dose: 300,
      is_narrow_ti: true,
      high_alert_note_es: "Siempre en mcg (no mg).",
    });

    const data = makeBaseAnalyzeResponse({ posology_references: [levoRef] });
    const alerts = evaluatePosologyAlerts(
      [
        {
          drug_inn_en: "levothyroxine",
          drug_display_es: "Levotiroxina",
          status: "adjust",
          dose_value: 50,
          dose_unit: "mg",
          frequency_code: "q24h_fasting",
        },
      ],
      data,
    );
    expect(alerts.some((a) => a.rule_id === "UNIT_SCALE_MISMATCH" && a.severity === "critical")).toBe(true);
  });

  it("converts pediatric drops (gotas @ 20 gotas/mL) to mg and flags overdose against mg/kg/day ceiling", () => {
    const apapRef = makePosologyRef({
      inn_en: "acetaminophen",
      inn_es: "Paracetamol",
      allowed_units: ["mg", "mL", "gotas"],
      confusable_units: ["g"],
      default_frequency_code: "q6h",
      requires_concentration_for_ml: true,
      liquid_concentrations: [
        {
          conc_id: "apap_drops_100",
          label_es: "100 mg/mL (gotas)",
          conc_mg: 100,
          conc_ml: 1,
          mg_per_ml: 100,
          is_concentrated_drops: true,
          storage_note_es: "Agitar bien",
        },
      ],
      max_single_dose: 1000,
      max_daily_dose: 4000,
      min_plausible_single_dose: 40,
      effective_max_daily_dose: 4000,
      pediatric_mg_kg_day_range: [40, 60],
      pediatric_mg_kg_day_max: 60,
      pediatric_absolute_max_daily_mg: 4000,
    });

    const data = makeBaseAnalyzeResponse({
      posology_references: [apapRef],
      profile_echo: {
        age_band: "0-17",
        pediatric_sub_band: "3-5",
        weight_kg: 10,
        country_iso2: "CL",
        sex: "unspecified",
        pregnant: false,
        lactating: false,
        pregnant_or_lactating: false,
        renal_status: "normal",
        hepatic_status: "normal",
        treatment_duration: "short_course",
        exposures: [],
        known_genotypes: [],
      },
    });

    // 80 gotas = 4 mL @ 100 mg/mL = 400 mg/toma * 4/día = 1600 mg/d = 160 mg/kg/d >> 60 mg/kg/d max!
    const alerts = evaluatePosologyAlerts(
      [
        {
          drug_inn_en: "acetaminophen",
          drug_display_es: "Paracetamol",
          status: "start",
          dose_value: 80,
          dose_unit: "gotas",
          conc_mg: 100,
          conc_ml: 1,
          frequency_code: "q6h",
        },
      ],
      data,
    );

    expect(
      alerts.some(
        (a) => a.rule_id === "PEDIATRIC_MG_KG_AND_LIQUID_TRAP" && a.severity === "critical",
      ),
    ).toBe(true);
  });

  it("accumulates standalone Paracetamol + FDC Zaldiar to catch hidden hepatotoxic daily sum > 4000 mg/day", () => {
    const apapRef = makePosologyRef({
      inn_en: "acetaminophen",
      inn_es: "Paracetamol",
      default_frequency_code: "q8h",
      max_single_dose: 1000,
      max_daily_dose: 4000,
      min_plausible_single_dose: 250,
      effective_max_daily_dose: 4000,
      fdc_known_acetaminophen_mg: 325,
    });

    const data = makeBaseAnalyzeResponse({
      posology_references: [apapRef],
      drugs: [
        {
          drug: {
            inn_en: "acetaminophen",
            inn_es: "Paracetamol",
            input_query: "Zaldiar",
            is_paused_by_md: false,
            resolved: true,
          },
        } as unknown as AnalyzeResponse["drugs"][number],
      ],
    });

    // 1000 mg q6h (4000 mg/d) + Zaldiar FDC (~975 mg/d) = 4975 mg/d > 4000 mg/d!
    const alerts = evaluatePosologyAlerts(
      [
        {
          drug_inn_en: "acetaminophen",
          drug_display_es: "Paracetamol",
          status: "keep",
          dose_value: 1000,
          dose_unit: "mg",
          frequency_code: "q6h",
        },
      ],
      data,
    );

    expect(
      alerts.some(
        (a) => a.alert_id === "cumulative_apap_sum" && a.severity === "critical",
      ),
    ).toBe(true);
  });

  it("reconciles QR Spanish/brand drug keys and propagates stop/start posologies into DailySchedulePlan & config", () => {
    const data = makeBaseAnalyzeResponse({
      drugs: [
        {
          drug: {
            inn_en: "simvastatin",
            inn_es: "Simvastatina",
            input_query: "Zocor",
            resolved: true,
          },
        } as unknown as AnalyzeResponse["drugs"][number],
      ],
    });

    const rawPlan: AgreedActionPlan = {
      decisions: [],
      posologies: [
        {
          drug_inn_en: "simvastatina",
          drug_display_es: "Simvastatina",
          status: "stop",
          timing_note_es: "Cruce con Amlodipino",
        },
        {
          drug_inn_en: "pantoprazole",
          drug_display_es: "Pantoprazol",
          status: "start",
          dose_value: 40,
          dose_unit: "mg",
          frequency_code: "q24h_fasting",
          duration_days: 28,
        },
      ],
      follow_up_labs: [],
      clinician_note_es: "",
      follow_up_days: 14,
      created_date_iso: "2026-12-14",
    };

    const reconciled = reconcileAgreedPlanPosologies(rawPlan, data)!;
    expect(reconciled.posologies?.[0].drug_inn_en).toBe("simvastatin");

    const schedule: DailySchedulePlan = {
      slots: [
        {
          slot_id: "bedtime",
          label_es: "Noche",
          suggested_time_es: "22:00",
          items: [
            {
              drug_inn_en: "simvastatin",
              drug_inn_es: "Simvastatina",
              is_chronic: true,
              dose_text: "40 mg",
              food_instruction_es: "Con o sin comida",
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

    const nextSchedule = applyAgreedPlanToSchedule(schedule, reconciled)!;
    // Simvastatin moved out of bedtime into hold_confirm!
    expect(nextSchedule.slots.find((s) => s.slot_id === "bedtime")).toBeUndefined();
    const holdSlot = nextSchedule.slots.find((s) => s.slot_id === "hold_confirm");
    expect(holdSlot?.items.some((i) => i.drug_inn_en === "simvastatin")).toBe(true);
    // Pantoprazole appended into fasting_early!
    const fastingSlot = nextSchedule.slots.find((s) => s.slot_id === "fasting_early");
    expect(fastingSlot?.items.some((i) => i.drug_inn_en === "pantoprazole" && i.dose_text === "40 mg")).toBe(true);

    const cfg: PrintableScheduleConfig = {
      startDateIso: "2026-12-14",
      checklistMode: "weekdays",
      includeInteractions: true,
      includeRecommendations: true,
      includeUrgentAlarms: true,
      customFooterNote: "",
      rowOverrides: {
        simvastatin: {
          drug_inn_en: "simvastatin",
          dose_text: "40 mg",
          frequency_label_es: "1 vez al día",
          times_text: "22:00",
          duration_days: null,
          duration_label_es: "Continuo",
          food_instruction_es: "Con o sin comida",
          interaction_note_es: "",
          recommendation_es: "",
        },
      },
    };
    const nextCfg = applyAgreedPlanToScheduleConfig(cfg, reconciled)!;
    expect(nextCfg.rowOverrides.simvastatin).toBeUndefined();
  });

  it("relocates frequency-changed active drugs across pillbox slots and preserves swapped-out stopped drugs in hold_confirm", () => {
    const baseSchedule: DailySchedulePlan = {
      slots: [
        {
          slot_id: "with_breakfast",
          label_es: "Mañana",
          suggested_time_es: "08:30",
          items: [
            {
              drug_inn_en: "clopidogrel",
              drug_inn_es: "Clopidogrel",
              is_chronic: true,
              dose_text: null,
              food_instruction_es: "Con o sin comidas",
              badges_es: [],
              do_not_crush: false,
              swallowing_note_es: null,
            },
            {
              drug_inn_en: "rosuvastatin",
              drug_inn_es: "Rosuvastatina",
              is_chronic: true,
              dose_text: null,
              food_instruction_es: "Con o sin comidas",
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

    const plan: AgreedActionPlan = {
      decisions: [],
      follow_up_labs: [],
      clinician_note_es: "",
      created_date_iso: "2026-12-15",
      posologies: [
        {
          drug_inn_en: "pantoprazole",
          drug_display_es: "Pantoprazol",
          status: "start",
          dose_value: 40,
          dose_unit: "mg",
          frequency_code: "q24h_fasting",
          timing_note_es: "Reemplaza a Omeprazol",
        },
        {
          drug_inn_en: "rosuvastatin",
          drug_display_es: "Rosuvastatina",
          status: "adjust",
          dose_value: 10,
          dose_unit: "mg",
          frequency_code: "q24h_pm",
        },
        {
          drug_inn_en: "omeprazole",
          drug_display_es: "Omeprazol",
          status: "stop",
          timing_note_es: "Sustituido por Pantoprazol",
        },
      ],
    };

    const next = applyAgreedPlanToSchedule(baseSchedule, plan)!;
    // Pantoprazol lands in fasting_early with explicit fasting instruction + 40 mg
    const fasting = next.slots.find((s) => s.slot_id === "fasting_early");
    expect(fasting?.items.some((i) => i.drug_inn_en === "pantoprazole" && i.dose_text === "40 mg")).toBe(true);
    expect(fasting?.items[0].food_instruction_es.toLowerCase()).toContain("en ayunas");
    // Rosuvastatin relocated cleanly from with_breakfast -> bedtime!
    const breakfast = next.slots.find((s) => s.slot_id === "with_breakfast");
    expect(breakfast?.items.some((i) => i.drug_inn_en === "rosuvastatin")).toBe(false);
    const bedtime = next.slots.find((s) => s.slot_id === "bedtime");
    expect(bedtime?.items.some((i) => i.drug_inn_en === "rosuvastatin" && i.dose_text === "10 mg")).toBe(true);
    const rosuRow = defaultRowFromItem(bedtime!.items[0], bedtime!.suggested_time_es, "bedtime");
    const rosuBands = resolveBandsForRow("bedtime", rosuRow);
    expect(rosuBands.bands[0]).toEqual({ bandId: "noche", timeLabel: "22:00" });

    // applyAgreedPlanToScheduleConfig preserves explicit "En ayunas" for q24h_fasting after live swap
    const postSwapCfg: PrintableScheduleConfig = {
      startDateIso: "2026-12-15",
      checklistMode: "weekdays",
      includeInteractions: true,
      includeRecommendations: true,
      includeUrgentAlarms: true,
      customFooterNote: "",
      rowOverrides: {
        pantoprazole: {
          drug_inn_en: "pantoprazole",
          dose_text: "",
          frequency_label_es: "1 vez al día",
          times_text: "07:30",
          duration_days: null,
          duration_label_es: "Continuo",
          food_instruction_es: "30–60 min antes del desayuno",
          interaction_note_es: "",
          recommendation_es: "",
          slot_override: "before_breakfast",
        },
      },
    };
    const mergedCfg = applyAgreedPlanToScheduleConfig(postSwapCfg, plan)!;
    expect(mergedCfg.rowOverrides.pantoprazole.food_instruction_es.toLowerCase()).toContain("en ayunas");

    // Swapped-out Omeprazol STILL appears in hold_confirm as SUSPENDIDO!
    const hold = next.slots.find((s) => s.slot_id === "hold_confirm");
    expect(hold?.items.some((i) => i.drug_inn_en === "omeprazole")).toBe(true);
    expect(hold?.items[0].recommendation_es).toContain("Sustituido por Pantoprazol");
  });

  it("blocks QR/pillbox with critical SAME_CLASS_DUPLICATE_POSOLOGY until statin duplication is resolved & cleanly flips winner", () => {
    const statinDup: DuplicateIngredientAlert = {
      inn_en: "class:statins",
      inn_es: "Estatinas (Inhibidores de HMG-CoA reductasa)",
      source_inputs: ["Atorvastatina", "Rosuvastatina"],
      severity: "major",
      duplication_kind: "same_class",
      class_id: "statins",
      class_label_es: "Estatinas (Inhibidores de HMG-CoA reductasa)",
      involved_inns_en: ["atorvastatin", "rosuvastatin"],
      involved_inns_es: ["Atorvastatina", "Rosuvastatina"],
      title_es: "Duplicidad terapéutica de estatinas: Atorvastatina + Rosuvastatina",
      patient_summary_es: "Tienes dos medicamentos distintos para el colesterol.",
      caregiver_action_es: "Confirmar cuál única estatina debe quedar en el pastillero.",
      clinical_detail_es: "Duplicidad terapéutica de estatinas.",
      resolution_summary_es: "Rosuvastatina tiene menos cruces CYP3A4.",
      head_to_head_candidates: [],
    };

    const atorvaRef = makePosologyRef({
      inn_en: "atorvastatin",
      inn_es: "Atorvastatina",
      default_frequency_code: "q24h_pm",
      typical_regimens: [
        {
          regimen_id: "atorva_40",
          label_es: "40 mg · c/24 h",
          indication_es: "Dislipidemia",
          dose_value: 40,
          unit: "mg",
          frequency_code: "q24h_pm",
          duration_days_hint: null,
          population: "adult",
        },
      ],
    });
    const rosuRef = makePosologyRef({
      inn_en: "rosuvastatin",
      inn_es: "Rosuvastatina",
      default_frequency_code: "q24h_pm",
      typical_regimens: [
        {
          regimen_id: "rosu_20",
          label_es: "20 mg · c/24 h",
          indication_es: "Dislipidemia",
          dose_value: 20,
          unit: "mg",
          frequency_code: "q24h_pm",
          duration_days_hint: null,
          population: "adult",
        },
      ],
    });

    const data = makeBaseAnalyzeResponse({
      drugs: [
        {
          drug: { resolved: true, inn_en: "atorvastatin", inn_es: "Atorvastatina", input_query: "Atorvastatina" },
        },
        {
          drug: { resolved: true, inn_en: "rosuvastatin", inn_es: "Rosuvastatina", input_query: "Rosuvastatina" },
        },
      ] as unknown as AnalyzeResponse["drugs"],
      duplicate_alerts: [statinDup],
      posology_references: [atorvaRef, rosuRef],
    });

    // 1. Before resolution (empty posologies): critical SAME_CLASS_DUPLICATE_POSOLOGY fires
    const emptyAlerts = evaluatePosologyAlerts([], data);
    expect(
      emptyAlerts.some(
        (a) => a.rule_id === "SAME_CLASS_DUPLICATE_POSOLOGY" && a.severity === "critical",
      ),
    ).toBe(true);

    // 2. Both statins active in Step 2: still critical!
    const bothActive: AgreedDrugPosology[] = [
      {
        drug_inn_en: "atorvastatin",
        drug_display_es: "Atorvastatina",
        status: "keep",
        dose_value: 40,
        dose_unit: "mg",
        frequency_code: "q24h_pm",
      },
      {
        drug_inn_en: "rosuvastatin",
        drug_display_es: "Rosuvastatina",
        status: "keep",
        dose_value: 20,
        dose_unit: "mg",
        frequency_code: "q24h_pm",
      },
    ];
    const bothAlerts = evaluatePosologyAlerts(bothActive, data);
    expect(
      bothAlerts.some(
        (a) => a.rule_id === "SAME_CLASS_DUPLICATE_POSOLOGY" && a.severity === "critical",
      ),
    ).toBe(true);

    // 3. One-click resolve: keep Rosuvastatina, stop Atorvastatina -> critical alert disappears!
    const refsByInn = { atorvastatin: atorvaRef, rosuvastatin: rosuRef };
    const resolvedRosu = applyDuplicationResolutionToPosologies({
      dup: statinDup,
      keepInnEn: "rosuvastatin",
      keepDisplayEs: "Rosuvastatina",
      stopDrugs: [{ inn_en: "atorvastatin", inn_es: "Atorvastatina" }],
      currentPosologies: bothActive,
      dataDrugs: data.drugs,
      posologyRefsByInn: refsByInn,
    });
    expect(resolvedRosu.find((p) => p.drug_inn_en === "atorvastatin")?.status).toBe("stop");
    expect(resolvedRosu.find((p) => p.drug_inn_en === "rosuvastatin")?.status).toBe("keep");
    const afterResolveAlerts = evaluatePosologyAlerts(resolvedRosu, data);
    expect(afterResolveAlerts.some((a) => a.rule_id === "SAME_CLASS_DUPLICATE_POSOLOGY")).toBe(false);

    // 4. Flip clinician choice to Atorvastatina -> cleanly reactivates Atorvastatina and stops Rosuvastatina!
    const flippedAtorva = applyDuplicationResolutionToPosologies({
      dup: statinDup,
      keepInnEn: "atorvastatin",
      keepDisplayEs: "Atorvastatina",
      stopDrugs: [{ inn_en: "rosuvastatin", inn_es: "Rosuvastatina" }],
      currentPosologies: resolvedRosu,
      dataDrugs: data.drugs,
      posologyRefsByInn: refsByInn,
    });
    expect(flippedAtorva.find((p) => p.drug_inn_en === "atorvastatin")?.status).toBe("keep");
    expect(flippedAtorva.find((p) => p.drug_inn_en === "rosuvastatin")?.status).toBe("stop");
    expect(
      evaluatePosologyAlerts(flippedAtorva, data).some(
        (a) => a.rule_id === "SAME_CLASS_DUPLICATE_POSOLOGY",
      ),
    ).toBe(false);
  });

  it("v2.30.2 blocks active Fexuprazan (P-CAB) alongside active Mycophenolate mofetil until paused or Myfortic/EC-MPS is documented", () => {
    const data = makeBaseAnalyzeResponse();
    const clashingPlan: AgreedDrugPosology[] = [
      {
        drug_inn_en: "fexuprazan",
        drug_display_es: "Fexuprazán",
        status: "keep",
        dose_value: 40,
        dose_unit: "mg",
        frequency_code: "q24h_am",
      },
      {
        drug_inn_en: "mycophenolate",
        drug_display_es: "Micofenolato (Mofetilo / Sódico)",
        status: "keep",
        dose_value: 1000,
        dose_unit: "mg",
        frequency_code: "q12h",
      },
    ];

    const clashAlerts = evaluatePosologyAlerts(clashingPlan, data);
    const fexuAlert = clashAlerts.find((a) => a.alert_id === "mmf_acid_ph_clash_fexuprazan");
    expect(fexuAlert).toBeDefined();
    expect(fexuAlert?.severity).toBe("critical");
    expect(fexuAlert?.quick_fix_patch?.status).toBe("pause");

    // 1. Documenting Myfortic / EC-MPS on Mycophenolate clears the pH clash
    const withEcMps: AgreedDrugPosology[] = clashingPlan.map((p) =>
      p.drug_inn_en === "mycophenolate"
        ? { ...p, timing_note_es: "Confirmado Micofenolato sódico entérico (Myfortic® / EC-MPS)" }
        : p,
    );
    expect(
      evaluatePosologyAlerts(withEcMps, data).some((a) => a.alert_id === "mmf_acid_ph_clash_fexuprazan"),
    ).toBe(false);

    // 2. Pausing Fexuprazan also clears the pH clash
    const withPausedFexu: AgreedDrugPosology[] = clashingPlan.map((p) =>
      p.drug_inn_en === "fexuprazan" ? { ...p, status: "pause", resume_days: 7 } : p,
    );
    expect(
      evaluatePosologyAlerts(withPausedFexu, data).some((a) => a.alert_id === "mmf_acid_ph_clash_fexuprazan"),
    ).toBe(false);
  });
});
