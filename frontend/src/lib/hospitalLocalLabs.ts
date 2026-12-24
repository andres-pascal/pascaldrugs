/**
 * 100% Client-Side RAM-Only Hospital Lab Reference & Auto-Classifier (v2.28.2 · 0% PHI · No-SaMD).
 *
 * - Provides explicit reference ranges and alert cutoffs for Renal, Hepatic, Metabolic & Nutritional axes.
 * - Optionally retains exact numeric values strictly in React RAM during the active session so clinicians
 *   can include them in their copied HCE / Evolución 4-Ejes clinical note.
 * - NEVER sent to the backend API, NEVER persisted to localStorage/IndexedDB, NEVER encoded in `#case=` QR links.
 */

import type {
  HepaticChildPugh,
  MetabolicFlag,
  NutritionalFlag,
  PatientProfileInput,
  RenalContext,
} from "./types";

export interface LocalHospitalLabsRecord {
  egfr_ml_min?: string;
  creatinine_mg_dl?: string;
  bilirubin_mg_dl?: string;
  child_pugh_pts?: string;
  potassium_meq_l?: string;
  sodium_meq_l?: string;
  magnesium_mg_dl?: string;
  phosphorus_mg_dl?: string;
  glucose_mg_dl?: string;
  lactate_mmol_l?: string;
  bicarb_meq_l?: string;
  qtc_ms?: string;
  bmi_kg_m2?: string;
  albumin_g_dl?: string;
}

export type LocalLabKey = keyof LocalHospitalLabsRecord;

export interface HospitalLabFieldSpec {
  key: LocalLabKey;
  axis: "renal" | "hepatic" | "metabolic_electrolyte" | "nutritional_route";
  label: string;
  shortLabel: string;
  unit: string;
  normalRangeEs: string;
  alertCutoffEs: string;
  placeholder: string;
  min: number;
  max: number;
  step: string;
}

