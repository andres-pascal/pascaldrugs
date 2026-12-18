/**
 * Behavioral Daily-Life Helpers (DOM-free · 0% PHI):
 * - Discreet 0%-PHI .ics generator (Orthogonal checkups & 12-month VUS reclassification)
 * - Pharmacy / OTC Counter Quick Interceptor ("Pregunta antes de tomar")
 * - 15-Second Evidence Scripts for Noise (always searchable by GP even without an upload)
 * - 6 Life-Event Triggers + 4 Curated Interactive Demo Slices (Slice 1-3 + Multi-Assay/VUS)
 */

import type { CubeQueryRequest, TriggerType } from "./types";

function formatIcsDate(d: Date): string {
  const y = d.getUTCFullYear();
  const m = String(d.getUTCMonth() + 1).padStart(2, "0");
  const day = String(d.getUTCDate()).padStart(2, "0");
  return `${y}${m}${day}`;
}

/** Generate an RFC 5545 all-day .ics calendar reminder with discreet 0%-PHI title by default. */
export function buildDiscreetIcsEvent(params: {
  titleDiscreet?: string;
  description: string;
  daysFromNow: number;
}): string {
  const start = new Date(Date.now() + params.daysFromNow * 86_400_000);
  const end = new Date(start.getTime() + 86_400_000);
  const stamp = new Date().toISOString().replace(/[-:]/g, "").slice(0, 15) + "Z";
  const summary = params.titleDiscreet || "Control preventivo de salud — llevar resumen";
  const safeDesc = params.description.replace(/\r?\n/g, "\\n");
  return [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Concomitant Pascal//Cube v3.1 0-PHI//ES",
    "BEGIN:VEVENT",
    `UID:cube31-${Date.now()}@pascal.local`,
    `DTSTAMP:${stamp}`,
    `DTSTART;VALUE=DATE:${formatIcsDate(start)}`,
    `DTEND;VALUE=DATE:${formatIcsDate(end)}`,
    `SUMMARY:${summary}`,
    `DESCRIPTION:${safeDesc}`,
    "END:VEVENT",
    "END:VCALENDAR",
    "",
  ].join("\r\n");
}

export interface OtcCounterCheckItem {
  id: string;
  categoryLabel: string;
  examples: string;
  triggerGenes: string[];
  riskVerdict: "STOP_HOLD" | "CAUTION" | "SAFE_MYTH_DEBUNKED";
  headline: string;
  saferAlternative: string;
  evidenceRef: string;
}

