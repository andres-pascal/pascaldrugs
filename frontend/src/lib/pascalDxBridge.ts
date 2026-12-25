/**
 * Stateless Zero-PHI Handoff Bridge: Pascal Clínico (`#pascal_dx_orders=`) -> Concomitant Pascal.
 *
 * - Decodes Base64URL UTF-8 JSON emitted by `clinico.drugsconcomitant.com` (`buildConcomitantDeepLink`).
 * - Strictly RAM-only clinical context banner (0% PHI in server logs or localStorage).
 * - Isolates `clinical_bridge_only` hospital supportive interventions (oxygen, IV crystalloids,
 *   dextrose IV, blood products, therapeutic plasma exchange, CPAP/BiPAP) into informational
 *   banner chips so they NEVER pollute Concomitant Pascal's medication list.
 */

import { sanitizeNoteNoPhi } from "./caseCodec";
import type {
  AgeBand,
  AllergyTag,
  CareContextInput,
  CareSetting,
  ClinicalConditionCode,
  DeclaredConditionContext,
  ExternalConditionAlternativeLineInput,
  HepaticChildPugh,
  MetabolicFlag,
  NutritionalFlag,
  PatientProfileInput,
  PediatricSubBand,
  PrescriptionSource,
  RenalContext,
  TreatmentStage,
} from "./types";

const MAX_PASCAL_DX_TOKEN_CHARS = 32_768;
const MAX_OUTPATIENT_MEDICATIONS = 18;
const MAX_HOSPITAL_MEDICATIONS = 40;

export interface PascalDxOrderInput {
  drug_id: string;
  atc?: string[];
  daily_dose_mg?: number | null;
  route?: string;
  infusion_mode?: string;
  therapy_status?: string;
  days_on_therapy?: number;
  loading_dose_given?: boolean;
  indication?: string;
  indication_criticality?: number;
  relapse_daily_hazard?: number;
}

export interface PascalDxExternalDrugInput {
  drug_id: string;
  name_es?: string;
  inn_en?: string;
  atc?: string[];
  tags?: string[];
}

export interface PascalDxUnlinkedDrugInput {
  drug_name_es?: string;
  inn_en?: string;
  rxcui?: string;
  atc?: string[];
  reason?: string;
}

export interface PascalDxAlternativeLineInput {
  line_id: string;
  line_tier?: "1L" | "1L_alt" | "2L" | "enabler" | "3L" | "bridge_monitor";
  line_label_es?: string;
  required_inns_en?: string[];
  replaces_inns_en?: string[];
  guideline_citation_es?: string;
  evidence_grade_es?: string;
  is_enabler_addon?: boolean;
  monitoring_thresholds_es?: string[];
}

export interface PascalDxPayload {
  contract_version?: string;
  source?: string;
  disease_id?: string;
  disease_name_es?: string;
  icd11_code?: string;
  scenario_id?: string | null;
  line_id?: string | null;
  patient_state?: {
    setting?: string;
    weight_kg?: number | null;
    age_years?: number | null;
    sex?: string | null;
    allergies?: string[];
    modifiers?: Record<string, unknown>;
    baseline_tier1_drugs?: string[];
    external_baseline_drugs?: PascalDxExternalDrugInput[];
  };
  orders?: PascalDxOrderInput[];
  unlinked_drugs?: PascalDxUnlinkedDrugInput[];
  /** Contract v2.3 (Ola 4): alternative therapeutic lines for ANY of Pascal Clínico's 1,213 diseases (0% PHI). */
  condition_alternative_lines?: PascalDxAlternativeLineInput[];
}

export interface PascalDxSupportiveChip {
  id: string;
  label_es: string;
  note_es: string;
}

export interface PascalDxOriginBanner {
  diseaseId: string;
  diseaseNameEs: string;
  icd11Code: string;
  scenarioId: string | null;
  lineId: string | null;
  settingLabelEs: string;
  contractVersion: string;
  baselineCount: number;
  proposedCount: number;
  externalAlternativeLinesCount: number;
  supportiveCareItems: PascalDxSupportiveChip[];
  supportiveCrossAlerts: string[];
  unmappedAllergies: string[];
  contextBadges: string[];
  notices: string[];
}

export interface DecodedPascalDxHandoff {
  medications: string[];
  chronicMedications: string[];
  stages: Record<string, TreatmentStage>;
  prescriptionSources: Record<string, PrescriptionSource>;
  purposes: Record<string, string>;
  purposeFreeNotes: Record<string, string>;
  drugConditions: Record<string, ClinicalConditionCode>;
  declaredConditions: DeclaredConditionContext[];
  externalConditionLines: ExternalConditionAlternativeLineInput[];
  doses: Record<string, string>;
  prescribers: Record<string, string>;
  profile: PatientProfileInput;
  careContext: CareContextInput;
  banner: PascalDxOriginBanner;
}

const VALID_INDICATION_CODES = new Set<string>([
  "h_pylori",
  "gerd_ulcer",
  "gastroprotection",
  "infection_acute",
  "dyslipidemia_cv",
  "antiplatelet_cv",
  "anticoagulation",
  "hypertension_hf",
  "arrhythmia",
  "depression_anxiety",
  "neuropathic_pain",
  "sleep_anxiety",
  "psychosis_mood",
  "epilepsy_neuralgia",
  "pain_inflammation",
  "gout",
  "diabetes",
  "hypothyroidism",
  "osteoporosis",
  "oncology_transplant",
  "nausea",
  "mineral_supplement",
  "prostate",
  "allergy_asthma",
  "contraception",
  "autoimmune_rheum",
]);

