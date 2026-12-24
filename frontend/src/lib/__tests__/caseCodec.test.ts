import { describe, expect, it } from "vitest";
import {
  decodeCaseHash,
  encodeCaseHashAsync,
  encodeCaseHashSync,
  sanitizeNoteNoPhi,
  type CaseSnapshotState,
} from "@/lib/caseCodec";

function makeSnapshot(note = "Controlar potasio en 14 días"): CaseSnapshotState {
  return {
    medications: ["Metotrexato", "Ácido fólico", "Amoxicilina"],
    chronicMedications: ["Metotrexato", "Ácido fólico"],
    purposes: {},
    doses: { metotrexato: "15 mg" },
    profile: {
      age_band: "40-64",
      country_iso2: "CL",
      sex: "female",
      pregnant: false,
      lactating: false,
      pregnant_or_lactating: false,
      renal_status: "normal",
      hepatic_status: "normal",
      treatment_duration: "chronic",
      exposures: [],
      known_genotypes: [],
    },
    careContext: {
      observed_symptoms: [],
      adherence_barriers: [],
      dinner_style: "latam",
    },
    agreedPlan: {
      decisions: [],
      posologies: [
        {
          drug_inn_en: "methotrexate",
          drug_display_es: "Metotrexato",
          status: "keep",
          dose_value: 15,
          dose_unit: "mg",
          frequency_code: "weekly",
          weekly_day: "X",
        },
        {
          drug_inn_en: "amoxicillin",
          drug_display_es: "Amoxicilina",
          status: "start",
          dose_value: 5,
          dose_unit: "mL",
          conc_mg: 250,
          conc_ml: 5,
          frequency_code: "q8h",
          duration_days: 7,
          timing_note_es: "Con comida",
        },
      ],
      follow_up_labs: ["Hemograma"],
      clinician_note_es: note,
      follow_up_days: 14,
      created_date_iso: "2026-12-14",
    },
  };
}