export const OTC_PHARMACY_GUARDRAILS: OtcCounterCheckItem[] = [
  {
    id: "nsaids_otc",
    categoryLabel: "Analgésicos AINEs / Antigripales",
    examples: "Ibuprofeno, naproxeno, celecoxib, ketorolaco, diclofenaco, combos antigripales",
    triggerGenes: ["CYP2C9", "APOL1"],
    riskVerdict: "STOP_HOLD",
    headline: "Evitar AINEs de venta libre si tienes CYP2C9 IM/PM (especialmente con warfarina/ERC) o APOL1 de alto riesgo sin rescate p.N264K.",
    saferAlternative: "Preguntar en farmacia por paracetamol en dosis segura o analgesia tópica (y revisar que los antigripales no oculten ibuprofeno).",
    evidenceRef: "CPIC NSAIDs 2020 (Theken); KDIGO APOL1",
  },
  {
    id: "h2_alcohol_aldh2",
    categoryLabel: "Antiácidos H2 / Antihistamínicos con alcohol",
    examples: "Famotidina (Pepcid), cetirizina para 'tapar el rubor facial'",
    triggerGenes: ["ALDH2"],
    riskVerdict: "STOP_HOLD",
    headline: "JAMÁS uses famotidina ni antihistamínicos para disimular el rubor en ALDH2*2: ocultan la señal sin limpiar el acetaldehído carcinógeno.",
    saferAlternative: "Elegir bebidas sin alcohol (reduce drásticamente el riesgo de carcinoma escamoso de esófago).",
    evidenceRef: "Brooks et al., PLoS Med 2009; China Kadoorie Biobank",
  },
  {
    id: "iron_vitc_hfe",
    categoryLabel: "Multivitamínicos con hierro / Vitamina C megadosis",
    examples: "Suplementos de hierro, multivitamínicos estándar, Vit C >500 mg con comidas, ostras crudas",
    triggerGenes: ["HFE"],
    riskVerdict: "STOP_HOLD",
    headline: "En HFE C282Y/C282Y evitar suplementos con hierro, megadosis de vitamina C con comidas y mariscos crudos (riesgo Vibrio vulnificus).",
    saferAlternative: "Multivitamínicos 'sin hierro añadido' y frutas/verduras dietéticas normales.",
    evidenceRef: "EASL Hemochromatosis 2022",
  },
  {
    id: "aminoglycoside_drops",
    categoryLabel: "Antibióticos / Gotas óticas con aminoglucósidos",
    examples: "Gentamicina, amikacina, tobramicina, neomicina (IV/IM o gotas con tímpano perforado)",
    triggerGenes: ["MT-RNR1"],
    riskVerdict: "STOP_HOLD",
    headline: "En MT-RNR1 evitar aminoglucósidos sistémicos y gotas óticas con neomicina/gentamicina ante sospecha de perforación timpánica.",
    saferAlternative: "Consultar antibiótico alternativo no aminoglucósido (p. ej. gotas con fluoroquinolona).",
    evidenceRef: "CPIC Aminoglycosides 2022; PALOH JAMA Pediatr 2022",
  },
  {
    id: "g6pd_everyday",
    categoryLabel: "Productos oxidativos / Mitos en G6PD",
    examples: "Habas, naftalina, henna tópica, rasburicasa, primaquina, dapsona (Nota: aspirina <=1 g/d es segura)",
    triggerGenes: ["G6PD"],
    riskVerdict: "CAUTION",
    headline: "Evitar habas, naftalina, henna y fármacos oxidativos CPIC. Dato tranquilizador CPIC 2022: la aspirina cardioprotectora (<=1 g/d) NO está contraindicada.",
    saferAlternative: "Mantener aspirina si la indicó tu cardiólogo y vigilar infecciones agudas (disparador #1 de hemólisis).",
    evidenceRef: "CPIC G6PD 2022 (Gammal et al.)",
  },
];

export interface QuickNoiseScript {
  marker: string;
  label: string;
  script15s: string;
  clinicalAlternative: string;
  citation: string;
}

export const GP_QUICK_NOISE_SCRIPTS: QuickNoiseScript[] = [
  {
    marker: "MTHFR",
    label: "MTHFR (C677T / A1298C)",
    script15s:
      "Más del 40 % de las personas sanas tienen estas variantes comunes de MTHFR. ACMG y ACOG demostraron que no causan trombosis ni justifican metilfolato caro ni repetir ADN. Si sospechamos déficit nutricional, medimos folato y B12 en sangre.",
    clinicalAlternative: "Folato sérico / B12 solo si indicación clínica (0 ADN extra)",
    citation: "ACMG Practice Guideline; ACOG; AHA/ACC",
  },
  {
    marker: "ACTN3",
    label: "ACTN3 / ACE (Deporte)",
    script15s:
      "El Comité Olímpico Internacional y la medicina del deporte confirman que ACTN3/ACE no sirven para elegir rutinas de fuerza vs. resistencia ni predecir lesiones; el beneficio real proviene de combinar aeróbico y fuerza.",
    clinicalAlternative: "Plan combinado >=150 min/sem aeróbico + 2x/sem fuerza",
    citation: "Consensos COI / AIS (BJSM)",
  },
  {
    marker: "SLC6A4",
    label: "SLC6A4 / HTR2A / COMT / OPRM1",
    script15s:
      "El consorcio internacional CPIC clasificó estos genes sin evidencia accionable (Nivel C/D). Para ajustar antidepresivos o analgésicos nos basamos en tu clínica, tus interacciones farmacológicas y solo enzimas validadas (CYP2C19/CYP2D6).",
    clinicalAlternative: "Evaluación clínica + fenoconversión DDI + CYP2C19/CYP2D6 CLIA si indicado",
    citation: "CPIC SSRI 2023; CPIC Opioids 2021",
  },
  {
    marker: "NUTRIGENETICS_MACROS",
    label: "Dieta por ADN (Carbs vs Grasas)",
    script15s:
      "El ensayo clínico DIETFITS (JAMA 2018) demostró que elegir dieta baja en grasas o baja en carbohidratos según el ADN no mejora los resultados. La calidad del patrón (Mediterráneo/DASH) y la sostenibilidad mandan.",
    clinicalAlternative: "Patrón Mediterráneo / DASH + LDL/ApoB y HbA1c",
    citation: "DIETFITS RCT (Gardner et al., JAMA 2018)",
  },
  {
    marker: "VITD_GC_CYP2R1",
    label: "SNPs de Vitamina D (GC/CYP2R1)",
    script15s:
      "Estos SNPs predicen muy poco tus niveles reales (dependen del sol y la dieta). Si existe indicación clínica, medimos directamente 25(OH)D en sangre, nunca repetimos ADN.",
    clinicalAlternative: "25(OH)D sérica solo si indicación clínica",
    citation: "Endocrine Society 2024",
  },
  {
    marker: "PRS_MDD",
    label: "PRS Psiquiátrico / Alzheimer no-APOE",
    script15s:
      "Los puntajes poligénicos psiquiátricos y de Alzheimer no-APOE no diagnostican ni eligen tratamientos y pueden provocar efecto nocebo. Los excluimos por seguridad clínica y nos enfocamos en tus metas reales y factores modificables.",
    clinicalAlternative: "Evaluación clínica + 14 factores modificables Lancet 2024",
    citation: "ISPG; eMERGE IV; Lancet Commission 2024",
  },
];

