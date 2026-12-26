import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";
import { RegimenOptimizerModal } from "../RegimenOptimizerModal";
import type { AnalyzeResponse, FullResolutionBundle, RegimenOptimizeResponse } from "@/lib/types";

function makeAnalyzeFixture(careSetting: AnalyzeResponse["profile_echo"]["care_setting"] = "hospital_ward"): AnalyzeResponse {
  return {
    app_name: "Concomitant Pascal",
    lang: "es",
    disclaimer_es: "No-SaMD",
    overall_vigilance_level: "priority",
    overall_headline_patient_es: "",
    overall_headline_caregiver_es: "",
    overall_headline_clinical_es: "",
    incomplete_coverage_warning_es: null,
    profile_echo: {
      age_band: "65-79",
      sex: "unspecified",
      treatment_duration: "chronic",
      country_iso2: "CO",
      renal_status: "moderate_ckd",
      hepatic_status: "normal",
      pregnant: false,
      lactating: false,
      allergies: [],
      exposures: [],
      known_genotypes: [],
      care_setting: careSetting,
    },
    country_context: {
      iso2: "CO",
      country_name_es: "Colombia",
      locale: "es-CO",
      region: "LATAM",
      emergency_number_es: "123",
      primary_biogeographical_group: "Latino",
      primary_biogeographical_group_es: "Latino",
      secondary_groups: [],
      admixture_note_es: "",
    },
    drugs: [],
    duplicate_alerts: [],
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
    data_sources_used: [],
    source_health: [],
    unresolved_inputs: [],
    clinical_brief_30s: null,
  };
}