export const HOSPITAL_LAB_SPECS: readonly HospitalLabFieldSpec[] = [
  // Axis 1: Renal
  {
    key: "egfr_ml_min",
    axis: "renal",
    label: "TFGe",
    shortLabel: "TFGe",
    unit: "mL/min",
    normalRangeEs: "Ref. 60–120",
    alertCutoffEs: "30–59 mod · <30 grave · >130 ARC",
    placeholder: "Ej. 26 o 145",
    min: 1,
    max: 260,
    step: "1",
  },
  {
    key: "creatinine_mg_dl",
    axis: "renal",
    label: "Creatinina sérica",
    shortLabel: "Cr",
    unit: "mg/dL",
    normalRangeEs: "Ref. 0,6–1,2",
    alertCutoffEs: "Registro · ↑≥0,3 o ×1,5 = LRA",
    placeholder: "Ej. 2.4",
    min: 0.1,
    max: 25,
    step: "0.1",
  },
  // Axis 2: Hepatic
  {
    key: "child_pugh_pts",
    axis: "hepatic",
    label: "Child-Pugh",
    shortLabel: "Child-Pugh",
    unit: "pts",
    normalRangeEs: "Escala 5–15",
    alertCutoffEs: "5–6 A · 7–9 B · 10–15 C",
    placeholder: "Ej. 11",
    min: 5,
    max: 15,
    step: "1",
  },
  {
    key: "bilirubin_mg_dl",
    axis: "hepatic",
    label: "Bilirrubina total",
    shortLabel: "BT",
    unit: "mg/dL",
    normalRangeEs: "Ref. 0,2–1,2",
    alertCutoffEs: ">2,0 colestasis / alteración",
    placeholder: "Ej. 3.6",
    min: 0.1,
    max: 50,
    step: "0.1",
  },
  // Axis 3: Metabolic / Electrolytes / QTc
  {
    key: "potassium_meq_l",
    axis: "metabolic_electrolyte",
    label: "Potasio (K+)",
    shortLabel: "K+",
    unit: "mEq/L",
    normalRangeEs: "Ref. 3,5–5,0",
    alertCutoffEs: "<3,5 bajo · >5,0 alto",
    placeholder: "Ej. 3.1 o 5.7",
    min: 1.5,
    max: 9.5,
    step: "0.1",
  },
  {
    key: "sodium_meq_l",
    axis: "metabolic_electrolyte",
    label: "Sodio (Na+)",
    shortLabel: "Na+",
    unit: "mEq/L",
    normalRangeEs: "Ref. 135–145",
    alertCutoffEs: "<135 hiponatremia",
    placeholder: "Ej. 128",
    min: 100,
    max: 180,
    step: "1",
  },
  {
    key: "magnesium_mg_dl",
    axis: "metabolic_electrolyte",
    label: "Magnesio (Mg2+)",
    shortLabel: "Mg2+",
    unit: "mg/dL",
    normalRangeEs: "Ref. 1,7–2,4",
    alertCutoffEs: "<1,7 bajo (<1,2 severo)",
    placeholder: "Ej. 1.3",
    min: 0.3,
    max: 8,
    step: "0.1",
  },
  {
    key: "glucose_mg_dl",
    axis: "metabolic_electrolyte",
    label: "Glucemia",
    shortLabel: "Gluc",
    unit: "mg/dL",
    normalRangeEs: "Ref. 70–140",
    alertCutoffEs: "<70 hipo · ≥200 hiperglucemia",
    placeholder: "Ej. 62 o 280",
    min: 20,
    max: 1200,
    step: "1",
  },
  {
    key: "lactate_mmol_l",
    axis: "metabolic_electrolyte",
    label: "Lactato",
    shortLabel: "Lact",
    unit: "mmol/L",
    normalRangeEs: "Ref. <2,0",
    alertCutoffEs: "≥2,0 acidosis / hiperlactatemia",
    placeholder: "Ej. 3.4",
    min: 0.2,
    max: 25,
    step: "0.1",
  },
  {
    key: "bicarb_meq_l",
    axis: "metabolic_electrolyte",
    label: "Bicarbonato (HCO3-)",
    shortLabel: "HCO3-",
    unit: "mEq/L",
    normalRangeEs: "Ref. 22–26",
    alertCutoffEs: "<20 acidosis metabólica",
    placeholder: "Ej. 16",
    min: 3,
    max: 50,
    step: "0.5",
  },
  {
    key: "qtc_ms",
    axis: "metabolic_electrolyte",
    label: "QTc basal",
    shortLabel: "QTc",
    unit: "ms",
    normalRangeEs: "Ref. <450–460",
    alertCutoffEs: "≥470 prolongado (≥500 alto riesgo)",
    placeholder: "Ej. 492",
    min: 300,
    max: 700,
    step: "1",
  },
  {
    key: "bmi_kg_m2",
    axis: "metabolic_electrolyte",
    label: "IMC",
    shortLabel: "IMC",
    unit: "kg/m²",
    normalRangeEs: "Ref. 18,5–24,9",
    alertCutoffEs: "≥35 obesidad severa · <18,5 desnut.",
    placeholder: "Ej. 41",
    min: 10,
    max: 90,
    step: "0.5",
  },
  // Axis 4: Nutritional
  {
    key: "albumin_g_dl",
    axis: "nutritional_route",
    label: "Albúmina sérica",
    shortLabel: "Albúmina",
    unit: "g/dL",
    normalRangeEs: "Ref. 3,5–5,0",
    alertCutoffEs: "<3,0 baja · <2,5 severa",
    placeholder: "Ej. 2.3",
    min: 0.5,
    max: 6.5,
    step: "0.1",
  },
  {
    key: "phosphorus_mg_dl",
    axis: "nutritional_route",
    label: "Fósforo (P)",
    shortLabel: "P",
    unit: "mg/dL",
    normalRangeEs: "Ref. 2,5–4,5",
    alertCutoffEs: "<2,5 riesgo realimentación",
    placeholder: "Ej. 1.8",
    min: 0.3,
    max: 15,
    step: "0.1",
  },
] as const;

export interface LabEvaluationBadge {
  key: LocalLabKey;
  shortLabel: string;
  formattedValue: string;
  unit: string;
  tone: "normal" | "caution" | "critical";
  tagEs: string;
}

export function parseLocalLabNumber(raw?: string): number | null {
  if (!raw) return null;
  const clean = raw.trim().replace(",", ".");
  if (!clean) return null;
  const num = Number(clean);
  return Number.isFinite(num) ? num : null;
}

