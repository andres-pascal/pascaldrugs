import { describe, expect, it } from "vitest";
import { verifyBoxAgainstCurrentPlan } from "@/lib/boxInHandVerifier";
import {
  applyOptimizerBundleToPlan,
  expandFdcMedicationsForBatch,
  parseDoseHintFromLabel,
} from "@/lib/planSwitchSync";
import type {
  AgreedActionPlan,
  DrugVigilanceSummary,
  FullResolutionBundle,
  PlanBatchRegimenMutation,
} from "@/lib/types";

function makeDrugSummary(
  inn_en: string,
  inn_es: string,
  input_query: string,
  source_combo_brand: string | null = null,
): DrugVigilanceSummary {
  return {
    drug: {
      input_query,
      inn_en,
      inn_es,
      rxcui: "0000",
      atc_code: "R01BA03",
      therapeutic_class_es: "Medicamento",
      resolution_source: "local_catalog",
      resolved: true,
      source_combo_brand,
    },
  } as unknown as DrugVigilanceSummary;
}

describe("v2.46.0 FDC atomic splitting, non-PPI deprescribing & unit parsing", () => {
  const dolexDrugs: DrugVigilanceSummary[] = [
    makeDrugSummary("acetaminophen", "Paracetamol", "Dolex Gripa", "Dolex Gripa (Paracetamol + Fenilefrina + Clorfenamina)"),
    makeDrugSummary("phenylephrine", "Fenilefrina", "Dolex Gripa", "Dolex Gripa (Paracetamol + Fenilefrina + Clorfenamina)"),
    makeDrugSummary("chlorpheniramine", "Clorfenamina", "Dolex Gripa", "Dolex Gripa (Paracetamol + Fenilefrina + Clorfenamina)"),
    makeDrugSummary("losartan", "Losartán", "Losartán", null),
  ];

  it("splits FDC box atomically on single-ingredient deprescribe without deleting surviving siblings (Paracetamol)", () => {
    const res = expandFdcMedicationsForBatch({
      medications: ["Dolex Gripa", "Losartán"],
      batchMutations: [
        { kind: "deprescribe", drugName: "Dolex Gripa", targetInnEn: "phenylephrine" },
      ],
      dataDrugs: dolexDrugs,
    });

    expect(res.medications).toEqual(["Paracetamol", "Fenilefrina", "Clorfenamina", "Losartán"]);
    expect(res.batchMutations).toEqual([
      { kind: "deprescribe", drugName: "Fenilefrina", targetInnEn: "phenylephrine" },
    ]);
    expect(res.splitFromFdcMap["dolex gripa"]).toEqual(["Paracetamol", "Fenilefrina", "Clorfenamina"]);
  });

  it("handles simultaneous FDC deprescribe (Fenilefrina) + sibling swap (Clorfenamina -> Desloratadina) without collision", () => {
    const batch: PlanBatchRegimenMutation[] = [
      { kind: "deprescribe", drugName: "Dolex Gripa", targetInnEn: "phenylephrine" },
      { kind: "swap", replaceDrugName: "Dolex Gripa", addDrugName: "Desloratadina", targetInnEn: "chlorpheniramine" },
    ];
    const res = expandFdcMedicationsForBatch({
      medications: ["Dolex Gripa", "Losartán"],
      batchMutations: batch,
      dataDrugs: dolexDrugs,
    });

    expect(res.medications).toEqual(["Paracetamol", "Fenilefrina", "Clorfenamina", "Losartán"]);
    expect(res.batchMutations[0]).toMatchObject({ kind: "deprescribe", drugName: "Fenilefrina" });
    expect(res.batchMutations[1]).toMatchObject({
      kind: "swap",
      replaceDrugName: "Clorfenamina",
      addDrugName: "Desloratadina",
    });
  });

  it("does NOT label non-PPI deprescribing (Fenilefrina) with AGA/ACG gastro guidelines and passes targetInnEn", () => {
    const emptyPlan: AgreedActionPlan = {
      created_date_iso: "2026-12-24",
      decisions: [],
      posologies: [],
      follow_up_labs: [],
      clinician_note_es: "",
    };
    const bundle = {
      bundle_id: "b1",
      is_custom_selection: false,
      verification_status: "verified_100pct_clean",
      status_badge_es: "100 % limpio (6/6)",
      summary_es: "Retirar Fenilefrina presora",
      total_problems_count: 6,
      problems_actively_resolved_count: 3,
      problems_auto_resolved_cascade_count: 3,
      problems_mitigated_count: 0,
      problems_anchor_monitoring_count: 0,
      problems_unresolved_count: 0,
      minimal_steps_count: 1,
      redundant_steps_pruned_count: 0,
      anchors_preserved: true,
      organ_shift_status: "none",
      organ_shifts: [],
      resolved_edge_ids: [],
      mitigated_edge_ids: [],
      monitored_anchor_edge_ids: [],
      remaining_edge_ids: [],
      steps: [
        {
          option_id: "opt_mbe_deprescribe_otc:phenylephrine",
          action_type: "deprescribe",
          source_drug_inn_en: "phenylephrine",
          source_drug_es: "Fenilefrina",
          replacement_drug_inn_en: null,
          replacement_drug_es: null,
          summary_es: "Retirar Dolex Gripa combinado y conservar solo Paracetamol monofármaco (sin Fenilefrina presora)",
          mechanism_basis_es: "Elimina agonismo alfa-1 presor",
          mbe_basis_es: "ESC HTA 2024 · ARIA 2024",
          monitoring_labs_es: [],
          monitoring_thresholds_es: [],
          suggested_timing_note_es: null,
        },
      ],
      problem_coverage: [],
      anchor_monitoring_protocols_es: [],
      cross_candidate_clashes: [],
      redundant_selection_hints: [],
      resulting_regimen_inns_en: [],
      resulting_regimen_display_es: [],
    } as unknown as FullResolutionBundle;

    const out = applyOptimizerBundleToPlan({
      bundle,
      currentPlan: emptyPlan,
      dataDrugs: dolexDrugs,
      posologyRefsByInn: {},
      linkedByOption: {},
      isHospitalMode: false,
    });

    expect(out.nextPlan.decisions[0].evidence_grade_es).toBe("Deprescripción MBE");
    expect(out.nextPlan.decisions[0].evidence_grade_es).not.toContain("AGA/ACG");
    const phenPos = (out.nextPlan.posologies || []).find((p) => p.drug_inn_en === "phenylephrine");
    expect(phenPos?.status).toBe("stop");
    expect(phenPos?.timing_note_es).not.toContain("AGA/ACG");
    expect(out.batchMutations[0]).toMatchObject({
      kind: "deprescribe",
      drugName: "Dolex Gripa",
      targetInnEn: "phenylephrine",
    });
  });

  it("parses spray/sachet units cleanly (puls., aplicación, sobres)", () => {
    expect(parseDoseHintFromLabel("Mometasona 2 puls. c/24h").dose_unit).toBe("puff");
    expect(parseDoseHintFromLabel("Azelastina 1 aplicación c/12h")).toMatchObject({
      dose_value: 1,
      dose_unit: "puff",
      frequency_code: "q12h",
    });
    expect(parseDoseHintFromLabel("Alginato de sodio 10 mL c/8h")).toMatchObject({
      dose_value: 10,
      dose_unit: "mL",
      frequency_code: "q8h",
    });
  });

  it("classifies non-PPI deprescribing decision as CAJA SUSPENDIDA in boxInHandVerifier even with 'Desescalar' wording", () => {
    const plan: AgreedActionPlan = {
      created_date_iso: "2026-12-24",
      decisions: [
        {
          option_id: "opt_mbe_deprescribe_otc:phenylephrine",
          action_type: "pause_temporary",
          target_drug_es: "Fenilefrina",
          label_es: "Desescalar Fenilefrina en HTA",
          resume_days: null,
          evidence_basis_es: "ESC HTA 2024",
          evidence_kind: "mechanism_function",
        },
      ],
      posologies: [],
      follow_up_labs: [],
      clinician_note_es: "",
    };
    const res = verifyBoxAgainstCurrentPlan(
      { inn_en: "phenylephrine", display_name: "Fenilefrina", ingredients_display: ["Fenilefrina"] },
      {
        agreedPlan: plan,
        existingMedications: ["Losartán"],
        resolvedDrugInns: ["losartan"],
      },
    );
    expect(res.kind).toBe("suspended_in_plan");
  });
});