function makeOptimizerFixture(bundleOverrides: Partial<FullResolutionBundle> = {}): RegimenOptimizeResponse {
  const counts = {
    total_risk_score: 40,
    major_ddi: 2,
    moderate_ddi: 1,
    phenoconversions: 0,
    pgx_actionable: 0,
    allergies: 0,
    duplications: 0,
    organ_contra: 1,
    hospital_4axis_critical: 1,
    hospital_4axis_major: 1,
    acb_total: 2,
  };

  const defaultBundle: FullResolutionBundle = {
    bundle_id: "bundle:test_v2330",
    is_custom_selection: false,
    verification_status: "verified_with_anchor_monitoring",
    status_badge_es: "Cobertura con vigilancia documentada",
    summary_es: "1 ajuste activo y 1 vigilancia residual.",
    total_problems_count: 2,
    problems_actively_resolved_count: 1,
    problems_auto_resolved_cascade_count: 0,
    problems_mitigated_count: 0,
    problems_anchor_monitoring_count: 1,
    problems_unresolved_count: 0,
    minimal_steps_count: 2,
    redundant_steps_pruned_count: 0,
    anchors_preserved: true,
    organ_shift_status: "caution_monitor",
    organ_shifts: [],
    alerts_before: counts,
    alerts_after: { ...counts, total_risk_score: 12, major_ddi: 0 },
    resolved_edge_ids: ["p1"],
    mitigated_edge_ids: [],
    monitored_anchor_edge_ids: ["p2"],
    remaining_edge_ids: [],
    steps: [
      {
        option_id: "opt_enabler:patiromer",
        action_type: "add_enabler",
        source_drug_inn_en: "losartan",
        source_drug_es: "Losartán",
        replacement_drug_inn_en: "patiromer",
        replacement_drug_es: "Patirómero",
        summary_es: "Añadir Patirómero (separar ≥3 h de Levotiroxina)",
        mechanism_basis_es: "Quelante selectivo de K+ colónico",
        mbe_basis_es: "KDIGO 2024 / ESC IC",
        suggested_timing_note_es: "Separar ≥3 h de Levotiroxina y fármacos orales",
        monitoring_labs_es: ["Potasio sérico (K+)"],
        monitoring_thresholds_es: ["Mantener K+ entre 4,0 y 5,0 mEq/L", "Suspender si K+ < 3,5 mEq/L"],
        epistemic_layer: "E1_DIRECT",
      },
      {
        option_id: "opt_mon:amiodarone",
        action_type: "monitor_keep",
        source_drug_inn_en: "amiodarone",
        source_drug_es: "Amiodarona",
        summary_es: "Mantener Amiodarona con monitoreo ECG/QTc",
        mechanism_basis_es: "Ancla antiarrítmica",
        mbe_basis_es: "ESC FA 2024",
        monitoring_labs_es: ["ECG basal y seriado (QTc)"],
        monitoring_thresholds_es: ["Interrumpir si QTc > 500 ms o ΔQTc > 60 ms"],
        epistemic_layer: "E1_DIRECT",
      },
    ],
    problem_coverage: [
      {
        problem_id: "p1",
        problem_title_es: "Hiperkalemia con SRAA",
        coverage_kind: "resolved_by_direct_action",
        resolved_by_option_id: "opt_enabler:patiromer",
        action_summary_es: "Añadir Patirómero",
        monitoring_protocol_es: [],
      },
      {
        problem_id: "p2",
        problem_title_es: "Riesgo QTc con Amiodarona",
        coverage_kind: "irreducible_anchor_monitoring",
        resolved_by_option_id: "opt_mon:amiodarone",
        action_summary_es: "Vigilancia ECG",
        monitoring_protocol_es: ["Interrumpir si QTc > 500 ms"],
      },
    ],
    anchor_monitoring_protocols_es: ["Amiodarona: ECG QTc"],
    cross_candidate_clashes: [
      {
        clash_id: "clash:demo",
        severity: "moderate",
        clash_kind: "vulnerable_organ_stack_shift",
        source_problem_ids: ["p1", "p2"],
        clashing_option_ids: ["opt_enabler:patiromer"],
        involved_drugs_es: ["Patirómero"],
        title_es: "Aviso demostrativo de choque moderado",
        explanation_es: "Explicación de prueba.",
        suggested_repair_problem_id: "p1",
        suggested_repair_option_ids: ["opt_mon:amiodarone"],
        suggested_repair_summary_es: "Cambiar a SZC o protocolo de monitoreo seriado",
      },
    ],
    redundant_selection_hints: [],
    resulting_regimen_inns_en: ["losartan", "patiromer", "amiodarone"],
    resulting_regimen_display_es: ["Losartán", "Patirómero", "Amiodarona"],
    pathology_coverage_preserved: true,
    abandoned_pathology_warnings_es: [],
    ...bundleOverrides,
  };

  return {
    lang: "es",
    alert_drug_count: 2,
    show_conflict_graph: true,
    inferred_disease_codes: ["hypertension_hf", "anticoagulation"],
    active_disease_labels_es: ["HTA / IC", "Anticoagulación"],
    patient_state_tags_es: ["ERC moderada", "Hiperkalemia"],
    baseline_alerts: counts,
    headline_es: "2 conflictos activos.",
    drug_groups: [],
    conflict_problems: [
      {
        problem_id: "p1",
        problem_number: 1,
        edge_kind: "organ_4axis",
        severity: "critical",
        affected_organ_axis: "metabolic_electrolyte",
        affected_axis_label_es: "Electrolitos (K+)",
        is_hyperedge: false,
        graph_edge_ids: ["p1"],
        involved_drug_inns_en: ["losartan"],
        involved_drugs_es: ["Losartán"],
        title_es: "Hiperkalemia con SRAA",
        mechanism_short_es: "Retención renal de potasio",
        clinical_explanation_es: "SRAA eleva potasio sérico.",
        touches_protected_anchor: true,
        protected_anchor_inns_en: ["losartan"],
        resolvability: "guideline_rescue_recommended",
        resolvability_note_es: "Rescate con habilitador.",
        is_dead_end_rescued: true,
        dead_end_reason_code: "D3_PROTECTED_ANCHOR",
        dead_end_banner_es: "Fármaco ancla SRAA rescatado con quelante de K+.",
        target_mechanistic_profile: {
          therapeutic_goal_es: "Control de hiperkalemia manteniendo SRAA",
          required_mechanisms_es: ["Quelante selectivo colónico de K+"],
          excluded_pathways_es: ["Suspensión abrupta de SRAA sin alternativa"],
          example_reference_inns_es: ["Patirómero", "Ciclosilicato de zirconio sódico"],
          guideline_basis_es: "KDIGO 2024 & ESC Heart Failure 2023",
          epistemic_layer: "E3_EXPLORATORY",
          no_samd_disclaimer_es: "Orientación bibliográfica No-SaMD.",
        },
        sibling_problem_ids: [],
        recommended_option_id: "opt_enabler:patiromer",
        options: [
          {
            option_id: "opt_enabler:patiromer",
            action_type: "add_enabler",
            resolution_rung: 2,
            resolution_status: "mitigated_by_protocol",
            source_drug_inn_en: "losartan",
            source_drug_es: "Losartán",
            replacement_drug_inn_en: "patiromer",
            replacement_drug_es: "Patirómero",
            title_es: "Añadir Patirómero (habilitador SRAA)",
            suitability_tier: "optimal",
            suitability_badge_es: "Óptima",
            preserves_protected_anchors: true,
            is_default_selected: true,
            resolves_problem_ids: ["p1"],
            auto_resolves_sibling_problem_ids: [],
            persisting_or_new_conflict_titles_es: ["Requiere separación ≥3 h de Levotiroxina"],
            organ_shift_status: "caution_monitor",
            organ_shift_warnings_es: ["Advertencia orgánica 1: vigilar Mg2+", "Advertencia orgánica 2: separar levotiroxina"],
            organ_shifts: [],
            mechanism_basis_es: "Intercambio catiónico colónico K+/Ca2+",
            mbe_guideline_basis_es: "KDIGO 2024",
            support_pillar_tags: ["MBE", "Guías"],
            patient_state_fit_es: "Compatible con ERC",
            monitoring_labs_es: ["Potasio sérico", "Magnesio sérico"],
            official_sources_es: "FDA SPL / KDIGO 2024",
            rescue_kind: "add_enabler",
            epistemic_layer: "E1_DIRECT",
            monitoring_role: "primary_plan",
            monitoring_thresholds_es: ["Mantener K+ 4,0–5,0 mEq/L"],
            local_access_badge_es: "Autorización previa en Colombia (MIPRES)",
            audit_proof: {
              epistemic_layer: "E1_DIRECT",
              epistemic_label_es: "E1 · Evidencia directa en guía",
              mechanism_summary_es: "Quelante selectivo colónico de K+",
              guideline_line_es: "KDIGO 2024 · Rescate SRAA",
              organ_state_summary_es: "Sin sobrecarga renal adicional",
              local_access_summary_es: "Disponibilidad regulada CO",
              evidence_caveat_es: "Confirmar cobertura local y separación horaria ≥3 h",
            },
          },
          {
            option_id: "opt_mon:losartan",
            action_type: "monitor_keep",
            resolution_rung: 5,
            resolution_status: "monitored_anchor",
            source_drug_inn_en: "losartan",
            source_drug_es: "Losartán",
            title_es: "Mantener Losartán bajo vigilancia estrecha",
            suitability_tier: "good_with_monitoring",
            suitability_badge_es: "Peldaño 5 · Protocolo MBE y Monitoreo",
            preserves_protected_anchors: true,
            is_default_selected: false,
            resolves_problem_ids: ["p1"],
            auto_resolves_sibling_problem_ids: [],
            persisting_or_new_conflict_titles_es: [],
            organ_shift_status: "none",
            organ_shift_warnings_es: [],
            organ_shifts: [],
            mechanism_basis_es: "ARA-II",
            mbe_guideline_basis_es: "ESC 2024",
            support_pillar_tags: ["MBE"],
            patient_state_fit_es: "Vigilar K+",
            monitoring_labs_es: ["K+ en 48–72 h"],
            official_sources_es: "ESC 2024",
            rescue_kind: "monitoring_protocol",
            epistemic_layer: "E1_DIRECT",
            monitoring_role: "anchor_surveillance",
            monitoring_thresholds_es: ["Suspender si K+ > 5,5 mEq/L"],
            local_access_badge_es: "Acceso universal",
            audit_proof: {
              epistemic_layer: "E1_DIRECT",
              epistemic_label_es: "E1 · Protocolo de vigilancia",
              mechanism_summary_es: "ARA-II ancla",
              guideline_line_es: "ESC 2024",
              organ_state_summary_es: "Riesgo residual de hiperkalemia",
              local_access_summary_es: "Acceso universal",
            },
          },
        ],
      },
    ],
    default_full_bundle: defaultBundle,
    no_samd_notice_es: "No-SaMD · 0 % PHI",
  };
}

