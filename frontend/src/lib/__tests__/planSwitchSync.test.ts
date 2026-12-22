import { describe, expect, it } from "vitest";
import {
  applySwitchConductaToPosologies,
  findTargetDrugInRegimen,
  parseDoseHintFromLabel,
} from "../planSwitchSync";
import type { DrugPosologyReference, DrugVigilanceSummary } from "../types";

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
});
