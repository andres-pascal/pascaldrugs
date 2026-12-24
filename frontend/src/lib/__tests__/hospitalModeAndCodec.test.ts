import { describe, expect, it } from "vitest";
import {
  assessQrPayloadCapacity,
  buildCaseShareUrl,
  decodeCaseHash,
  encodeCaseHashSync,
  type CaseSnapshotState,
} from "../caseCodec";
import {
  applyLocalLabsToProfile,
  evaluateLocalLabValue,
  formatLocalLabsForClinicalRecord,
} from "../hospitalLocalLabs";
import { decodePascalDxOrdersHash } from "../pascalDxBridge";
import { applySwitchConductaToPosologies } from "../planSwitchSync";
import { evaluatePosologyAlerts } from "../posologySafety";
import { parseBulkMedicationList } from "../proLicense";
import type { AgreedDrugPosology, AnalyzeResponse, DrugPosologyReference } from "../types";

describe("v2.28.0 Hospitalario Mode — Kardex Paste, 40-Drug Codec, QR Guard & Pascal Clínico Bridge", () => {
  it("parseBulkMedicationList scrubs EHR PHI headers, strips IV/SNG routes, and scales to 40 meds", () => {
    const kardexLines = [
      "Paciente: Juan Pérez González",
      "RUT: 12.345.678-9",
      "Cama: UCI-04",
      "Fecha: 22/12/2026",
      "PA 110/70",
      "1. Meropenem 1 g IV c/8h",
      "2. Vancomicina 1 g EV c/12h",
      "3. Furosemida 40 mg IV c/12h",
      "4. Propofol 200 mg BIC",
      "5. Levotiroxina 100 mcg SNG en ayunas",
    ];
    for (let i = 6; i <= 32; i += 1) {
      kardexLines.push(`${i}. FarmacoHospital${i} ${i * 10} mg VO c/24h`);
    }
    const raw = kardexLines.join("\n");

    const outpatientParsed = parseBulkMedicationList(raw, 18);
    expect(outpatientParsed.length).toBe(18);
    expect(outpatientParsed[0]).toEqual({ name: "Meropenem", dose: "1 g" });
    expect(outpatientParsed.some((x) => /juan|rut|cama|110\/70/i.test(x.name))).toBe(false);

    const hospitalParsed = parseBulkMedicationList(raw, 40);
    expect(hospitalParsed.length).toBe(32);
    expect(hospitalParsed[3]).toEqual({ name: "Propofol", dose: "200 mg" });
    expect(hospitalParsed[4]).toEqual({ name: "Levotiroxina", dose: "100 mcg" });
  });

  it("caseCodec round-trips 28 ICU medications with categorical 4-axis flags and enforces professional role", async () => {
    const meds = Array.from({ length: 28 }, (_, idx) => `DrugICU${idx + 1}`);
    const state: CaseSnapshotState = {
      medications: meds,
      chronicMedications: meds.slice(0, 5),
      purposes: {},
      doses: { drugicu1: "1 g" },
      profile: {
        age_band: "65-79",
        country_iso2: "CL",
        sex: "male",
        pregnant: false,
        lactating: false,
        renal_status: "severe_ckd",
        hepatic_status: "impaired",
        care_setting: "icu",
        renal_context: "crrt",
        hepatic_child_pugh: "child_b",
        metabolic_flags: ["hypokalemia", "baseline_qtc_prolonged"],
        nutritional_flags: ["enteral_tube_sng_peg", "hypoalbuminemia_malnutrition"],
        treatment_duration: "short_course",
        exposures: [],
        known_genotypes: [],
      },
      careContext: {
        observed_symptoms: [],
        adherence_barriers: [],
        dinner_style: "latam",
      },
      agreedPlan: null,
    };

    const token = encodeCaseHashSync(state);
    const url = buildCaseShareUrl("https://drugsconcomitant.com/", state, "professional", token);
    const hash = url.slice(url.indexOf("#"));
    const decoded = await decodeCaseHash(hash);

    expect(decoded).not.toBeNull();
    expect(decoded?.role).toBe("professional");
    expect(decoded?.state.medications.length).toBe(28);
    expect(decoded?.state.profile.care_setting).toBe("icu");
    expect(decoded?.state.profile.renal_context).toBe("crrt");
    expect(decoded?.state.profile.hepatic_child_pugh).toBe("child_b");
    expect(decoded?.state.profile.metabolic_flags).toEqual(["hypokalemia", "baseline_qtc_prolonged"]);
    expect(decoded?.state.profile.nutritional_flags).toEqual([
      "enteral_tube_sng_peg",
      "hypoalbuminemia_malnutrition",
    ]);

    const capLarge = assessQrPayloadCapacity(url, 28);
    expect(capLarge.status).toBe("too_large_for_qr");
    const capSmall = assessQrPayloadCapacity("https://drugsconcomitant.com/#case=j.abc", 4);
    expect(capSmall.status).toBe("optimal");
  });

  it("pascalDxBridge auto-activates Hospitalario ICU (<=40) and enteral_tube_sng_peg from ward/ICU orders", () => {
    const orders = Array.from({ length: 24 }, (_, idx) => ({
      drug_id: `hospital_med_${idx + 1}`,
      route: idx === 0 ? "enteral_tube" : "iv",
      daily_dose_mg: 500,
    }));
    const payload = {
      contract_version: "2.2",
      source: "pascal-dx",
      disease_id: "septic_shock",
      disease_name_es: "Choque séptico",
      icd11_code: "1G40",
      patient_state: {
        setting: "icu",
        age_years: 72,
        sex: "female",
        modifiers: { aki: true, hypoalbuminemia: true },
      },
      orders,
    };
    const b64 = Buffer.from(JSON.stringify(payload), "utf8")
      .toString("base64")
      .replace(/\+/g, "-")
      .replace(/\//g, "_")
      .replace(/=+$/g, "");

    const decoded = decodePascalDxOrdersHash(`#pascal_dx_orders=${b64}`, "CL");
    expect(decoded).not.toBeNull();
    expect(decoded?.profile.care_setting).toBe("icu");
    expect(decoded?.profile.renal_context).toBe("aki_unstable");
    expect(decoded?.profile.nutritional_flags).toContain("enteral_tube_sng_peg");
    expect(decoded?.profile.nutritional_flags).toContain("hypoalbuminemia_malnutrition");
    expect(decoded?.medications.length).toBe(24);
  });

  it("hospitalLocalLabs classifies numeric values into categorical 4-axis flags and formats RAM-only HCE record", () => {
    const albEval = evaluateLocalLabValue("albumin_g_dl", "2.3");
    expect(albEval?.tone).toBe("critical");
    expect(albEval?.tagEs).toContain("<2,5");

    const { nextProfile, appliedLabels } = applyLocalLabsToProfile(
      {
        egfr_ml_min: "26",
        albumin_g_dl: "2.3",
        potassium_meq_l: "3.1",
        qtc_ms: "492",
        phosphorus_mg_dl: "1.9",
        child_pugh_pts: "11",
      },
      {
        age_band: "65-79",
        country_iso2: "CL",
        sex: "male",
        pregnant: false,
        lactating: false,
        renal_status: "normal",
        hepatic_status: "normal",
        care_setting: "icu",
        renal_context: "none",
        hepatic_child_pugh: "none",
        metabolic_flags: [],
        nutritional_flags: ["enteral_tube_sng_peg"],
        treatment_duration: "short_course",
        exposures: [],
        known_genotypes: [],
      },
    );

    expect(nextProfile.renal_status).toBe("severe_ckd");
    expect(nextProfile.hepatic_child_pugh).toBe("child_c");
    expect(nextProfile.metabolic_flags).toContain("hypokalemia");
    expect(nextProfile.metabolic_flags).toContain("baseline_qtc_prolonged");
    expect(nextProfile.nutritional_flags).toContain("hypoalbuminemia_malnutrition");
    expect(nextProfile.nutritional_flags).toContain("refeeding_risk");
    // Preserves manual non-numeric route flags
    expect(nextProfile.nutritional_flags).toContain("enteral_tube_sng_peg");
    expect(appliedLabels.length).toBeGreaterThanOrEqual(5);

    const hceLine = formatLocalLabsForClinicalRecord({
      egfr_ml_min: "26",
      albumin_g_dl: "2.3",
      potassium_meq_l: "3.1",
    });
    expect(hceLine).toContain("TFGe 26 mL/min");
    expect(hceLine).toContain("Albúmina 2.3 g/dL");
    expect(hceLine).toContain("K+ 3.1 mEq/L");
  });

  it("v2.29.0 evaluatePosologyAlerts enforces Tier-2 stratum caps and all 4-axis real-time hospital guardrails", () => {
    const meroRef: DrugPosologyReference = {
      inn_en: "meropenem",
      inn_es: "Meropenem",
      coverage_tier: "class_reference",
      coverage_badge_es: "Referencia de clase",
      canonical_unit: "mg",
      allowed_units: ["mg", "g"],
      confusable_units: [],
      default_frequency_code: "q8h",
      allowed_frequencies: ["q8h", "q12h", "q24h_am"],
      forbidden_frequencies: [],
      typical_regimens: [
        {
          regimen_id: "mero_ckd4",
          label_es: "ERC <30: 500 mg c/12 h IV",
          indication_es: "Ajuste en ERC grave",
          dose_value: 500,
          unit: "mg",
          frequency_code: "q12h",
          population: "renal_ckd",
          note_es: "Ajuste renal ficha técnica",
        },
      ],
      effective_max_daily_dose: 1000,
      effective_cap_reason_es: "ERC grave (TFGe <30): tope 1000 mg/día.",
      is_contraindicated_in_profile: false,
      cap_breakdown: [
        {
          source_kind: "renal",
          max_daily_dose: 1000,
          unit: "mg",
          reason_es: "ERC grave: ≤1000 mg/día",
          source: "FDA SPL §2.2",
        },
      ],
      requires_concentration_for_ml: false,
      liquid_concentrations: [],
      allow_tablet_split: true,
      is_narrow_ti: false,
      organ_and_age_cues_es: [],
      official_source: "FDA SPL §2.2",
      last_reviewed_iso: "2026-12-22",
    };

    const mockAnalyze = {
      profile_echo: {
        age_band: "65-79",
        country_iso2: "CL",
        sex: "male",
        pregnant: false,
        lactating: false,
        renal_status: "severe_ckd",
        hepatic_status: "impaired",
        care_setting: "icu",
        renal_context: "aki_unstable",
        hepatic_child_pugh: "child_c",
        metabolic_flags: ["hyperkalemia", "metabolic_acidosis"],
        nutritional_flags: [
          "enteral_tube_sng_peg",
          "npo_fasting",
          "parenteral_nutrition_tpn",
          "hypoalbuminemia_malnutrition",
        ],
        treatment_duration: "short_course",
        exposures: [],
        known_genotypes: [],
      },
      drugs: [],
      duplicate_alerts: [],
      allergy_alerts: [],
      interactions: [],
      posology_references: [meroRef],
      hospital_safety: {
        care_setting: "icu",
        overall_status: "critical",
        total_findings: 1,
        critical_count: 1,
        major_count: 0,
        moderate_count: 0,
        summary_headline_clinical_es: "",
        summary_headline_patient_es: "",
        axis_cards: [],
        findings: [
          {
            finding_id: "hosp:nutrition:tube_dnc:omeprazole",
            axis: "nutritional_route",
            severity: "major",
            trigger_flags: ["enteral_tube_sng_peg"],
            drug_inn_en: "omeprazole",
            drug_inn_es: "Omeprazol",
            involved_drugs_es: ["Omeprazol"],
            mechanism_code: "tube_do_not_crush",
            title_es: "Omeprazol: NO TRITURAR",
            clinical_detail_es: "",
            patient_summary_es: "",
            action_cue_es: "",
            monitoring_cues_es: [],
            linked_lab_exam_ids: [],
            source_citation: "ASPEN",
          },
        ],
        priority_monitoring_cues_es: [],
        npo_or_route_bridge_drugs_es: [],
        do_not_crush_drugs_es: ["Omeprazol"],
        no_samd_notice_es: "",
        last_reviewed_iso: "2026-12-22",
      },
    } as unknown as AnalyzeResponse;

    const posologies: AgreedDrugPosology[] = [
      { drug_inn_en: "meropenem", drug_display_es: "Meropenem", status: "keep", dose_value: 1000, dose_unit: "mg", frequency_code: "q8h" },
      { drug_inn_en: "omeprazole", drug_display_es: "Omeprazol", status: "keep", dose_value: 20, dose_unit: "mg", frequency_code: "q24h_fasting" },
      { drug_inn_en: "empagliflozin", drug_display_es: "Empagliflozina", status: "keep", dose_value: 10, dose_unit: "mg", frequency_code: "q24h_am" },
      { drug_inn_en: "metformin", drug_display_es: "Metformina", status: "keep", dose_value: 850, dose_unit: "mg", frequency_code: "q12h" },
      { drug_inn_en: "spironolactone", drug_display_es: "Espironolactona", status: "keep", dose_value: 25, dose_unit: "mg", frequency_code: "q24h_am" },
      { drug_inn_en: "ceftriaxone", drug_display_es: "Ceftriaxona", status: "keep", dose_value: 1000, dose_unit: "mg", frequency_code: "q12h" },
    ];

    const alerts = evaluatePosologyAlerts(posologies, mockAnalyze);
    const ids = new Set(alerts.map((a) => a.alert_id));

    expect(ids.has("daily_cap_meropenem")).toBe(true);
    expect(ids.has("hosp4_sng_dnc_omeprazole")).toBe(true);
    expect(ids.has("hosp4_npo_antidiab_empagliflozin")).toBe(true);
    expect(ids.has("hosp4_aki_acid_metformin")).toBe(true);
    expect(ids.has("hosp4_hyperk_spironolactone")).toBe(true);
    expect(ids.has("hosp4_tpn_ceftriaxone")).toBe(true);

    // Quick-fix timing note on Ceftriaxone & Omeprazol clears those route alerts immediately
    const patched = posologies.map((p) =>
      p.drug_inn_en === "ceftriaxone"
        ? { ...p, timing_note_es: "Lumen exclusivo separado de NPT/Ca²⁺ (nunca en Y)" }
        : p.drug_inn_en === "omeprazole"
          ? { ...p, timing_note_es: "Vía IV o dispersable apta para SNG" }
          : p,
    );
    const afterAlerts = new Set(evaluatePosologyAlerts(patched, mockAnalyze).map((a) => a.alert_id));
    expect(afterAlerts.has("hosp4_tpn_ceftriaxone")).toBe(false);
    expect(afterAlerts.has("hosp4_sng_dnc_omeprazole")).toBe(false);
  });

  it("v2.29.0 applySwitchConductaToPosologies syncs 4-axis dose_adjust/schedule_space and caseCodec preserves hospital_4axis", async () => {
    const mockDrugs = [
      {
        drug: {
          input_query: "Meropenem",
          inn_en: "meropenem",
          inn_es: "Meropenem",
          resolved: true,
        },
      },
    ] as unknown as AnalyzeResponse["drugs"];

    const syncRes = applySwitchConductaToPosologies({
      optionId: "hosp4:adjust:severe_ckd:meropenem",
      isSelecting: true,
      actionType: "dose_adjust",
      targetDrugEs: "Meropenem",
      labelEs: "Ajustar pauta de Meropenem según estrato (ERC <30: 500 mg c/12 h IV)",
      currentPosologies: [],
      dataDrugs: mockDrugs,
      posologyRefsByInn: {
        meropenem: {
          inn_en: "meropenem",
          inn_es: "Meropenem",
          canonical_unit: "mg",
          default_frequency_code: "q12h",
          typical_regimens: [
            {
              regimen_id: "mero_ckd4",
              label_es: "ERC <30: 500 mg c/12 h IV",
              indication_es: "Ajuste en ERC grave",
              dose_value: 500,
              unit: "mg",
              frequency_code: "q12h",
              population: "renal_ckd",
            },
          ],
        } as unknown as DrugPosologyReference,
      },
      linkedByOption: {},
      customNoteEs: "Ajuste renal ficha técnica (TFGe 10–25 mL/min)",
    });

    expect(syncRes.adjustedTargetKey).toBe("meropenem");
    expect(syncRes.nextPosologies[0]?.status).toBe("adjust");
    expect(syncRes.nextPosologies[0]?.dose_value).toBe(500);
    expect(syncRes.nextPosologies[0]?.frequency_code).toBe("q12h");
    expect(syncRes.nextPosologies[0]?.timing_note_es).toContain("Ajuste renal");

    // caseCodec round-trip for evidence_kind: "hospital_4axis"
    const state: CaseSnapshotState = {
      medications: ["Meropenem"],
      chronicMedications: [],
      purposes: {},
      doses: {},
      profile: {
        age_band: "65-79",
        country_iso2: "CL",
        sex: "male",
        pregnant: false,
        lactating: false,
        renal_status: "severe_ckd",
        hepatic_status: "normal",
        care_setting: "hospital_ward",
        renal_context: "none",
        hepatic_child_pugh: "none",
        metabolic_flags: [],
        nutritional_flags: [],
        treatment_duration: "short_course",
        exposures: [],
        known_genotypes: [],
      },
      careContext: { observed_symptoms: [], adherence_barriers: [], dinner_style: "latam" },
      agreedPlan: {
        decisions: [
          {
            option_id: "hosp4:adjust:severe_ckd:meropenem",
            action_type: "dose_adjust",
            target_drug_es: "Meropenem",
            label_es: "Ajustar Meropenem (ERC <30)",
            evidence_kind: "hospital_4axis",
            evidence_basis_es: "Eje Renal · FDA SPL",
          },
        ],
        posologies: syncRes.nextPosologies,
        follow_up_labs: [],
        clinician_note_es: "",
        created_date_iso: "2026-12-22",
      },
    };
    const token = encodeCaseHashSync(state);
    const decoded = await decodeCaseHash(`#case=${token}`);
    expect(decoded?.state.agreedPlan?.decisions[0]?.evidence_kind).toBe("hospital_4axis");
  });

  it("v2.38.2 regression guard: adding a medication in Hospitalario mode NEVER re-triggers initial hydration or kicks back to Profesional", async () => {
    const fs = await import("node:fs");
    const path = await import("node:path");
    const pageSrc = fs.readFileSync(
      path.resolve(__dirname, "../../app/page.tsx"),
      "utf8",
    );
    // 1. One-shot mount guard prevents hydration useEffect from ever re-running after adding a drug
    expect(pageSrc).toContain("hasHydratedInitialRef");
    expect(pageSrc).toContain("if (hasHydratedInitialRef.current) return;");
    // 2. handleRequestViewMode & handleLockHospitalMode must read medicationsLengthRef (NOT depend on [medications.length])
    expect(pageSrc).toContain("medicationsLengthRef.current > 18");
    expect(pageSrc).not.toMatch(/handleRequestViewMode[\s\S]{0,900}\[medications\.length\]/);
    expect(pageSrc).not.toMatch(/handleLockHospitalMode[\s\S]{0,600}\[medications\.length\]/);
  });

  it("v2.38.3 regression guard: DrugSearchInput scopes indication dropdown to each drug's habitual indications by default", async () => {
    const fs = await import("node:fs");
    const path = await import("node:path");
    const searchSrc = fs.readFileSync(
      path.resolve(__dirname, "../../components/DrugSearchInput.tsx"),
      "utf8",
    );
    expect(searchSrc).toContain("localDrugIndications");
    expect(searchSrc).toContain("Indicaciones habituales de");
    expect(searchSrc).toContain("+ Otra (off-label)");
  });

  it("v2.38.4 regression guard: Hospitalario Kardex grid uses items-start (no empty stretched cards), pinned close button and clinical labels", async () => {
    const fs = await import("node:fs");
    const path = await import("node:path");
    const searchSrc = fs.readFileSync(
      path.resolve(__dirname, "../../components/DrugSearchInput.tsx"),
      "utf8",
    );
    expect(searchSrc).toContain("grid grid-cols-1 items-start gap-2 sm:grid-cols-2 lg:grid-cols-3");
    expect(searchSrc).toContain("flex items-start justify-between gap-1.5");
    expect(searchSrc).toContain("Esquemas guardados · 0 % PHI");
    expect(searchSrc).toContain("Marca en cada fármaco:");
  });
});
