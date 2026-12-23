import { describe, expect, it } from "vitest";
import {
  buildPascalClinicoReturnPayload,
  decodePascalDxOrdersHash,
  extractPascalDxTokenFromUrlOrHash,
} from "../pascalDxBridge";

function encodeBase64UrlJson(obj: unknown): string {
  const bytes = new TextEncoder().encode(JSON.stringify(obj));
  let bin = "";
  for (let i = 0; i < bytes.length; i += 1) bin += String.fromCharCode(bytes[i]);
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

describe("pascalDxBridge (#pascal_dx_orders=)", () => {
  it("decodes Diverticulitis Aguda regimen with Metronidazole + Ciprofloxacin + allergies + CKD", () => {
    const payload = {
      contract_version: "2.2.0",
      source: "pascal-dx",
      disease_id: "acute_diverticulitis",
      disease_name_es: "Diverticulitis Aguda",
      icd11_code: "DC70",
      scenario_id: "wses_ambulatory",
      line_id: "line_1_oral",
      patient_state: {
        setting: "emergency",
        weight_kg: 74,
        age_years: 78,
        sex: "female",
        allergies: ["betalactam", "azole"],
        modifiers: { ckd_gfr_lt_30: true, age_ge_75_or_frail: true, diabetes_mellitus: true },
        baseline_tier1_drugs: ["apixaban"],
        external_baseline_drugs: [
          { drug_id: "hidrocortisona_corticoides", name_es: "Corticoides sistémicos / Hidrocortisona", atc: ["H02AB09"] },
        ],
      },
      orders: [
        { drug_id: "apixaban", daily_dose_mg: 10, route: "oral", therapy_status: "chronic", days_on_therapy: 90 },
        { drug_id: "hidrocortisona_corticoides", daily_dose_mg: null, route: "oral", therapy_status: "chronic" },
        { drug_id: "ciprofloxacin", daily_dose_mg: 1000, route: "oral", therapy_status: "new_start", indication: "Diverticulitis aguda" },
        { drug_id: "metronidazole", daily_dose_mg: 1500, route: "oral", therapy_status: "new_start", indication: "Cobertura anaerobia" },
      ],
    };

    const decoded = decodePascalDxOrdersHash(`#pascal_dx_orders=${encodeBase64UrlJson(payload)}`, "CL");
    expect(decoded).not.toBeNull();
    expect(decoded!.medications).toEqual(["Apixabán", "Hidrocortisona", "Ciprofloxacino", "Metronidazol"]);
    expect(decoded!.doses["apixabán"]).toBe("10 mg/24h");
    expect(decoded!.doses["ciprofloxacino"]).toBe("1000 mg/24h");
    expect(decoded!.doses["metronidazol"]).toBe("1500 mg/24h");
    expect(decoded!.profile.age_band).toBe("65-79");
    expect(decoded!.profile.is_frail_older_adult).toBe(true);
    expect(decoded!.profile.renal_status).toBe("severe_ckd");
    expect(decoded!.profile.allergies).toEqual(["penicillin_betalactam"]);
    expect(decoded!.banner.unmappedAllergies).toContain("Antifúngicos azoles (ATC J02AC)");
    expect(decoded!.banner.diseaseNameEs).toBe("Diverticulitis Aguda");
    expect(decoded!.banner.icd11Code).toBe("DC70");
    expect(decoded!.banner.baselineCount).toBe(2);
    expect(decoded!.banner.proposedCount).toBe(2);
  });

  it("isolates clinical_bridge_only hospital supportive items into banner chips and emits cross-alerts", () => {
    const payload = {
      contract_version: "2.2.0",
      source: "pascal-dx",
      disease_id: "septic_shock_test",
      disease_name_es: "Shock Séptico",
      icd11_code: "1G41",
      patient_state: { setting: "icu", age_years: 52, sex: "male", allergies: [], modifiers: {} },
      orders: [
        { drug_id: "ceftriaxone", daily_dose_mg: 2000, route: "iv", therapy_status: "new_start" },
        { drug_id: "bleomycin", daily_dose_mg: null, route: "iv", therapy_status: "chronic" },
        { drug_id: "medical_oxygen", daily_dose_mg: null, route: "inhaled", therapy_status: "new_start" },
        { drug_id: "balanced_crystalloid", daily_dose_mg: null, route: "iv", therapy_status: "new_start" },
        { drug_id: "therapeutic_plasma_exchange", daily_dose_mg: null, route: "iv", therapy_status: "new_start" },
      ],
    };

    const decoded = decodePascalDxOrdersHash(`#pascal_dx_orders=${encodeBase64UrlJson(payload)}`, "CO");
    expect(decoded).not.toBeNull();
    // Hospital supportive items MUST NEVER enter medications[]!
    expect(decoded!.medications).toEqual(["Ceftriaxone", "Bleomycin"]);
    expect(decoded!.banner.supportiveCareItems.map((s) => s.id)).toEqual([
      "medical_oxygen",
      "balanced_crystalloid",
      "therapeutic_plasma_exchange",
    ]);
    expect(decoded!.banner.supportiveCrossAlerts.length).toBeGreaterThanOrEqual(2);
    expect(decoded!.doses["ceftriaxone"]).toBe("2000 mg/24h IV");
  });

  it("guards pediatric 70 kg default trap, generic NSAID placeholder, and empty overview links", () => {
    const pedPayload = {
      contract_version: "2.1.0",
      source: "pascal-dx",
      disease_name_es: "Fiebre pediátrica",
      icd11_code: "MG26",
      patient_state: {
        setting: "outpatient",
        age_years: 5,
        weight_kg: 70,
        sex: "unknown",
        allergies: [],
        modifiers: {},
        external_baseline_drugs: [{ drug_id: "aine_generico", name_es: "AINE (clase no especificada)", atc: ["M01A"] }],
      },
      orders: [{ drug_id: "aine_generico", daily_dose_mg: null, route: "oral", therapy_status: "chronic" }],
    };

    const decoded = decodePascalDxOrdersHash(`https://drugsconcomitant.com/#pascal_dx_orders=${encodeBase64UrlJson(pedPayload)}`);
    expect(decoded).not.toBeNull();
    expect(decoded!.profile.age_band).toBe("0-17");
    expect(decoded!.profile.pediatric_sub_band).toBe("3-5");
    expect(decoded!.profile.weight_kg).toBeNull();
    expect(decoded!.medications).toEqual([]);
    expect(decoded!.banner.notices.some((n) => n.includes("70 kg"))).toBe(true);
    expect(decoded!.banner.notices.some((n) => n.includes("AINE genérico"))).toBe(true);
  });

  it("hydrates canonical declaredConditions, drugConditions & safe purpose codes from Pascal Clínico (Ola 1)", () => {
    const payload = {
      contract_version: "2.2.0",
      source: "pascal-dx",
      disease_id: "cirrhosis_pbe_ascites",
      disease_name_es: "Cirrosis Child-Pugh C con ascitis y várices",
      icd11_code: "DB93",
      scenario_id: "decompensated_ascites",
      line_id: "line_1_hospital",
      patient_state: {
        setting: "hospital_ward",
        age_years: 66,
        sex: "male",
        allergies: [],
        modifiers: { cirrhosis: true, atrial_fibrillation: true },
      },
      orders: [
        { drug_id: "spironolactone", daily_dose_mg: 100, route: "oral", therapy_status: "chronic", indication: "Ascitis cirrótica" },
        { drug_id: "carvedilol", daily_dose_mg: 12.5, route: "oral", therapy_status: "chronic", indication: "Profilaxis variceal hipertensión portal" },
      ],
    };

    const decoded = decodePascalDxOrdersHash(`#pascal_dx_orders=${encodeBase64UrlJson(payload)}`, "CO");
    expect(decoded).not.toBeNull();
    const condIds = decoded!.declaredConditions.map((c) => c.condition_id);
    expect(condIds).toContain("cirrhosis_ascites");
    expect(condIds).toContain("portal_htn_variceal_prophylaxis");
    expect(decoded!.drugConditions["espironolactona"] ?? decoded!.drugConditions["spironolactone"]).toBe("cirrhosis_ascites");
    // Canonical purpose_code must only contain snake_case INDICATION_CATALOG keys (never raw free prose!)
    for (const val of Object.values(decoded!.purposes)) {
      expect(val).toMatch(/^[a-z0-9_]+$/);
    }
  });

  it("decodes bidirectional contract v2.3 condition_alternative_lines[] & P1 conditions and builds 0%-PHI return payload", () => {
    const payload = {
      contract_version: "2.3.0",
      source: "pascal-dx",
      disease_id: "breast_cancer_hr_pos",
      disease_name_es: "Cáncer de mama RE+ en terapia con Tamoxifeno",
      icd11_code: "2C60",
      patient_state: { setting: "outpatient", age_years: 58 },
      orders: [
        { drug_id: "tamoxifen", therapy_status: "chronic" },
        { drug_id: "paroxetine", therapy_status: "chronic" },
      ],
      condition_alternative_lines: [
        {
          line_id: "pc_ssri_venlafaxine",
          line_tier: "1L_alt",
          line_label_es: "Venlafaxina (sin inhibición CYP2D6 sobre Tamoxifeno)",
          required_inns_en: ["venlafaxine"],
          replaces_inns_en: ["paroxetine"],
          guideline_citation_es: "CPIC Tamoxifen-CYP2D6 · ESMO",
          evidence_grade_es: "1A · CPIC / ESMO",
        },
      ],
    };
    const decoded = decodePascalDxOrdersHash(`#pascal_dx_orders=${encodeBase64UrlJson(payload)}`, "CO");
    expect(decoded).not.toBeNull();
    expect(decoded!.declaredConditions.map((c) => c.condition_id)).toContain("breast_cancer_tamoxifen_cyp2d6");
    expect(decoded!.externalConditionLines).toHaveLength(1);
    expect(decoded!.externalConditionLines[0].required_inns_en).toEqual(["venlafaxine"]);
    expect(decoded!.banner.externalAlternativeLinesCount).toBe(1);

    const ret = buildPascalClinicoReturnPayload({
      diseaseId: "breast_cancer_hr_pos",
      reconciledInnsEn: ["tamoxifen", "venlafaxine"],
      selectedLineIds: ["pc_ssri_venlafaxine"],
      unresolvedMusCount: 0,
    });
    expect(ret.contract_version).toBe("2.3");
    expect(ret.zero_phi).toBe(true);
    expect(ret.reconciled_inns_en).toEqual(["tamoxifen", "venlafaxine"]);
  });

  it("rejects malformed or oversized tokens cleanly", () => {
    expect(extractPascalDxTokenFromUrlOrHash("#case=abc")).toBeNull();
    expect(decodePascalDxOrdersHash("#pascal_dx_orders=not-valid-base64!!!")).toBeNull();
    expect(decodePascalDxOrdersHash(`#pascal_dx_orders=${"a".repeat(40_000)}`)).toBeNull();
  });
});