function mapIndicationTextToCanonicalCode(raw?: string): string | null {
  if (!raw || !raw.trim()) return null;
  const low = raw.trim().toLowerCase();
  if (VALID_INDICATION_CODES.has(low)) return low;
  if (/h\.?\s*pylori/.test(low)) return "h_pylori";
  if (/esofagitis|barrett|ulcera|úlcera|reflujo|erge|gastritis/.test(low)) return "gerd_ulcer";
  if (/gastroprote/.test(low)) return "gastroprotection";
  if (/valvula|válvula|fibrilaci|anticoagul|tromboembol|tev|tvp|tep/.test(low)) return "anticoagulation";
  if (/stent|icp|antiagreg|coronar|infarto|sca/.test(low)) return "antiplatelet_cv";
  if (/colesterol|dislipid|estatin/.test(low)) return "dyslipidemia_cv";
  if (/hipertensi|insuficiencia card|ascitis|cirrosis|ic-fer|hfref/.test(low)) return "hypertension_hf";
  if (/arritmia/.test(low)) return "arrhythmia";
  if (/epilep|convulsi|trigem|trigém/.test(low)) return "epilepsy_neuralgia";
  if (/neuropat|neuropát|migraña|migrana/.test(low)) return "neuropathic_pain";
  if (/bipolar|psicos|esquizof|litio/.test(low)) return "psychosis_mood";
  if (/depres|ansiedad/.test(low)) return "depression_anxiety";
  if (/insomnio|sueño|sueno/.test(low)) return "sleep_anxiety";
  if (/diabet|cetoacid|glucem/.test(low)) return "diabetes";
  if (/tiroid|hipotiroid/.test(low)) return "hypothyroidism";
  if (/gota|urico|úrico/.test(low)) return "gout";
  if (/osteopor/.test(low)) return "osteoporosis";
  if (/trasplante|transplant|cancer|cáncer|oncolog|quimiot|carcinoma/.test(low)) return "oncology_transplant";
  if (/artritis|lupus|psoriasis|autoinmun|reumat/.test(low)) return "autoimmune_rheum";
  if (/sepsis|shock|blee|esbl|vih|hiv|vhb|hbv|covid|infecci|neumon|itu|bacteriem/.test(low)) return "infection_acute";
  if (/asma|epoc|alergia|rinitis/.test(low)) return "allergy_asthma";
  if (/nause|náuse|vomit|vómit/.test(low)) return "nausea";
  if (/prostat|próstat|hpb/.test(low)) return "prostate";
  if (/dolor|inflamaci|fiebre/.test(low)) return "pain_inflammation";
  return null;
}

function mapTextAndIcdToConditionCodes(
  textBlob: string,
  icd11?: string,
  mods?: Record<string, unknown>,
): ClinicalConditionCode[] {
  const out: ClinicalConditionCode[] = [];
  const add = (c: ClinicalConditionCode) => {
    if (!out.includes(c)) out.push(c);
  };
  const low = textBlob.toLowerCase();
  const icd = (icd11 || "").trim().toUpperCase();

  if (/valvula mecanica|válvula mecánica|protesis valvular|prótesis valvular|mechanical valve|estenosis mitral|antifosfolip/.test(low) || /^(BB7|BB8|QB50|4A45)/.test(icd)) {
    add("mechanical_heart_valve");
  }
  if (/stent|icp|angioplastia|triple terapia|augustus/.test(low) && (/fibrilaci|atrial fibrillation|\bfa\b/.test(low) || Boolean(mods?.atrial_fibrillation))) {
    add("af_recent_pci");
  } else if (/fibrilacion auricular|fibrilación auricular|atrial fibrillation/.test(low) || Boolean(mods?.atrial_fibrillation) || icd.startsWith("BC81.3")) {
    add("af_nonvalvular");
  }
  if (/cirrosis|ascitis|pbe|peritonitis bacteriana|child.?pugh|child c|cirrhosis|ascites/.test(low) || Boolean(mods?.cirrhosis) || /^(DB93|DB94|ME04)/.test(icd)) {
    add("cirrhosis_ascites");
  }
  if (/hipertension portal|hipertensión portal|varices|várices|baveno|portal hypertension/.test(low) || /^(DB98\.7|DA26\.0)/.test(icd)) {
    add("portal_htn_variceal_prophylaxis");
  }
  if (/insuficiencia cardiaca|insuficiencia cardíaca|heart failure|ic-fer|hfref/.test(low) || /^(BD10|BD11)/.test(icd)) {
    add("hfref_four_pillars");
  }
  if (/esofagitis.*(grado\s*[cd]|los angeles|erosiva grave)|barrett|hemorragia digestiva|ulcera peptica|úlcera péptica|\bhda\b/.test(low) || /^(DA23|DA24|DA60|DA63)/.test(icd)) {
    add("esophagitis_la_cd_barrett_ugib");
  }
  if (/blee|esbl|shock septico|shock séptico|septic shock|bacteriemia/.test(low) || /^(1G40|1G41)/.test(icd)) {
    add("septic_shock_esbl");
  }
  if (/\bvih\b|\bhiv\b|antirretroviral|rilpivirina/.test(low) || /^(1C60|1C61|1C62)/.test(icd)) {
    add("hiv_art_chronic");
  }
  if (/\bvhb\b|\bhbv\b|hbsag|hepatitis b/.test(low) || /^(1E51\.0|1E50\.1)/.test(icd)) {
    add("hbv_chronic_coinfection");
  }
  if (/covid|sars-cov-2|paxlovid/.test(low) || icd.startsWith("RA01")) {
    add("covid19_high_risk_outpatient");
  }
  if (/trasplante|transplant|injerto|tacrolimus|ciclosporina/.test(low) || icd.startsWith("QB63")) {
    add("solid_organ_transplant_cni");
  }
  if (/micofenolato|mycophenolate|myfortic|cellcept|nefritis lupica/.test(low)) {
    add("solid_organ_transplant_mmf");
  }
  if (/capecitabina|fluorouracilo|5-fu|folfox|capox|dpyd/.test(low)) {
    add("oncology_fluoropyrimidine");
  }
  if (/bipolar|litio|lithium/.test(low) || /^(6A60|6A61)/.test(icd)) {
    add("bipolar_lithium");
  }
  if (/artritis reumatoide|psoriasis|metotrexato|methotrexate/.test(low) || /^(FA20|EA90)/.test(icd)) {
    add("autoimmune_dmard_mtx");
  }
  if (/embarazo|gestacional|preeclampsia|puerperio|lactancia|epidural|neuroaxial/.test(low) || /^(JA2|JA4|JA6)/.test(icd)) {
    add("obstetric_vte_pregnancy");
  }
  if (/cetoacidosis|euglucem|perioperatorio|\bnpo\b|\bdka\b/.test(low) || icd.startsWith("5A22")) {
    add("dka_euglycemic_sglt2i");
  }
  // P1 Declarative Condition Pack mappings (Ola 4 · v2.36.0)
  if (/sindrome coronario agudo|síndrome coronario agudo|\bdapt\b|doble antiagregaci/.test(low) || /^(BA41|BA42)/.test(icd)) {
    add("acs_recent_dapt_lt12m");
  }
  if (/tromboembolismo pulmonar|\btep\b|\btvp\b|trombosis venosa profunda/.test(low) || /^(BB00|BD71)/.test(icd)) {
    add("vte_active_acute_lt3m");
  }
  if (/parkinson|levodopa/.test(low) || icd.startsWith("8A00")) {
    add("parkinson_motor_fluctuations");
  }
  if (/miastenia gravis|myasthenia gravis/.test(low) || icd.startsWith("8C60")) {
    add("myasthenia_gravis");
  }
  if (/qt largo|long qt|torsades/.test(low) || /^(BC65\.0|BC71)/.test(icd)) {
    add("long_qt_congenital_or_tdp");
  }
  if (/\basma\b|\basthma\b/.test(low) || icd.startsWith("CA23")) {
    add("asthma_persistent_controller");
  }
  if (/\bepoc\b|\bcopd\b/.test(low) || icd.startsWith("CA22")) {
    add("copd_exacerbation_or_severe");
  }
  if (/h\.?\s*pylori|helicobacter/.test(low) || icd.startsWith("DA42.1")) {
    add("h_pylori_active_eradication");
  }
  if (/tuberculosis|\btb activa\b|rifampicina/.test(low) || /^(1B10|1B11|1B12)/.test(icd)) {
    add("tuberculosis_active_rize");
  }
  if (/aspergilosis|mucormicosis|micosis invasiva/.test(low) || /^(1F20|1F2C)/.test(icd)) {
    add("fungal_invasive_mold_azole");
  }
  if (/\bsarm\b|\bmrsa\b|endocarditis/.test(low) || icd.startsWith("BB40")) {
    add("mrsa_bacteremia_endocarditis");
  }
  if (/clostridioides|clostridium difficile|c\.?\s*diff/.test(low) || icd.startsWith("1A04")) {
    add("c_difficile_colitis");
  }
  if (/clozapina|esquizofrenia resistente/.test(low) || icd.startsWith("6A20")) {
    add("psychosis_clozapine_anchor");
  }
  if (/tamoxifeno|tamoxifen|cancer de mama|cáncer de mama/.test(low) || /^(2C60|2C61)/.test(icd)) {
    add("breast_cancer_tamoxifen_cyp2d6");
  }
  // Complete 40/40 ClinicalConditionCode mappings (v2.57.0)
  if (/hta resistente|hipertension resistente|hipertensión resistente|nefroprotecci/.test(low) || /^(BA00|BA01)/.test(icd)) {
    add("hta_resistant_ckd");
  }
  if (/dispepsia|reflujo leve|erge leve|gastroprotecci/.test(low) || /^(DA22|DD90)/.test(icd)) {
    add("gerd_mild_functional");
  }
  if (/tev.*(cancer|cáncer|oncolog)|trombosis.*(cancer|cáncer|oncolog)/.test(low)) {
    add("vte_cancer_associated");
  }
  if (/erc.*(g4|g5|estadio 4|estadio 5|severa|avanzada|di[aá]lisis)|tfge?\s*<\s*30/.test(low) || Boolean(mods?.ckd_gfr_lt_30) || /^GB61\.[45]/.test(icd)) {
    add("chronic_kidney_disease_g4_g5");
  }
  if (/estado epil[eé]ptico|epilepsia refractaria|status epilepticus/.test(low) || /^8A62/.test(icd)) {
    add("epilepsy_status_or_refractory");
  }
  if (/\bgota\b|hiperuricemia|tofos|gout/.test(low) || /^FA25/.test(icd)) {
    add("gout_chronic_tophaceous_ckd");
  }
  if (/hipotiroid|levotiroxina|hypothyroid/.test(low) || /^5A00/.test(icd)) {
    add("thyroid_hypo_replacement");
  }
  if (/osteoporosis grave|osteoporosis severa|fractura osteopor[oó]tica|denosumab/.test(low) || /^FB83/.test(icd)) {
    add("severe_osteoporosis_antiresorptive");
  }
  return out;
}