export function evaluateLocalLabValue(
  key: LocalLabKey,
  raw?: string,
): LabEvaluationBadge | null {
  const num = parseLocalLabNumber(raw);
  if (num === null || num <= 0) return null;
  const spec = HOSPITAL_LAB_SPECS.find((s) => s.key === key);
  if (!spec) return null;
  const formattedValue = raw!.trim();

  let tone: "normal" | "caution" | "critical" = "normal";
  let tagEs = "En rango";

  switch (key) {
    case "egfr_ml_min":
      if (num < 30) {
        tone = "critical";
        tagEs = "ERC grave (<30)";
      } else if (num < 60) {
        tone = "caution";
        tagEs = "ERC mod. (30–59)";
      } else if (num > 130) {
        tone = "caution";
        tagEs = "ARC (>130)";
      } else {
        tagEs = "Conservada";
      }
      break;
    case "creatinine_mg_dl":
      if (num >= 2.0) {
        tone = "critical";
        tagEs = "Elevada (≥2,0)";
      } else if (num > 1.3) {
        tone = "caution";
        tagEs = "Límite / alta (>1,3)";
      }
      break;
    case "child_pugh_pts":
      if (num >= 10 && num <= 15) {
        tone = "critical";
        tagEs = "Child-Pugh C";
      } else if (num > 15) {
        tone = "critical";
        tagEs = "Fuera de rango (5–15)";
      } else if (num >= 7) {
        tone = "caution";
        tagEs = "Child-Pugh B";
      } else if (num >= 5) {
        tone = "caution";
        tagEs = "Child-Pugh A";
      }
      break;
    case "bilirubin_mg_dl":
      if (num > 3.0) {
        tone = "critical";
        tagEs = "Elevada (>3,0)";
      } else if (num > 2.0) {
        tone = "caution";
        tagEs = "Colestasis (>2,0)";
      } else if (num > 1.2) {
        tone = "caution";
        tagEs = "Leve (>1,2)";
      }
      break;
    case "potassium_meq_l":
      if (num < 3.0) {
        tone = "critical";
        tagEs = "Hipokalemia severa";
      } else if (num < 3.5) {
        tone = "caution";
        tagEs = "K+ bajo (<3,5)";
      } else if (num > 5.5) {
        tone = "critical";
        tagEs = "Hiperkalemia severa";
      } else if (num > 5.0) {
        tone = "caution";
        tagEs = "K+ alto (>5,0)";
      }
      break;
    case "sodium_meq_l":
      if (num < 130) {
        tone = "critical";
        tagEs = "Hiponatremia mod/sev";
      } else if (num < 135) {
        tone = "caution";
        tagEs = "Na+ bajo (<135)";
      } else if (num > 145) {
        tone = "caution";
        tagEs = "Na+ alto (>145)";
      }
      break;
    case "magnesium_mg_dl":
      if (num < 1.2) {
        tone = "critical";
        tagEs = "Mg2+ severo (<1,2)";
      } else if (num < 1.7) {
        tone = "caution";
        tagEs = "Mg2+ bajo (<1,7)";
      }
      break;
    case "phosphorus_mg_dl":
      if (num < 1.5) {
        tone = "critical";
        tagEs = "Hipofosfatemia severa";
      } else if (num < 2.5) {
        tone = "caution";
        tagEs = "P bajo (<2,5)";
      }
      break;
    case "glucose_mg_dl":
      if (num < 70) {
        tone = "critical";
        tagEs = "Hipoglucemia (<70)";
      } else if (num >= 250) {
        tone = "critical";
        tagEs = "Hiperglucemia ≥250";
      } else if (num >= 180) {
        tone = "caution";
        tagEs = "Glucemia alta (≥180)";
      }
      break;
    case "lactate_mmol_l":
      if (num >= 4.0) {
        tone = "critical";
        tagEs = "Lactato crítico (≥4)";
      } else if (num >= 2.0) {
        tone = "caution";
        tagEs = "Hiperlactatemia (≥2)";
      }
      break;
    case "bicarb_meq_l":
      if (num < 15) {
        tone = "critical";
        tagEs = "Acidosis severa (<15)";
      } else if (num < 20) {
        tone = "caution";
        tagEs = "HCO3- bajo (<20)";
      }
      break;
    case "qtc_ms":
      if (num >= 500) {
        tone = "critical";
        tagEs = "QTc crítico (≥500)";
      } else if (num >= 470) {
        tone = "caution";
        tagEs = "QTc prolongado (≥470)";
      }
      break;
    case "bmi_kg_m2":
      if (num >= 40) {
        tone = "critical";
        tagEs = "Obesidad clase III (≥40)";
      } else if (num >= 35) {
        tone = "caution";
        tagEs = "Obesidad severa (≥35)";
      } else if (num < 18.5) {
        tone = "caution";
        tagEs = "Bajo peso (<18,5)";
      }
      break;
    case "albumin_g_dl":
      if (num < 2.5) {
        tone = "critical";
        tagEs = "Baja severa (<2,5)";
      } else if (num < 3.0) {
        tone = "caution";
        tagEs = "Hipoalbuminemia (<3,0)";
      } else if (num < 3.5) {
        tone = "caution";
        tagEs = "Límite baja (3,0–3,4)";
      }
      break;
  }

  return {
    key,
    shortLabel: spec.shortLabel,
    formattedValue,
    unit: spec.unit,
    tone,
    tagEs,
  };
}

