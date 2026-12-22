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
import { parseBulkMedicationList } from "../proLicense";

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
});