const SETTING_LABELS_ES: Record<string, string> = {
  outpatient: "Consultorio / APS",
  outpatient_complex: "Polifarmacia compleja / Post-alta",
  emergency: "Guardia / Urgencias",
  emergency_ed: "Guardia / Urgencias",
  ward: "Sala de Internación",
  hospital_ward: "Sala de Internación",
  icu: "Terapia Intensiva (UCI)",
};

const ALLERGY_MAP: Record<string, AllergyTag> = {
  betalactam: "penicillin_betalactam",
  macrolide: "macrolides",
  fluoroquinolone: "fluoroquinolones",
  acei_angioedema: "ace_inhibitors",
  nsaid: "nsaid_aspirin",
};

const UNMAPPED_ALLERGY_LABELS_ES: Record<string, string> = {
  azole: "Antifúngicos azoles (ATC J02AC)",
  ssri_snri: "ISRS / IRSN (ATC N06AB / N06AX)",
};

// Special external_baseline_drugs IDs whose raw snake_case IDs differ from Concomitant Pascal's catalog
const EXTERNAL_ID_BRIDGES: Record<string, string | null> = {
  hidrocortisona_corticoides: "Hidrocortisona",
  amoxicilina_clavulanico: "Amoxicilina / Ácido clavulánico",
  anticonceptivos_orales: "Etinilestradiol",
  aine_generico: null, // Generic class placeholder — surfaced in banner notice instead of medications[]
};

// Clean display names for Tier-1 / canonical FDC snake_case keys
const FRIENDLY_DISPLAY_OVERRIDES: Record<string, string> = {
  acetaminophen: "Paracetamol",
  amiodarone: "Amiodarona",
  amlodipine: "Amlodipino",
  apixaban: "Apixabán",
  atorvastatin: "Atorvastatina",
  calcium_carbonate: "Carbonato de calcio",
  ciprofloxacin: "Ciprofloxacino",
  clarithromycin: "Claritromicina",
  doxycycline: "Doxiciclina",
  fentanyl: "Fentanilo",
  furosemide: "Furosemida",
  ibuprofen: "Ibuprofeno",
  isavuconazole: "Isavuconazol",
  levofloxacin: "Levofloxacino",
  linezolid: "Linezolid",
  meropenem: "Meropenem",
  metronidazole: "Metronidazol",
  omeprazole: "Omeprazol",
  ondansetron: "Ondansetrón",
  paroxetine: "Paroxetina",
  phenytoin: "Fenitoína",
  posaconazole_susp: "Posaconazol",
  quetiapine: "Quetiapina",
  rifampin: "Rifampicina",
  rosuvastatin: "Rosuvastatina",
  simvastatin: "Simvastatina",
  spironolactone: "Espironolactona",
  tamoxifen: "Tamoxifeno",
  valproate: "Ácido valproico",
  venlafaxine: "Venlafaxina",
  voriconazole: "Voriconazol",
  amoxicillin_clavulanate: "Amoxicilina / Ácido clavulánico",
  ampicillin_sulbactam: "Ampicilina / Sulbactam",
  piperacillin_tazobactam: "Piperacilina / Tazobactam",
  sulfamethoxazole_trimethoprim: "Trimetoprim / Sulfametoxazol",
  trimethoprim_sulfamethoxazole: "Trimetoprim / Sulfametoxazol",
};

