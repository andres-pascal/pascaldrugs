import { describe, expect, it } from "vitest";
import {
  applyOptimizerBundleToPlan,
  applySwitchConductaToPosologies,
  findTargetDrugInRegimen,
  parseDoseHintFromLabel,
} from "../planSwitchSync";
import type {
  AgreedActionPlan,
  DrugPosologyReference,
  DrugVigilanceSummary,
  FullResolutionBundle,
} from "../types";

const MOCK_DRUGS: DrugVigilanceSummary[] = [
  {
    drug: {
      input_query: "Clopidogrel",
      inn_en: "clopidogrel",
      inn_es: "Clopidogrel",
      resolved: true,
      is_chronic: true,
      is_paused_by_md: false,
      treatment_stage: "chronic_months",
      prescription_source: "prescribed_md",
      therapeutic_class_es: "Antiagregante",
      patient_role_es: "Anticoagulante/antiagregante",
      resolution_source: "local_catalog",
    },
    vigilance_level: "priority",
    data_coverage: "curated_cube",
    pgx_findings: [],
    common_effects_es: [],
    red_flag_symptoms_es: [],
    practical_tips_es: [],
  } as unknown as DrugVigilanceSummary,
  {
    drug: {
      input_query: "Omeprazol 20 mg",
      inn_en: "omeprazole",
      inn_es: "Omeprazol",
      resolved: true,
      is_chronic: true,
      is_paused_by_md: false,
      treatment_stage: "chronic_months",
      prescription_source: "prescribed_md",
      therapeutic_class_es: "IBP",
      patient_role_es: "Protector gástrico",
      resolution_source: "local_catalog",
    },
    vigilance_level: "priority",
    data_coverage: "curated_cube",
    pgx_findings: [],
    common_effects_es: [],
    red_flag_symptoms_es: [],
    practical_tips_es: [],
  } as unknown as DrugVigilanceSummary,
];

const MOCK_PANTO_REF = {
  inn_en: "pantoprazole",
  inn_es: "Pantoprazol",
  coverage_tier: "curated_v1",
  canonical_unit: "mg",
  default_frequency_code: "q24h_fasting",
  typical_regimens: [
    {
      regimen_id: "panto_40",
      label_es: "40 mg · ayunas",
      indication_es: "ERGE / gastroprotección",
      dose_value: 40,
      unit: "mg",
      frequency_code: "q24h_fasting",
      duration_days_hint: null,
      population: "adult",
    },
  ],
} as unknown as DrugPosologyReference;

