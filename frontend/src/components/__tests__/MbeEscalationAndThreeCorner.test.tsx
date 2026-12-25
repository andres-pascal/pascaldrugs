import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";
import { DeadEndRescueThreeCornerCard } from "../DeadEndRescueThreeCornerCard";
import { MbeEscalationDrawer } from "../MbeEscalationDrawer";
import {
  buildPascalClinicoReturnUrl,
  decodePascalDxOrdersHash,
  extractPascalDxTokenFromUrlOrHash,
} from "@/lib/pascalDxBridge";
import type { AnalyzeResponse, ConflictProblemItem, RegimenOptimizeResponse } from "@/lib/types";

describe("Gate 44 — Capa de Escalada MBE / Pascal Clínico & Tarjeta 3 Esquinas (v2.57.0)", () => {
  it("supports #pascal_dx= alias, maps the 8 new ClinicalConditionCodes, and builds 0% PHI return URL", () => {
    const rawPayload = {
      contract_version: "2.3",
      source: "pascal-dx",
      disease_id: "gout_ckd_01",
      disease_name_es: "Gota crónica tofácea en ERC estadio 4",
      icd11_code: "FA25",
      orders: [{ drug_id: "allopurinol", therapy_status: "chronic" }],
      condition_alternative_lines: [
        {
          line_id: "pc_gout_pred",
          line_tier: "2L",
          line_label_es: "Prednisona curso corto en crisis de gota",
          required_inns_en: ["prednisone"],
          replaces_inns_en: ["colchicine"],
          guideline_citation_es: "EULAR / ACR Gout 2020",
        },
      ],
    };
    const b64 = Buffer.from(JSON.stringify(rawPayload), "utf-8")
      .toString("base64")
      .replace(/\+/g, "-")
      .replace(/\//g, "_")
      .replace(/=+$/, "");

    // Must accept BOTH #pascal_dx= alias and #pascal_dx_orders=
    expect(extractPascalDxTokenFromUrlOrHash(`https://drugsconcomitant.com/#pascal_dx=${b64}`)).toBe(b64);
    const decoded = decodePascalDxOrdersHash(`#pascal_dx=${b64}`, "CO");
    expect(decoded).not.toBeNull();
    const condIds = (decoded?.declaredConditions || []).map((c) => c.condition_id);
    expect(condIds).toContain("gout_chronic_tophaceous_ckd");
    expect(condIds).toContain("chronic_kidney_disease_g4_g5");
    expect(decoded?.externalConditionLines).toHaveLength(1);
    expect(decoded?.externalConditionLines[0].required_inns_en).toEqual(["prednisone"]);

    // Bidirectional 0% PHI return URL
    const retUrl = buildPascalClinicoReturnUrl({
      diseaseId: "gout_ckd_01",
      reconciledInnsEn: ["prednisone", "pravastatin"],
      selectedLineIds: ["pc_gout_pred"],
      unresolvedMusCount: 0,
    });
    expect(retUrl).toContain("https://clinico.drugsconcomitant.com/#pascal_concomitant_return=");
    const token = decodeURIComponent(retUrl.split("#pascal_concomitant_return=")[1]);
    const backJson = JSON.parse(Buffer.from(token.replace(/-/g, "+").replace(/_/g, "/"), "base64").toString("utf-8"));
    expect(backJson.zero_phi).toBe(true);
    expect(backJson.reconciled_inns_en).toEqual(["prednisone", "pravastatin"]);
    expect(backJson.disease_id).toBe("gout_ckd_01");
  });

  it("renders DeadEndRescueThreeCornerCard with 3 actionable tabs and MBE Escalation CTA", () => {
    const problem: ConflictProblemItem = {
      problem_id: "p_deadend",
      problem_number: 1,
      edge_kind: "ddi_major",
      severity: "major",
      affected_organ_axis: "gi_bleeding",
      affected_axis_label_es: "Sangrado GI",
      is_hyperedge: false,
      graph_edge_ids: ["e1"],
      involved_drug_inns_en: ["tenoxicam", "clopidogrel"],
      involved_drugs_es: ["Tenoxicam", "Clopidogrel"],
      title_es: "Sangrado antihemostático Tenoxicam + Clopidogrel",
      mechanism_short_es: "Sinergia COX-1 + P2Y12",
      clinical_explanation_es: "Mayor riesgo de sangrado GI.",
      touches_protected_anchor: true,
      protected_anchor_inns_en: ["clopidogrel"],
      resolvability: "monitoring_alternatives_exhausted",
      resolvability_note_es: "Callejón terapéutico.",
      sibling_problem_ids: [],
      options: [],
      target_mechanistic_profile: {
        therapeutic_goal_es: "Analgesia sin inhibición COX sistémica",
        required_mechanisms_es: ["Analgesia central o tópica local"],
        excluded_pathways_es: ["AINE sistémico COX-1/2"],
        example_reference_inns_es: ["Paracetamol", "Diclofenaco tópico"],
        guideline_basis_es: "Escalera del Dolor OMS / ACR",
        epistemic_layer: "E3_EXPLORATORY",
        no_samd_disclaimer_es: "Orientación bibliográfica No-SaMD.",
      },
      three_corner_pareto: {
        corner_a_ideal_guideline_es: "Escalar peldaño OMS (Paracetamol / tópico).",
        corner_a_management_path_es: "MIPRES / PBS",
        corner_b_summary_es: "AINE tópico localizado disponible en petitorio.",
        corner_c_irreducible_protocol_es: "Monitoreo de hemoglobina e IBP.",
        corner_c_specialist_referral_es: "Conciliar con dolor/cardiología.",
      },
    };

    const html = renderToStaticMarkup(
      React.createElement(DeadEndRescueThreeCornerCard, {
        problem,
        primarySourceInn: "tenoxicam",
        primarySourceLabelEs: "Tenoxicam",
        onOpenMbeDrawer: vi.fn(),
        onSimulateCandidateInGraph: vi.fn(),
        onMarkLocalUnavailable: vi.fn(),
      }),
    );

    expect(html).toContain('data-testid="dead-end-three-corner-card"');
    expect(html).toContain("Escalar 2.ª–3.ª línea (MBE / Pascal Clínico)");
    expect(html).toContain("Esquina A · Ideal MBE (gestión de acceso)");
    expect(html).toContain("Esquina B · Mejor respaldo local (Nivel 2)");
    expect(html).toContain("Esquina C · Protocolo + Especialista (Nivel 3)");
    expect(html).toContain("Probar Paracetamol");
    expect(html).toContain("Probar Diclofenaco tópico");
  });

  it("renders MbeEscalationDrawer with active escalation status, matched 2L/3L guidelines, and 0% PHI notice", () => {
    const analyzeStub = {
      lang: "es",
      profile_echo: { country_iso2: "CO", care_setting: "outpatient" },
      drugs: [
        { drug: { inn_en: "enalapril", inn_es: "Enalapril", resolved: true } },
        { drug: { inn_en: "tenoxicam", inn_es: "Tenoxicam", resolved: true } },
      ],
      clinical_guidelines: [
        {
          guideline_id: "hypertension_esc_2024",
          title_es: "Hipertensión Arterial (ESC 2024)",
          organization: "ESC",
          evidence_year: 2024,
          domain_label_es: "Cardiovascular",
          treatment_lines: [
            {
              line_code: "second_line",
              line_label_es: "2.ª línea antihipertensiva",
              summary_es: "Betabloqueadores vasodilatadores o calcioantagonistas.",
              example_agents_es: ["Amlodipino", "Nebivolol"],
              evidence_grade_es: "ESC Clase I",
              matched_user_drugs_es: [],
            },
          ],
        },
      ],
    } as unknown as AnalyzeResponse;

    const optStub = {
      alert_drug_count: 2,
      drug_groups: [{ drug_inn_en: "enalapril", drug_inn_es: "Enalapril" }],
      mus_dead_end_count: 1,
      mbe_escalation_layer: {
        activated: true,
        external_bridge_lines_received: 1,
        external_bridge_lines_promoted_to_graph: 1,
        internal_mbe_escalations_promoted: 0,
        matched_guideline_ids: ["hypertension_esc_2024"],
        available_escalation_items: [],
        headline_es: "1 línea de Pascal Clínico integrada directamente en el Grafo tras verificación G1–G5.",
      },
    } as unknown as RegimenOptimizeResponse;

    const html = renderToStaticMarkup(
      React.createElement(MbeEscalationDrawer, {
        open: true,
        onClose: vi.fn(),
        data: analyzeStub,
        result: optStub,
        activeExternalLines: [
          {
            line_id: "pc_hta_2l",
            line_tier: "2L",
            line_label_es: "Nebivolol 2.ª línea ESC",
            required_inns_en: ["nebivolol"],
            replaces_inns_en: ["enalapril"],
            guideline_citation_es: "ESC 2024",
            evidence_grade_es: "2.ª línea",
            is_enabler_addon: false,
            monitoring_thresholds_es: [],
          },
        ],
        activeConditionCodes: ["hta_resistant_ckd"],
        focusDrugInn: "enalapril",
        pascalDxDiseaseId: "hta_01",
        pascalDxDiseaseNameEs: "Hipertensión arterial esencial",
        reconciledInnsEn: ["nebivolol", "diclofenac topical"],
        onSimulateEscalationLine: vi.fn(),
        onRemoveEscalationLine: vi.fn(),
        onToggleConditionCode: vi.fn(),
        onImportPascalDxLines: vi.fn(),
      }),
    );

    expect(html).toContain('data-testid="mbe-escalation-drawer"');
    expect(html).toContain("Capa de Escalada MBE / Pascal Clínico");
    expect(html).toContain("0 % PHI · No-SaMD · G1–G5");
    expect(html).toContain("⚡ Simular Nebivolol");
    expect(html).toContain("32 Guías + 40 Escenarios");
    expect(html).toContain("Pascal Clínico (1.213)");
  });
});