// Isolated clinical_bridge_only hospital supportive items — NEVER enter medications[]!
const SUPPORTIVE_SPECS: Record<string, { id: string; label_es: string; note_es: string }> = {
  medical_oxygen: {
    id: "medical_oxygen",
    label_es: "Oxígeno medicinal",
    note_es: "Soporte ventilatorio/O2 activo en Pascal Clínico.",
  },
  cpap_positive_airway_pressure: {
    id: "cpap_positive_airway_pressure",
    label_es: "CPAP / Auto-PAP",
    note_es: "Soporte de presión positiva continua (dispositivo no farmacológico).",
  },
  bipap_noninvasive_ventilation: {
    id: "bipap_noninvasive_ventilation",
    label_es: "Ventilación BiPAP",
    note_es: "Soporte ventilatorio no invasivo (dispositivo no farmacológico).",
  },
  balanced_crystalloid: {
    id: "balanced_crystalloid",
    label_es: "Cristaloide balanceado IV (Ringer Lactato)",
    note_es: "Fluidoterapia hospitalaria IV (Ringer Lactato contiene calcio: no mezclar con ceftriaxona).",
  },
  sodium_chloride_0_9: {
    id: "sodium_chloride_0_9",
    label_es: "Solución salina NaCl 0,9 % IV",
    note_es: "Cristaloide isotónico IV hospitalario.",
  },
  hypertonic_saline_3pct: {
    id: "hypertonic_saline_3pct",
    label_es: "Solución salina hipertónica NaCl 3 % IV",
    note_es: "Solución hiperosmolar IV de alto riesgo (control estricto de Na+).",
  },
  dextrose_iv: {
    id: "dextrose_iv",
    label_es: "Dextrosa IV",
    note_es: "Aporte parenteral de glucosa IV (en riesgo de Wernicke administrar Tiamina IV antes).",
  },
  packed_red_blood_cells: {
    id: "packed_red_blood_cells",
    label_es: "Concentrado de glóbulos rojos",
    note_es: "Hemoterapia hospitalaria (protocolo transfusional).",
  },
  balanced_blood_products: {
    id: "balanced_blood_products",
    label_es: "Hemoderivados balanceados 1:1:1",
    note_es: "Protocolo de transfusión masiva balanceada.",
  },
  fresh_frozen_plasma: {
    id: "fresh_frozen_plasma",
    label_es: "Plasma fresco congelado (PFC)",
    note_es: "Hemoderivado hospitalario.",
  },
  therapeutic_plasma_exchange: {
    id: "therapeutic_plasma_exchange",
    label_es: "Plasmaféresis terapéutica (PLEX)",
    note_es: "Aféresis terapéutica: puede depurar mAbs/fármacos de alta unión proteica (administrar tras PLEX).",
  },
};

const SUPPORTIVE_ATC_PREFIXES = ["B05BB", "B05AX", "V03AN", "B05BA03"];

function matchSupportiveEntry(rawId: string, atcs?: string[]): { id: string; label_es: string; note_es: string } | null {
  const norm = rawId.trim().toLowerCase().replace(/[\s-]+/g, "_");
  if (SUPPORTIVE_SPECS[norm]) return SUPPORTIVE_SPECS[norm];
  if (norm.includes("oxygen") || norm === "oxigeno") return SUPPORTIVE_SPECS.medical_oxygen;
  if (norm.includes("cpap")) return SUPPORTIVE_SPECS.cpap_positive_airway_pressure;
  if (norm.includes("bipap")) return SUPPORTIVE_SPECS.bipap_noninvasive_ventilation;
  if (norm.includes("plasma_exchange") || norm.includes("plasmapheresis")) return SUPPORTIVE_SPECS.therapeutic_plasma_exchange;
  if (norm.includes("fresh_frozen_plasma")) return SUPPORTIVE_SPECS.fresh_frozen_plasma;
  if (norm.includes("blood_products")) return SUPPORTIVE_SPECS.balanced_blood_products;
  if (norm.includes("red_blood_cell")) return SUPPORTIVE_SPECS.packed_red_blood_cells;
  if (norm.includes("hypertonic_saline") || norm.includes("sodium_chloride_3")) return SUPPORTIVE_SPECS.hypertonic_saline_3pct;
  if (norm.includes("dextrose") && norm !== "dextromethorphan") return SUPPORTIVE_SPECS.dextrose_iv;
  if (norm.includes("ringer") || norm.includes("balanced_crystalloid") || norm.includes("balanced_isotonic")) {
    return SUPPORTIVE_SPECS.balanced_crystalloid;
  }
  if (norm.includes("normal_saline") || norm.includes("sodium_chloride_0") || norm.includes("isotonic_saline") || norm.includes("isotonic_crystalloid") || norm.includes("sodium_chloride_isotonic") || norm.includes("sodium_chloride_cold")) {
    return SUPPORTIVE_SPECS.sodium_chloride_0_9;
  }
  if (atcs && atcs.some((a) => SUPPORTIVE_ATC_PREFIXES.some((p) => a.toUpperCase().startsWith(p)))) {
    const a0 = atcs[0]?.toUpperCase() ?? "";
    if (a0.startsWith("V03AN")) return SUPPORTIVE_SPECS.medical_oxygen;
    if (a0.startsWith("B05BA03")) return SUPPORTIVE_SPECS.dextrose_iv;
    if (a0.startsWith("B05AX")) return SUPPORTIVE_SPECS.packed_red_blood_cells;
    return SUPPORTIVE_SPECS.balanced_crystalloid;
  }
  return null;
}