describe("planSwitchSync (Conductas acordadas -> Posología)", () => {
  it("matches simple and compound target_drug_es against active drugs", () => {
    expect(findTargetDrugInRegimen("Omeprazol", MOCK_DRUGS)?.drug.inn_en).toBe("omeprazole");
    expect(findTargetDrugInRegimen("Omeprazol / Esomeprazol", MOCK_DRUGS)?.drug.inn_en).toBe("omeprazole");
    expect(findTargetDrugInRegimen("Omeprazol (IBP)", MOCK_DRUGS)?.drug.inn_en).toBe("omeprazole");
  });

  it("parses dose & frequency hints cleanly from structured labels", () => {
    expect(parseDoseHintFromLabel("Cambiar Omeprazol por Pantoprazol 40 mg/día")).toEqual({
      dose_value: 40,
      dose_unit: "mg",
      frequency_code: "q24h_am",
    });
    expect(parseDoseHintFromLabel("Cambiar IBP a Rabeprazol 20 mg c/12h")).toEqual({
      dose_value: 20,
      dose_unit: "mg",
      frequency_code: "q12h",
    });
  });

  it("suspends Omeprazol and inserts Pantoprazol as Iniciar (nuevo) 40 mg on check, then reverts cleanly on uncheck", () => {
    const res1 = applySwitchConductaToPosologies({
      optionId: "omep_clopi_panto",
      isSelecting: true,
      actionType: "switch_drug",
      targetDrugEs: "Omeprazol",
      labelEs: "Cambiar Omeprazol por Pantoprazol 40 mg/día",
      replacementInnEn: "pantoprazole",
      replacementDisplayEs: "Pantoprazol",
      currentPosologies: [],
      dataDrugs: MOCK_DRUGS,
      posologyRefsByInn: { pantoprazole: MOCK_PANTO_REF },
      linkedByOption: {},
    });

    const omep = res1.nextPosologies.find((p) => p.drug_inn_en === "omeprazole");
    const panto = res1.nextPosologies.find((p) => p.drug_inn_en === "pantoprazole");
    expect(omep?.status).toBe("stop");
    expect(omep?.timing_note_es).toBe("Sustituido por Pantoprazol");
    expect(panto?.status).toBe("start");
    expect(panto?.dose_value).toBe(40);
    expect(panto?.dose_unit).toBe("mg");
    expect(panto?.frequency_code).toBe("q24h_fasting");
    expect(panto?.timing_note_es).toBe("Reemplaza a Omeprazol");
    expect(res1.needsReferenceFetch).toBe(false);

    // Unchecking reverts both auto-linked entries cleanly
    const res2 = applySwitchConductaToPosologies({
      optionId: "omep_clopi_panto",
      isSelecting: false,
      actionType: "switch_drug",
      targetDrugEs: "Omeprazol",
      labelEs: "Cambiar Omeprazol por Pantoprazol 40 mg/día",
      replacementInnEn: "pantoprazole",
      replacementDisplayEs: "Pantoprazol",
      currentPosologies: res1.nextPosologies,
      dataDrugs: MOCK_DRUGS,
      posologyRefsByInn: { pantoprazole: MOCK_PANTO_REF },
      linkedByOption: res1.nextLinkedByOption,
    });

    expect(res2.nextPosologies).toHaveLength(0);
    expect(res2.nextLinkedByOption).toEqual({});
  });

  it("flags needsReferenceFetch when replacement drug reference is not yet cached", () => {
    const res = applySwitchConductaToPosologies({
      optionId: "mech_family_gastroprotection_fexuprazan",
      isSelecting: true,
      actionType: "switch_drug",
      targetDrugEs: "Omeprazol",
      labelEs: "Sustituir Omeprazol por Fexuprazán (P-CAB) — misma función",
      replacementInnEn: "fexuprazan",
      replacementDisplayEs: "Fexuprazán",
      currentPosologies: [],
      dataDrugs: MOCK_DRUGS,
      posologyRefsByInn: {},
      linkedByOption: {},
    });

    expect(res.needsReferenceFetch).toBe(true);
    expect(res.addedReplacementKey).toBe("fexuprazan");
    expect(res.nextPosologies.find((p) => p.drug_inn_en === "omeprazole")?.status).toBe("stop");
    expect(res.nextPosologies.find((p) => p.drug_inn_en === "fexuprazan")?.status).toBe("start");
  });

  it("v2.30.0 sequentially applies a 2-step Conflict Graph optimal path without clobbering prior swaps", () => {
    const step1 = applySwitchConductaToPosologies({
      optionId: "opt_swap:omeprazole_to_famotidine",
      isSelecting: true,
      actionType: "switch_drug",
      targetDrugEs: "Omeprazol",
      labelEs: "Sustituir Omeprazol por Famotidina",
      replacementInnEn: "famotidine",
      replacementDisplayEs: "Famotidina",
      currentPosologies: [],
      dataDrugs: MOCK_DRUGS,
      posologyRefsByInn: {},
      linkedByOption: {},
      customNoteEs: "Relevo simulado por Famotidina (0 cruces)",
    });

    const step2 = applySwitchConductaToPosologies({
      optionId: "opt_adj:clopidogrel",
      isSelecting: true,
      actionType: "dose_adjust",
      targetDrugEs: "Clopidogrel",
      labelEs: "Mantener Clopidogrel sin interferencia CYP2C19",
      currentPosologies: step1.nextPosologies,
      dataDrugs: MOCK_DRUGS,
      posologyRefsByInn: {},
      linkedByOption: step1.nextLinkedByOption,
      customNoteEs: "Ancla protegida sin choque CYP2C19",
    });

    expect(step2.nextPosologies.find((p) => p.drug_inn_en === "omeprazole")?.status).toBe("stop");
    expect(step2.nextPosologies.find((p) => p.drug_inn_en === "famotidine")?.status).toBe("start");
    expect(step2.nextPosologies.find((p) => p.drug_inn_en === "clopidogrel")?.status).toBe("adjust");
    expect(step2.nextPosologies.find((p) => p.drug_inn_en === "clopidogrel")?.timing_note_es).toContain(
      "Ancla protegida",
    );
  });

  it("v2.30.2 respects pauseResumeDays consistently and never clips replacement drug names in timing_note_es", () => {
    const paused = applySwitchConductaToPosologies({
      optionId: "opt_mbe_deprescribe_ppi:omeprazole",
      isSelecting: true,
      actionType: "pause_temporary",
      targetDrugEs: "Omeprazol",
      labelEs: "Reevaluar indicación estricta de Omeprazol / desescalar",
      currentPosologies: [],
      dataDrugs: MOCK_DRUGS,
      posologyRefsByInn: {},
      linkedByOption: {},
      customNoteEs: "Desescalada gradual / reevaluación clínica de Omeprazol",
      pauseResumeDays: 7,
    });
    expect(paused.nextPosologies.find((p) => p.drug_inn_en === "omeprazole")?.resume_days).toBe(7);

    const swapped = applySwitchConductaToPosologies({
      optionId: "opt_swap:omeprazole_to_famotidine",
      isSelecting: true,
      actionType: "switch_drug",
      targetDrugEs: "Omeprazol",
      labelEs: "Sustituir Omeprazol por Famotidina",
      replacementInnEn: "famotidine",
      replacementDisplayEs: "Famotidina",
      currentPosologies: [],
      dataDrugs: MOCK_DRUGS,
      posologyRefsByInn: {},
      linkedByOption: {},
      customNoteEs: "Relevo simulado por Famotidina (menor carga de cruces en simulación)",
    });
    expect(swapped.nextPosologies.find((p) => p.drug_inn_en === "omeprazole")?.timing_note_es).toContain(
      "Sustituido por Famotidina",
    );
    expect(swapped.nextPosologies.find((p) => p.drug_inn_en === "famotidine")?.timing_note_es).toContain(
      "Reemplaza a Omeprazol",
    );
  });

  it("v2.31.0 applyOptimizerBundleToPlan syncs multi-swap, explicit null resume_days, Myfortic EC-MPS 140-char note, anchor labs, and batchMutations atomically", () => {
    const mkDrug = (inn_en: string, inn_es: string, input_query: string): DrugVigilanceSummary =>
      ({
        drug: {
          input_query,
          inn_en,
          inn_es,
          resolved: true,
          is_chronic: true,
          is_paused_by_md: false,
          treatment_stage: "chronic_months",
          prescription_source: "prescribed_md",
          therapeutic_class_es: "Medicamento",
          patient_role_es: "Tratamiento",
          resolution_source: "local_catalog",
        },
        vigilance_level: "priority",
        data_coverage: "curated_cube",
        pgx_findings: [],
        common_effects_es: [],
        red_flag_symptoms_es: [],
        practical_tips_es: [],
      }) as unknown as DrugVigilanceSummary;

    const drugs = [
      ...MOCK_DRUGS,
      mkDrug("mycophenolate", "Micofenolato (Mofetilo / Sódico)", "Micofenolato"),
      mkDrug("amitriptyline", "Amitriptilina", "Amitriptilina"),
      mkDrug("hydrochlorothiazide", "Hidroclorotiazida", "Hidroclorotiazida"),
    ];

    const emptyPlan: AgreedActionPlan = {
      decisions: [],
      posologies: [],
      follow_up_labs: [],
      clinician_note_es: "",
      created_date_iso: "2026-12-22",
    };

    const bundle: FullResolutionBundle = {
      bundle_id: "bundle:test_integral",
      is_custom_selection: false,
      verification_status: "verified_with_anchor_monitoring",
      status_badge_es: "Solución integral 4/4 (con vigilancia)",
      summary_es: "Cobertura integral verificada.",
      total_problems_count: 4,
      problems_actively_resolved_count: 3,
      problems_auto_resolved_cascade_count: 0,
      problems_mitigated_count: 0,
      problems_anchor_monitoring_count: 1,
      problems_unresolved_count: 0,
      minimal_steps_count: 4,
      redundant_steps_pruned_count: 0,
      anchors_preserved: true,
      organ_shift_status: "none",
      organ_shifts: [],
      alerts_before: {
        total_risk_score: 120,
        major_ddi: 1,
        moderate_ddi: 2,
        phenoconversions: 1,
        pgx_actionable: 0,
        allergies: 0,
        duplications: 0,
        organ_contra: 0,
        hospital_4axis_critical: 0,
        hospital_4axis_major: 1,
        acb_total: 3,
      },
      alerts_after: {
        total_risk_score: 18,
        major_ddi: 0,
        moderate_ddi: 0,
        phenoconversions: 0,
        pgx_actionable: 0,
        allergies: 0,
        duplications: 0,
        organ_contra: 0,
        hospital_4axis_critical: 0,
        hospital_4axis_major: 1,
        acb_total: 1,
      },
      resolved_edge_ids: ["e1", "e2", "e3"],
      mitigated_edge_ids: [],
      monitored_anchor_edge_ids: ["e4"],
      remaining_edge_ids: [],
      steps: [
        {
          option_id: "opt_swap:amitriptyline_to_venlafaxine",
          action_type: "switch_drug",
          source_drug_inn_en: "amitriptyline",
          source_drug_es: "Amitriptilina",
          replacement_drug_inn_en: "venlafaxine",
          replacement_drug_es: "Venlafaxina",
          summary_es: "Sustituir Amitriptilina por Venlafaxina",
          mechanism_basis_es: "IRSN sin prolongación QTc ni ACB alto",
          mbe_basis_es: "1.ª línea dolor neuropático",
          monitoring_labs_es: ["Presión arterial y Na+ sérico"],
        },
        {
          option_id: "opt_form:mycophenolate_ec_mps",
          action_type: "formulation_switch",
          source_drug_inn_en: "mycophenolate",
          source_drug_es: "Micofenolato",
          summary_es: "Confirmar o valorar Micofenolato sódico entérico (Myfortic® / EC-MPS)",
          mechanism_basis_es: "Liberación entérica inmune al pH gástrico",
          mbe_basis_es: "FDA SPL / AST Trasplante",
          suggested_timing_note_es: "Inmune al pH gástrico incluso junto a IBP/P-CAB",
        },
        {
          option_id: "opt_pause_state:hydrochlorothiazide",
          action_type: "pause_temporary",
          source_drug_inn_en: "hydrochlorothiazide",
          source_drug_es: "Hidroclorotiazida",
          summary_es: "Pausar temporalmente Hidroclorotiazida mientras se corrige K+",
          mechanism_basis_es: "Evita agravar hipokalemia",
          mbe_basis_es: "Conciliación clínica",
          suggested_resume_days: 7,
        },
        {
          option_id: "opt_mbe_support:mycophenolate",
          action_type: "monitor_keep",
          source_drug_inn_en: "mycophenolate",
          source_drug_es: "Micofenolato",
          summary_es: "Mantener Micofenolato con monitoreo de albúmina y hemograma",
          mechanism_basis_es: "Fracción libre aumentada en hipoalbuminemia",
          mbe_basis_es: "Guías AST Trasplante",
          monitoring_labs_es: ["Albúmina sérica y fracción libre / TDM", "Hemograma completo (CBC / RAN)"],
        },
      ],
      problem_coverage: [],
      anchor_monitoring_protocols_es: ["Micofenolato: Albúmina sérica y hemograma"],
      cross_candidate_clashes: [],
      redundant_selection_hints: [],
      resulting_regimen_inns_en: ["mycophenolate", "venlafaxine"],
      resulting_regimen_display_es: ["Micofenolato", "Venlafaxina"],
    };

    const res = applyOptimizerBundleToPlan({
      bundle,
      currentPlan: emptyPlan,
      dataDrugs: drugs,
      posologyRefsByInn: {},
      linkedByOption: {},
      resumeDaysOverrides: { "opt_pause_state:hydrochlorothiazide": null },
    });

    expect(res.nextPlan.decisions.length).toBe(4);
    expect(res.nextPlan.posologies?.find((p) => p.drug_inn_en === "amitriptyline")?.status).toBe("stop");
    expect(res.nextPlan.posologies?.find((p) => p.drug_inn_en === "venlafaxine")?.status).toBe("start");
    const hctzRow = res.nextPlan.posologies?.find((p) => p.drug_inn_en === "hydrochlorothiazide");
    expect(hctzRow?.status).toBe("pause");
    expect(hctzRow?.resume_days).toBeNull();
    const mmfRow = res.nextPlan.posologies?.find((p) => p.drug_inn_en === "mycophenolate");
    expect(mmfRow?.status).toBe("adjust");
    expect(mmfRow?.timing_note_es).toMatch(/myfortic|ec-?mps/i);
    expect((mmfRow?.timing_note_es || "").length).toBeLessThanOrEqual(140);
    expect(res.nextPlan.follow_up_labs.some((l) => l.includes("Albúmina"))).toBe(true);
    expect(res.nextPlan.follow_up_labs.some((l) => l.includes("Presión arterial"))).toBe(true);
    expect(res.batchMutations).toHaveLength(2);
    expect(res.batchMutations[0]).toMatchObject({
      kind: "swap",
      replaceDrugName: "Amitriptilina",
      addDrugName: "Venlafaxina",
    });
    expect(res.batchMutations[1]).toMatchObject({
      kind: "pause",
      drugName: "Hidroclorotiazida",
      resumeDays: null,
    });
  });

  it("Gate 15 (v2.33.0): conserves 100% of monitoring_thresholds_es, epistemic_layer, confirmed_formulation, and abandonment warnings into AgreedActionPlan", () => {
    const mkDrug = (inn_en: string, inn_es: string): DrugVigilanceSummary =>
      ({
        drug: {
          input_query: inn_es,
          inn_en,
          inn_es,
          resolved: true,
          is_chronic: true,
          is_paused_by_md: false,
          treatment_stage: "chronic_months",
          prescription_source: "prescribed_md",
          therapeutic_class_es: "Demo",
          patient_role_es: "Demo",
          resolution_source: "local_catalog",
        },
        vigilance_level: "priority",
        data_coverage: "full_curated",
        pgx_findings: [],
        common_effects_es: [],
        red_flag_symptoms_es: [],
        practical_tips_es: [],
      }) as unknown as DrugVigilanceSummary;

    const bundle: FullResolutionBundle = {
      bundle_id: "bundle:gate15",
      is_custom_selection: false,
      verification_status: "pathology_abandonment_risk",
      status_badge_es: "Riesgo de abandono",
      summary_es: "Prueba Gate 15",
      total_problems_count: 2,
      problems_actively_resolved_count: 1,
      problems_auto_resolved_cascade_count: 0,
      problems_mitigated_count: 1,
      problems_anchor_monitoring_count: 0,
      problems_unresolved_count: 0,
      minimal_steps_count: 2,
      redundant_steps_pruned_count: 0,
      anchors_preserved: true,
      organ_shift_status: "none",
      organ_shifts: [],
      alerts_before: {
        total_risk_score: 20, major_ddi: 1, moderate_ddi: 0, phenoconversions: 0,
        pgx_actionable: 0, allergies: 0, duplications: 0, organ_contra: 0,
        hospital_4axis_critical: 1, hospital_4axis_major: 0, acb_total: 0,
      },
      alerts_after: {
        total_risk_score: 5, major_ddi: 0, moderate_ddi: 0, phenoconversions: 0,
        pgx_actionable: 0, allergies: 0, duplications: 0, organ_contra: 0,
        hospital_4axis_critical: 0, hospital_4axis_major: 0, acb_total: 0,
      },
      resolved_edge_ids: ["e1"],
      mitigated_edge_ids: ["e2"],
      monitored_anchor_edge_ids: [],
      remaining_edge_ids: [],
      steps: [
        {
          option_id: "opt_form:mycophenolate_ec_mps",
          action_type: "formulation_switch",
          source_drug_inn_en: "mycophenolate",
          source_drug_es: "Micofenolato",
          summary_es: "Confirmar Myfortic® (EC-MPS)",
          mechanism_basis_es: "Inmune al pH gástrico",
          mbe_basis_es: "Guías AST",
          confirmed_formulation_code: "mycophenolate_ec_mps",
          epistemic_layer: "E1_DIRECT",
          monitoring_labs_es: ["Hemograma completo"],
          monitoring_thresholds_es: [
            "Umbral 1: RAN < 1.500/µL → ajustar",
            "Umbral 2: K+ > 5,5 mEq/L → escalar",
            "Umbral 3: QTc > 500 ms → suspender",
            "Umbral 4: Cr ↑ > 30 % → reevaluar",
            "Umbral 5: Albúmina < 2,5 g/dL → vigilar fracción libre",
          ],
        },
      ],
      problem_coverage: [],
      anchor_monitoring_protocols_es: [],
      cross_candidate_clashes: [],
      redundant_selection_hints: [],
      resulting_regimen_inns_en: ["mycophenolate"],
      resulting_regimen_display_es: ["Micofenolato"],
      pathology_coverage_preserved: false,
      abandoned_pathology_warnings_es: ["Anticoagulación sin cobertura activa"],
    };

    const res = applyOptimizerBundleToPlan({
      bundle,
      currentPlan: { decisions: [], posologies: [], follow_up_labs: [], clinician_note_es: "", created_date_iso: "2026-12-23" },
      dataDrugs: [mkDrug("mycophenolate", "Micofenolato")],
      posologyRefsByInn: {},
      linkedByOption: {},
    });

    // 100% of ALL 5 monitoring_thresholds_es conserved (never truncated at 4 or dropped!)
    expect(res.nextPlan.decisions[0].monitoring_thresholds_es).toHaveLength(5);
    expect(res.nextPlan.decisions[0].monitoring_cues_es).toHaveLength(6);
    expect(res.nextPlan.decisions[0].epistemic_layer).toBe("E1_DIRECT");
    for (let i = 1; i <= 5; i++) {
      expect(res.nextPlan.follow_up_labs.some((l) => l.includes(`Umbral ${i}:`))).toBe(true);
    }
    // Explicit confirmed_formulation propagated onto Step 2 posology
    const mmf = res.nextPlan.posologies?.find((p) => p.drug_inn_en === "mycophenolate");
    expect(mmf?.confirmed_formulation).toBe("mycophenolate_ec_mps");
    // Abandonment warnings propagated onto AgreedActionPlan
    expect(res.nextPlan.pathology_abandonment_warnings_es).toEqual(["Anticoagulación sin cobertura activa"]);
  });
});
