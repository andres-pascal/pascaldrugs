import { describe, expect, it } from "vitest";
import {
  buildLensDraftSelections,
  filterAndRecrownProblemOptions,
} from "../viableUniverse";
import type { ConflictProblemItem, ProblemResolutionOption } from "../types";

function makeTradeoffOption(
  id: string,
  repInn: string,
  isMbeRef: boolean,
  winningLenses: ProblemResolutionOption["winning_lens_ids"],
): ProblemResolutionOption {
  return {
    option_id: id,
    action_type: "switch_drug",
    resolution_rung: 1,
    resolution_status: "eliminated",
    source_drug_inn_en: "simvastatin",
    source_drug_es: "Simvastatina",
    replacement_drug_inn_en: repInn,
    replacement_drug_es: repInn,
    title_es: `Cambiar por ${repInn}`,
    suitability_tier: "optimal",
    suitability_badge_es: "Óptima",
    preserves_protected_anchors: true,
    is_default_selected: isMbeRef,
    resolves_problem_ids: ["p1"],
    auto_resolves_sibling_problem_ids: [],
    persisting_or_new_conflict_titles_es: [],
    organ_shift_status: "none",
    organ_shift_warnings_es: [],
    organ_shifts: [],
    mechanism_basis_es: "Sin CYP3A4.",
    mbe_guideline_basis_es: "ESC / AHA.",
    support_pillar_tags: ["MBE"],
    patient_state_fit_es: "Compatible.",
    monitoring_labs_es: [],
    official_sources_es: "FDA SPL",
    evidence_pyramid_level: "nivel_1_mbe_direct",
    evidence_pyramid_rank: 1,
    is_bap_recommended: isMbeRef,
    is_mbe_standard_reference: isMbeRef,
    winning_lens_ids: winningLenses,
  };
}

function makeTradeoffProblem(): ConflictProblemItem {
  return {
    problem_id: "p1",
    problem_number: 1,
    edge_kind: "ddi_major",
    severity: "major",
    affected_organ_axis: "pk_cyp_metabolism",
    affected_axis_label_es: "Metabolismo CYP",
    is_hyperedge: false,
    graph_edge_ids: ["e1"],
    involved_drug_inns_en: ["simvastatin", "clarithromycin"],
    involved_drugs_es: ["Simvastatina", "Claritromicina"],
    title_es: "Simvastatina + Claritromicina",
    mechanism_short_es: "CYP3A4",
    clinical_explanation_es: "Inhibición CYP3A4.",
    touches_protected_anchor: false,
    protected_anchor_inns_en: [],
    resolvability: "resolvable_modifiable",
    resolvability_note_es: "Resoluble.",
    sibling_problem_ids: [],
    recommended_option_id: "opt_rosu",
    active_lens_id: "bap_mbe_balanced",
    decision_geometry: "explicit_tradeoff",
    lens_consensus_summary_es: "Trade-off explícito: Rosuvastatina en MBE; Pravastatina en Mecanismo CYP/PD.",
    lens_winners_by_id: {
      bap_mbe_balanced: "opt_rosu",
      acute_organ_safety: "opt_rosu",
      minimal_mechanistic_friction: "opt_prava",
      pk_stability_washout: "opt_prava",
      low_ram_tolerability: "opt_prava",
    },
    options: [
      makeTradeoffOption("opt_rosu", "rosuvastatin", true, ["bap_mbe_balanced", "acute_organ_safety"]),
      makeTradeoffOption("opt_prava", "pravastatin", false, [
        "minimal_mechanistic_friction",
        "pk_stability_washout",
        "low_ram_tolerability",
      ]),
    ],
  };
}

describe("v2.50.0 Multi-Lens BAP-Rx 0 ms Client Switching & WG-5 MBE Reference Pinning", () => {
  it("instantly promotes the active specialty lens winner while keeping MBE standard reference visible", () => {
    const prob = makeTradeoffProblem();

    const balanced = filterAndRecrownProblemOptions(prob, new Set(), 5, "bap_mbe_balanced");
    expect(balanced.effectiveBapWinnerId).toBe("opt_rosu");
    expect(balanced.primaryVisible[0].option_id).toBe("opt_rosu");

    const mech = filterAndRecrownProblemOptions(prob, new Set(), 5, "minimal_mechanistic_friction");
    expect(mech.effectiveBapWinnerId).toBe("opt_prava");
    expect(mech.primaryVisible[0].option_id).toBe("opt_prava");
    // WG-5: MBE standard reference stays visible right behind!
    expect(mech.primaryVisible.some((o) => o.option_id === "opt_rosu" && o.is_mbe_standard_reference)).toBe(true);
  });

  it("updates draftSelections across problems in 0 ms when switching lenses and respects crossed-out stock", () => {
    const prob = makeTradeoffProblem();

    const mechDraft = buildLensDraftSelections([prob], "pk_stability_washout", new Set());
    expect(mechDraft.p1).toBe("opt_prava");

    // If pravastatin is out of stock locally, falls back cleanly to rosuvastatin in 0 ms!
    const fallbackDraft = buildLensDraftSelections([prob], "pk_stability_washout", new Set(["pravastatin"]));
    expect(fallbackDraft.p1).toBe("opt_rosu");
  });
});
