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
    id: "clopidogrel_heart",
    categoryLabel: "Antiplaquetarios (Clopidogrel / Corazón)",
    examples: "Clopidogrel (Plavix), prevención tras stent, angioplastia o infarto",
    triggerGenes: ["CYP2C19"],
    riskVerdict: "STOP_HOLD",
    headline:
      "¿Por qué evitar clopidogrel si tu enzima CYP2C19 trabaja lento? Porque el clopidogrel entra inactivo al cuerpo y necesita esa enzima del hígado para 'encenderse' y proteger tus arterias. Sin activarse bien, aumenta el riesgo de nuevos coágulos.",
    saferAlternative:
      "Preguntar al cardiólogo por ticagrelor o prasugrel (actúan directamente sin depender de CYP2C19; nunca suspendas tu pastilla sin hablar con tu médico).",
    evidenceRef: "Guía internacional CPIC Clopidogrel 2022 · Advertencia FDA",
  },
  {
    id: "statins_muscle",
    categoryLabel: "Estatinas (Colesterol y dolor muscular)",
    examples: "Simvastatina 40 mg, rosuvastatina 40 mg, atorvastatina",
    triggerGenes: ["SLCO1B1", "ABCG2"],
    riskVerdict: "CAUTION",
    headline:
      "Variantes en SLCO1B1 (simvastatina) o ABCG2 (rosuvastatina) hacen que el medicamento se acumule más en sangre y cause dolores musculares innecesarios.",
    saferAlternative:
      "Consultar cambio a atorvastatina o a una dosis moderada combinada con ezetimibe (protege igual tu corazón sin dolor muscular).",
    evidenceRef: "Guía CPIC Estatinas 2022",
  },
  {
    id: "warfarin_anticoag",
    categoryLabel: "Anticoagulantes clásicos (Warfarina / Acenocumarol)",
    examples: "Warfarina (Coumadin), acenocumarol (Sintrom) en fibrilación auricular o trombosis",
    triggerGenes: ["VKORC1", "CYP2C9"],
    riskVerdict: "STOP_HOLD",
    headline:
      "Con variantes en VKORC1 o CYP2C9, la dosis habitual de inicio (5 mg) puede adelgazar demasiado la sangre y causar sangrados graves en las primeras 2 semanas.",
    saferAlternative:
      "Preguntar al médico si eres candidato/a a un anticoagulante moderno (apixabán, rivaroxabán, edoxabán) o iniciar con dosis muy reducida guiada y control temprano de INR.",
    evidenceRef: "Guía CPIC Warfarina · Algoritmo IWPC · Estudios ARISTOTLE/RE-LY",
  },
  {
    id: "nsaids_otc",
    categoryLabel: "Antiinflamatorios comunes y antigripales",
    examples: "Ibuprofeno, naproxeno, celecoxib, ketorolaco, diclofenaco, combos antigripales",
    triggerGenes: ["CYP2C9", "APOL1"],
    riskVerdict: "STOP_HOLD",
    headline:
      "Evitar antiinflamatorios de venta libre si eliminas lento por CYP2C9 (riesgo de sangrado gástrico, sobre todo con anticoagulantes) o si tienes perfil renal APOL1 sin rescate protector.",
    saferAlternative:
      "Preguntar en farmacia por paracetamol en dosis segura o geles tópicos (revisar siempre que los antigripales no escondan ibuprofeno o naproxeno).",
    evidenceRef: "CPIC Antiinflamatorios 2020 (Theken) · Guías renales KDIGO",
  },
  {
    id: "opioids_pain",
    categoryLabel: "Analgésicos fuertes (Codeína / Tramadol)",
    examples: "Codeína, tramadol (a veces combinados con paracetamol para dolor agudo o dental)",
    triggerGenes: ["CYP2D6", "CYP2D6_DDI_PHENOCONVERSION"],
    riskVerdict: "STOP_HOLD",
    headline:
      "La codeína y el tramadol necesitan la enzima CYP2D6 para convertirse en analgésico activo: si está lenta o bloqueada por otro fármaco (como bupropión/fluoxetina), no alivian el dolor; si es ultrarrápida, pueden sedar en exceso.",
    saferAlternative:
      "Preguntar al médico por opciones que no dependan de CYP2D6 (paracetamol, analgesia local o alternativas seguras según tu dolor y riñón).",
    evidenceRef: "Guía CPIC Opioides 2021",
  },
  {
    id: "estrogens_aco",
    categoryLabel: "Anticonceptivos con estrógenos / Terapia hormonal",
    examples: "Píldoras combinadas con etinilestradiol, parche, anillo vaginal, terapia hormonal oral",
    triggerGenes: ["F5", "F2"],
    riskVerdict: "STOP_HOLD",
    headline:
      "Combinar Factor V Leiden o variante F2 con estrógenos multiplica el riesgo de coágulos en piernas o pulmón (trombosis venosa).",
    saferAlternative:
      "Consultar métodos igual de efectivos libres de estrógenos (DIU hormonal o de cobre, implante o píldora de solo progestágeno).",
    evidenceRef: "Criterios OMS / CDC MEC Categoría 4 · ASH Trombofilia 2023",
  },
  {
    id: "ppi_stomach",
    categoryLabel: "Protectores gástricos (Omeprazol / Pantoprazol)",
    examples: "Omeprazol, esomeprazol, pantoprazol, lansoprazol para reflujo o gastritis",
    triggerGenes: ["CYP2C19"],
    riskVerdict: "CAUTION",
    headline:
      "La enzima CYP2C19 elimina estos protectores gástricos; si trabajas lento, usar dosis plenas por meses eleva su concentración (y además omeprazol puede bloquear a clopidogrel).",
    saferAlternative:
      "Consultar reducción de dosis de mantenimiento o usar rabeprazol/famotidina si tu médico lo considera adecuado.",
    evidenceRef: "Guía CPIC Inhibidores de Bomba de Protones 2020",
  },
  {
    id: "antidepressants_mood",
    categoryLabel: "Antidepresivos y ansiedad (ISRS)",
    examples: "Escitalopram, citalopram, sertralina, fluoxetina, bupropión",
    triggerGenes: ["CYP2C19", "CYP2D6", "CYP2D6_DDI_PHENOCONVERSION"],
    riskVerdict: "CAUTION",
    headline:
      "Las enzimas CYP2C19 y CYP2D6 regulan cuánto dura cada antidepresivo en sangre. Además, bupropión y fluoxetina bloquean CYP2D6 y afectan a otras medicinas simultáneas.",
    saferAlternative:
      "Conversar con tu médico/psiquiatra sobre opciones independientes de estas dos vías (como desvenlafaxina) o ajustes graduales; jamás suspendas de golpe.",
    evidenceRef: "Guía CPIC Antidepresivos 2023",
  },
  {
    id: "gout_allopurinol",
    categoryLabel: "Ácido úrico y gota (Alopurinol)",
    examples: "Alopurinol para bajar el ácido úrico",
    triggerGenes: ["HLA-B*58:01"],
    riskVerdict: "STOP_HOLD",
    headline:
      "En personas con el marcador inmune HLA-B*58:01, el alopurinol puede provocar una reacción grave en piel y mucosas.",
    saferAlternative:
      "Consultar alternativas seguras con el médico (febuxostat evaluando salud cardíaca, o manejo uricosúrico coadyuvante).",
    evidenceRef: "CPIC Alopurinol · Colegio Americano de Reumatología",
  },
  {
    id: "epilepsy_cbz",
    categoryLabel: "Epilepsia o neuralgia (Carbamazepina / Fenitoína)",
    examples: "Carbamazepina, oxcarbazepina, fenitoína para convulsiones o dolor facial del trigémino",
    triggerGenes: ["HLA-B*15:02", "HLA-A*31:01"],
    riskVerdict: "STOP_HOLD",
    headline:
      "Ciertos marcadores inmunes (HLA-B*15:02 y HLA-A*31:01) aumentan el riesgo de reacciones cutáneas graves ante toda la familia de anticonvulsivantes aromáticos.",
    saferAlternative:
      "Preguntar al neurólogo por alternativas seguras sin ese riesgo (como levetiracetam en epilepsia o pregabalina en neuralgia).",
    evidenceRef: "CPIC Carbamazepina · Advertencia FDA",
  },
  {
    id: "anesthesia_surgery",
    categoryLabel: "Cirugías y anestesia general",
    examples: "Gases anestésicos inhalados (sevoflurano, desflurano) y succinilcolina",
    triggerGenes: ["RYR1", "CACNA1S"],
    riskVerdict: "STOP_HOLD",
    headline:
      "En portadores de RYR1 o CACNA1S ciertos gases anestésicos pueden causar una crisis de fiebre muscular grave en quirófano (hipertermia maligna).",
    saferAlternative:
      "Entregar tu Pasaporte QR al anestesiólogo antes de cualquier operación: con anestesia intravenosa total la cirugía es completamente segura.",
    evidenceRef: "CPIC RYR1/CACNA1S · MHAUS",
  },
  {
    id: "h2_alcohol_aldh2",
    categoryLabel: "Antiácidos o antihistamínicos para 'tapar' el rubor del alcohol",
    examples: "Famotidina (Pepcid), cetirizina antes de beber alcohol",
    triggerGenes: ["ALDH2"],
    riskVerdict: "STOP_HOLD",
    headline:
      "JAMÁS uses famotidina ni antihistamínicos para disimular el enrojecimiento facial en ALDH2*2: ocultan la señal de alarma sin limpiar el acetaldehído cancerígeno.",
    saferAlternative:
      "Elegir bebidas sin alcohol (reduce drásticamente el riesgo de cáncer de esófago).",
    evidenceRef: "Brooks et al., PLoS Med 2009 · China Kadoorie Biobank",
  },
  {
    id: "iron_vitc_hfe",
    categoryLabel: "Suplementos con hierro, Vitamina C alta y mariscos crudos",
    examples: "Multivitamínicos con hierro, Vit C >500 mg con comidas, ostras o mariscos crudos",
    triggerGenes: ["HFE"],
    riskVerdict: "STOP_HOLD",
    headline:
      "En variante HFE evitar suplementos con hierro, megadosis de vitamina C junto a las comidas y mariscos crudos (riesgo de infección grave por Vibrio si sube el hierro).",
    saferAlternative:
      "Elegir multivitamínicos 'sin hierro añadido', cocinar bien los mariscos y controlar ferritina periódicamente.",
    evidenceRef: "Guía Europea EASL Hemocromatosis 2022",
  },
  {
    id: "aminoglycoside_drops",
    categoryLabel: "Antibióticos y gotas de oído (Aminoglucósidos)",
    examples: "Gentamicina, amikacina, tobramicina, neomicina (inyectables o gotas con tímpano perforado)",
    triggerGenes: ["MT-RNR1"],
    riskVerdict: "STOP_HOLD",
    headline:
      "En variante mitocondrial MT-RNR1 una sola dosis de aminoglucósidos puede dañar la audición de forma irreversible.",
    saferAlternative:
      "Pedir un antibiótico alternativo no aminoglucósido (y gotas óticas con fluoroquinolona si hay duda de perforación timpánica).",
    evidenceRef: "CPIC Aminoglucósidos 2022 · Estudio PALOH (JAMA Pediatr)",
  },
  {
    id: "g6pd_everyday",
    categoryLabel: "Habas, antipolillas, henna y mitos en G6PD",
    examples: "Habas, naftalina, henna tópica, rasburicasa, primaquina, dapsona (Nota: aspirina baja dosis es segura)",
    triggerGenes: ["G6PD"],
    riskVerdict: "CAUTION",
    headline:
      "Evitar habas, naftalina, henna y fármacos oxidativos de alto riesgo. Dato tranquilizador de la guía CPIC 2022: la aspirina cardioprotectora habitual (<=1 g/día) NO está contraindicada.",
    saferAlternative:
      "Mantener aspirina si la indicó tu cardiólogo y consultar rápido ante fiebre/infección con orina oscura o color amarillo en los ojos.",
    evidenceRef: "CPIC G6PD 2022 (Gammal et al.)",
  },
];