describe("Gate 14 — RegimenOptimizerModal UI Parity & Safety Contracts (v2.33.0)", () => {
  it("renders anti-automation-bias breakdown, visible OptionAuditProof+caveat without hover, monitoring_protocol badge, ALL organ_shift_warnings, add_enabler Exclude, clash repair summary, E3 guideline basis, and Step 3 preview", () => {
    const html = renderToStaticMarkup(
      React.createElement(RegimenOptimizerModal, {
        open: true,
        onClose: vi.fn(),
        data: makeAnalyzeFixture("hospital_ward"),
        appliedOptionIds: [],
        onApplySingleOption: vi.fn(),
        onApplyGraphPath: vi.fn(),
        onApplyBundle: vi.fn(),
        initialResult: makeOptimizerFixture(),
      }),
    );

    // 1. Anti-automation-bias explicit active vs residual surveillance counts
    expect(html).toContain("✓ 1 activos");
    expect(html).toContain("🛡️ 1 vigilancia residual");
    expect(html).not.toContain("Resueltos limpios 2/2");

    // 2. Always-visible FDA Criterion-4 Audit Proof strip + evidence_caveat_es (NO hover needed!)
    expect(html).toContain('data-testid="audit-proof-strip"');
    expect(html).toContain("E1 · Evidencia directa en guía");
    expect(html).toContain("Confirmar cobertura local y separación horaria ≥3 h");

    // 3. monitoring_protocol badge is NEVER suppressed + monitoring_role visible
    expect(html).toContain("⚠️ Riesgo residual bajo vigilancia");
    expect(html).toContain("Vigilancia de ancla");

    // 4. ALL organ_shift_warnings_es rendered (not only index [0]!) + persisting_or_new_conflict_titles_es
    expect(html).toContain("Advertencia orgánica 1: vigilar Mg2+");
    expect(html).toContain("Advertencia orgánica 2: separar levotiroxina");
    expect(html).toContain("Requiere separación ≥3 h de Levotiroxina");

    // 5. Exclude button enabled on add_enabler (Patirómero)
    expect(html).toContain("Excluir Patirómero");

    // 6. CrossCandidateClash suggested_repair_summary_es + TargetMechanisticProfile guideline_basis_es
    expect(html).toContain("Cambiar a SZC o protocolo de monitoreo seriado");
    expect(html).toContain("KDIGO 2024 &amp; ESC Heart Failure 2023");

    // 7. Step 3 unified consolidated Before->After + Evidence Level preview (v2.54.1)
    expect(html).toContain("Cambios aplicados / propuestos · Antes → Después (1)");
    expect(html).toContain("Sin cambiar principio activo / vigilancia (1)");
    expect(html).toContain("Nivel II");
    expect(html).toContain("Nivel IV");
  });

  it("renders mandatory red pathology abandonment alert + checkbox and disables Apply buttons when pathology_coverage_preserved is false", () => {
    const html = renderToStaticMarkup(
      React.createElement(RegimenOptimizerModal, {
        open: true,
        onClose: vi.fn(),
        data: makeAnalyzeFixture("hospital_ward"),
        appliedOptionIds: [],
        onApplySingleOption: vi.fn(),
        onApplyGraphPath: vi.fn(),
        onApplyBundle: vi.fn(),
        initialResult: makeOptimizerFixture({
          verification_status: "pathology_abandonment_risk",
          pathology_coverage_preserved: false,
          abandoned_pathology_warnings_es: [
            "Anticoagulación (FA / TEV) queda sin cobertura terapéutica tras pausar Apixabán.",
          ],
        }),
      }),
    );

    expect(html).toContain("⚠️ Riesgo de abandono terapéutico");
    expect(html).toContain("Anticoagulación (FA / TEV) queda sin cobertura terapéutica tras pausar Apixabán.");
    expect(html).toContain('type="checkbox"');
    // Apply button must be disabled until clinician explicitly checks the abandonment confirmation box
    expect(html).toMatch(/<button[^>]*disabled=""[^>]*>[\s\S]*Aplicar solución/);
  });

  it("renders visible verification error alert (never silent) and defaults to Guardia Triage lens on emergency_ed", () => {
    const html = renderToStaticMarkup(
      React.createElement(RegimenOptimizerModal, {
        open: true,
        onClose: vi.fn(),
        data: makeAnalyzeFixture("emergency_ed"),
        appliedOptionIds: [],
        onApplySingleOption: vi.fn(),
        onApplyGraphPath: vi.fn(),
        onApplyBundle: vi.fn(),
        initialResult: makeOptimizerFixture(),
        initialVerifyError: "HTTP 422: límite excedido",
      }),
    );

    expect(html).toContain("No se pudo verificar tu combinación personalizada en vivo");
    expect(html).toContain("HTTP 422: límite excedido");
    expect(html).toContain("Reintentar verificación");
    expect(html).toContain("🚨 Triaje Urgencias");
    expect(html).toMatch(/<button[^>]*disabled=""[^>]*>[\s\S]*Aplicar solución/);
  });

  it("renders Ola 2 VoI non-blocking clarification band and Level-1 Pareto 5D portfolio transitions with 34-country access", () => {
    const baseResult = makeOptimizerFixture();
    const html = renderToStaticMarkup(
      React.createElement(RegimenOptimizerModal, {
        open: true,
        onClose: vi.fn(),
        data: makeAnalyzeFixture("hospital_ward"),
        appliedOptionIds: [],
        onApplySingleOption: vi.fn(),
        onApplyGraphPath: vi.fn(),
        onApplyBundle: vi.fn(),
        initialResult: {
          ...baseResult,
          disambiguation_prompts: [
            {
              prompt_id: "voi:vka_indication",
              pivot_drug_inn_en: "warfarin",
              pivot_drug_es: "Warfarina",
              question_es:
                "¿La indicación de Warfarina corresponde a válvula protésica mecánica o fibrilación auricular no valvular?",
              has_hard_constraint_divergence: true,
              choices: [
                {
                  choice_id: "mechanical_heart_valve",
                  label_es: "Válvula protésica mecánica",
                  condition_id: "mechanical_heart_valve",
                  impact_hint_es: "Contraindica DOACs (Apixabán/Rivaroxabán/Dabigatrán).",
                },
                {
                  choice_id: "af_nonvalvular",
                  label_es: "FA no valvular / TEV",
                  condition_id: "af_nonvalvular",
                  impact_hint_es: "Habilita DOACs como alternativa de 1.ª línea.",
                },
              ],
              minimax_default_note_es:
                "Sin confirmación, Pascal asume postura conservadora minimax y evita sustituir Warfarina por DOACs.",
            },
          ],
          portfolio_optimization: {
            evaluated_problems_count: 2,
            connected_components_count: 1,
            solver_strategy: "branch_and_bound_exact",
            solver_runtime_ms: 4.2,
            country_iso2: "CO",
            country_formulary_short: "PBS / MIPRES",
            minimax_safe_note_es:
              "Postura conservadora activa: se bloquean DOACs mientras no se descarte válvula mecánica.",
            portfolios: [
              {
                portfolio_id: "pf_1",
                rank_label_es: "Óptimo Pareto #1 · Mínimo riesgo + PBS",
                pareto_frontier_rank: 1,
                evidence_tier_summary_es: "100 % 1.ª línea MBE",
                local_access_summary_es: "PBS / MIPRES: Acceso público amplio",
                pleiotropic_shared_inns_en: ["apixaban"],
                resulting_regimen_inns_en: ["apixaban", "clopidogrel", "pantoprazole"],
                resulting_regimen_display_es: ["Apixabán", "Clopidogrel", "Pantoprazol"],
                transitions: [
                  {
                    condition_id: "afib_non_valvular",
                    condition_label_es: "FA no valvular + ICP reciente",
                    line_id: "afib_pci_apix_clopi",
                    line_tier: "1L",
                    line_label_es: "Apixabán + Clopidogrel (terapia antitrombótica dual)",
                    transition_kind: "atomic_multi_drug_switch",
                    from_inns_en: ["warfarin", "aspirin"],
                    to_inns_en: ["apixaban", "clopidogrel"],
                    from_display_es: ["Warfarina", "Ácido acetilsalicílico"],
                    to_display_es: ["Apixabán", "Clopidogrel"],
                    guideline_citation_es: "ESC AF 2024 · AUGUSTUS",
                    evidence_grade_es: "1A · ECA + Guía",
                    local_access_tier_es: "Acceso público amplio (PBS)",
                    monitoring_thresholds_es: ["Hemoglobina / función renal anual"],
                  },
                ],
                alerts_before: baseResult.baseline_alerts,
                alerts_after: {
                  ...baseResult.baseline_alerts,
                  total_risk_score: 4,
                  major_ddi: 0,
                  moderate_ddi: 0,
                },
                risk_reduction_pct: 92,
                epistemic_layer: "E1_DIRECT",
              },
            ],
          },
        },
      }),
    );

    // 1. Active VoI Non-Blocking Clarification Band
    expect(html).toContain("Aclaración rápida de contexto clínico");
    expect(html).toContain("Cambia contraindicación dura");
    expect(html).toContain("Válvula protésica mecánica");
    expect(html).toContain("Continuar sin especificar");

    // 2. Nivel 1 Joint Disease-Line Portfolio Panel (Pareto 5D + 34-country access)
    expect(html).toContain("Nivel 1 · Portafolio Conjunto de Líneas Terapéuticas MBE (Pareto 5D)");
    expect(html).toContain("PBS / MIPRES");
    expect(html).toContain("Óptimo Pareto #1 · Mínimo riesgo + PBS");
    expect(html).toContain("−92 % carga de riesgo");
    expect(html).toContain("Apixabán + Clopidogrel (terapia antitrombótica dual)");
    expect(html).toContain("E1 · Guía Directa");
  });

  it("renders Ola 3 CIMA psum shortage banner, 3-Level Confidence badges, Level-2 Family Fallback (strictly E2), QuickXplain MUS/MCS & 3-Corner Pareto", () => {
    const baseResult = makeOptimizerFixture();
    const enrichedProblems = baseResult.conflict_problems ? [...baseResult.conflict_problems] : [];
    enrichedProblems[0] = {
      ...enrichedProblems[0],
      confidence_level: "level_3_irreducible_mus",
      mus_certificate: {
        problem_id: enrichedProblems[0].problem_id,
        is_unsatisfiable: true,
        solver_runtime_ms: 1.8,
        headline_es:
          "Núcleo mínimo inviable (2 restricción(es) en choque): Válvula mecánica + Capecitabina-Warfarina",
        mus_constraints: [
          {
            constraint_id: "H3:condition:mechanical_heart_valve",
            category_code: "H3",
            label_es: "Restricción dura de escenario: Válvula protésica mecánica",
            explanation_es: "Contraindica anticoagulantes directos (ACOD).",
            involved_drugs_es: ["Warfarina", "Apixabán"],
          },
          {
            constraint_id: "H7:local_availability:CO",
            category_code: "H7",
            label_es: "Disponibilidad local / acceso (exclusiones de petitorio local)",
            explanation_es: "Limita alternativas locales en CO.",
            involved_drugs_es: ["Patirómero"],
          },
        ],
        mcs_levers: [
          {
            lever_id: "mcs:H7",
            relaxes_constraint_id: "H7:local_availability:CO",
            action_label_es: "Iniciar gestión MIPRES / comité técnico-científico (PBS)",
            unlocks_hint_es: "Desbloquea alternativas de guía.",
            requires_specialist: false,
          },
        ],
      },
      level2_family_fallback: [
        {
          inn_en: "amlodipine",
          display_es: "Amlodipino",
          family_id: "fam:ccb_dhp",
          family_label_es: "Calcioantagonistas dihidropiridínicos (neutros en K+)",
          is_cross_family_bridge: true,
          bridge_rationale_es: "Control de presión arterial neutro en potasio sérico.",
          conservation_band_es: "Conservación moderada (puente funcional validado)",
          availability_level: "public_formulary_universal",
          availability_badge_es: "Acceso público amplio · PBS / MIPRES",
          route_class_es: "Vía oral ambulatoria",
          setting_compatible: true,
          formulation_note_es: null,
          is_cima_shortage: false,
          alerts_after: { ...baseResult.baseline_alerts, total_risk_score: 10, major_ddi: 0 },
          risk_reduction_pct: 75,
          resolves_alerts_es: ["Hiperkalemia (K+)"],
          remaining_or_new_alerts_es: [],
          non_guideline_notice_es:
            "Aproximación farmacológica Nivel 2 (Familia Funcional Validada × Disponibilidad Local): no equivale a una línea de guía clínica MBE curada.",
          smpc_verification_note_es: "Verificar ficha técnica oficial antes de conciliar.",
          epistemic_layer: "E2_MECHANISTIC",
        },
      ],
      three_corner_pareto: {
        corner_a_ideal_guideline_es: "Línea MBE de referencia (Patirómero, SZC) — requiere gestión MIPRES.",
        corner_a_management_path_es: "gestión MIPRES / comité técnico-científico (PBS)",
        corner_b_local_family_candidate: null,
        corner_b_summary_es: "Aproximación Nivel 2 disponible localmente: Amlodipino (−75 % riesgo).",
        corner_c_irreducible_protocol_es: "Núcleo inviable MUS: Válvula mecánica + escasez local.",
        corner_c_specialist_referral_es: "Interconsulta con especialidad tratante para conciliar esquema.",
      },
    };

    const html = renderToStaticMarkup(
      React.createElement(RegimenOptimizerModal, {
        open: true,
        onClose: vi.fn(),
        data: makeAnalyzeFixture("hospital_ward"),
        appliedOptionIds: [],
        onApplySingleOption: vi.fn(),
        onApplyGraphPath: vi.fn(),
        onApplyBundle: vi.fn(),
        initialResult: {
          ...baseResult,
          conflict_problems: enrichedProblems,
          cima_shortage_warnings_es: [
            "Desabastecimiento activo CIMA AEMPS (psum): Pantoprazol — penalizado en el ranking de disponibilidad para España.",
          ],
          local_formulary_overlay_active: true,
          mus_dead_end_count: 1,
        },
      }),
    );

    // 1. Spain CIMA psum shortage banner
    expect(html).toContain("Desabastecimiento activo detectado en CIMA AEMPS (psum)");
    expect(html).toContain("Pantoprazol");

    // 2. Explicit 3-Level Confidence badge on problem header
    expect(html).toContain("Nivel 3 · Callejón Irreducible (MUS)");

    // 3. Level-2 Validated Family x Local Availability band (strictly E2, never Level-1 MBE!)
    expect(html).toContain("Nivel 2 · Respaldo por Familia Funcional Validada × Disponibilidad Local");
    expect(html).toContain("E2 · Mecanística (No equivale a guía MBE)");
    expect(html).toContain("Amlodipino");
    expect(html).toContain("No disponible aquí");

    // 4. QuickXplain MUS/MCS certificate + 3-Corner Dead-End Pareto Frontier
    expect(html).toContain("Nivel 3 · Certificado de Callejón Sin Salida (QuickXplain MUS)");
    expect(html).toContain("Palancas de desbloqueo (Cortes Mínimos MCS)");
    expect(html).toContain("Esquina A · Ideal MBE (gestión de acceso)");
    expect(html).toContain("Esquina B · Mejor respaldo local (Nivel 2)");
    expect(html).toContain("Esquina C · Protocolo + Especialista (Nivel 3)");
  });

  it("renders dedicated Grafo tab button and accordion-collapsed secondary problems to eliminate scroll fatigue", () => {
    const base = makeOptimizerFixture();
    const p1 = base.conflict_problems![0];
    const p2 = {
      ...p1,
      problem_id: "p2_second",
      problem_number: 2,
      title_es: "Prolongación QTc secundaria de prueba",
      clinical_explanation_es: "TEXTO_INTERNO_P2_SOLO_DESPLEGADO",
    };
    const html = renderToStaticMarkup(
      React.createElement(RegimenOptimizerModal, {
        open: true,
        onClose: vi.fn(),
        data: makeAnalyzeFixture("hospital_ward"),
        appliedOptionIds: [],
        onApplySingleOption: vi.fn(),
        onApplyGraphPath: vi.fn(),
        onApplyBundle: vi.fn(),
        initialResult: {
          ...base,
          conflict_problems: [p1, p2],
        },
      }),
    );

    // Dedicated 3-tab surface switch (Problemas | Grafo | Por Fármaco)
    expect(html).toContain('data-testid="optimizer-tab-problems"');
    expect(html).toContain('data-testid="optimizer-tab-graph"');
    expect(html).toContain('data-testid="optimizer-tab-per-drug"');
    expect(html).toContain("1 desplegado");
    expect(html).toContain("Desplegar todos");

    // P1 is expanded by default; P2 shows its selectable title header collapsed (not its internal scroll wall!)
    expect(html).toContain("Hiperkalemia con SRAA");
    expect(html).toContain("Prolongación QTc secundaria de prueba");
    expect(html).toContain("Desplegar");
    expect(html).toContain("Contraer");
    expect(html).not.toContain("TEXTO_INTERNO_P2_SOLO_DESPLEGADO");
  });
});