describe("caseCodec — Zero-PHI sanitization & compact QR posology round-trip", () => {
  it("strips emails, phones, CL RUT, ES DNI, BR CPF, MX CURP, and US SSN from shared notes", () => {
    const dirty =
      "Correo juan.perez@clinica.cl RUT 12.345.678-K DNI 12345678A CPF 123.456.789-01 CURP ABCD850101HDFRRL09 SSN 123-45-6789 Tel +56 9 8765 4321";
    const cleaned = sanitizeNoteNoPhi(dirty);
    expect(cleaned).not.toContain("juan.perez@clinica.cl");
    expect(cleaned).not.toContain("12.345.678-K");
    expect(cleaned).not.toContain("12345678A");
    expect(cleaned).not.toContain("123.456.789-01");
    expect(cleaned).not.toContain("ABCD850101HDFRRL09");
    expect(cleaned).not.toContain("123-45-6789");
    expect(cleaned).not.toContain("8765 4321");
    expect(cleaned).toContain("[correo-omitido]");
    expect(cleaned).toContain("[id-omitido]");
  });

  it("round-trips structured posologies (weekly_day, liquid conc_mg/conc_ml, duration_days) cleanly via sync & async hash", async () => {
    const snap = makeSnapshot("Control clínico en 2 semanas");

    for (const token of [encodeCaseHashSync(snap), await encodeCaseHashAsync(snap)]) {
      const decoded = await decodeCaseHash(`#case=${token}`);
      expect(decoded).not.toBeNull();
      const pos = decoded!.state.agreedPlan?.posologies || [];
      expect(pos).toHaveLength(2);
      expect(pos[0]).toMatchObject({
        status: "keep",
        dose_value: 15,
        dose_unit: "mg",
        frequency_code: "weekly",
        weekly_day: "X",
      });
      expect(pos[1]).toMatchObject({
        status: "start",
        dose_value: 5,
        dose_unit: "mL",
        conc_mg: 250,
        conc_ml: 5,
        frequency_code: "q8h",
        duration_days: 7,
      });
    }
  });

  it("preserves pl.px doses even when progressive QR trimming drops verbose notes on oversized cases", async () => {
    const bigSnap = makeSnapshot("Nota clínica muy extensa ".repeat(10));
    bigSnap.medications = [
      "Metotrexato",
      "Ácido fólico",
      "Amoxicilina",
      "Losartán",
      "Metformina",
      "Atorvastatina",
      "Omeprazol",
      "Levotiroxina",
      "Aspirina",
      "Bisoprolol",
      "Amlodipino",
      "Espironolactona",
    ];
    bigSnap.agreedPlan!.decisions = Array.from({ length: 6 }, (_, i) => ({
      option_id: `opt_${i}`,
      action_type: "monitor_keep",
      target_drug_es: bigSnap.medications[i],
      label_es: `Conducta clínica detallada de seguimiento número ${i + 1} basada en guía vigente`,
      evidence_basis_es: "ESC 2024 + KDIGO 2024 + ADA 2025",
      evidence_kind: "international_guideline",
      evidence_grade_es: "Clase I · Nivel A",
    }));

    const tok = await encodeCaseHashAsync(bigSnap);
    const decoded = await decodeCaseHash(`#case=${tok}`);
    expect(decoded).not.toBeNull();
    // Safety invariant: pl.px posologies are NEVER stripped during trimming!
    expect(decoded!.state.agreedPlan?.posologies?.length).toBe(2);
    expect(decoded!.state.agreedPlan?.posologies?.[0].weekly_day).toBe("X");
  });

  it("round-trips AgreedPgxAdjustment constancia (pl.pg), respects include_genotypes_in_qr privacy toggle, and scrubs DOB/MRN", async () => {
    const snap = makeSnapshot("DOB: 1979-03-14 MRN #HOSP9921 Ajuste PGx confirmado");
    snap.profile.known_genotypes = [
      { gene: "CYP2C19", phenotype: "PM", diplotype: "*2/*2", source_context: "lab_report_uploaded" },
    ];
    snap.agreedPlan!.include_genotypes_in_qr = false;
    snap.agreedPlan!.pgx_adjustments = [
      {
        id: "pgx_const_clopidogrel_CYP2C19",
        gene: "CYP2C19",
        phenotype: "PM",
        diplotype: "*2/*2",
        source_context: "lab_report_uploaded",
        target_drug_en: "clopidogrel",
        target_drug_es: "Clopidogrel",
        action: "switch",
        replacement_drug_es: "Prasugrel",
        evidence_basis_es: "CPIC Nivel A · Clopidogrel CYP2C19",
        summary_es: "Sustituir Clopidogrel por Prasugrel por CYP2C19 *2/*2 (PM)",
      },
    ];

    // Default privacy-first: raw genotypes omitted when include_genotypes_in_qr=false, while pl.pg constancia survives!
    const tokenPrivate = await encodeCaseHashAsync(snap);
    const decodedPrivate = await decodeCaseHash(`#case=${tokenPrivate}`);
    expect(decodedPrivate).not.toBeNull();
    expect(decodedPrivate!.state.profile.known_genotypes).toEqual([]);
    expect(decodedPrivate!.state.agreedPlan?.pgx_adjustments).toHaveLength(1);
    expect(decodedPrivate!.state.agreedPlan?.pgx_adjustments?.[0]).toMatchObject({
      gene: "CYP2C19",
      phenotype: "PM",
      diplotype: "*2/*2",
      action: "switch",
      replacement_drug_es: "Prasugrel",
    });
    expect(decodedPrivate!.state.agreedPlan?.clinician_note_es).not.toContain("1979-03-14");
    expect(decodedPrivate!.state.agreedPlan?.clinician_note_es).not.toContain("HOSP9921");

    // Opt-in raw genotypes included with diplotype & source_context
    snap.agreedPlan!.include_genotypes_in_qr = true;
    const tokenOptIn = await encodeCaseHashAsync(snap);
    const decodedOptIn = await decodeCaseHash(`#case=${tokenOptIn}`);
    expect(decodedOptIn!.state.profile.known_genotypes).toEqual([
      { gene: "CYP2C19", phenotype: "PM", diplotype: "*2/*2", source_context: "lab_report_uploaded" },
    ]);
  });
});