function base64UrlToUtf8(b64url: string): string {
  const padded = b64url.replace(/-/g, "+").replace(/_/g, "/") + "=".repeat((4 - (b64url.length % 4)) % 4);
  const binary = atob(padded);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) {
    bytes[i] = binary.charCodeAt(i);
  }
  return new TextDecoder().decode(bytes);
}

function humanizeDrugId(rawId: string, fallbackNameEs?: string): string {
  const cleanId = rawId.trim().toLowerCase();
  if (FRIENDLY_DISPLAY_OVERRIDES[cleanId]) return FRIENDLY_DISPLAY_OVERRIDES[cleanId];
  if (fallbackNameEs) {
    // Strip parenthetical clinical prose from Pascal Clínico display names so the drug token stays clean
    const stripped = fallbackNameEs.replace(/\s*\([^)]*\)/g, "").trim();
    if (stripped.length >= 2 && stripped.length <= 72) return stripped;
  }
  const spaced = rawId.trim().replace(/_+/g, " ").replace(/\s+/g, " ");
  return spaced.charAt(0).toUpperCase() + spaced.slice(1);
}

function formatDailyDoseForBridge(dailyDoseMg: number | null | undefined, route?: string): string | null {
  if (dailyDoseMg == null || !Number.isFinite(dailyDoseMg) || dailyDoseMg <= 0) return null;
  const rounded = Math.round(dailyDoseMg * 100) / 100;
  const routeSfx = route && route !== "oral" && route !== "enteral_tube" ? ` ${route.toUpperCase()}` : "";
  const formatted = `${rounded} mg/24h${routeSfx}`;
  return formatted.slice(0, 32);
}

function mapAge(ageYears: number | null | undefined, frailModifier: boolean): { age_band: AgeBand; pediatric_sub_band: PediatricSubBand | null } {
  if (ageYears != null && Number.isFinite(ageYears) && ageYears >= 0) {
    if (ageYears < 18) {
      const sub: PediatricSubBand =
        ageYears <= 2 ? "0-2" : ageYears <= 5 ? "3-5" : ageYears <= 11 ? "6-11" : "12-17";
      return { age_band: "0-17", pediatric_sub_band: sub };
    }
    if (ageYears <= 39) return { age_band: "18-39", pediatric_sub_band: null };
    if (ageYears <= 64) return { age_band: "40-64", pediatric_sub_band: null };
    if (ageYears <= 79) return { age_band: "65-79", pediatric_sub_band: null };
    return { age_band: "80+", pediatric_sub_band: null };
  }
  if (frailModifier) return { age_band: "65-79", pediatric_sub_band: null };
  return { age_band: "40-64", pediatric_sub_band: null };
}