export interface CubeEvidenceSourceSummary {
  id: string;
  tableName: string;
  plainTitle: string;
  whatItEvaluates: string;
  scientificSources: string;
  limitationNote: string;
}

export const CUBE_EVIDENCE_CATALOG: CubeEvidenceSourceSummary[] = [
  {
    id: "pgx",
    tableName: "cpic_pharmvar_v31",
    plainTitle: "Respuesta a Medicamentos (Farmacogenética)",
    whatItEvaluates: "18 genes pan-étnicos (CYP2C19, CYP2D6, CYP2C9, VKORC1, SLCO1B1, ABCG2, DPYD, NUDT15, TPMT, UGT1A1, HLA, G6PD, MT-RNR1, RYR1, APOE).",
    scientificSources: "Consorcio CPIC Nivel A, DPWG (Países Bajos), PharmVar, PMDA Japón, FDA & AEMPS.",
    limitationNote: "Los chips caseros no pueden leer copias de CYP2D6, tipos HLA ni repeticiones largas (UGT1A1*28).",
  },
  {
    id: "pheno",
    tableName: "phenoconversion_v31",
    plainTitle: "Interacciones y Órganos (Fenoconversión Dinámica)",
    whatItEvaluates: "Cómo tus medicamentos actuales, la función del hígado (Child-Pugh), el riñón (eGFR) y la inflamación (PCR) cambian tu metabolismo real hoy.",
    scientificSources: "Tabla FDA de Inhibidores CYP, Klomp/Swen, Lenoir CPT 2021, base Concomitant Pascal.",
    limitationNote: "Requiere mantener al día tu lista de medicación y análisis básicos de riñón/hígado.",
  },
  {
    id: "acmg",
    tableName: "acmg_monogenic_v31",
    plainTitle: "Genes Hereditarios Accionables y Modificadores",
    whatItEvaluates: "Genes de alto impacto (BRCA1/2, MLH1, LDLR, RYR1, HFE), penetrancia moderada (ATM/CHEK2) y modificadores (F5×estrógenos, APOL1+p.N264K, ALDH2).",
    scientificSources: "ACMG SF v3.3, ClinGen, NCCN, EASL 2022, Hung JASN 2023 (rescate APOL1).",
    limitationNote: "En chips caseros la sensibilidad para variantes raras es baja (<35 %) y los positivos raros tienen 84–96 % de falsos positivos (Weedon BMJ 2021).",
  },
  {
    id: "prs",
    tableName: "prs_calpred_v31",
    plainTitle: "Puntajes de Riesgo Acumulado Calibrados por Ancestría",
    whatItEvaluates: "Riesgo cardiovascular, mama, próstata (ventana 55–69 EUR), diabetes tipo 2 y riñón con banda de incertidumbre al 90 %.",
    scientificSources: "BOADICEA v7 / CanRisk 2025, CalPred (Nat Genet 2024), GAUDI/PROSPER/GPSMult, BARCODE1 (NEJM 2025), ESC/ACC-AHA.",
    limitationNote: "Un puntaje acumulado nunca diagnostica ni sustituye análisis clínicos (colesterol, calcio coronario, mamografía) y se desactiva si la enfermedad ya existe.",
  },
  {
    id: "qc",
    tableName: "assay_manifests_qc_v31",
    plainTitle: "Credibilidad Técnica y Siguiente Examen Exacto",
    whatItEvaluates: "Compara qué lee cada tecnología (Microarray DTC, Panel NGS, Exoma, Genoma 30x, Long-Read) y enruta al examen confirmatorio exacto (+ qué NO pedir).",
    scientificSources: "Weedon BMJ 2021, Tandy-Connor Genet Med 2018, AMP PGx Tier 1/2.",
    limitationNote: "Sin validación en laboratorio clínico acreditado (CLIA/CAP/ISO 15189) ninguna decisión irreversible está permitida.",
  },
  {
    id: "lifestyle",
    tableName: "lifestyle_redflags_v31",
    plainTitle: "Hábitos Cotidianos Comprobados y Señales de Alarma",
    whatItEvaluates: "Solo hábitos y evitaciones con reducción real demostrada en ensayos clínicos (sin dietas ni suplementos pseudocientíficos por ADN).",
    scientificSources: "DPP (NEJM), Khera (NEJM), Life's Essential 8, PREDIMED, U.S. POINTER (JAMA 2025), Lancet Dementia 2024, PREPARE (Lancet 2023).",
    limitationNote: "Los hábitos potencian tu prevención, pero nunca reemplazan medicamentos ni tamizajes indicados por tu médico.",
  },
  {
    id: "blacklist",
    tableName: "blacklists_noise_v31",
    plainTitle: "Filtro de Ruido y Marcadores Refutados",
    whatItEvaluates: "Excluye antes de analizar marcadores sin utilidad clínica (MTHFR, ACTN3, ACE, SLC6A4, COMT, dietas por ADN, SNPs de Vit D, PRS psiquiátrico).",
    scientificSources: "ACMG (MTHFR), DIETFITS (JAMA 2018), COI/BJSM (ACTN3), CPIC Nivel C/D, ISPG.",
    limitationNote: "Filtrar estos marcadores te protege de gastos inútiles, suplementos sin prueba y ansiedad injustificada.",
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