export interface LifeEventTriggerSpec {
  id: string;
  label: string;
  shortDesc: string;
  triggerType: TriggerType;
  patchPatient?: Partial<CubeQueryRequest["patient"]>;
  suggestedDrug?: string;
}

export const LIFE_EVENT_TRIGGERS: LifeEventTriggerSpec[] = [
  {
    id: "new_rx",
    label: "Nueva receta / farmacia",
    shortDesc: "Activa PGx + fenoconversión DDI hoy",
    triggerType: "NEW_RX",
  },
  {
    id: "reproductive",
    label: "Anticoncepción / embarazo",
    shortDesc: "Despierta F5 Leiden / F2 ante estrógenos",
    triggerType: "REPRODUCTIVE",
    suggestedDrug: "aco_estrogenos",
  },
  {
    id: "surgery",
    label: "Cirugía / urgencias",
    shortDesc: "Despliega RYR1 TIVA, MT-RNR1 y QR",
    triggerType: "PLANNED_SURGERY_CHEMO",
    patchPatient: { planned_surgery: true },
  },
  {
    id: "cascade",
    label: "Diagnóstico familiar joven",
    shortDesc: "Recalibra tamizaje y cascada AD 50 %",
    triggerType: "CASCADE",
  },
  {
    id: "menopause",
    label: "Menopausia",
    shortDesc: "Reactiva vigilancia HFE (hierro) y CV",
    triggerType: "PREEMPTIVE",
    patchPatient: { postmenopausal: true },
  },
  {
    id: "oncology",
    label: "Inicio oncológico",
    shortDesc: "Orden consolidada CLIA STAT (DPYD/UGT1A1/MLH1)",
    triggerType: "PLANNED_SURGERY_CHEMO",
    patchPatient: { active_oncology: true },
  },
];

export interface DemoSlicePreset {
  id: string;
  badge: string;
  title: string;
  subtitle: string;
  request: CubeQueryRequest;
}

