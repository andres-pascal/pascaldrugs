import { describe, expect, it } from "vitest";
import {
  buildPrintSafetyAudit,
  extractFinalRegimenForPrintAudit,
} from "../printSafetyAudit";
import type { AgreedActionPlan, AnalyzeResponse } from "../types";

function makeMockAnalysis(overrides: Partial<AnalyzeResponse> = {}): AnalyzeResponse {
  return {
    app_name: "Concomitant Pascal",
    lang: "es",
    disclaimer_es: "No-SaMD",
    overall_vigilance_level: "standard",
    overall_headline_patient_es: "",
    overall_headline_caregiver_es: "",
    overall_headline_clinical_es: "",
    incomplete_coverage_warning_es: null,
    profile_echo: {
      age_band: "65-79",
      country_iso2: "CO",
      sex: "unspecified",
      treatment_duration: "chronic",
      renal_status: "normal",
      hepatic_status: "normal",
      pregnant: false,
      lactating: false,
      allergies: [],
      exposures: [],
      known_genotypes: [],
    },
    country_context: {
      iso2: "CO",
      name_es: "Colombia",
      country_name_es: "Colombia",
      primary_biogeographical_group: "Latino",
      primary_biogeographical_group_es: "Latino",
      emergency_number_es: "123",
      adr_portal_name_es: "INVIMA",
      adr_portal_url: "https://invima.gov.co",
    } as unknown as AnalyzeResponse["country_context"],
    drugs: [
      {
        drug: {
          input_query: "Micofenolato",
          inn_en: "mycophenolate",
          inn_es: "Micofenolato (Mofetilo / Sódico)",
          resolved: true,
          is_chronic: true,
          is_paused_by_md: false,
          treatment_stage: "chronic_months",
          prescription_source: "prescribed_md",
          therapeutic_class_es: "Inmunosupresor",
          patient_role_es: "Defensas",
          resolution_source: "local_catalog",
        },
        vigilance_level: "standard",
        data_coverage: "curated_cube",
        pgx_findings: [],
        common_effects_es: [],
        red_flag_symptoms_es: [],
        practical_tips_es: [],
      },
      {
        drug: {
          input_query: "Omeprazol",
          inn_en: "omeprazole",
          inn_es: "Omeprazol",
          resolved: true,
          is_chronic: true,
          is_paused_by_md: false,
          treatment_stage: "chronic_months",
          prescription_source: "prescribed_md",
          therapeutic_class_es: "IBP",
          patient_role_es: "Estómago",
          resolution_source: "local_catalog",
        },
        vigilance_level: "priority",
        data_coverage: "curated_cube",
        pgx_findings: [],
        common_effects_es: [],
        red_flag_symptoms_es: [],
        practical_tips_es: [],
      },
      {
        drug: {
          input_query: "Metformina",
          inn_en: "metformin",
          inn_es: "Metformina",
          resolved: true,
          is_chronic: true,
          is_paused_by_md: false,
          treatment_stage: "chronic_months",
          prescription_source: "prescribed_md",
          therapeutic_class_es: "Antidiabético",
          patient_role_es: "Azúcar",
          resolution_source: "local_catalog",
        },
        vigilance_level: "standard",
        data_coverage: "curated_cube",
        pgx_findings: [],
        common_effects_es: [],
        red_flag_symptoms_es: [],
        practical_tips_es: [],
      },
    ] as unknown as AnalyzeResponse["drugs"],
    duplicate_alerts: [],
    allergy_alerts: [],
    before_first_dose: null,
    interactions: [],
    phenoconversions: [],
    exposure_alerts: [],
    faers_co_reported_pairs: [],
    pathway_map: [],
    daily_schedule: null,
    symptom_correlations: [],
    symptom_triage: [],
    monitoring_orders: [],
    teach_back_points_es: [],
    combo_expansions_es: [],
    red_flag_checklist_es: [],
    symptoms_checklist_es: [],
    practical_tips_summary_es: [],
    consultation_questions: [],
    data_sources_used: ["FDA SPL"],
    source_health: [],
    unresolved_inputs: [],
    clinical_brief_30s: null,
    ...overrides,
  };
}

