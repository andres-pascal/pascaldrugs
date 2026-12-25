import { describe, expect, it } from "vitest";
import {
  buildRecrownedDraftSelections,
  filterAndRecrownProblemOptions,
  groupUniverseOptions,
} from "../viableUniverse";
import type { ConflictProblemItem, ProblemResolutionOption } from "../types";

function makeOpt(
  id: string,
  action: ProblemResolutionOption["action_type"],
  repInn: string | null,
  rank: 1 | 2 | 3 | 4 = 1,
  bap = false,
): ProblemResolutionOption {
  return {
    option_id: id,
    action_type: action,
    resolution_rung: action === "monitor_keep" ? 5 : 1,
    resolution_status: action === "monitor_keep" ? "monitored_anchor" : "eliminated",
    source_drug_inn_en: "omeprazole",
    source_drug_es: "Omeprazol",
    replacement_drug_inn_en: repInn,
    replacement_drug_es: repInn ? repInn.toUpperCase() : null,
    title_es: `Opción ${id}`,
    suitability_tier: "optimal",
    suitability_badge_es: "Óptima",
    preserves_protected_anchors: true,
    is_default_selected: bap,
    resolves_problem_ids: action === "monitor_keep" ? [] : ["p1"],
    auto_resolves_sibling_problem_ids: [],
    persisting_or_new_conflict_titles_es: [],
    organ_shift_status: "none",
    organ_shift_warnings_es: [],
    organ_shifts: [],
    mechanism_basis_es: "Sin inhibición CYP2C19.",
    mbe_guideline_basis_es: "ESC / ACC.",
    support_pillar_tags: ["MBE"],
    patient_state_fit_es: "Compatible.",
    monitoring_labs_es: [],
    official_sources_es: "FDA SPL",
    evidence_pyramid_level:
      rank === 1
        ? "nivel_1_mbe_direct"
        : rank === 2
          ? "nivel_2_protocol_pgx"
          : rank === 3
            ? "nivel_3_mechanistic_bridge"
            : "nivel_4_exploratory_anchor",
    evidence_pyramid_rank: rank,
    is_bap_recommended: bap,
  };
}

function makeProblem(): ConflictProblemItem {
  return {
    problem_id: "p1",
    problem_number: 1,
    edge_kind: "ddi_major",
    severity: "major",
    affected_organ_axis: "pk_cyp_metabolism",
    affected_axis_label_es: "Metabolismo CYP",
    is_hyperedge: false,
    graph_edge_ids: ["e1"],
    involved_drug_inns_en: ["clopidogrel", "omeprazole"],
    involved_drugs_es: ["Clopidogrel", "Omeprazol"],
    title_es: "Clopidogrel + Omeprazol",
    mechanism_short_es: "CYP2C19",
    clinical_explanation_es: "Inhibición CYP2C19.",
    touches_protected_anchor: true,
    protected_anchor_inns_en: ["clopidogrel"],
    resolvability: "resolvable_modifiable",
    resolvability_note_es: "Resoluble.",
    sibling_problem_ids: [],
    recommended_option_id: "opt_panto",
    options: [
      makeOpt("opt_panto", "switch_drug", "pantoprazole", 1, true),
      makeOpt("opt_rabe", "switch_drug", "rabeprazole", 1, false),
      makeOpt("opt_mon", "monitor_keep", null, 4, false),
    ],
    extended_viable_options: [
      makeOpt("opt_famo", "switch_drug", "famotidine", 3, false),
      makeOpt("opt_depres", "deprescribe", null, 2, false),
    ],
    total_viable_count: 5,
  };
}

describe("v2.49.0 Full Viable Universe & 0 ms Stock Cross-Out Re-Crowning", () => {
  it("instantly promotes the next viable option from extended_viable_options when top options are crossed out", () => {
    const prob = makeProblem();

    // 1. Cross out #1 Pantoprazole -> #2 Rabeprazole becomes effective BAP winner in 0 ms
    const v1 = filterAndRecrownProblemOptions(prob, new Set(["pantoprazole"]));
    expect(v1.effectiveBapWinnerId).toBe("opt_rabe");
    expect(v1.crossedOutOptions.map((o) => o.option_id)).toEqual(["opt_panto"]);
    expect(v1.activeNonMonitorCount).toBe(3);

    // 2. Cross out both Pantoprazole & Rabeprazole -> extended Famotidine is promoted automatically!
    const { nextDraft, exhaustedProblemIds, promotedCount } = buildRecrownedDraftSelections(
      [prob],
      { p1: "opt_panto" },
      new Set(["pantoprazole", "rabeprazole"]),
    );
    expect(nextDraft.p1).toBe("opt_famo");
    expect(promotedCount).toBe(1);
    expect(exhaustedProblemIds).toEqual([]);
  });

  it("signals server rescue exhaustion ONLY when zero non-monitor options remain", () => {
    const prob = makeProblem();
    prob.extended_viable_options = [makeOpt("opt_famo", "switch_drug", "famotidine", 3, false)];
    const { exhaustedProblemIds, nextDraft } = buildRecrownedDraftSelections(
      [prob],
      { p1: "opt_panto" },
      new Set(["pantoprazole", "rabeprazole", "famotidine"]),
    );
    expect(exhaustedProblemIds).toEqual(["p1"]);
    expect(nextDraft.p1).toBe("opt_mon");
  });

  it("groups universe options cleanly into MBE direct, Mechanistic, and Non-swap buckets", () => {
    const prob = makeProblem();
    const view = filterAndRecrownProblemOptions(prob, new Set());
    const buckets = groupUniverseOptions([...view.primaryVisible, ...view.overflowAvailable]);
    expect(buckets.mbeDirect.map((o) => o.option_id)).toEqual(["opt_panto", "opt_rabe"]);
    expect(buckets.mechanistic.map((o) => o.option_id)).toEqual(["opt_famo"]);
    expect(buckets.nonSwap.map((o) => o.option_id)).toEqual(["opt_depres", "opt_mon"]);
  });
});