export function getEvaluatedLocalLabBadges(labs: LocalHospitalLabsRecord): LabEvaluationBadge[] {
  const out: LabEvaluationBadge[] = [];
  for (const spec of HOSPITAL_LAB_SPECS) {
    const badge = evaluateLocalLabValue(spec.key, labs[spec.key]);
    if (badge) out.push(badge);
  }
  return out;
}

export function countLocalHospitalLabs(labs: LocalHospitalLabsRecord): number {
  return getEvaluatedLocalLabBadges(labs).length;
}

export function applyLocalLabsToProfile(
  labs: LocalHospitalLabsRecord,
  profile: PatientProfileInput,
): { nextProfile: PatientProfileInput; appliedLabels: string[] } {
  let nextRenalStatus = profile.renal_status;
  let nextRenalContext: RenalContext = profile.renal_context || "none";
  let nextHepaticStatus = profile.hepatic_status;
  let nextChild: HepaticChildPugh = profile.hepatic_child_pugh || "none";
  const metSet = new Set<MetabolicFlag>(profile.metabolic_flags || []);
  const nutSet = new Set<NutritionalFlag>(profile.nutritional_flags || []);
  const appliedLabels: string[] = [];

  const egfr = parseLocalLabNumber(labs.egfr_ml_min);
  if (egfr !== null && egfr > 0) {
    if (egfr < 30) {
      nextRenalStatus = "severe_ckd";
      if (nextRenalContext === "arc_hyperfiltration") nextRenalContext = "none";
      appliedLabels.push("ERC <30");
    } else if (egfr < 60) {
      nextRenalStatus = "moderate_ckd";
      if (nextRenalContext === "arc_hyperfiltration") nextRenalContext = "none";
      appliedLabels.push("ERC 30–59");
    } else if (egfr > 130) {
      nextRenalStatus = "normal";
      nextRenalContext = "arc_hyperfiltration";
      appliedLabels.push("ARC (>130)");
    } else {
      nextRenalStatus = "normal";
      if (nextRenalContext === "arc_hyperfiltration") nextRenalContext = "none";
    }
  }

  const cpScore = parseLocalLabNumber(labs.child_pugh_pts);
  if (cpScore !== null && cpScore >= 5 && cpScore <= 15) {
    nextHepaticStatus = "impaired";
    if (cpScore <= 6) {
      nextChild = "child_a";
      appliedLabels.push("Child-Pugh A");
    } else if (cpScore <= 9) {
      nextChild = "child_b";
      appliedLabels.push("Child-Pugh B");
    } else {
      nextChild = "child_c";
      appliedLabels.push("Child-Pugh C");
    }
  } else if (cpScore !== null && cpScore > 0 && cpScore < 5) {
    if (nextChild === "child_a" || nextChild === "child_b" || nextChild === "child_c") {
      nextChild = "none";
    }
  }

  const bili = parseLocalLabNumber(labs.bilirubin_mg_dl);
  if (bili !== null && bili > 2.0) {
    nextHepaticStatus = "impaired";
    if (nextChild === "none") {
      nextChild = "acute_cholestatic";
      appliedLabels.push("Colestasis (BT >2,0)");
    }
  }

  const kVal = parseLocalLabNumber(labs.potassium_meq_l);
  if (kVal !== null && kVal > 0) {
    if (kVal < 3.5) {
      metSet.add("hypokalemia");
      metSet.delete("hyperkalemia");
      appliedLabels.push("K+ bajo (<3,5)");
    } else if (kVal > 5.0) {
      metSet.add("hyperkalemia");
      metSet.delete("hypokalemia");
      appliedLabels.push("K+ alto (>5,0)");
    } else {
      metSet.delete("hypokalemia");
      metSet.delete("hyperkalemia");
    }
  }

  const naVal = parseLocalLabNumber(labs.sodium_meq_l);
  if (naVal !== null && naVal > 0) {
    if (naVal < 135) {
      metSet.add("hyponatremia");
      appliedLabels.push("Na+ bajo (<135)");
    } else {
      metSet.delete("hyponatremia");
    }
  }

  const mgVal = parseLocalLabNumber(labs.magnesium_mg_dl);
  if (mgVal !== null && mgVal > 0) {
    if (mgVal < 1.7) {
      metSet.add("hypomagnesemia");
      appliedLabels.push("Mg2+ bajo (<1,7)");
    } else {
      metSet.delete("hypomagnesemia");
    }
  }

  const gluVal = parseLocalLabNumber(labs.glucose_mg_dl);
  if (gluVal !== null && gluVal > 0) {
    if (gluVal < 70) {
      metSet.add("hypoglycemia_risk");
      metSet.delete("hyperglycemia_dka");
      appliedLabels.push("Hipoglucemia (<70)");
    } else if (gluVal >= 180) {
      metSet.add("hyperglycemia_dka");
      metSet.delete("hypoglycemia_risk");
      appliedLabels.push(gluVal >= 250 ? "Hiperglucemia (≥250)" : "Hiperglucemia (≥180)");
    } else {
      metSet.delete("hypoglycemia_risk");
      metSet.delete("hyperglycemia_dka");
    }
  }

  const lacVal = parseLocalLabNumber(labs.lactate_mmol_l);
  const hco3Val = parseLocalLabNumber(labs.bicarb_meq_l);
  if ((lacVal !== null && lacVal >= 2.0) || (hco3Val !== null && hco3Val > 0 && hco3Val < 20)) {
    metSet.add("metabolic_acidosis");
    appliedLabels.push("Acidosis metabólica/láctica");
  } else if ((lacVal !== null && lacVal > 0 && lacVal < 2.0) || (hco3Val !== null && hco3Val >= 20)) {
    metSet.delete("metabolic_acidosis");
  }

  const qtcVal = parseLocalLabNumber(labs.qtc_ms);
  if (qtcVal !== null && qtcVal > 0) {
    if (qtcVal >= 470) {
      metSet.add("baseline_qtc_prolonged");
      appliedLabels.push("QTc ≥470 ms");
    } else {
      metSet.delete("baseline_qtc_prolonged");
    }
  }

  const bmiVal = parseLocalLabNumber(labs.bmi_kg_m2);
  if (bmiVal !== null && bmiVal > 0) {
    if (bmiVal >= 35) {
      metSet.add("obesity_severe");
      appliedLabels.push("IMC ≥35");
    } else {
      metSet.delete("obesity_severe");
      if (bmiVal < 18.5) {
        nutSet.add("hypoalbuminemia_malnutrition");
        appliedLabels.push("Desnutrición (IMC <18,5)");
      }
    }
  }

  const alb = parseLocalLabNumber(labs.albumin_g_dl);
  if (alb !== null && alb > 0) {
    if (alb < 3.0) {
      nutSet.add("hypoalbuminemia_malnutrition");
      appliedLabels.push(alb < 2.5 ? "Albúmina <2,5 (severa)" : "Albúmina <3,0");
    } else if (bmiVal === null || bmiVal >= 18.5) {
      nutSet.delete("hypoalbuminemia_malnutrition");
    }
  }

  const phos = parseLocalLabNumber(labs.phosphorus_mg_dl);
  if (phos !== null && phos > 0) {
    if (phos < 2.5) {
      nutSet.add("refeeding_risk");
      appliedLabels.push("Realimentación (P <2,5)");
    } else {
      nutSet.delete("refeeding_risk");
    }
  }

  return {
    nextProfile: {
      ...profile,
      renal_status: nextRenalStatus,
      renal_context: nextRenalContext,
      hepatic_status: nextHepaticStatus,
      hepatic_child_pugh: nextChild,
      metabolic_flags: Array.from(metSet),
      nutritional_flags: Array.from(nutSet),
    },
    appliedLabels,
  };
}

export function formatLocalLabsForClinicalRecord(labs: LocalHospitalLabsRecord): string {
  const badges = getEvaluatedLocalLabBadges(labs);
  if (badges.length === 0) return "";
  return badges
    .map((b) =>
      b.tone === "normal"
        ? `${b.shortLabel} ${b.formattedValue} ${b.unit}`
        : `${b.shortLabel} ${b.formattedValue} ${b.unit} (${b.tagEs})`,
    )
    .join(" · ");
}