export const DEMO_SLICE_PRESETS: DemoSlicePreset[] = [
  {
    id: "slice1_brca_dtc",
    badge: "Corte 1 · DTC Anti-Pánico",
    title: "Mujer 42 a. EUR + tellmeGen (BRCA1 rara + CAD p94 + MTHFR)",
    subtitle: "Demuestra Escudo Anti-Pánico Tier 4 (Sanger dirigido), calibración CAD y supresión MTHFR con guion 15 s.",
    request: {
      case_id: "DEMO_SLICE_1",
      assay: {
        platform: "DTC_ARRAY_RAW",
        lab_grade: "DTC_OR_RESEARCH",
        acquisition_mode: "PREEXISTING_IN_HAND",
        manifest_custom_probes: [],
      },
      patient: {
        age: 42,
        sex: "F",
        postmenopausal: false,
        ancestry_weights: { EUR: 1.0 },
        prior_stroke: false,
        family_history_premature: [],
        established_diagnoses: [],
        preclinical_early_states: [],
        competing_mortality_tier: "STANDARD",
        child_pugh: "NONE",
        labs: {},
        planned_surgery: false,
        active_oncology: false,
        valvular_af: false,
      },
      exposures: {
        trigger_type: "PREEMPTIVE",
        active_drugs: [],
        planned_drugs: [],
        chronic_tolerated_drugs: [],
        alcohol_use: "NONE",
      },
      variants: [
        {
          gene: "BRCA1",
          variant: "c.5266dupC",
          hgvs_c: "NM_007294.4:c.5266dupC",
          rsid: "rs80357906",
          af_pop_matched: 0.00018,
          probed_directly: true,
          source_label: "tellmeGen GSA v3 (raw)",
        },
        {
          gene: "MTHFR",
          variant: "C677T",
          genotype: "TT",
          rsid: "rs1801133",
          source_label: "tellmeGen GSA v3 (raw)",
        },
      ],
      prs_inputs: [{ domain: "CAD", percentile: 94.0 }],
      audience: "PATIENT_PLAIN",
    },
  },
  {
    id: "slice2_asn6_warfarin",
    badge: "Corte 2 · Geriatría EAS STAT",
    title: "Hombre 75 a. EAS (ASN-6) + tellmeGen (Warfarina -> DOAC + BARCODE1)",
    subtitle: "Compuerta FA no valvular -> DOAC hoy (reduce HIC 50 %), pantoprazol CYP2C19 PM y descarte BARCODE1 fuera de ventana.",
    request: {
      case_id: "DEMO_SLICE_2_ASN6",
      assay: {
        platform: "DTC_ARRAY_RAW",
        lab_grade: "DTC_OR_RESEARCH",
        acquisition_mode: "PREEXISTING_IN_HAND",
        manifest_custom_probes: [],
      },
      patient: {
        age: 75,
        sex: "M",
        ancestry_weights: { EAS: 1.0 },
        prior_stroke: true,
        family_history_premature: [],
        established_diagnoses: ["FA_NO_VALVULAR", "AF"],
        preclinical_early_states: [],
        competing_mortality_tier: "MODERATE_COMORBID",
        child_pugh: "NONE",
        egfr: 58,
        labs: {},
        planned_surgery: false,
        active_oncology: false,
        valvular_af: false,
      },
      exposures: {
        trigger_type: "NEW_RX",
        active_drugs: ["pantoprazol"],
        planned_drugs: ["warfarina"],
        chronic_tolerated_drugs: ["pantoprazol"],
        alcohol_use: "NONE",
      },
      variants: [
        { gene: "VKORC1", variant: "-1639G>A", genotype: "A/A", rsid: "rs9923231", probed_directly: true, af_pop_matched: 0.89 },
        { gene: "CYP2C9", diplotype: "*1/*3", rsid: "rs1057910", probed_directly: true, af_pop_matched: 0.04 },
        { gene: "CYP2C19", diplotype: "*2/*3", rsid: "rs4244285", probed_directly: true, af_pop_matched: 0.35 },
        { gene: "HLA-B*15:02", genotype: "NEG", is_negative_report: true },
      ],
      prs_inputs: [{ domain: "PROSTATE_BARCODE1", percentile: 93.0 }],
      audience: "GP_PRIMARY_CARE_1PAGE",
    },
  },
  {
    id: "slice3_asn2_wgs",
    badge: "Corte 3 · WGS CLIA SAS",
    title: "Hombre 37 a. SAS (ASN-2) + WGS 30x CLIA (Lp(a) 190 + G6PD×HbA1c + APOE Bóveda)",
    subtitle: "Anula PREVENT 2,8 % con SAS+Lp(a)+CAD p96, reemplaza HbA1c por OGTT (G6PD XY) y protege APOE ε4/ε4 en bóveda PIN.",
    request: {
      case_id: "DEMO_SLICE_3_ASN2",
      assay: {
        platform: "WGS_30X_SHORT",
        lab_grade: "CLIA_CAP_CLINICAL",
        acquisition_mode: "PREEXISTING_IN_HAND",
        manifest_custom_probes: [],
      },
      patient: {
        age: 37,
        sex: "M",
        ancestry_weights: { SAS: 1.0 },
        bmi: 26.5,
        prior_stroke: false,
        family_history_premature: ["CAD_PREMATURE"],
        established_diagnoses: [],
        preclinical_early_states: ["PREDIABETES"],
        competing_mortality_tier: "STANDARD",
        child_pugh: "NONE",
        labs: { prevent_10y_pct: 2.8, lpa_mg_dl: 190.0 },
        planned_surgery: false,
        active_oncology: false,
        valvular_af: false,
      },
      exposures: {
        trigger_type: "PREEMPTIVE",
        active_drugs: [],
        planned_drugs: [],
        chronic_tolerated_drugs: [],
        alcohol_use: "NONE",
      },
      variants: [
        { gene: "G6PD", variant: "G6PD_Med_rs5030868", genotype: "Med", rsid: "rs5030868", dp: 34, gq: 99, build: "GRCh38" },
        { gene: "CYP2C19", diplotype: "*2/*2", rsid: "rs4244285", dp: 41, gq: 99, build: "GRCh38" },
        { gene: "APOE", genotype: "e4/e4", rsid: "rs429358", dp: 36, gq: 99, build: "GRCh38" },
        { gene: "LDLR", is_negative_report: true, dp: 38, gq: 99, build: "GRCh38" },
      ],
      prs_inputs: [{ domain: "CAD", percentile: 96.0 }],
      audience: "PATIENT_PLAIN",
    },
  },
  {
    id: "slice4_multi_vus_ddi",
    badge: "Corte 4 · Multi-Prueba + VUS + DDI",
    title: "Fusión DTC + Sanger 1-Sitio + Panel CLIA (VUS PALB2 + MLH1 + Bupropión DDI)",
    subtitle: "Muestra reconciliación multi-fuente (Sanger 1-sitio sin falso-verde), carril VUS con .ics 12m, cascada CLIA y fenoconversión DDI.",
    request: {
      case_id: "DEMO_SLICE_4_MULTI",
      assay: {
        platform: "DTC_ARRAY_RAW",
        lab_grade: "DTC_OR_RESEARCH",
        acquisition_mode: "PREEXISTING_IN_HAND",
        manifest_custom_probes: [],
      },
      patient: {
        age: 44,
        sex: "F",
        postmenopausal: false,
        ancestry_weights: { EUR: 0.72, AMR: 0.24, AFR: 0.04 },
        prior_stroke: false,
        family_history_premature: ["HBOC"],
        established_diagnoses: ["MDD"],
        preclinical_early_states: [],
        competing_mortality_tier: "STANDARD",
        child_pugh: "NONE",
        egfr: 82,
        crp_mg_l: 4,
        labs: {},
        planned_surgery: false,
        active_oncology: false,
        valvular_af: false,
      },
      exposures: {
        trigger_type: "CHRONIC_RX",
        active_drugs: ["bupropión", "escitalopram"],
        planned_drugs: [],
        chronic_tolerated_drugs: ["bupropión"],
        alcohol_use: "NONE",
      },
      variants: [
        {
          gene: "BRCA1",
          variant: "c.5266dupC",
          hgvs_c: "NM_007294.4:c.5266dupC",
          is_negative_report: true,
          assay_scope: "single_site_sanger",
          assay_override: { platform: "NGS_PANEL", lab_grade: "CLIA_CAP_CLINICAL", acquisition_mode: "PREEXISTING_IN_HAND", manifest_custom_probes: [] },
          source_label: "Sanger CLIA 1-sitio (2025)",
        },
        {
          gene: "MLH1",
          variant: "c.350C>T",
          hgvs_c: "NM_000249.4:c.350C>T",
          assay_override: { platform: "WGS_30X_SHORT", lab_grade: "CLIA_CAP_CLINICAL", acquisition_mode: "PREEXISTING_IN_HAND", manifest_custom_probes: [] },
          dp: 42,
          gq: 99,
          build: "GRCh38",
          source_label: "Panel/WGS CLIA (2025)",
        },
        {
          gene: "PALB2",
          variant: "c.1234G>A",
          hgvs_c: "NM_024675.4:c.1234G>A",
          clinical_classification: "VUS",
          clinvar_id: "VCV000123456",
          assay_override: { platform: "NGS_PANEL", lab_grade: "CLIA_CAP_CLINICAL", acquisition_mode: "PREEXISTING_IN_HAND", manifest_custom_probes: [] },
          source_label: "Panel CLIA (2025)",
        },
        {
          gene: "CYP2C19",
          diplotype: "*17/*17",
          probed_directly: true,
          af_pop_matched: 0.21,
          source_label: "tellmeGen GSA v3 (raw)",
        },
      ],
      prs_inputs: [
        { domain: "CAD", percentile: 88.0 },
        { domain: "PRS_MDD", percentile: 97.0 },
      ],
      audience: "GP_PRIMARY_CARE_1PAGE",
    },
  },
];