export function extractPascalDxTokenFromUrlOrHash(rawInput: string): string | null {
  const hashIdx = rawInput.indexOf("#");
  const fragment = hashIdx >= 0 ? rawInput.slice(hashIdx + 1) : rawInput.replace(/^#/, "");
  if (!fragment.includes("pascal_dx_orders=") && !fragment.includes("pascal_dx=")) return null;
  try {
    const params = new URLSearchParams(fragment);
    const token = params.get("pascal_dx_orders") || params.get("pascal_dx");
    if (!token || token.length > MAX_PASCAL_DX_TOKEN_CHARS) return null;
    return token.trim();
  } catch {
    return null;
  }
}

export function decodePascalDxOrdersHash(
  rawHashOrUrl: string,
  defaultCountryIso2 = "CL",
): DecodedPascalDxHandoff | null {
  const token = extractPascalDxTokenFromUrlOrHash(rawHashOrUrl);
  if (!token) return null;

  let payload: PascalDxPayload;
  try {
    const parsed = JSON.parse(base64UrlToUtf8(token));
    if (!parsed || typeof parsed !== "object") return null;
    payload = parsed as PascalDxPayload;
    if (payload.source !== "pascal-dx" && !Array.isArray(payload.orders) && !payload.patient_state) {
      return null;
    }
  } catch {
    return null;
  }

  const ps = payload.patient_state ?? {};
  const mods = ps.modifiers ?? {};
  const notices: string[] = [];
  const contextBadges: string[] = [];
  const unmappedAllergies: string[] = [];
  const supportiveMap = new Map<string, PascalDxSupportiveChip>();

  // 1. Profile hydration (0% PHI)
  const frailFlag = Boolean(mods.age_ge_75_or_frail);
  const { age_band, pediatric_sub_band } = mapAge(ps.age_years, frailFlag);
  const sexRaw = (ps.sex ?? "unknown").toLowerCase();
  const sex: PatientProfileInput["sex"] =
    sexRaw === "female" ? "female" : sexRaw === "male" ? "male" : "unspecified";

  // Guard Pascal Clínico's default 70 kg weight when age_years <= 10!
  let safeWeightKg: number | null = null;
  if (typeof ps.weight_kg === "number" && Number.isFinite(ps.weight_kg) && ps.weight_kg >= 2 && ps.weight_kg <= 250) {
    if (age_band === "0-17") {
      const isDefaultAdultTrap = ps.age_years != null && ps.age_years <= 10 && ps.weight_kg === 70;
      if (!isDefaultAdultTrap) {
        safeWeightKg = Math.round(ps.weight_kg * 10) / 10;
      } else {
        notices.push("Se omitió el peso por defecto (70 kg) en paciente pediátrico ≤10 años; ingresa el peso real en kg para posología pediátrica.");
      }
    }
  }

  const mappedAllergies: AllergyTag[] = [];
  for (const al of ps.allergies ?? []) {
    const k = String(al).trim().toLowerCase();
    if (ALLERGY_MAP[k]) {
      if (!mappedAllergies.includes(ALLERGY_MAP[k])) mappedAllergies.push(ALLERGY_MAP[k]);
    } else if (UNMAPPED_ALLERGY_LABELS_ES[k]) {
      unmappedAllergies.push(UNMAPPED_ALLERGY_LABELS_ES[k]);
    } else if (k) {
      unmappedAllergies.push(sanitizeNoteNoPhi(k));
    }
  }

  const isReproductiveAge =
    age_band === "18-39" || age_band === "40-64" || (age_band === "0-17" && pediatric_sub_band === "12-17");
  const pregnant = Boolean(mods.pregnancy) && sex !== "male" && isReproductiveAge;
  const lactating = Boolean(mods.lactating) && sex !== "male" && isReproductiveAge && !pregnant;
  const renal_status: PatientProfileInput["renal_status"] = mods.ckd_gfr_lt_30
    ? "severe_ckd"
    : mods.ckd_moderate
      ? "moderate_ckd"
      : "normal";
  const hepatic_status: PatientProfileInput["hepatic_status"] =
    mods.hepatic_impairment || mods.cirrhosis ? "impaired" : "normal";

  const rawSetting = (ps.setting ?? "outpatient").toLowerCase();
  const totalIncomingOrders = (payload.orders?.length ?? 0) + (payload.unlinked_drugs?.length ?? 0);
  const care_setting: CareSetting =
    rawSetting === "icu"
      ? "icu"
      : rawSetting === "emergency" || rawSetting === "emergency_ed" || rawSetting === "ed"
        ? "emergency_ed"
        : rawSetting === "outpatient_complex"
          ? totalIncomingOrders > 28
            ? "hospital_ward"
            : "outpatient_complex"
          : rawSetting === "ward" || rawSetting === "hospital_ward" || totalIncomingOrders > MAX_OUTPATIENT_MEDICATIONS
            ? "hospital_ward"
            : "outpatient";
  const maxAnalyzeMeds =
    care_setting === "outpatient"
      ? MAX_OUTPATIENT_MEDICATIONS
      : care_setting === "outpatient_complex"
        ? 28
        : MAX_HOSPITAL_MEDICATIONS;

  const renal_context: RenalContext = mods.crrt
    ? "crrt"
    : mods.hemodialysis || mods.dialysis
      ? "hemodialysis"
      : mods.aki || mods.aki_unstable
        ? "aki_unstable"
        : "none";
  const hepatic_child_pugh: HepaticChildPugh = mods.child_pugh_c
    ? "child_c"
    : mods.child_pugh_b
      ? "child_b"
      : mods.cirrhosis
        ? "child_a"
        : "none";
  const metabolic_flags: MetabolicFlag[] = [];
  if (mods.hypokalemia) metabolic_flags.push("hypokalemia");
  if (mods.hyperkalemia) metabolic_flags.push("hyperkalemia");
  if (mods.hyponatremia) metabolic_flags.push("hyponatremia");
  if (mods.hypomagnesemia) metabolic_flags.push("hypomagnesemia");
  if (mods.baseline_qtc_prolonged || mods.qtc_prolonged) metabolic_flags.push("baseline_qtc_prolonged");
  if (mods.obesity_severe || mods.obesity_bmi_ge_40) metabolic_flags.push("obesity_severe");

  const nutritional_flags: NutritionalFlag[] = [];
  const hasEnteralTubeOrder = (payload.orders ?? []).some((o) =>
    /^(?:enteral_tube|sng|peg|ng_tube)$/i.test((o?.route || "").trim()),
  );
  if (hasEnteralTubeOrder || mods.enteral_tube) nutritional_flags.push("enteral_tube_sng_peg");
  if (mods.parenteral_nutrition || mods.tpn) nutritional_flags.push("parenteral_nutrition_tpn");
  if (mods.hypoalbuminemia || mods.malnutrition) nutritional_flags.push("hypoalbuminemia_malnutrition");
  if (mods.npo || mods.npo_fasting) nutritional_flags.push("npo_fasting");
  if (mods.dysphagia) nutritional_flags.push("dysphagia");

  if (mods.active_cancer || mods.metastatic_cancer) contextBadges.push("Cáncer activo");
  if (mods.atrial_fibrillation) contextBadges.push("Fibrilación auricular");
  if (mods.diabetes_mellitus) contextBadges.push("Diabetes mellitus");
  if (mods.obesity_bmi_ge_30) contextBadges.push("Obesidad IMC ≥30");
  if (typeof mods.host_immune_status === "string" && mods.host_immune_status !== "unknown" && mods.host_immune_status !== "immunocompetent") {
    contextBadges.push(`Inmunocompromiso: ${sanitizeNoteNoPhi(mods.host_immune_status)}`);
  }

  // 2. Map external_baseline_drugs metadata by drug_id for friendly names & ATC fallback
  const extById = new Map<string, PascalDxExternalDrugInput>();
  for (const ext of ps.external_baseline_drugs ?? []) {
    if (ext?.drug_id) extById.set(ext.drug_id.toLowerCase(), ext);
  }
  const baselineTier1Set = new Set((ps.baseline_tier1_drugs ?? []).map((x) => x.toLowerCase()));

  // 3. Reconcile orders + optional future v2.2 unlinked_drugs
  const medications: string[] = [];
  const seenLower = new Set<string>();
  const chronicMedications: string[] = [];
  const stages: Record<string, TreatmentStage> = {};
  const prescriptionSources: Record<string, PrescriptionSource> = {};
  const purposes: Record<string, string> = {};
  const purposeFreeNotes: Record<string, string> = {};
  const drugConditions: Record<string, ClinicalConditionCode> = {};
  const doses: Record<string, string> = {};
  const prescribers: Record<string, string> = {};
  const declaredCondSet = new Set<ClinicalConditionCode>();
  const globalDxText = [
    payload.disease_id || "",
    payload.disease_name_es || "",
    payload.scenario_id || "",
    payload.line_id || "",
    ...contextBadges,
  ].join(" ");
  for (const cid of mapTextAndIcdToConditionCodes(globalDxText, payload.icd11_code, mods)) {
    declaredCondSet.add(cid);
  }
  let baselineCount = 0;
  let proposedCount = 0;
  let overflowCount = 0;

  const pushDrug = (
    rawId: string,
    opts: {
      nameEs?: string;
      atc?: string[];
      dailyDoseMg?: number | null;
      route?: string;
      therapyStatus?: string;
      daysOnTherapy?: number;
      indication?: string;
      isBaseline: boolean;
    },
  ) => {
    const cleanId = rawId.trim().toLowerCase();
    if (!cleanId) return;

    // 3A. Isolate hospital supportive/procedural entries (clinical_bridge_only) into banner chips
    const sup = matchSupportiveEntry(cleanId, opts.atc);
    if (sup) {
      supportiveMap.set(sup.id, sup);
      return;
    }

    // 3B. Handle special external_baseline_drugs IDs (including generic NSAID class placeholder)
    if (cleanId in EXTERNAL_ID_BRIDGES) {
      const bridged = EXTERNAL_ID_BRIDGES[cleanId];
      if (bridged === null) {
        notices.push("Se indicó AINE genérico en Pascal Clínico: agrega arriba el AINE concreto (ej. ibuprofeno o naproxeno) para analizar interacciones exactas.");
        return;
      }
      rawId = bridged;
      opts.nameEs = bridged;
    }

    const displayName = humanizeDrugId(rawId, opts.nameEs);
    const key = displayName.toLowerCase();
    if (seenLower.has(key)) {
      if (opts.isBaseline && stages[key] === "to_start") {
        stages[key] = "chronic_months";
        if (!chronicMedications.includes(displayName)) chronicMedications.push(displayName);
      }
      return;
    }
    if (medications.length >= maxAnalyzeMeds) {
      overflowCount += 1;
      return;
    }

    seenLower.add(key);
    medications.push(displayName);
    if (opts.isBaseline) baselineCount += 1;
    else proposedCount += 1;

    const status = (opts.therapyStatus ?? (opts.isBaseline ? "chronic" : "new_start")).toLowerCase();
    if (status === "chronic" || (status === "days_known" && (opts.daysOnTherapy ?? 0) >= 60)) {
      stages[key] = "chronic_months";
      chronicMedications.push(displayName);
    } else if (status === "days_known") {
      stages[key] = "starting_weeks";
    } else {
      stages[key] = "to_start";
    }

    prescriptionSources[key] = "prescribed_md";
    prescribers[key] = opts.isBaseline ? "Basal" : "Pascal Clínico";
    if (opts.indication && opts.indication.trim()) {
      const cleanInd = sanitizeNoteNoPhi(opts.indication).slice(0, 64);
      const canonPurpose = mapIndicationTextToCanonicalCode(cleanInd);
      if (canonPurpose) {
        purposes[key] = canonPurpose;
      }
      purposeFreeNotes[key] = cleanInd;
      const indConds = mapTextAndIcdToConditionCodes(cleanInd);
      if (indConds.length > 0) {
        drugConditions[key] = indConds[0];
        for (const ic of indConds) declaredCondSet.add(ic);
      }
    }
    const doseStr = formatDailyDoseForBridge(opts.dailyDoseMg, opts.route);
    if (doseStr) {
      doses[key] = doseStr;
    }
  };

  for (const ord of payload.orders ?? []) {
    if (!ord?.drug_id) continue;
    const ext = extById.get(ord.drug_id.toLowerCase());
    const isBase =
      baselineTier1Set.has(ord.drug_id.toLowerCase()) ||
      Boolean(ext) ||
      ord.therapy_status === "chronic";
    pushDrug(ext?.inn_en || ord.drug_id, {
      nameEs: ext?.name_es,
      atc: ord.atc ?? ext?.atc,
      dailyDoseMg: ord.daily_dose_mg,
      route: ord.route,
      therapyStatus: ord.therapy_status,
      daysOnTherapy: ord.days_on_therapy,
      indication: ord.indication,
      isBaseline: isBase,
    });
  }

  // Forward-compatible support for contract v2.2 `unlinked_drugs[]`
  for (const u of payload.unlinked_drugs ?? []) {
    const rawKey = (u.inn_en || u.drug_name_es || "").trim();
    if (!rawKey) continue;
    pushDrug(rawKey, {
      nameEs: u.drug_name_es,
      atc: u.atc,
      therapyStatus: "new_start",
      isBaseline: false,
    });
  }

  if (overflowCount > 0) {
    notices.push(`Se importaron los primeros ${maxAnalyzeMeds} medicamentos (${overflowCount} omitidos por el límite máximo por consulta).`);
  }
  if (medications.length === 0) {
    notices.push("Se importó el perfil y contexto clínico desde Pascal Clínico sin fármacos vinculados aún — agrega medicamentos arriba para analizar.");
  }

  // 4. Contextual cross-alerts between isolated hospital supportive items and imported drugs
  const supportiveCrossAlerts: string[] = [];
  const medJoined = medications.join(" ").toLowerCase();
  if (supportiveMap.has("medical_oxygen") && medJoined.includes("bleomicin") || (supportiveMap.has("medical_oxygen") && medJoined.includes("bleomycin"))) {
    supportiveCrossAlerts.push("Oxígeno medicinal + Bleomicina: riesgo de toxicidad pulmonar grave con FiO2 elevada (mantener SpO2 objetivo 88–92 % según protocolo).");
  }
  if (supportiveMap.has("balanced_crystalloid") && (medJoined.includes("ceftriaxon") || medJoined.includes("ceftriaxone"))) {
    supportiveCrossAlerts.push("Cristaloide con calcio (Ringer Lactato) + Ceftriaxona: no administrar simultáneamente por la misma vía Y (riesgo de precipitación, contraindicado en neonatos).");
  }
  if (supportiveMap.has("therapeutic_plasma_exchange") && /(rituximab|eculizumab|ravulizumab|inmunoglobulina|ivig|enalapril|ramipril|lisinopril)/.test(medJoined)) {
    supportiveCrossAlerts.push("Plasmaféresis (PLEX): depura anticuerpos monoclonales/IGIV (administrar tras la sesión) y puede causar reacciones bradicinérgicas graves con IECA.");
  }

  const iso2 = /^[A-Z]{2}$/.test(defaultCountryIso2.toUpperCase()) ? defaultCountryIso2.toUpperCase() : "CL";
  const allChronic = medications.length > 0 && chronicMedications.length === medications.length;

  const profile: PatientProfileInput = {
    age_band,
    pediatric_sub_band,
    weight_kg: safeWeightKg,
    sex,
    country_iso2: iso2,
    pregnant,
    lactating,
    pregnant_or_lactating: pregnant || lactating,
    renal_status,
    hepatic_status,
    care_setting,
    renal_context,
    hepatic_child_pugh,
    metabolic_flags,
    nutritional_flags,
    is_frail_older_adult: frailFlag && (age_band === "65-79" || age_band === "80+"),
    allergies: mappedAllergies,
    exposures: [],
    treatment_duration: allChronic ? "chronic" : "short_course",
    known_genotypes: [],
  };

  const careContext: CareContextInput = {
    observed_symptoms: [],
    adherence_barriers: [],
    dinner_style: iso2 === "ES" ? "spain" : "latam",
  };

  // Forward-compatible support for contract v2.3 `condition_alternative_lines[]` (1,213 diseases without duplication, 0% PHI!)
  const VALID_TIERS = new Set(["1L", "1L_alt", "2L", "enabler", "3L", "bridge_monitor"]);
  const externalConditionLines: ExternalConditionAlternativeLineInput[] = [];
  for (const rawLine of (payload.condition_alternative_lines ?? []).slice(0, 12)) {
    if (!rawLine || typeof rawLine !== "object") continue;
    const reqInns = Array.isArray(rawLine.required_inns_en)
      ? rawLine.required_inns_en
          .map((x) => (typeof x === "string" ? x.trim().toLowerCase().replace(/_/g, " ") : ""))
          .filter((x) => x.length >= 2 && x.length <= 64)
          .slice(0, 6)
      : [];
    if (reqInns.length === 0) continue;
    const repInns = Array.isArray(rawLine.replaces_inns_en)
      ? rawLine.replaces_inns_en
          .map((x) => (typeof x === "string" ? x.trim().toLowerCase().replace(/_/g, " ") : ""))
          .filter((x) => x.length >= 2 && x.length <= 64)
          .slice(0, 8)
      : [];
    const tier = rawLine.line_tier && VALID_TIERS.has(rawLine.line_tier) ? rawLine.line_tier : "2L";
    externalConditionLines.push({
      line_id: sanitizeNoteNoPhi(rawLine.line_id || `pc_line_${externalConditionLines.length + 1}`).slice(0, 64),
      line_tier: tier,
      line_label_es: sanitizeNoteNoPhi(rawLine.line_label_es || reqInns.join(" + ")).slice(0, 160),
      required_inns_en: reqInns,
      replaces_inns_en: repInns,
      guideline_citation_es: sanitizeNoteNoPhi(
        rawLine.guideline_citation_es || "Pascal Clínico · Guía de referencia",
      ).slice(0, 160),
      evidence_grade_es: sanitizeNoteNoPhi(rawLine.evidence_grade_es || "Línea Pascal Clínico v2.3").slice(0, 80),
      is_enabler_addon: Boolean(rawLine.is_enabler_addon),
      monitoring_thresholds_es: Array.isArray(rawLine.monitoring_thresholds_es)
        ? rawLine.monitoring_thresholds_es
            .filter((t): t is string => typeof t === "string" && t.trim().length > 0)
            .map((t) => sanitizeNoteNoPhi(t).slice(0, 140))
            .slice(0, 4)
        : [],
    });
  }
  if (externalConditionLines.length > 0) {
    contextBadges.push(`${externalConditionLines.length} línea(s) terapéutica(s) alternativas heredadas (v2.3)`);
  }

  const settingKey = (ps.setting ?? "outpatient").toLowerCase();
  const banner: PascalDxOriginBanner = {
    diseaseId: sanitizeNoteNoPhi(payload.disease_id || ""),
    diseaseNameEs: sanitizeNoteNoPhi(payload.disease_name_es || "Caso clínico"),
    icd11Code: sanitizeNoteNoPhi(payload.icd11_code || ""),
    scenarioId: payload.scenario_id ? sanitizeNoteNoPhi(payload.scenario_id) : null,
    lineId: payload.line_id ? sanitizeNoteNoPhi(payload.line_id) : null,
    settingLabelEs: SETTING_LABELS_ES[settingKey] || sanitizeNoteNoPhi(settingKey),
    contractVersion: sanitizeNoteNoPhi(payload.contract_version || "2.1.0"),
    baselineCount,
    proposedCount,
    externalAlternativeLinesCount: externalConditionLines.length,
    supportiveCareItems: Array.from(supportiveMap.values()),
    supportiveCrossAlerts,
    unmappedAllergies,
    contextBadges,
    notices,
  };

  const declaredConditions: DeclaredConditionContext[] = Array.from(declaredCondSet).map((condition_id) => ({
    condition_id,
    source: "pascal_clinico",
    time_phase: "unspecified",
  }));

  return {
    medications,
    chronicMedications,
    stages,
    prescriptionSources,
    purposes,
    purposeFreeNotes,
    drugConditions,
    declaredConditions,
    externalConditionLines,
    doses,
    prescribers,
    profile,
    careContext,
    banner,
  };
}

export interface PascalClinicoReturnHandoffV23 {
  contract_version: "2.3";
  source: "concomitant_pascal";
  disease_id: string;
  reconciled_inns_en: string[];
  selected_line_ids: string[];
  unresolved_mus_count: number;
  zero_phi: true;
}

/**
 * Bidirectional v2.3 Return Payload back to Pascal Clínico (stateless, closed INN enums only, 0% PHI).
 */
export function buildPascalClinicoReturnPayload(params: {
  diseaseId: string;
  reconciledInnsEn: string[];
  selectedLineIds?: string[];
  unresolvedMusCount?: number;
}): PascalClinicoReturnHandoffV23 {
  const cleanInns = Array.from(
    new Set(
      (params.reconciledInnsEn || [])
        .map((x) => x.trim().toLowerCase())
        .filter((x) => x.length >= 2 && x.length <= 64),
    ),
  ).slice(0, 40);
  const cleanLines = Array.from(
    new Set((params.selectedLineIds || []).map((x) => sanitizeNoteNoPhi(x).slice(0, 64)).filter(Boolean)),
  ).slice(0, 12);
  return {
    contract_version: "2.3",
    source: "concomitant_pascal",
    disease_id: sanitizeNoteNoPhi(params.diseaseId || "").slice(0, 64),
    reconciled_inns_en: cleanInns,
    selected_line_ids: cleanLines,
    unresolved_mus_count: Math.max(0, Math.floor(params.unresolvedMusCount ?? 0)),
    zero_phi: true,
  };
}

function utf8ToBase64Url(input: string): string {
  const bytes = new TextEncoder().encode(input);
  let bin = "";
  for (let i = 0; i < bytes.length; i += 1) {
    bin += String.fromCharCode(bytes[i]);
  }
  const b64 = typeof btoa === "function" ? btoa(bin) : Buffer.from(bytes).toString("base64");
  return b64.replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

/**
 * Build stateless 0% PHI return deep-link URL back to Pascal Clínico (`#pascal_concomitant_return=...`).
 */
export function buildPascalClinicoReturnUrl(
  params: {
    diseaseId: string;
    reconciledInnsEn: string[];
    selectedLineIds?: string[];
    unresolvedMusCount?: number;
  },
  baseUrl = "https://clinico.drugsconcomitant.com/",
): string {
  const payload = buildPascalClinicoReturnPayload(params);
  const token = utf8ToBase64Url(JSON.stringify(payload));
  const cleanBase = baseUrl.replace(/#.*$/, "");
  return `${cleanBase}#pascal_concomitant_return=${encodeURIComponent(token)}`;
}