describe("printSafetyAudit (v2.31.1)", () => {
  it("extractFinalRegimenForPrintAudit excludes stopped/paused drugs and includes newly started replacements", () => {
    const base = makeMockAnalysis();
    const plan: AgreedActionPlan = {
      decisions: [],
      posologies: [
        {
          drug_inn_en: "omeprazole",
          drug_display_es: "Omeprazol",
          status: "stop",
          timing_note_es: "Sustituido por Almagato",
        },
        {
          drug_inn_en: "almagate",
          drug_display_es: "Almagato / Antiácido",
          status: "start",
          dose_value: 500,
          dose_unit: "mg",
          frequency_code: "q12h",
        },
        {
          drug_inn_en: "mycophenolate",
          drug_display_es: "Micofenolato (Mofetilo / Sódico)",
          status: "keep",
          dose_value: 1000,
          dose_unit: "mg",
          frequency_code: "q12h",
        },
      ],
      follow_up_labs: [],
      clinician_note_es: "",
      created_date_iso: "2026-12-22",
    };

    const ext = extractFinalRegimenForPrintAudit(base, plan);
    expect(ext.activeDisplayNames).toContain("Almagato / Antiácido");
    expect(ext.activeDisplayNames).toContain("Micofenolato");
    expect(ext.activeDisplayNames).toContain("Metformina");
    expect(ext.activeDisplayNames).not.toContain("Omeprazol");
    expect(ext.stoppedOrPausedDisplayNames).toEqual(["Omeprazol (suspendido)"]);
  });

  it("returns passed_clean when final re-evaluation finds zero interactions or alerts", () => {
    const fresh = makeMockAnalysis();
    const ext = extractFinalRegimenForPrintAudit(fresh, null);
    const audit = buildPrintSafetyAudit({
      freshAnalysis: fresh,
      extraction: ext,
      agreedPlan: null,
      templateMode: "agreed_plan",
      auditSource: "live_final_reanalysis",
      verifiedAtEs: "22/12/2026 20:40",
    });
    expect(audit.status).toBe("passed_clean");
    expect(audit.blocking_items).toHaveLength(0);
    expect(audit.caution_items).toHaveLength(0);
    expect(audit.headline_es).toContain("APROBADA");
  });

  it("returns passed_with_cautions for moderate spacing-only interactions", () => {
    const fresh = makeMockAnalysis({
      interactions: [
        {
          finding_id: "ddi:almagate:mycophenolate",
          drug_a_es: "Almagato",
          drug_b_es: "Micofenolato",
          drug_a_en: "almagate",
          drug_b_en: "mycophenolate",
          involved_drugs_en: ["almagate", "mycophenolate"],
          severity: "moderate",
          actionability_tier: "adjust_monitor",
          resolution_owner: "pharmacist",
          interaction_context: "chronic_plus_acute",
          mechanism_type: "PK",
          shared_pathways: ["Quelación GI"],
          title_es: "Quelación por Mg²⁺/Al³⁺ reduce absorción de Micofenolato",
          clinical_detail_es: "Separar al menos 2 horas.",
          management_es: "Separar tomas ≥2 horas.",
          spacing_solvable: true,
          spacing_note_es: "Separar ≥2 h de Micofenolato.",
          source: "FDA SPL",
        } as unknown as AnalyzeResponse["interactions"][number],
      ],
    });
    const ext = extractFinalRegimenForPrintAudit(fresh, null);
    const audit = buildPrintSafetyAudit({
      freshAnalysis: fresh,
      extraction: ext,
      agreedPlan: null,
      templateMode: "fridge_pillbox",
      auditSource: "live_final_reanalysis",
      verifiedAtEs: "22/12/2026 20:40",
    });
    expect(audit.status).toBe("passed_with_cautions");
    expect(audit.blocking_items).toHaveLength(0);
    expect(audit.caution_items).toHaveLength(1);
    expect(audit.caution_items[0].action_note_es).toContain("≥2 h");
  });

  it("returns persisting_alerts when a major interaction persists — and clears MMF+PPI only when Myfortic®/EC-MPS is explicitly documented", () => {
    const freshWithMajor = makeMockAnalysis({
      interactions: [
        {
          finding_id: "ddi:mycophenolate:omeprazole",
          drug_a_es: "Micofenolato",
          drug_b_es: "Omeprazol",
          drug_a_en: "mycophenolate",
          drug_b_en: "omeprazole",
          involved_drugs_en: ["mycophenolate", "omeprazole"],
          severity: "major",
          actionability_tier: "avoid_modify",
          resolution_owner: "prescriber",
          interaction_context: "chronic_plus_chronic",
          mechanism_type: "PK",
          shared_pathways: ["pH gástrico"],
          title_es: "Omeprazol reduce absorción de Micofenolato mofetilo",
          clinical_detail_es: "Evitar combinación con MMF o cambiar a Myfortic®.",
          management_es: "Sustituir IBP o confirmar EC-MPS.",
          spacing_solvable: false,
          source: "FDA SPL",
        } as unknown as AnalyzeResponse["interactions"][number],
      ],
    });

    // Without Myfortic® confirmation -> MUST flag persisting_alerts!
    const ext1 = extractFinalRegimenForPrintAudit(freshWithMajor, null);
    const audit1 = buildPrintSafetyAudit({
      freshAnalysis: freshWithMajor,
      extraction: ext1,
      agreedPlan: null,
      templateMode: "agreed_plan",
      auditSource: "live_final_reanalysis",
      verifiedAtEs: "22/12/2026 20:41",
    });
    expect(audit1.status).toBe("persisting_alerts");
    expect(audit1.blocking_items).toHaveLength(1);
    expect(audit1.headline_es).toContain("PERSISTE");

    // With explicit Myfortic® / EC-MPS note on mycophenolate -> passes cleanly!
    const planMyfortic: AgreedActionPlan = {
      decisions: [],
      posologies: [
        {
          drug_inn_en: "mycophenolate",
          drug_display_es: "Micofenolato",
          status: "adjust",
          dose_value: 720,
          dose_unit: "mg",
          frequency_code: "q12h",
          timing_note_es: "Micofenolato sódico entérico (Myfortic® / EC-MPS) — inmune al pH gástrico",
        },
        {
          drug_inn_en: "omeprazole",
          drug_display_es: "Omeprazol",
          status: "keep",
          dose_value: 20,
          dose_unit: "mg",
          frequency_code: "q24h_fasting",
        },
      ],
      follow_up_labs: [],
      clinician_note_es: "",
      created_date_iso: "2026-12-22",
    };
    const ext2 = extractFinalRegimenForPrintAudit(freshWithMajor, planMyfortic);
    expect(ext2.hasExplicitMyforticNote).toBe(true);
    const audit2 = buildPrintSafetyAudit({
      freshAnalysis: freshWithMajor,
      extraction: ext2,
      agreedPlan: planMyfortic,
      templateMode: "agreed_plan",
      auditSource: "live_final_reanalysis",
      verifiedAtEs: "22/12/2026 20:42",
    });
    expect(audit2.status).toBe("passed_clean");
    expect(audit2.blocking_items).toHaveLength(0);
  });

  it("sends canonical inn_en for slash-display drugs and recognizes Peldaño 5 documented anchor monitoring without downgrading unaddressed DDIs (v2.31.2)", () => {
    const base = makeMockAnalysis({
      hospital_safety: {
        is_hospital_mode: true,
        active_triggers_es: ["Hipoalbuminemia"],
        axis_summaries: [],
        findings: [
          {
            finding_id: "hosp:nutrition:albumin_free:mycophenolate",
            axis: "nutritional_route",
            severity: "major",
            trigger_flags: ["hypoalbuminemia_malnutrition"],
            drug_inn_en: "mycophenolate",
            drug_inn_es: "Micofenolato (Mofetilo / Sódico)",
            involved_drugs_es: ["Micofenolato (Mofetilo / Sódico)"],
            mechanism_code: "albumin_free_fraction_toxicity",
            title_es: "Micofenolato: unión a albúmina >90 % — aumento de fracción libre activa",
            clinical_detail_es: "MPA unido ~97 % a albúmina.",
            patient_summary_es: "Requiere vigilancia estrecha.",
            action_cue_es: "Vigilar hemograma completo (CBC/RAN), tolerancia digestiva y albúmina.",
            monitoring_cues_es: ["Hemograma completo (CBC/RAN)", "Albúmina sérica"],
            linked_lab_exam_ids: ["cbc_anc"],
            source_citation: "FDA CellCept §12.3",
            official_reference_url: "https://dailymed.nlm.nih.gov/dailymed/",
            structured_options: [],
          },
        ],
        do_not_crush_list_es: [],
        npo_bridge_drugs_es: [],
        no_samd_disclaimer_es: "No-SaMD",
      } as unknown as AnalyzeResponse["hospital_safety"],
    });

    const planWithAnchor: AgreedActionPlan = {
      decisions: [
        {
          option_id: "opt_mbe_support:mycophenolate",
          action_type: "monitor_keep",
          target_drug_es: "Micofenolato",
          label_es: "Mantener Micofenolato con vigilancia de CBC/RAN, tolerancia GI y albúmina",
          evidence_kind: "clinical_monitoring",
          evidence_grade_es: "Peldaño 5 · Vigilancia ancla",
          acknowledged_finding_ids: ["hosp:nutrition:albumin_free:mycophenolate"],
          monitoring_cues_es: ["Hemograma (CBC/RAN)", "Albúmina sérica"],
        },
      ],
      posologies: [
        {
          drug_inn_en: "almagate",
          drug_display_es: "Almagato / Antiácido",
          status: "start",
          dose_value: 1000,
          dose_unit: "mg",
          frequency_code: "q8h",
        },
        {
          drug_inn_en: "mycophenolate",
          drug_display_es: "Micofenolato",
          status: "keep",
          dose_value: 1000,
          dose_unit: "mg",
          frequency_code: "q12h",
        },
        {
          drug_inn_en: "omeprazole",
          drug_display_es: "Omeprazol",
          status: "stop",
        },
      ],
      follow_up_labs: ["Hemograma completo (CBC/RAN)"],
      clinician_note_es: "",
      created_date_iso: "2026-12-23",
    };

    const ext = extractFinalRegimenForPrintAudit(base, planWithAnchor);
    // API payload uses canonical 'almagate' (NEVER raw slash display string that could split!)
    expect(ext.activeEntries.find((e) => e.name === "almagate")).toBeDefined();
    expect(ext.activeDisplayNames).toContain("Almagato / Antiácido");

    const audit = buildPrintSafetyAudit({
      freshAnalysis: base,
      extraction: ext,
      agreedPlan: planWithAnchor,
      templateMode: "agreed_plan",
      auditSource: "live_final_reanalysis",
      verifiedAtEs: "23/12/2026 09:00",
    });
    expect(audit.status).toBe("passed_with_documented_monitoring");
    expect(audit.blocking_items).toHaveLength(0);
    expect(audit.documented_anchor_items).toHaveLength(1);
    expect(audit.documented_anchor_items[0].documented_decision_grade_es).toContain("Peldaño 5");

    // Safety guardrail: opt_mbe_support:mycophenolate MUST NEVER downgrade an unaddressed major DDI!
    const baseWithUnaddressedDdi = makeMockAnalysis({
      hospital_safety: base.hospital_safety,
      interactions: [
        {
          finding_id: "ddi:mycophenolate:omeprazole",
          drug_a_es: "Micofenolato",
          drug_b_es: "Omeprazol",
          drug_a_en: "mycophenolate",
          drug_b_en: "omeprazole",
          involved_drugs_en: ["mycophenolate", "omeprazole"],
          severity: "major",
          actionability_tier: "avoid_modify",
          resolution_owner: "prescriber",
          interaction_context: "chronic_plus_chronic",
          mechanism_type: "PK",
          shared_pathways: ["pH gástrico"],
          title_es: "Omeprazol reduce absorción de Micofenolato mofetilo",
          clinical_detail_es: "Evitar combinación con MMF.",
          management_es: "Sustituir IBP.",
          spacing_solvable: false,
          source: "FDA SPL",
        } as unknown as AnalyzeResponse["interactions"][number],
      ],
    });
    const auditStrict = buildPrintSafetyAudit({
      freshAnalysis: baseWithUnaddressedDdi,
      extraction: ext,
      agreedPlan: planWithAnchor,
      templateMode: "agreed_plan",
      auditSource: "live_final_reanalysis",
      verifiedAtEs: "23/12/2026 09:01",
    });
    expect(auditStrict.status).toBe("persisting_alerts");
    expect(auditStrict.blocking_items).toHaveLength(1);
    expect(auditStrict.documented_anchor_items).toHaveLength(1);
  });

  it("Gate 15 (v2.33.0): extractFinalRegimenForPrintAudit propagates explicit confirmed_formulation even without regex note text", () => {
    const base = makeMockAnalysis();
    const planWithExplicitFormulation: AgreedActionPlan = {
      decisions: [],
      posologies: [
        {
          drug_inn_en: "mycophenolate",
          drug_display_es: "Micofenolato",
          status: "adjust",
          confirmed_formulation: "mycophenolate_ec_mps",
          timing_note_es: "Tomar c/12h",
        },
      ],
      follow_up_labs: [],
      clinician_note_es: "",
      created_date_iso: "2026-12-23",
    };
    const ext = extractFinalRegimenForPrintAudit(base, planWithExplicitFormulation);
    expect(ext.hasExplicitMyforticNote).toBe(true);
    const mmfEntry = ext.activeEntries.find((e) => e.name === "mycophenolate");
    expect(mmfEntry?.confirmed_formulation).toBe("mycophenolate_ec_mps");
  });
});
