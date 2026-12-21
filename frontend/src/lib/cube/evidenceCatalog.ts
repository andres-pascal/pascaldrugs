/**
 * Complete Portable Catalog of Genetic Variables & Official Evidence x Actionability Hierarchy (2025-2026).
 * DOM-free · 0% PHI · Reusable identically in Web/PWA (Fase 1) and iOS/Android Expo (Fase 2).
 *
 * Official Cube Hierarchy (Grado A -> Grado E):
 * - Grado A (Nivel 1 · Accionable Clínico Establecido): 84 ACMG SF v3.3 (PMID 40568962) + 24 PGx (CPIC A/FDA/DPWG) + 113 Portadores ACMG Tier 3
 * - Grado B (Nivel 2 · Accionable Modificador / Adjunto Calibrado): 10 PRS (6 en Cubo + 4 piloto eMERGE IV) + 8 modificadores prácticos/etiológicos
 * - Grado C (Nivel 3 · Accionable en Contexto / Moderada o Debatida): 5 genes penetrancia moderada + CDH1 (indicación) + MC1R + CYP1A2
 * - Grado D (Nivel 4 · Biología Real, NO Accionable / Descriptivo): Rasgos GWAS replicados (base de futura capa exploratoria) + ABO/RHD DTC
 * - Grado E (Nivel 5 · Refutado / Sin Validez Clínica): 17 marcadores comerciales suprimidos automáticamente
 */

export type EvidenceLevel = 1 | 2 | 3 | 4 | 5;
export type HierarchyGrade = "A" | "B" | "C" | "D" | "E";

export type ActionabilityPotential =
  | "ALTO_CLINICO"
  | "CONDICIONAL_MODIFICADOR"
  | "LIMITADO_CONTEXTO"
  | "NULO_DESCRIPTIVO"
  | "REFUTADO_NO_ACTUAR";

export type TechReadStatus = "APTO" | "ORIENTATIVO" | "CIEGO" | "NO_REPETIR";

export interface PlatformReadabilityMatrix {
  dtc: TechReadStatus;
  wes: TechReadStatus;
  panel: TechReadStatus;
  wgs: TechReadStatus;
}

export type EvidenceCategory =
  | "MEDICAMENTOS"
  | "HEREDITARIO_ACMG"
  | "PORTADORES_REPRODUCTIVO"
  | "RIESGO_ACUMULADO_PRS"
  | "HABITOS_Y_MODIFICADORES"
  | "DESCARTADOS_SIN_VALIDEZ";

export type CubeEngineCoverage =
  | "ACTIVO_EN_MOTOR_V31"
  | "REFERENCIA_AMPLIADA"
  | "FILTRADO_AUTOMATICAMENTE";

export interface EvidenceVariableEntry {
  id: string;
  symbol: string;
  plainName: string;
  level: EvidenceLevel;
  hierarchyGrade: HierarchyGrade;
  levelLabel: string;
  actionabilityPotential: ActionabilityPotential;
  actionabilityLabel: string;
  category: EvidenceCategory;
  categoryLabel: string;
  engineStatus: CubeEngineCoverage;
  variableCount: number;
  /** Clear plain-Spanish definition of WHAT characteristic X actually is. */
  characteristicDefinition: string;
  /** Biological/clinical summary & concrete reason WHY X is (or isn't) actionable. */
  clinicalSummary: string;
  /** Explicit statement of concrete harm prevented / effect size / clinical action unlocked. */
  whyActionableDetail: string;
  /** Explicit guardrail of WHEN X is NOT actionable (prevents overreaction or false reassurance). */
  whenNotActionable: string;
  /** Inheritance or biological mechanism label. */
  inheritanceOrMechanism: string;
  knownExamples: string;
  readableBy: string;
  techMatrix: PlatformReadabilityMatrix;
  scientificSources: string;
  matchTokens: string[];
}

export interface EvidenceLevelSummary {
  level: EvidenceLevel;
  grade: HierarchyGrade;
  shortTitle: string;
  hierarchyName: string;
  potentialBadge: string;
  badgeText: string;
  consensusRule: string;
  totalActionableCountLabel: string;
  toneClass: string;
  barColorClass: string;
}

export const EVIDENCE_LEVEL_SUMMARIES: EvidenceLevelSummary[] = [
  {
    level: 1,
    grade: "A",
    shortTitle: "Nivel 1 · Evidencia clínica establecida",
    hierarchyName: "Grado A · Accionable Clínico Establecido",
    potentialBadge: "Potencial accionable: ALTO",
    badgeText: "Grado A · Nivel 1",
    consensusRule:
      "Respaldo oficial vinculante (ACMG SF v3.3, CPIC Nivel A, FDA Sec. 1, DPWG, ClinGen Definitive/Strong). Cambia medicamentos, dosis, anestesia, vigilancia o planificación familiar tras confirmación clínica.",
    totalActionableCountLabel: "84 ACMG + 24 medicamentos + 113 portadores",
    toneClass: "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300",
    barColorClass: "bg-emerald-600",
  },
  {
    level: 2,
    grade: "B",
    shortTitle: "Nivel 2 · Emergente y modificadores prácticos",
    hierarchyName: "Grado B · Accionable Modificador / Adjunto Calibrado",
    potentialBadge: "Potencial accionable: CONDICIONAL",
    badgeText: "Grado B · Nivel 2",
    consensusRule:
      "Accionable únicamente al combinarse con edad, ancestría, exposición (estrógenos, alcohol) o exámenes clínicos directos (colesterol ApoB/Lp(a)/CAC, densidad mamaria, ferritina, albúmina en orina).",
    totalActionableCountLabel: "10 PRS (6 en Cubo + 4 piloto) + 8 modificadores",
    toneClass: "bg-sky-100 text-sky-950 ring-1 ring-sky-300",
    barColorClass: "bg-sky-600",
  },
  {
    level: 3,
    grade: "C",
    shortTitle: "Nivel 3 · Evidencia moderada o debatida",
    hierarchyName: "Grado C · Accionable Solo en Contexto / Debatido",
    potentialBadge: "Potencial accionable: LIMITADO",
    badgeText: "Grado C · Nivel 3",
    consensusRule:
      "Biología real, pero la decisión depende del contexto familiar (genes de cáncer moderados / CDH1 por indicación) o aún no supera la observación empírica (cafeína, sensibilidad solar).",
    totalActionableCountLabel: "6 genes en contexto + 2 rasgos debatidos",
    toneClass: "bg-amber-100 text-amber-950 ring-1 ring-amber-300",
    barColorClass: "bg-amber-500",
  },
  {
    level: 4,
    grade: "D",
    shortTitle: "Nivel 4 · Biología real, solo descriptivo",
    hierarchyName: "Grado D · Biología Real, NO Accionable (Descriptivo)",
    potentialBadge: "Potencial accionable: NULO (curiosidad)",
    badgeText: "Grado D · Nivel 4",
    consensusRule:
      "Asociaciones GWAS reales y replicadas pero sin impacto médico ni cambios en tu cuidado diario (futura capa exploratoria aislada; ABO/RHD en chip jamás reemplaza análisis de sangre).",
    totalActionableCountLabel: "Rasgos descriptivos replicados (ojos, sabor, cerumen)",
    toneClass: "bg-slate-100 text-slate-800 ring-1 ring-slate-300",
    barColorClass: "bg-slate-500",
  },
  {
    level: 5,
    grade: "E",
    shortTitle: "Nivel 5 · Refutado o sin validez clínica",
    hierarchyName: "Grado E · Refutado / Bloqueado (NO actuar)",
    potentialBadge: "Potencial accionable: DESCARTADO",
    badgeText: "Grado E · Nivel 5",
    consensusRule:
      "Refutados explícitamente por ensayos clínicos y sociedades médicas (ACMG, ACOG, CPIC Nivel C, DIETFITS, COI/ISPG). El Cubo los aísla para evitar ansiedad, suplementos y gastos inútiles.",
    totalActionableCountLabel: "17 marcadores vigilados y suprimidos",
    toneClass: "bg-rose-100 text-rose-950 ring-1 ring-rose-300",
    barColorClass: "bg-rose-600",
  },
];

export const COMPLETE_EVIDENCE_VARIABLES: EvidenceVariableEntry[] = [
  // =========================================================================
  // GRADO A (NIVEL 1) — FARMACOGENÉTICA (24 genes oficiales)
  // =========================================================================
  {
    id: "pgx_cyp2c19",
    symbol: "CYP2C19",
    plainName: "Enzima hepática CYP2C19 (activadora y limpiadora de fármacos)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Cambia selección o dosis de medicamentos",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Enzima del hígado que cumple dos funciones opuestas: activa medicamentos que entran inactivos (como el clopidogrel) y elimina del organismo otros que ya entran activos (como omeprazol, pantoprazol, escitalopram y voriconazol).",
    clinicalSummary:
      "Activa el antiplaquetario clopidogrel y elimina protectores del estómago, antidepresivos y antifúngicos.",
    whyActionableDetail:
      "En metabolizadores intermedios o lentos, el clopidogrel pierde protección antiplaquetaria (1,5–3× más riesgo de coágulo en stent/infarto); cambiar a ticagrelor o prasugrel evita eventos isquémicos (POPular Genetics NEJM 2019, NNT ~37; TAILOR-PCI JAMA 2020; PREPARE Lancet 2023 −30 % RAMs). En omeprazol/escitalopram orienta ajustes seguros de dosis.",
    whenNotActionable:
      "Jamás suspender un antiplaquetario ya recetado sin coordinación inmediata con el cardiólogo. Además, inhibidores actuales (omeprazol, fluoxetina, fluconazol) o cirrosis pueden bloquear la enzima aunque tu genética sea normal.",
    inheritanceOrMechanism: "Herencia codominante (alelos *2, *3, *17, *35; nota CPIC: *2/*17 = Intermedio)",
    knownExamples: "Clopidogrel (Plavix), omeprazol, pantoprazol, escitalopram, citalopram, sertralina, voriconazol",
    readableBy: "Chip comercial (sondas comunes *2/*3/*17 → confirmar en laboratorio), Panel médico o Genoma Completo 30x (exoma es ciego a *17 y *35).",
    techMatrix: { dtc: "ORIENTATIVO", wes: "CIEGO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC Nivel A (2020–2023) · FDA Sec. 1 · POPular Genetics NEJM 2019 · AHA 2024",
    matchTokens: ["CYP2C19"],
  },
  {
    id: "pgx_cyp2d6",
    symbol: "CYP2D6",
    plainName: "Enzima hepática CYP2D6 (analgésicos fuertes, corazón y ánimo)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Previene toxicidad grave o falla terapéutica",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Enzima hepática que procesa cerca de 1 de cada 4 medicamentos de uso frecuente y además tiene copias extra, deleciones completas o genes híbridos (*36+*10, *68+*4).",
    clinicalSummary:
      "Activa codeína, tramadol y tamoxifeno, y controla la eliminación de metoprolol, ondansetrón y varios antidepresivos/antipsicóticos.",
    whyActionableDetail:
      "En ultrarrápidos (UM), codeína y tramadol generan sobredosis aguda con riesgo de depresión respiratoria mortal (FDA Boxed Warning); en lentos (PM), no alivian el dolor, el tamoxifeno protege peor frente a recaída de cáncer de mama y el metoprolol se acumula ~5× (bradicardia severa, CPIC oct. 2024).",
    whenNotActionable:
      "Nunca cambiar tamoxifeno basándose en un chip comercial (ciego a copias/híbridos). Si tomas bupropión, fluoxetina o paroxetina, la enzima queda bloqueada temporalmente sin importar tus genes.",
    inheritanceOrMechanism: "Actividad enzimática con número de copias (CNV) e híbridos + fenoconversión DDI",
    knownExamples: "Codeína, tramadol (Tramal), tamoxifeno, metoprolol, ondansetrón, amitriptilina, venlafaxina, atomoxetina",
    readableBy: "Panel médico con conteo de copias (CNV), Genoma Completo 30x (con Cyrius/Aldy) o Lectura Larga HiFi (chip comercial y exoma son CIEGOS).",
    techMatrix: { dtc: "CIEGO", wes: "CIEGO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC Nivel A (2018–2026) · FDA Sec. 1 · PharmVar · DPWG",
    matchTokens: ["CYP2D6", "CYP2D6_DDI_PHENOCONVERSION"],
  },
  {
    id: "pgx_cyp2c9",
    symbol: "CYP2C9",
    plainName: "Enzima hepática CYP2C9 (antiinflamatorios y anticoagulantes)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Previene hemorragias y toxicidad renal/neurológica",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Enzima del hígado encargada de eliminar del organismo los antiinflamatorios más comunes (ibuprofeno, naproxeno, celecoxib), anticoagulantes clásicos (warfarina) y fármacos como fenitoína o siponimod.",
    clinicalSummary:
      "Cuando trabaja más lento, esos medicamentos permanecen más tiempo en sangre y suben el riesgo de sangrado digestivo, cerebral o toxicidad.",
    whyActionableDetail:
      "Reduce sangrados mayores con warfarina (ensayos EU-PACT/GIFT), evita hemorragia digestiva/daño renal por AINEs (2–7× exposición en PM), exige prueba obligatoria antes de siponimod (contraindicado en *3/*3) y ajusta fenitoína (−25 % a −50 %).",
    whenNotActionable:
      "Un chip comercial suele medir solo *2 y *3 y pierde variantes africanas clave (*5/*6/*8/*11); un negativo en chip no garantiza actividad normal en personas con ancestría africana.",
    inheritanceOrMechanism: "Herencia codominante pan-étnica (*2, *3, *5, *6, *8, *11)",
    knownExamples: "Ibuprofeno (Advil), naproxeno (Apronax), celecoxib (Celebrex), meloxicam, warfarina, fenitoína, siponimod",
    readableBy: "Panel médico pan-étnico o Genoma Completo 30x (chip comercial solo mide *2/*3).",
    techMatrix: { dtc: "ORIENTATIVO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC Nivel A (Warfarina 2017 · AINEs 2020 · Fenitoína 2020) · FDA Sec. 1",
    matchTokens: ["CYP2C9"],
  },
  {
    id: "pgx_vkorc1",
    symbol: "VKORC1",
    plainName: "Sensibilidad a anticoagulantes clásicos (VKORC1)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Previene sangrados graves en el inicio",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Gen que fabrica la proteína diana sobre la cual actúan la warfarina y el acenocumarol (Sintrom) para volver la sangre más fluida.",
    clinicalSummary:
      "Determina la sensibilidad biológica a warfarina/acenocumarol; orienta elegir anticoagulantes modernos o dosis iniciales muy bajas.",
    whyActionableDetail:
      "Quienes tienen dos copias de la variante promotora (-1639 A/A, ~90 % en Asia del Este y ~15 % en Europa/LATAM) requieren ~50 % menos dosis (1–2 mg/día en vez de 5 mg); además en arritmia no valvular priorizar un anticoagulante moderno oral (DOAC) reduce ~50 % el sangrado cerebral.",
    whenNotActionable:
      "No afecta a los anticoagulantes modernos (apixabán, rivaroxabán, edoxabán, dabigatrán). Jamás suspender un anticoagulante sin supervisión médica.",
    inheritanceOrMechanism: "Variante promotora c.-1639G>A (rs9923231) · Efecto aditivo por copias",
    knownExamples: "Warfarina (Coumadin), acenocumarol (Sintrom)",
    readableBy: "Chip comercial (orientativo → confirmar), Panel médico rápido o Genoma Completo 30x (exoma es ciego a la zona promotora).",
    techMatrix: { dtc: "ORIENTATIVO", wes: "CIEGO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC Warfarin 2017 · Algoritmo IWPC (NEJM 2009) · FDA Sec. 1 · ARISTOTLE/RE-LY",
    matchTokens: ["VKORC1"],
  },
  {
    id: "pgx_slco1b1",
    symbol: "SLCO1B1",
    plainName: "Transportador SLCO1B1 (tolerancia muscular a estatinas)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Evita miopatía y abandono de estatinas",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Proteína transportadora en la entrada del hígado encargada de absorber las estatinas desde la sangre para que actúen bajando el colesterol.",
    clinicalSummary:
      "Cuando la puerta trabaja lento, ciertas estatinas (especialmente simvastatina en dosis altas) quedan circulando de más y provocan dolores o daño muscular.",
    whyActionableDetail:
      "Estudio SEARCH (NEJM 2008): multiplica 4,5× por copia y 16,9× en homocigotos el riesgo de miopatía con simvastatina 80 mg. Rotar a atorvastatina/pravastatina/rosuvastatina ajustada mantiene la protección cardíaca evitando dolor y abandono.",
    whenNotActionable:
      "No impide bajar el colesterol ni justifica suspender una estatina sin reemplazo médico.",
    inheritanceOrMechanism: "Alelos PharmVar *5 / *15 (rs4149056 c.521T>C) · Efecto amplificado en ERC",
    knownExamples: "Simvastatina (Zocor), atorvastatina (Lipitor), lovastatina, pitavastatina, pravastatina",
    readableBy: "Chip comercial (orientativo), Panel médico, Exoma o Genoma Completo 30x.",
    techMatrix: { dtc: "ORIENTATIVO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC Statins 2022 · SEARCH NEJM 2008 · DPWG",
    matchTokens: ["SLCO1B1"],
  },
  {
    id: "pgx_abcg2",
    symbol: "ABCG2",
    plainName: "Transportador ABCG2 (tolerancia a rosuvastatina)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Ajusta dosis de rosuvastatina para evitar dolor muscular",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Transportador intestinal y hepático que limita cuánto se absorbe y cuánto se acumula de rosuvastatina en la sangre.",
    clinicalSummary:
      "Muy frecuente en Asia (~30 %) y Latinoamérica (~15–20 %); en función reducida duplica los niveles sanguíneos de rosuvastatina.",
    whyActionableDetail:
      "CPIC Estatinas 2022 recomienda tope ≤20 mg de rosuvastatina (o ≤10 mg + ezetimiba si coexiste SLCO1B1 reducido) o rotar a atorvastatina, previniendo mialgias y manteniendo la meta de colesterol LDL.",
    whenNotActionable:
      "No obliga a suspender el tratamiento del colesterol si ya toleras bien una dosis baja.",
    inheritanceOrMechanism: "Variante codificante c.421C>A (rs2231142) · Función reducida (C/A) o pobre (A/A)",
    knownExamples: "Rosuvastatina (Crestor)",
    readableBy: "Chip comercial (orientativo), Panel médico, Exoma o Genoma Completo 30x.",
    techMatrix: { dtc: "ORIENTATIVO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC Statins 2022",
    matchTokens: ["ABCG2"],
  },
  {
    id: "pgx_dpyd",
    symbol: "DPYD",
    plainName: "Enzima DPYD (seguridad en quimioterapia 5-FU / capecitabina)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Previene toxicidad oncológica grave o letal",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Enzima responsable de inactivar más del 80 % de dos quimioterapias muy usadas en cáncer digestivo y de mama: 5-fluorouracilo (5-FU) y capecitabina.",
    clinicalSummary:
      "Su déficit provoca acumulación tóxica severa en médula ósea y mucosas, prevenible reduciendo la dosis inicial o cambiando de esquema.",
    whyActionableDetail:
      "Estudio prospectivo Henricks (Lancet Oncology 2018): reducir 50 % la dosis inicial en portadores redujo toxicidad grave de ~73 % a ~28 % y evitó muertes por toxicidad. Cuenta con FDA Boxed Warning (2025/2026) y tamizaje obligatorio EMA.",
    whenNotActionable:
      "REGLA IRREVERSIBLE: jamás recortar una quimioterapia curativa solo por un chip casero, y JAMÁS dar luz verde a dosis plena por un chip negativo (es ciego a HapB3 y c.557A>G africana). Exige laboratorio médico acreditado.",
    inheritanceOrMechanism: "Alelos AMP Tier 1 pan-étnicos (*2A, *13, HapB3 c.1129-5923C>G, c.557A>G, c.2846A>T)",
    knownExamples: "Capecitabina (Xeloda), 5-fluorouracilo (5-FU), tegafur, flucitosina",
    readableBy: "Panel médico pan-étnico (incluyendo HapB3 y c.557A>G) o Genoma Completo 30x (chip casero y exoma son CIEGOS a variantes clave).",
    techMatrix: { dtc: "CIEGO", wes: "CIEGO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC Nivel A · FDA Boxed Warning 2025/2026 · Henricks Lancet Oncol 2018 · AMP 2024",
    matchTokens: ["DPYD"],
  },
  {
    id: "pgx_ugt1a1",
    symbol: "UGT1A1",
    plainName: "Enzima hepática UGT1A1 (irinotecán y bilirrubina)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Previene neutropenia y diarrea severa oncológica",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Enzima del hígado que conjuga y elimina tanto la bilirrubina natural (síndrome de Gilbert benigno) como el metabolito activo SN-38 de la quimioterapia irinotecán.",
    clinicalSummary:
      "En metabolizadores lentos (*28/*28, *6/*6 o *6/*28) el fármaco se acumula y multiplica el riesgo de bajada severa de defensas y diarrea grave.",
    whyActionableDetail:
      "Guías DPWG/PMDA/FDA indican iniciar irinotecán al 70 % de dosis (y contraindicarlo si coexiste cirrosis Child-Pugh B/C), reducir belinostat 25 % y vigilar neutropenia en sacituzumab govitecán o ictericia severa en atazanavir.",
    whenNotActionable:
      "Fuera de oncología o atazanavir, una elevación leve de bilirrubina indirecta (Gilbert) es completamente benigna y no requiere tratamiento.",
    inheritanceOrMechanism: "Repetición promotora *28 (rs3064744) + SNP asiático *6 (rs4148323)",
    knownExamples: "Irinotecán (Camptosar), sacituzumab govitecán (Trodelvy), belinostat, atazanavir",
    readableBy: "Panel médico capaz de leer repeticiones (*28 + *6) o Genoma Completo 30x (chip casero y exoma son CIEGOS a *28).",
    techMatrix: { dtc: "CIEGO", wes: "CIEGO", panel: "APTO", wgs: "APTO" },
    scientificSources: "DPWG · PMDA Japón · FDA Sec. 1 · CPIC Atazanavir",
    matchTokens: ["UGT1A1"],
  },
  {
    id: "pgx_nudt15_tpmt",
    symbol: "NUDT15 / TPMT",
    plainName: "Enzimas NUDT15 y TPMT (seguridad con azatioprina e inmunosupresores)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Previene bajada mortal de defensas",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 2,
    characteristicDefinition:
      "Dos enzimas complementarias que desactivan los inmunosupresores de la familia tiopurinas (azatioprina, 6-mercaptopurina y tioguanina).",
    clinicalSummary:
      "TPMT predomina en Europa/África y NUDT15 en Asia y Latinoamérica; tener TPMT normal NO protege si NUDT15 está reducido.",
    whyActionableDetail:
      "En metabolizadores lentos de cualquiera de las dos enzimas la toxicidad medular grave a dosis estándar roza el 100 %. Evitarlas en enfermedades autoinmunes o reducir 10× en leucemia previene pancitopenia fatal (CPIC 2025/2026).",
    whenNotActionable:
      "Un resultado doble heterocigoto sin fase en TPMT (*3B + *3C) requiere actividad enzimática en sangre (sin transfusión <90–120 días) para distinguir IM de PM.",
    inheritanceOrMechanism: "Doble vía codominante independiente (TPMT + NUDT15*3)",
    knownExamples: "Azatioprina (Imuran), 6-mercaptopurina, tioguanina",
    readableBy: "Panel médico rápido pan-étnico, Genoma Completo 30x o actividad enzimática TPMT en sangre.",
    techMatrix: { dtc: "CIEGO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC Nivel A (actualización 2025/2026) · FDA Sec. 1 · AMP Tier 1",
    matchTokens: ["NUDT15", "TPMT"],
  },
  {
    id: "pgx_hla_skin",
    symbol: "HLA-B*15:02 / HLA-A*31:01 / HLA-B*58:01",
    plainName: "Marcadores inmunológicos HLA (alergias graves en piel por medicamentos)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Previene reacciones cutáneas potencialmente mortales",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 3,
    characteristicDefinition:
      "Proteínas del sistema de defensa (complejo mayor de histocompatibilidad) que pueden presentar ciertos medicamentos como si fueran una amenaza, desencadenando una reacción alérgica grave en piel y mucosas (SJS/TEN/DRESS).",
    clinicalSummary:
      "Asociados con riesgo muy elevado (OR 10× a >500×) ante carbamazepina, oxcarbazepina, fenitoína, lamotrigina o alopurinol.",
    whyActionableDetail:
      "El tamizaje previo en Taiwán redujo los casos de SJS/TEN por carbamazepina y alopurinol prácticamente a cero (NEJM 2011; BMJ 2015). Existen alternativas inmediatas seguras (levetiracetam, pregabalina, febuxostat/uricosúricos).",
    whenNotActionable:
      "JAMÁS usar un chip comercial casero para descartar estos marcadores HLA (imputación no confiable fuera de poblaciones homogéneas). Si ya tomas el medicamento sin problemas hace >3 meses, no suspender bruscamente sin médico.",
    inheritanceOrMechanism: "Presencia dominante de alelo HLA de 4 dígitos (basta 1 copia positiva)",
    knownExamples: "Carbamazepina (Tegretol), oxcarbazepina, fenitoína, lamotrigina (FDA), alopurinol (para gota)",
    readableBy: "Tipificación HLA médica (PCR-SSO / HLA-NGS) o Genoma Completo 30x con software HLA dedicado.",
    techMatrix: { dtc: "CIEGO", wes: "CIEGO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC Nivel A · FDA Boxed Warning (incl. lamotrigina) · ACR 2020 · NEJM 2011 · BMJ 2015",
    matchTokens: ["HLA-B*15:02", "HLA-A*31:01", "HLA-B*58:01"],
  },
  {
    id: "pgx_g6pd",
    symbol: "G6PD",
    plainName: "Enzima G6PD (glóbulos rojos y ajuste de prueba de diabetes)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Previene hemólisis aguda y falsos negativos en diabetes",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Enzima ligada al cromosoma X que protege los glóbulos rojos frente al daño oxidativo causado por ciertos medicamentos, infecciones o habas.",
    clinicalSummary:
      "Evita crisis de anemia hemolítica aguda y advierte que la hemoglobina glicosilada (HbA1c) subestima el azúcar real en sangre.",
    whyActionableDetail:
      "FDA Boxed Warning en rasburicasa y pegloticasa; CPIC 2022/2023 lista los fármacos oxidativos de alto riesgo (y desmiente el mito de la aspirina baja dosis). Además evita subdiagnóstico de diabetes (Wheeler PLoS Med 2017: HbA1c baja ~0,7–0,8 % → usar curva de glucosa o fructosamina).",
    whenNotActionable:
      "En mujeres heterocigotas (XX), un ADN normal o portador no basta por inactivación aleatoria del cromosoma X: siempre confirmar con actividad enzimática cuantitativa en sangre.",
    inheritanceOrMechanism: "Ligada al cromosoma X (varones XY hemicigotos; mujeres XX requieren enzima en sangre)",
    knownExamples: "Primaquina, tafenoquina, dapsona, rasburicasa, pegloticasa, azul de metileno, habas",
    readableBy: "Genoma Completo 30x o Panel completo + actividad enzimática cuantitativa G6PD en sangre.",
    techMatrix: { dtc: "ORIENTATIVO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC G6PD 2022/2023 · FDA Sec. 1 · Wheeler PLoS Med 2017",
    matchTokens: ["G6PD"],
  },
  {
    id: "pgx_mtrnr1",
    symbol: "MT-RNR1",
    plainName: "Gen mitocondrial MT-RNR1 (protección del oído frente a antibióticos)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Previene sordera irreversible tras una sola dosis",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Gen del ADN mitocondrial (heredado por línea materna) que forma parte del ribosoma celular; ciertas variantes hacen que los antibióticos aminoglucósidos se peguen al oído interno como si fuera una bacteria.",
    clinicalSummary:
      "Incluso una sola dosis de gentamicina o amikacina puede causar pérdida auditiva bilateral permanente, 100 % evitable eligiendo otro antibiótico.",
    whyActionableDetail:
      "Estudio PALOH (JAMA Pediatr 2022): prueba rápida evitó sordera sin retrasar antibióticos en sepsis. Activa alerta permanente de por vida y aviso a familiares por línea materna.",
    whenNotActionable:
      "Jamás retrasar la primera dosis de un antibiótico alternativo en una infección grave. Regla asimétrica en chip DTC: un resultado 'normal' en chip NO descarta riesgo (ciego a heteroplasmia <35 %).",
    inheritanceOrMechanism: "Herencia mitocondrial materna (m.1555A>G, m.1494C>T, m.1095T>C)",
    knownExamples: "Gentamicina, amikacina, tobramicina, estreptomicina, neomicina (incluyendo gotas óticas)",
    readableBy: "Análisis mitocondrial clínico o Genoma Completo 30x (chip negativo y exoma son CIEGOS).",
    techMatrix: { dtc: "ORIENTATIVO", wes: "CIEGO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC Nivel A (2021) · FDA Sec. 1 · PALOH JAMA Pediatr 2022",
    matchTokens: ["MT-RNR1"],
  },
  {
    id: "pgx_cyp3a5",
    symbol: "CYP3A5",
    plainName: "Enzima CYP3A5 (dosis de tacrolimus en trasplantes)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Previene rechazo temprano en trasplante",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Enzima del hígado y riñón que acelera la eliminación del inmunosupresor tacrolimus; la mayoría de personas europeas no la expresan (*3/*3), mientras que 50–70 % de personas con ancestría africana sí son expresoras (*1).",
    clinicalSummary:
      "Los expresores (*1/*1 o *1/*3) eliminan tacrolimus más rápido y requieren dosis inicial 1,5–2× mayor para proteger el órgano trasplantado.",
    whyActionableDetail:
      "Permite alcanzar niveles terapéuticos a tiempo y reducir rechazo agudo en trasplante renal/hepático (CPIC Tacrolimus 2015 + monitoreo terapéutico TDM).",
    whenNotActionable:
      "Solo aplica a personas que recibirán tacrolimus. Los NO expresores (*3/*3) usan dosis estándar (NUNCA subir la dosis).",
    inheritanceOrMechanism: "Alelos pan-étnicos *1 (expresor) vs *3 (intrón profundo), *6 y *7 (nulos)",
    knownExamples: "Tacrolimus (Prograf, Envarsus XR)",
    readableBy: "Panel médico pan-étnico (*3/*6/*7) o Genoma Completo 30x (exoma es CIEGO a *3).",
    techMatrix: { dtc: "ORIENTATIVO", wes: "CIEGO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC Nivel A (2015) · FDA Sec. 1 · AMP Tier 1 (2023)",
    matchTokens: ["CYP3A5"],
  },
  {
    id: "pgx_apoe_safety",
    symbol: "APOE (ε4/ε4)",
    plainName: "Gen APOE — Seguridad obligatoria para terapias anti-amiloide",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Condicional en bóveda)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto (solo ante evaluación de terapia anti-amiloide)",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Gen que transporta colesterol en el cerebro. En personas sanas sin síntomas se mantiene en bóveda condicional; en neurología es un marcador de seguridad obligatorio para anticuerpos anti-amiloide.",
    clinicalSummary:
      "En homocigotos ε4/ε4 multiplica el riesgo de inflamación o microhemorragias cerebrales (ARIA-E ~32–41 %) bajo lecanemab/donanemab, con riesgo fatal si coexiste anticoagulación.",
    whyActionableDetail:
      "FDA Boxed Warning y restricción EMA (2025) exigen confirmar APOE antes de infundir lecanemab o donanemab; si hay anticoagulante activo representa una contraindicación de máxima seguridad.",
    whenNotActionable:
      "En personas asintomáticas NO diagnostica Alzheimer y NO cambia los 14 hábitos protectores cerebrales (Lancet 2024; U.S. POINTER JAMA 2025 funcionan igual sin conocer APOE).",
    inheritanceOrMechanism: "Haplotipo de 2 SNPs (rs429358 + rs7412 → ε2/ε3/ε4)",
    knownExamples: "Lecanemab (Leqembi), donanemab (Kisunla)",
    readableBy: "Análisis médico acreditado (qPCR CLIA FDA) o Genoma Completo 30x.",
    techMatrix: { dtc: "ORIENTATIVO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "FDA Boxed Warning · Restricción EMA 2025 · Lancet Commission 2024",
    matchTokens: ["APOE"],
  },
  {
    id: "pgx_hla_b5701",
    symbol: "HLA-B*57:01",
    plainName: "Marcador HLA-B*57:01 (hipersensibilidad a abacavir)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Prueba obligatoria antes de abacavir",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    characteristicDefinition:
      "Marcador del sistema inmune que predice con precisión casi perfecta la reacción de hipersensibilidad sistémica grave al antirretroviral abacavir.",
    clinicalSummary:
      "Contraindica abacavir de por vida; re-exponer a un portador puede ser mortal.",
    whyActionableDetail:
      "Ensayo PREDICT-1 (NEJM 2008): el tamizaje obligatorio redujo las reacciones inmunológicas confirmadas de 2,7 % a 0,0 % (100 % valor predictivo negativo).",
    whenNotActionable:
      "Solo aplica si se evalúa terapia VIH con abacavir; jamás sustituir la tipificación HLA clínica por un chip casero.",
    inheritanceOrMechanism: "Alelo HLA de 4 dígitos (basta 1 copia positiva)",
    knownExamples: "Abacavir (Ziagen, Triumeq, Kivexa)",
    readableBy: "Tipificación HLA médica (PCR-SSO / NGS) o Genoma Completo 30x.",
    techMatrix: { dtc: "CIEGO", wes: "CIEGO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC Nivel A · FDA Boxed Warning · PREDICT-1 NEJM 2008",
    matchTokens: ["HLA-B*57:01"],
  },
  {
    id: "pgx_cyp2b6",
    symbol: "CYP2B6",
    plainName: "Enzima hepática CYP2B6 (sertralina y efavirenz)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Ajusta sertralina y previene toxicidad de efavirenz",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    characteristicDefinition:
      "Enzima del hígado que elimina el antidepresivo sertralina (junto con CYP2C19) y el antirretroviral efavirenz.",
    clinicalSummary:
      "En metabolizadores lentos (*6/*6, *6/*18, *18/*18) sube 3–5× la toxicidad neurológica de efavirenz y los efectos adversos de sertralina.",
    whyActionableDetail:
      "CPIC SSRI 2023 y CPIC Efavirenz 2019 recomiendan reducir dosis inicial o elegir alternativas más seguras (dolutegravir/bictegravir en VIH; otros ISRS/IRSN en ánimo).",
    whenNotActionable:
      "NO usar CYP2B6 para ajustar metadona (CPIC Nivel C oct. 2024: sin evidencia accionable).",
    inheritanceOrMechanism: "Alelos pan-étnicos *4, *6, *9, *18 (frecuente en AFR) + híbridos CYP2B7",
    knownExamples: "Sertralina (Zoloft), efavirenz",
    readableBy: "Panel médico farmacogenético o Genoma Completo 30x / HiFi.",
    techMatrix: { dtc: "CIEGO", wes: "ORIENTATIVO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC Nivel A (Efavirenz 2019 · SSRI 2023) · FDA Sec. 1",
    matchTokens: ["CYP2B6"],
  },
  {
    id: "pgx_nat2",
    symbol: "NAT2",
    plainName: "Enzima NAT2 (hidralazina para presión arterial)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Nueva guía CPIC 2025)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Reduce riesgo de lupus inducido por hidralazina",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    characteristicDefinition:
      "Enzima hepática (N-acetiltransferasa 2) que divide a la población en acetiladores rápidos, intermedios y lentos.",
    clinicalSummary:
      "Primera guía CPIC Nivel A para NAT2 (fines 2025): en acetiladores lentos sube la exposición a hidralazina y el riesgo de lupus inducido por fármacos.",
    whyActionableDetail:
      "Guía iniciar dosis más bajas, limitar el techo diario (<200 mg/día) o elegir otro antihipertensivo seguro en acetiladores lentos.",
    whenNotActionable:
      "Para isoniazida (tuberculosis) todavía NO alcanza grado CPIC Nivel A ni FDA Sec. 1.",
    inheritanceOrMechanism: "Alelos *4 (rápido) vs *5, *6, *7, *14 (lentos; *14 clave en AFR)",
    knownExamples: "Hidralazina (Apresoline / BiDil)",
    readableBy: "Panel médico farmacogenético, Exoma o Genoma Completo 30x.",
    techMatrix: { dtc: "ORIENTATIVO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC Nivel A NAT2–Hidralazina (2025)",
    matchTokens: ["NAT2"],
  },
  {
    id: "pgx_cyp4f2",
    symbol: "CYP4F2",
    plainName: "Enzima CYP4F2 (ajuste fino de dosis de warfarina)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto (modificador conjunto en warfarina)",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    characteristicDefinition:
      "Enzima que degrada vitamina K en el hígado; la variante *3 deja más vitamina K disponible y hace que la persona necesite ligeramente más warfarina.",
    clinicalSummary:
      "Complementa a VKORC1 y CYP2C9: portadores de *3 suelen requerir ~5–10 % más dosis de mantenimiento.",
    whyActionableDetail:
      "Integrada en CPIC Warfarina 2017 y AMP Tier 1 para reducir el tiempo con coagulación subóptima durante el inicio de warfarina.",
    whenNotActionable:
      "Su efecto es mínimo en ancestría africana y no aplica si usas anticoagulantes modernos (DOAC).",
    inheritanceOrMechanism: "Variante *3 (rs2108622 p.Val433Met)",
    knownExamples: "Warfarina (Coumadin)",
    readableBy: "Panel médico, Exoma, Genoma Completo 30x o chip comercial (confirmar).",
    techMatrix: { dtc: "ORIENTATIVO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC Warfarin 2017 · AMP Tier 1 (2020)",
    matchTokens: ["CYP4F2"],
  },
  {
    id: "pgx_bche",
    symbol: "BCHE",
    plainName: "Enzima butirilcolinesterasa BCHE (anestesia en cirugía)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Previene parálisis respiratoria prolongada en quirófano",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    characteristicDefinition:
      "Enzima plasmática encargada de degradar en pocos minutos los relajantes musculares succinilcolina y mivacurio usados para intubar en cirugía.",
    clinicalSummary:
      "Su déficit prolonga el efecto de 5 minutos a 2–8+ horas de apnea postoperatoria evitable usando rocuronio o cisatracurio.",
    whyActionableDetail:
      "FDA Sec. 1 y DPWG recomiendan evitar succinilcolina/mivacurio en homocigotos o heterocigotos compuestos deficientes (riesgo >90 % de ventilación prolongada).",
    whenNotActionable:
      "Exento de compuerta de edad (importa en cualquier cirugía); la variante K aislada heterocigota tiene efecto mínimo.",
    inheritanceOrMechanism: "Autosómica recesiva / codominante (alelos Atípico A, Kalow K, F1/F2, Silencioso)",
    knownExamples: "Succinilcolina, mivacurio (alternativas seguras: rocuronio, cisatracurio)",
    readableBy: "Panel de anestesia/PGx, Exoma, Genoma Completo 30x o actividad BChE en sangre.",
    techMatrix: { dtc: "CIEGO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "FDA Sec. 1 · DPWG · RNPGx",
    matchTokens: ["BCHE"],
  },
  {
    id: "pgx_cftr_pgx",
    symbol: "CFTR (moduladores)",
    plainName: "Gen CFTR (elegibilidad para moduladores de fibrosis quística)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Establecida)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Define terapias dirigidas de alto impacto en FQ",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    characteristicDefinition:
      "Canal de cloro en pulmones y páncreas; las variantes exactas determinan qué pacientes con fibrosis quística responden a moduladores dirigidos de la proteína.",
    clinicalSummary:
      "Guía la indicación de ivacaftor y terapia triple (elexacaftor/tezacaftor/ivacaftor) solo en genotipos sensibles.",
    whyActionableDetail:
      "Mejora la función pulmonar (+10–14 % ppFEV1), reduce exacerbaciones ~55–63 % y evita terapias fútiles en variantes sin respuesta.",
    whenNotActionable:
      "Como marcador de tratamiento aplica únicamente a personas con diagnóstico confirmado de fibrosis quística (para personas sanas, ver Portadores Reproductivos).",
    inheritanceOrMechanism: "Autosómica recesiva (>177 variantes aprobadas FDA, incl. F508del y G551D)",
    knownExamples: "Ivacaftor (Kalydeco), Trikafta / Kaftrio",
    readableBy: "Panel médico CFTR (≥100 variantes) o Genoma Completo 30x (nunca chip casero).",
    techMatrix: { dtc: "CIEGO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CPIC Nivel A · FDA Sec. 1",
    matchTokens: ["CFTR"],
  },
  {
    id: "pgx_cyp3a4",
    symbol: "CYP3A4",
    plainName: "Enzima hepática CYP3A4 (quetiapina e inmunosupresores)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (DPWG / FDA)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Ajusta quetiapina y complementa tacrolimus",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    characteristicDefinition:
      "La enzima más abundante del hígado e intestino, involucrada en casi la mitad de los medicamentos (y blanco principal de interacciones como Paxlovid o claritromicina).",
    clinicalSummary:
      "Las variantes *22 (intrónica) y *20 (frecuente en población ibérica/LATAM) reducen la eliminación de quetiapina y tacrolimus.",
    whyActionableDetail:
      "Guía europea DPWG recomienda reducir quetiapina al 30 % en metabolizadores lentos (*22/*22 o *20) para evitar sedación severa, hipotensión y prolongación del QT.",
    whenNotActionable:
      "Las interacciones con otros medicamentos (Paxlovid, itraconazol, claritromicina, rifampicina) suelen tener un peso aún mayor que la variante germinal.",
    inheritanceOrMechanism: "Alelos *22 (intrón 6, rs35599367) y *20 (inserción ibérica/LATAM)",
    knownExamples: "Quetiapina (Seroquel), tacrolimus, ciclosporina",
    readableBy: "Panel médico PGx o Genoma Completo 30x (exoma es CIEGO a *22 intrónico).",
    techMatrix: { dtc: "CIEGO", wes: "CIEGO", panel: "APTO", wgs: "APTO" },
    scientificSources: "DPWG Actionable · FDA Sec. 1 · AMP Tier 1 (2023)",
    matchTokens: ["CYP3A4"],
  },

  // =========================================================================
  // GRADO A (NIVEL 1) — HEREDITARIOS ACMG SF v3.3 EXACTOS (84 GENES OFICIALES, PMID 40568962)
  // =========================================================================
  {
    id: "acmg_hboc_core",
    symbol: "BRCA1, BRCA2, PALB2",
    plainName: "Cáncer hereditario de mama, ovario, páncreas y próstata (núcleo HBOC)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (ACMG SF v3.3)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Vigilancia temprana, cirugía preventiva y terapias PARP",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 3,
    characteristicDefinition:
      "Genes reparadores de roturas del ADN celular. Una variante patogénica confirmada eleva sustancialmente el riesgo vitalicio de cáncer de mama y ovario (y en BRCA2 también próstata y páncreas).",
    clinicalSummary:
      "Orientan resonancia mamaria temprana desde los 25–30 años, asesoramiento oncológico, terapias dirigidas (inhibidores PARP) y estudio familiar en cascada (50 %).",
    whyActionableDetail:
      "ClinGen AWG Definitive (10AA/12 en BRCA1/2) y Strong (PALB2): la vigilancia con RMN y la prevención dirigida reducen de forma probada la mortalidad por cáncer avanzado.",
    whenNotActionable:
      "NUNCA actuar sobre una alerta rara de chip comercial (84–96 % son falsos positivos, Weedon BMJ 2021) ni sobre una Variante de Significado Incierto (VUS). Un negativo en chip NO descarta estas mutaciones.",
    inheritanceOrMechanism: "Autosómica dominante (50 % familiares 1.er grado) · Incluye deleciones grandes (CNV)",
    knownExamples: "RMN mamaria anual desde 25–30 años, inhibidores PARP (olaparib) en cáncer activo",
    readableBy: "Solo Panel médico (+CNV) o Genoma Completo 30x (chip casero es CIEGO y genera falsas alarmas).",
    techMatrix: { dtc: "CIEGO", wes: "ORIENTATIVO", panel: "APTO", wgs: "APTO" },
    scientificSources: "ACMG SF v3.3 (PMID 40568962) · CDC Tier 1 · ClinGen Definitive · NCCN",
    matchTokens: ["BRCA1", "BRCA2", "PALB2"],
  },
  {
    id: "acmg_lynch_core",
    symbol: "MLH1, MSH2, MSH6, PMS2",
    plainName: "Síndrome de Lynch (colon, endometrio y puente a inmunoterapia)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (ACMG SF v3.3)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Colonoscopía temprana e inmunoterapia dirigida",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 4,
    characteristicDefinition:
      "Genes de reparación de errores de apareamiento del ADN (MMR). Su alteración predispone sobre todo a cáncer colorrectal y de endometrio en edades más tempranas.",
    clinicalSummary:
      "Indican colonoscopía cada 1–2 años desde los 20–35 años, aspirina preventiva (CAPP2) y, ante tumor activo, evaluación urgente de inmunoterapia PD-1.",
    whyActionableDetail:
      "ClinGen AWG Definitive (10AA/12): la colonoscopía periódica previene el cáncer invasor y en tumores dMMR la inmunoterapia (KEYNOTE-177 / NICHE-2) supera ampliamente a la quimioterapia clásica.",
    whenNotActionable:
      "Requiere confirmación clínica (+CNV; PMS2 exige método que evite el pseudogén PMS2CL). Nota CDC Tier 1: las deleciones 3' de EPCAM también causan Lynch al silenciar MSH2.",
    inheritanceOrMechanism: "Autosómica dominante (50 % cascada familiar) · Nota: EPCAM 3'-del fuera de los 84 ACMG",
    knownExamples: "Colonoscopía cada 1–2 años, pembrolizumab / nivolumab si tumor dMMR",
    readableBy: "Panel médico (+CNV / manejo de PMS2) o Genoma Completo 30x / HiFi.",
    techMatrix: { dtc: "CIEGO", wes: "ORIENTATIVO", panel: "APTO", wgs: "APTO" },
    scientificSources: "ACMG SF v3.3 · CDC Tier 1 · ClinGen Definitive · NCCN Lynch 2025",
    matchTokens: ["MLH1", "MSH2", "MSH6", "PMS2"],
  },
  {
    id: "acmg_fh_core",
    symbol: "LDLR, APOB, PCSK9",
    plainName: "Hipercolesterolemia Familiar (colesterol LDL heredado muy alto)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (ACMG SF v3.3)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Previene ~75–80 % de infartos prematuros",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 3,
    characteristicDefinition:
      "Genes que retiran el colesterol 'malo' (LDL) de la sangre. Cuando fallan, el LDL permanece muy elevado desde la infancia y acelera la aterosclerosis coronaria.",
    clinicalSummary:
      "Tratar desde etapas tempranas con estatinas de alta intensidad, ezetimiba o inhibidores PCSK9 normaliza casi por completo la expectativa de vida.",
    whyActionableDetail:
      "ClinGen AWG Definitive (10CB/12) y CDC Tier 1 con la mayor relación costo-efectividad en cascada familiar: iniciar manejo precoz reduce ~75–80 % los infartos prematuros.",
    whenNotActionable:
      "En PCSK9 SOLO se reportan variantes de ganancia de función (las de pérdida de función son protectoras). En APOB solo variantes del dominio de unión a LDL.",
    inheritanceOrMechanism: "LDLR semidominante (+10–15 % CNV) · APOB AD · PCSK9 solo ganancia de función",
    knownExamples: "Atorvastatina, rosuvastatina, ezetimiba, evolocumab / alirocumab",
    readableBy: "Panel médico (+CNV) o Genoma Completo 30x + perfil lipídico en sangre.",
    techMatrix: { dtc: "CIEGO", wes: "ORIENTATIVO", panel: "APTO", wgs: "APTO" },
    scientificSources: "ACMG SF v3.3 · CDC Tier 1 · ClinGen Definitive · ESC/AHA",
    matchTokens: ["LDLR", "APOB", "PCSK9"],
  },
  {
    id: "acmg_anesthesia_core",
    symbol: "RYR1, CACNA1S",
    plainName: "Hipertermia maligna en quirófano (seguridad anestésica)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (ACMG SF v3.3 + CPIC A)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Alerta obligatoria de por vida antes de operar",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 2,
    characteristicDefinition:
      "Canales de calcio del músculo esquelético. En la vida diaria no dan síntomas, pero frente a ciertos gases anestésicos inhalados en cirugía disparan una liberación masiva de calcio con fiebre extrema.",
    clinicalSummary:
      "Prohíbe gases anestésicos volátiles y succinilcolina; usando anestesia intravenosa común (propofol) la cirugía es 100 % segura.",
    whyActionableDetail:
      "ClinGen AWG Strong (11CB/12) y CPIC Nivel A: previene una crisis intraoperatoria potencialmente fatal a cualquier edad (exento de compuerta de mortalidad competitiva) + cascada familiar 50 %.",
    whenNotActionable:
      "En RYR1 solo aplica a variantes patogénicas asociadas a hipertermia maligna (no variantes recesivas de miopatía congénita). Un chip casero es ciego.",
    inheritanceOrMechanism: "Autosómica dominante (50 % desde el nacimiento) · Solo variantes MH-GOF",
    knownExamples: "Evitar sevoflurano, desflurano, isoflurano y succinilcolina → usar propofol (TIVA)",
    readableBy: "Panel médico o Genoma Completo 30x (chip casero es CIEGO).",
    techMatrix: { dtc: "CIEGO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "ACMG SF v3.3 · CPIC RYR1/CACNA1S 2019 · MHAUS · ClinGen Strong",
    matchTokens: ["RYR1", "CACNA1S"],
  },
  {
    id: "acmg_hfe_core",
    symbol: "HFE (p.C282Y homocigoto)",
    plainName: "Hemocromatosis hereditaria (acumulación tratable de hierro)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (ACMG SF v3.3 · IEM)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto (solo en homocigotos C282Y/C282Y con control de ferritina)",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Gen regulador de la absorción intestinal de hierro (clasificado oficialmente en Errores Innatos del Metabolismo en ACMG SF v3.3).",
    clinicalSummary:
      "Solo aplica si heredas DOS copias de p.C282Y: vigilar ferritina y saturación de transferrina previene por completo cirrosis hepática y daño articular.",
    whyActionableDetail:
      "ClinGen AWG Definitive (10AB/12) y Guía EASL 2022: las donaciones/flebotomías antes de cirrosis normalizan la expectativa de vida; evita alcohol intenso y mariscos crudos (Vibrio vulnificus).",
    whenNotActionable:
      "NO accionable en portadores heterocigotos simples (C282Y/normal), H63D ni C282Y/H63D asintomáticos. Tampoco se indican flebotomías si ferritina y TSAT son normales.",
    inheritanceOrMechanism: "Estrictamente autosómica recesiva · SOLO homocigotos p.C282Y/p.C282Y",
    knownExamples: "Control de ferritina y transferrina, evitar suplementos con hierro y ostras crudas si sube",
    readableBy: "Chip comercial (orientativo → confirmar), Panel médico, Exoma o Genoma Completo 30x + sangre.",
    techMatrix: { dtc: "ORIENTATIVO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "ACMG SF v3.3 · EASL 2022 · ClinGen Definitive (10AB/12)",
    matchTokens: ["HFE"],
  },
  {
    id: "acmg_tp53_core",
    symbol: "TP53",
    plainName: "Síndrome de Li-Fraumeni (gen supresor tumoral TP53)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (ACMG SF v3.3 · Cáncer)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Protocolo Toronto con RMN y evitar radiación",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Gen maestro protector del genoma ('guardián del ADN'). Sus variantes germinales patogénicas confieren predisposición a múltiples tumores desde edades tempranas.",
    clinicalSummary:
      "Orienta vigilancia anual sin radiación (resonancia de cuerpo entero y cerebro, protocolo Toronto) y evitar tomografías o radioterapia innecesarias.",
    whyActionableDetail:
      "ClinGen AWG Strong (9CB/12) y estudio Villani (Lancet Oncol 2016): el protocolo de vigilancia con resonancia mostró mejora demostrada en supervivencia global.",
    whenNotActionable:
      "En adultos >50 años con VAF baja (<35 %) en sangre, siempre descartar hematopoyesis clonal (CHIP) en fibroblastos antes de diagnosticar Li-Fraumeni germinal.",
    inheritanceOrMechanism: "Autosómica dominante (50 % desde infancia) · Cuidado con CHIP somático",
    knownExamples: "RMN cuerpo entero anual, evitar radiación ionizante cuando existan alternativas",
    readableBy: "Solo Panel médico (+CNV) o Genoma Completo 30x (confirmando origen germinal si VAF baja).",
    techMatrix: { dtc: "CIEGO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "ACMG SF v3.3 · ClinGen Strong · Villani Lancet Oncol 2016",
    matchTokens: ["TP53"],
  },
  {
    id: "acmg_cardio_core",
    symbol: "MYBPC3, MYH7, KCNQ1, SCN5A",
    plainName: "Núcleo miocardiopatías hereditarias y arritmias (QT largo / Brugada)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (ACMG SF v3.3 · Cardio)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Previene muerte súbita y bloquea fármacos arritmogénicos",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 4,
    characteristicDefinition:
      "Genes estructurales del músculo cardíaco (MYBPC3, MYH7) y canales eléctricos del corazón (KCNQ1, SCN5A) que regulan el ritmo y el grosor del miocardio.",
    clinicalSummary:
      "Guían ecocardiogramas y ECG periódicos, bloqueo inmediato de fármacos que alargan el QT (CredibleMeds) o bloqueadores de sodio (Brugada), betabloqueantes y cascada familiar.",
    whyActionableDetail:
      "ClinGen AWG Strong (10–11/12): evitar fármacos disparadores, tratar fiebre rápido en Brugada e iniciar nadolol/vigilancia cardiológica previenen arritmias fatales.",
    whenNotActionable:
      "Un chip casero es ciego a miles de variantes y CNVs en estos genes; nunca descartar arritmia hereditaria por un chip comercial.",
    inheritanceOrMechanism: "Autosómica dominante (50 % cascada familiar desde la infancia/adolescencia)",
    knownExamples: "Lista CredibleMeds (QT largo), BrugadaDrugs.org, nadolol, ECG + ecocardiograma",
    readableBy: "Panel cardiológico médico (+CNV) o Genoma Completo 30x.",
    techMatrix: { dtc: "CIEGO", wes: "ORIENTATIVO", panel: "APTO", wgs: "APTO" },
    scientificSources: "ACMG SF v3.3 · ClinGen Strong · CredibleMeds · BrugadaDrugs",
    matchTokens: ["MYBPC3", "MYH7", "KCNQ1", "SCN5A"],
  },
  {
    id: "acmg_other_cancer_20",
    symbol: "APC, MUTYH, BMPR1A, SMAD4, STK11, PTEN, MEN1, RET, VHL, RB1, WT1, NF2, TSC1, TSC2, SDHB, SDHC, SDHD, SDHAF2, MAX, TMEM127",
    plainName: "Otros 20 genes oficiales ACMG SF v3.3 de cáncer, poliposis y síndromes endocrinos",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (ACMG SF v3.3 · Cáncer)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Vigilancia dirigida, cirugías preventivas y fármacos específicos",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 20,
    characteristicDefinition:
      "Completan exactamente los 28 genes oncológicos de ACMG SF v3.3 (3 HBOC + 4 Lynch + 1 TP53 + estos 20): poliposis digestivas, neoplasias endocrinas (MEN1/RET), VHL, paragangliomas y síndromes tumorales pediátricos.",
    clinicalSummary:
      "Permiten endoscopías precoces, tiroidectomía preventiva guiada por codón (RET), metanefrinas antes de cirugías (SDHB/VHL/RET) y terapias dirigidas (belzutifan, everolimus).",
    whyActionableDetail:
      "Evaluados por ClinGen AWG (Strong/Definitive 9–11/12 en APC, MUTYH bialélico, RET, MEN1, VHL, PTEN, STK11, RB1, NF2, TSC1/2, SDHB): previenen cáncer avanzado, ceguera y crisis catecolaminérgicas.",
    whenNotActionable:
      "MUTYH es ESTRICTAMENTE bialélico (no reportar heterocigoto simple como MAP); APC excluye variante de bajo riesgo p.Ile1307Lys; RET solo ganancia de función MEN2; SDHD/SDHAF2 dependen de transmisión paterna.",
    inheritanceOrMechanism: "19 Autosómicos dominantes + 1 estrictamente AR bialélico (MUTYH)",
    knownExamples: "Endoscopía temprana, metanefrinas, RMN, belzutifan (VHL), everolimus (TSC)",
    readableBy: "Solo Panel médico NGS (+CNV) o Genoma Completo 30x clínico (nunca chip casero).",
    techMatrix: { dtc: "CIEGO", wes: "ORIENTATIVO", panel: "APTO", wgs: "APTO" },
    scientificSources: "ACMG SF v3.3 (PMID 40568962, Tabla 1 · 28 cáncer exactos) · ClinGen AWG",
    matchTokens: [
      "APC", "MUTYH", "BMPR1A", "SMAD4", "STK11", "PTEN", "MEN1", "RET", "VHL", "RB1",
      "WT1", "NF2", "TSC1", "TSC2", "SDHB", "SDHC", "SDHD", "SDHAF2", "MAX", "TMEM127",
    ],
  },
  {
    id: "acmg_other_cardio_34",
    symbol: "TNNT2, TNNI3, TPM1, MYL2, MYL3, ACTC1, PRKAG2, LMNA, FLNC, TTN, BAG3, DES, RBM20, TNNC1, PLN, PKP2, DSP, DSC2, DSG2, TMEM43, KCNH2, CALM1, CALM2, CALM3, RYR2, CASQ2, TRDN, FBN1, TGFBR1, TGFBR2, SMAD3, ACTA2, MYH11, COL3A1",
    plainName: "Otros 34 genes oficiales ACMG SF v3.3 de miocardiopatías, arritmias y aorta",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (ACMG SF v3.3 · Cardio)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Previene muerte súbita cardíaca y disección de aorta",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 34,
    characteristicDefinition:
      "Completan exactamente los 41 genes cardiovasculares de ACMG SF v3.3 (3 FH + 4 núcleo + estos 34), incluyendo PLN añadido en agosto 2025, TTN, LMNA, KCNH2, PKP2/DSP y Marfan/Loeys-Dietz (FBN1, TGFBR1/2, COL3A1).",
    clinicalSummary:
      "Orientan imagen aórtica y cardíaca seriada, evitación de ejercicio extenuante en PKP2/DSP, evitar fluoroquinolonas en aortopatías, fármacos protectores (losartán/betabloqueantes) e indicación temprana de desfibrilador en LMNA/FLNC/RBM20/PLN.",
    whyActionableDetail:
      "ClinGen AWG Definitive/Strong (10–12/12 en FBN1, CALM1-3, RYR2, KCNH2, LMNA, TTNtv, DSP, PLN): previenen rotura aórtica fatal y muerte súbita en adultos jóvenes.",
    whenNotActionable:
      "Filtros estrictos ACMG v3.3: TTN SOLO truncantes en exones high-PSI (≥90 %, jamás missense); LMNA solo variantes cardíacas; CASQ2 y TRDN estrictamente AR bialélicos.",
    inheritanceOrMechanism: "32 Autosómicos dominantes + 2 estrictamente AR bialélicos (CASQ2, TRDN)",
    knownExamples: "Ecocardiograma, RMN aórtica/cardíaca, losartán, nadolol, evitar fluoroquinolonas",
    readableBy: "Solo Panel cardiológico médico (+CNV) o Genoma Completo 30x clínico.",
    techMatrix: { dtc: "CIEGO", wes: "ORIENTATIVO", panel: "APTO", wgs: "APTO" },
    scientificSources: "ACMG SF v3.3 (ago. 2025 · añadió PLN · 41 cardio exactos) · ClinGen AWG",
    matchTokens: [
      "TNNT2", "TNNI3", "TPM1", "MYL2", "MYL3", "ACTC1", "PRKAG2", "LMNA", "FLNC", "TTN",
      "BAG3", "DES", "RBM20", "TNNC1", "PLN", "PKP2", "DSP", "DSC2", "DSG2", "TMEM43",
      "KCNH2", "CALM1", "CALM2", "CALM3", "RYR2", "CASQ2", "TRDN", "FBN1", "TGFBR1",
      "TGFBR2", "SMAD3", "ACTA2", "MYH11", "COL3A1",
    ],
  },
  {
    id: "acmg_metabolic_misc_12",
    symbol: "GLA, OTC, GAA, BTD, ABCD1, CYP27A1, ATP7B, TTR, RPE65, HNF1A, ACVRL1, ENG",
    plainName: "Otros 12 genes oficiales ACMG SF v3.3 metabólicos y tratables (IEM + Otros)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (ACMG SF v3.3 · IEM/Otros)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Tratamientos específicos que cambian la historia natural",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 12,
    characteristicDefinition:
      "Completan exactamente los 7 genes IEM (+HFE) y 8 Otros (+RYR1/CACNA1S) de ACMG SF v3.3 = 84 genes totales: Fabry (GLA), OTC, Pompe (GAA), biotinidasa (BTD), ABCD1 y CYP27A1 (nuevos en v3.3), Wilson (ATP7B), amiloidosis TTR, MODY3 (HNF1A), RPE65 y HHT (ACVRL1/ENG).",
    clinicalSummary:
      "Enfermedades donde el diagnóstico precoz habilita terapias altamente efectivas: enzima/migalastat (Fabry), biotina oral (BTD), ácido quenodesoxicólico (CYP27A1), quelantes de cobre (Wilson), tafamidis/silenciadores (TTR), sulfonilureas (HNF1A) o terapia génica (RPE65/ABCD1).",
    whyActionableDetail:
      "ClinGen AWG Definitive/Strong (9–11/12): previenen insuficiencia hepática/neurológica, ceguera, coma hiperamonémico, miocardiopatía restrictiva (TTR p.Val142Ile afecta ~3,4 % de afrodescendientes) y ACV paradójico.",
    whenNotActionable:
      "Reglas estrictas v3.3: GAA, BTD, CYP27A1, ATP7B y RPE65 son ESTRICTAMENTE bialélicos; en ABCD1 JAMÁS reportar heterocigotas simples 46,XX como hallazgo secundario (solo XY hemicigotos y XX bialélicas; nota k PMC12318660).",
    inheritanceOrMechanism: "5 AR bialélicos · 3 ligados al X (GLA/OTC todos; ABCD1 no 46,XX het) · 4 AD",
    knownExamples: "Tafamidis (TTR), sulfonilureas (HNF1A), biotina (BTD), CDCA (CYP27A1), quelantes (ATP7B)",
    readableBy: "Solo Panel médico o Genoma Completo 30x clínico (ABCD1 tiene pseudogenes en exones 7–10).",
    techMatrix: { dtc: "CIEGO", wes: "ORIENTATIVO", panel: "APTO", wgs: "APTO" },
    scientificSources: "ACMG SF v3.3 (ago. 2025 · añadió ABCD1 y CYP27A1) · ClinGen AWG",
    matchTokens: [
      "GLA", "OTC", "GAA", "BTD", "ABCD1", "CYP27A1", "ATP7B", "TTR", "RPE65", "HNF1A",
      "ACVRL1", "ENG",
    ],
  },

  // =========================================================================
  // GRADO A (NIVEL 1 REPRODUCTIVO) — PORTADORES ACMG TIER 3 (113 genes)
  // =========================================================================
  {
    id: "carrier_acog_core",
    symbol: "CFTR, SMN1, HBB, HBA1/HBA2, FMR1",
    plainName: "Núcleo esencial de portadores para planificación familiar (ACOG / ACMG)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Reproductivo)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Solo para planificación familiar en pareja",
    category: "PORTADORES_REPRODUCTIVO",
    categoryLabel: "Portadores (planificación familiar)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 5,
    characteristicDefinition:
      "Estado de portador sano de condiciones recesivas o ligadas al X graves (fibrosis quística, atrofia muscular espinal, talasemias/drepanocitosis, síndrome X frágil).",
    clinicalSummary:
      "No enferman al portador adulto, pero si ambos miembros de la pareja portan el mismo gen existe 25 % de probabilidad en cada embarazo.",
    whyActionableDetail:
      "Habilita asesoramiento preconcepcional informado, estudio de pareja y opciones reproductivas con máxima precisión antes del embarazo.",
    whenNotActionable:
      "SEPARADO DEL CARRIL CLÍNICO INDIVIDUAL: ser portador sano de un gen recesivo NO significa estar enfermo ni requiere tratamientos personales.",
    inheritanceOrMechanism: "Autosómica recesiva (25 % si ambos portadores) + X frágil (expansión CGG)",
    knownExamples: "Estudio preconcepcional de pareja (CFTR ≥100 variantes, SMN1 CNV, FMR1 TP-PCR)",
    readableBy: "Panel médico de portadores + ensayos especiales obligatorios (CNV SMN1/HBA, TP-PCR FMR1).",
    techMatrix: { dtc: "CIEGO", wes: "CIEGO", panel: "APTO", wgs: "ORIENTATIVO" },
    scientificSources: "ACMG Tier 3 (Gregg 2021) · ACOG · ACMG CFTR 100-variant (2023)",
    matchTokens: ["CFTR", "SMN1", "HBB", "FMR1"],
  },
  {
    id: "carrier_tier3_expanded",
    symbol: "108 genes restantes ACMG Tier 3 (ej. DMD, F8, F9, CYP21A2, HEXA, GBA1, PAH, GJB2…)",
    plainName: "Panel ampliado pan-étnico de portadores reproductivos (ACMG Tier 3 completo)",
    level: 1,
    hierarchyGrade: "A",
    levelLabel: "Grado A · Nivel 1 (Reproductivo)",
    actionabilityPotential: "ALTO_CLINICO",
    actionabilityLabel: "Alto — Planificación familiar pan-étnica sin sesgo",
    category: "PORTADORES_REPRODUCTIVO",
    categoryLabel: "Portadores (planificación familiar)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 108,
    characteristicDefinition:
      "Estándar pan-étnico que reúne 97 condiciones recesivas con frecuencia de portador ≥1/200 en cualquier población + 16 ligadas al cromosoma X.",
    clinicalSummary:
      "Elimina el sesgo étnico histórico del tamizaje preconcepcional (Duchenne, hemofilia A/B, hiperplasia suprarrenal, Tay-Sachs, Gaucher, fenilcetonuria, sordera GJB2).",
    whyActionableDetail:
      "Entre 50 y 80 % de los adultos sanos portan ≥1 variante recesiva; conocerlo en pareja antes de concebir ofrece decisiones reproductivas tempranas.",
    whenNotActionable:
      "No se muestra como alerta médica aguda ni en menores de edad; exige módulo opt-in exclusivamente preconcepcional/prenatal.",
    inheritanceOrMechanism: "97 Autosómicos recesivos + 16 ligados al X (requiere manejo de pseudogenes CYP21A2/GBA1)",
    knownExamples: "Estudio preconcepcional pan-étnico en pareja",
    readableBy: "Panel médico pan-étnico de portadores o Genoma Completo 30x con algoritmos dedicados.",
    techMatrix: { dtc: "CIEGO", wes: "CIEGO", panel: "APTO", wgs: "ORIENTATIVO" },
    scientificSources: "ACMG Tier 3 Practice Resource (Gregg et al., Genet Med 2021)",
    matchTokens: ["DMD", "HEXA", "GBA1", "PAH", "GJB2", "CYP21A2"],
  },

  // =========================================================================
  // GRADO B (NIVEL 2) — PRS CALIBRADOS (10) + MODIFICADORES PRÁCTICOS (8)
  // =========================================================================
  {
    id: "prs_cad",
    symbol: "CAD (PRS Corazón)",
    plainName: "Riesgo acumulado de enfermedad coronaria (corazón)",
    level: 2,
    hierarchyGrade: "B",
    levelLabel: "Grado B · Nivel 2 (Adjunto clínico maduro)",
    actionabilityPotential: "CONDICIONAL_MODIFICADOR",
    actionabilityLabel: "Condicional — Modificador de intensidad preventiva y estatinas",
    category: "RIESGO_ACUMULADO_PRS",
    categoryLabel: "Riesgo acumulado (PRS)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Puntaje poligénico que resume el efecto acumulado de miles de variantes comunes asociadas a aterosclerosis coronaria, calibrado con edad, ancestría, colesterol y Lipoproteína(a).",
    clinicalSummary:
      "Potenciador de riesgo en zonas limítrofes (PREVENT/SCORE2) y en adultos jóvenes para afinar control lipídico y hábitos.",
    whyActionableDetail:
      "Consenso ESC 2025 y ACC/AHA 2026 lo reconocen como modificador de riesgo; en alto riesgo genético los hábitos favorables muestran reducción relativa ~46 % (Khera NEJM 2016, ARR observacional 2,6–5,6 % a 10 años).",
    whenNotActionable:
      "SE SUPRIME si ya tienes enfermedad coronaria diagnosticada (infarto/stent). Jamás suspender estatinas por un PRS bajo, y siempre desempatar zonas grises con calcio coronario (CAC) + ApoB + Lp(a).",
    inheritanceOrMechanism: "Multifactorial poligénico · Calibrado por ancestría + banda CalPred 90 %",
    knownExamples: "ApoB, Lipoproteína(a), puntaje de calcio coronario (CAC), prevención cardiovascular",
    readableBy: "Genoma Completo 30x, Low-Pass WGS o chip imputado (exoma WES NO sirve).",
    techMatrix: { dtc: "ORIENTATIVO", wes: "CIEGO", panel: "CIEGO", wgs: "APTO" },
    scientificSources: "Consenso ESC 2025 · ACC/AHA 2026 · Khera NEJM 2016 · CalPred Nat Genet 2024",
    matchTokens: ["CAD"],
  },
  {
    id: "prs_breast",
    symbol: "BREAST (PRS Mama)",
    plainName: "Riesgo acumulado de cáncer de mama (integrado tipo CanRisk/WISDOM)",
    level: 2,
    hierarchyGrade: "B",
    levelLabel: "Grado B · Nivel 2 (Adjunto clínico maduro)",
    actionabilityPotential: "CONDICIONAL_MODIFICADOR",
    actionabilityLabel: "Condicional — Personaliza frecuencia e imagen mamaria",
    category: "RIESGO_ACUMULADO_PRS",
    categoryLabel: "Riesgo acumulado (PRS)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Puntaje poligénico de variantes comunes (tipo PRS313) diseñado para integrarse dentro de modelos clínicos completos (edad, densidad mamaria BI-RADS, historia familiar y variante 6q25).",
    clinicalSummary:
      "Ayuda a decidir edad de inicio y si sumar ecografía o resonancia mamaria según el riesgo absoluto estimado.",
    whyActionableDetail:
      "Ensayo pragmático WISDOM 1.0 (JAMA dic. 2025; >28.000 mujeres): el tamizaje estratificado resultó seguro y casi duplicó la prevención en el grupo de alto riesgo.",
    whenNotActionable:
      "Solo aplica en sexo femenino sin cáncer de mama previo. Un PRS bajo en chip casero JAMÁS descarta BRCA1/2 ni PALB2 (~30 % de portadoras tienen PRS normal) y nunca cancela chequeos por edad.",
    inheritanceOrMechanism: "Multifactorial poligénico + BOADICEA v7 (curva a 10 a. en pico EAS/SAS 45–55 a.)",
    knownExamples: "Mamografía digital / ecografía / resonancia mamaria según densidad BI-RADS y CanRisk",
    readableBy: "Genoma Completo 30x o chip imputado calibrado por ancestría (exoma WES NO sirve).",
    techMatrix: { dtc: "ORIENTATIVO", wes: "CIEGO", panel: "CIEGO", wgs: "APTO" },
    scientificSources: "Ensayo WISDOM 1.0 (JAMA dic. 2025) · CanRisk / BOADICEA v7 · Mavaddat AJHG",
    matchTokens: ["BREAST"],
  },
  {
    id: "prs_prostate",
    symbol: "PROSTATE_BARCODE1",
    plainName: "Riesgo acumulado de cáncer de próstata (protocolo BARCODE1)",
    level: 2,
    hierarchyGrade: "B",
    levelLabel: "Grado B · Nivel 2 (Ventana validada estricta)",
    actionabilityPotential: "CONDICIONAL_MODIFICADOR",
    actionabilityLabel: "Condicional — Solo varones 55–69 años EUR ≥80 %",
    category: "RIESGO_ACUMULADO_PRS",
    categoryLabel: "Riesgo acumulado (PRS)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Puntaje poligénico prostático evaluado prospectivamente en el ensayo clínico BARCODE1 para focalizar resonancia magnética prostática en el 10 % de mayor riesgo.",
    clinicalSummary:
      "En varones de 55–69 años con ancestría europea ≥80 % en percentil ≥90 orienta protocolo dirigido de PSA + resonancia multiparamétrica.",
    whyActionableDetail:
      "BARCODE1 (NEJM abr. 2025, n=6.393): detectó cáncer en 40 % de biopsiados (55,1 % clínicamente significativos, 71,8 % pasados por alto por el circuito estándar). Nota honesta: aún no hay datos definitivos de reducción de mortalidad.",
    whenNotActionable:
      "BLOQUEADO fuera de 55–69 años o cuando la ancestría europea es <80 % (en población mestiza/africana/asiática requiere modelos multi-ancestría como Chen Nat Genet 2023 o decisión compartida estándar por PSA).",
    inheritanceOrMechanism: "Multifactorial poligénico · Ventana estricta edad [55–69] y p_EUR ≥0,80",
    knownExamples: "PSA + resonancia prostática multiparamétrica en consulta urológica",
    readableBy: "Genoma Completo 30x o chip imputado (exoma WES NO sirve).",
    techMatrix: { dtc: "ORIENTATIVO", wes: "CIEGO", panel: "CIEGO", wgs: "APTO" },
    scientificSources: "BARCODE1 (NEJM abr. 2025) · Chen Nat Genet 2023 (451-SNP multi-ancestría)",
    matchTokens: ["PROSTATE_BARCODE1"],
  },
  {
    id: "prs_t2d_ckd_af",
    symbol: "T2D, CKD, AF (PRS metabólico / renal / arritmia)",
    plainName: "Riesgos acumulados de diabetes tipo 2, riñón (CKD) y fibrilación auricular",
    level: 2,
    hierarchyGrade: "B",
    levelLabel: "Grado B · Nivel 2 (Piloto clínico eMERGE IV)",
    actionabilityPotential: "CONDICIONAL_MODIFICADOR",
    actionabilityLabel: "Condicional — Refuerza tamizaje bioquímico y hábitos",
    category: "RIESGO_ACUMULADO_PRS",
    categoryLabel: "Riesgo acumulado (PRS)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 3,
    characteristicDefinition:
      "Tres puntajes poligénicos implementados en la red hospitalaria eMERGE IV para reforzar detección temprana de prediabetes, daño renal silente o arritmia auricular.",
    clinicalSummary:
      "Apoyan metas preventivas comprobadas (bajar 5–7 % de peso reduce 58 % la diabetes, NNT 6,9 en DPP; dejar alcohol reduce recurrencia de FA) y tamizaje oportuno.",
    whyActionableDetail:
      "Red eMERGE IV (Nat Med 2024 / AJHG 2026; n=23.840) + DPP (NEJM 2002): convierten el riesgo genético en acciones bioquímicas/hábitos de daño cero.",
    whenNotActionable:
      "Un PRS de fibrilación auricular JAMÁS justifica anticoagulación sin ECG confirmado; en diabetes/ERC avanzada ya diagnosticadas prevalecen las metas clínicas.",
    inheritanceOrMechanism: "Multifactorial poligénico calibrado con banda CalPred 90 %",
    knownExamples: "Glucosa/curva de glucosa, albúmina en orina (UACR), presión arterial, ECG si síntomas",
    readableBy: "Genoma Completo 30x o chip imputado (con abstención en alta incertidumbre AFR/AMR).",
    techMatrix: { dtc: "ORIENTATIVO", wes: "CIEGO", panel: "CIEGO", wgs: "APTO" },
    scientificSources: "eMERGE IV (Nat Med 2024 · AJHG 2026) · DPP NEJM 2002 · Khan Nat Med 2022",
    matchTokens: ["T2D", "CKD", "AF"],
  },
  {
    id: "prs_emerge_other_4",
    symbol: "Asma, Hipercolesterolemia poligénica, Obesidad (IMC), Diabetes tipo 1 (+ Colon en validación)",
    plainName: "Otros 4 puntajes piloto eMERGE IV (+ Cáncer colorrectal en validación)",
    level: 2,
    hierarchyGrade: "B",
    levelLabel: "Grado B · Nivel 2 (Piloto en evolución)",
    actionabilityPotential: "CONDICIONAL_MODIFICADOR",
    actionabilityLabel: "Condicional / Piloto — Aún no desplaza clínica directa",
    category: "RIESGO_ACUMULADO_PRS",
    categoryLabel: "Riesgo acumulado (PRS)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 4,
    characteristicDefinition:
      "Segundo bloque de enfermedades evaluadas en sistemas de salud (eMERGE IV) junto con modelos emergentes de cáncer colorrectal.",
    clinicalSummary:
      "Cáncer colorrectal es el próximo candidato más fuerte cuando cierre validación multi-ancestría; T1D solo aplica con autoanticuerpos en niños/familiares; obesidad y colesterol poligénico se miden directo con báscula y análisis de sangre.",
    whyActionableDetail:
      "Solo aportan utilidad en nichos precisos (ej. colonoscopía más temprana o tamizaje de autoanticuerpos T1D), nunca para reemplazar exámenes directos baratos.",
    whenNotActionable:
      "No usar PRS de obesidad para dietas por ADN ni PRS de asma para indicar inhaladores en personas sin síntomas.",
    inheritanceOrMechanism: "Multifactorial poligénico en fase de implementación piloto",
    knownExamples: "Autoanticuerpos T1D en niños de riesgo, colonoscopía/FIT según guías",
    readableBy: "Genoma Completo 30x o Low-Pass WGS multi-ancestría.",
    techMatrix: { dtc: "ORIENTATIVO", wes: "CIEGO", panel: "CIEGO", wgs: "APTO" },
    scientificSources: "eMERGE IV (Nat Med 2024 · AJHG 2026) · Thomas Nat Commun 2023 (CRC)",
    matchTokens: ["ASTHMA", "T1D", "OBESITY", "CRC"],
  },
  {
    id: "mod_f5_f2",
    symbol: "F5 Leiden / F2 G20210A",
    plainName: "Factor V Leiden y Protrombina (coágulos ante estrógenos)",
    level: 2,
    hierarchyGrade: "B",
    levelLabel: "Grado B · Nivel 2 (Condicionado a exposición)",
    actionabilityPotential: "CONDICIONAL_MODIFICADOR",
    actionabilityLabel: "Condicional — Crítico SOLO si usas hormonas con estrógeno",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Modificadores y hábitos prácticos",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 2,
    characteristicDefinition:
      "Variantes comunes de la coagulación sanguínea (presentes en ~3–5 % de la población europea/latinoamericana) que aumentan la tendencia a trombosis venosa principalmente cuando se suman estrógenos.",
    clinicalSummary:
      "Combinadas con anticonceptivos con estrógeno o terapia hormonal oral multiplican ~35× (F5) o ~16× (F2) el riesgo de trombosis; métodos sin estrógenos eliminan ese riesgo.",
    whyActionableDetail:
      "Criterios OMS / CDC MEC Categoría 4 y DPWG: cambiar a DIU o progestágeno solo es una intervención reversible de daño cero que evita trombosis venosa profunda y embolia pulmonar.",
    whenNotActionable:
      "SIN exposición a estrógenos ni SERMs (y en heterocigotos asintomáticos), el Cubo suprime la alerta activa: NO requiere anticoagulantes ni tamizaje poblacional previo (ASH 2023).",
    inheritanceOrMechanism: "Autosómica dominante con compuerta obligatoria de exposición hormonal",
    knownExamples: "Evitar píldoras combinadas/parche/anillo con estrógeno → DIU o progestágeno solo",
    readableBy: "Chip comercial (alta concordancia → confirmar por PCR médica), Panel médico o Genoma Completo 30x.",
    techMatrix: { dtc: "ORIENTATIVO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "CDC MEC 2024 Cat. 4 · ASH Thrombophilia 2023 · DPWG F5",
    matchTokens: ["F5", "F2"],
  },
  {
    id: "mod_apol1",
    symbol: "APOL1 (G1/G2 + modificador protector p.N264K)",
    plainName: "Perfil renal APOL1 (protección frente a presión alta y AINEs)",
    level: 2,
    hierarchyGrade: "B",
    levelLabel: "Grado B · Nivel 2 (Modificador etiológico)",
    actionabilityPotential: "CONDICIONAL_MODIFICADOR",
    actionabilityLabel: "Condicional — Solo en bialélico G1/G2 sin rescate p.N264K",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Modificadores y hábitos prácticos",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Gen ligado a defensa frente a parásitos africanos; heredar DOS copias de riesgo (G1/G1, G1/G2 o G2/G2) aumenta la vulnerabilidad del riñón frente a hipertensión, inflamación y antiinflamatorios.",
    clinicalSummary:
      "Orienta control estricto de presión arterial (<120/80), evitación estricta de ibuprofeno/naproxeno de venta libre y control anual de albúmina en orina.",
    whyActionableDetail:
      "Ensayo GUARDD-US (JAMA Netw Open 2026): conocer el resultado aumentó +17,3 % el tamizaje de proteína en orina y bajó −4,1 mmHg la presión sistólica en hipertensos no controlados. La variante protectora p.N264K en cis neutraliza el riesgo (OR 3,94 → 0,19, Hung JASN 2023).",
    whenNotActionable:
      "NO es accionable con 1 sola copia (heterocigoto G0/G1) ni cuando existe el modificador protector p.N264K en cis sobre G2. Un chip casero suele ser ciego a G2 y p.N264K.",
    inheritanceOrMechanism: "Autosómica recesiva (2 copias G1/G2) con modificador cis protector p.N264K",
    knownExamples: "Evitar antiinflamatorios (ibuprofeno/naproxeno), control anual UACR y presión arterial",
    readableBy: "Panel renal médico o Genoma Completo 30x (chip casero es CIEGO a G2/p.N264K).",
    techMatrix: { dtc: "CIEGO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "GUARDD-US (JAMA Netw Open 2026) · Hung JASN 2023 · AASK NEJM 2013",
    matchTokens: ["APOL1"],
  },
  {
    id: "mod_6q25",
    symbol: "6q25 (rs140068132)",
    plainName: "Variante protectora mamaria 6q25 (enriquecida en Latinoamérica)",
    level: 2,
    hierarchyGrade: "B",
    levelLabel: "Grado B · Nivel 2 (Modificador de riesgo)",
    actionabilityPotential: "CONDICIONAL_MODIFICADOR",
    actionabilityLabel: "Condicional — Ajusta riesgo mamario calibrado en mujeres AMR",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Modificadores y hábitos prácticos",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Variante genética común en poblaciones indígenas americanas y latinoamericanas (cercana al gen ESR1) asociada consistentemente a menor incidencia de cáncer de mama.",
    clinicalSummary:
      "Reduce ~37–40 % por copia el riesgo estimado de cáncer de mama (especialmente RE−), evitando sobreestimaciones en modelos eurocéntricos.",
    whyActionableDetail:
      "Evita alarmas o resonancias innecesarias en mujeres latinoamericanas que quedan justo en el borde del umbral del 20 % (Fejerman Nat Commun 2014).",
    whenNotActionable:
      "JAMÁS reemplaza mamografías de rutina por edad ni atenúa la vigilancia en portadoras de BRCA1/2 o PALB2.",
    inheritanceOrMechanism: "Efecto protector por copia (0, 1 o 2 alelos G en rs140068132)",
    knownExamples: "Ajuste calibrado dentro del modelo de riesgo mamario",
    readableBy: "Chip comercial o Genoma Completo 30x.",
    techMatrix: { dtc: "APTO", wes: "CIEGO", panel: "CIEGO", wgs: "APTO" },
    scientificSources: "Fejerman et al., Nature Communications 2014 · Hoffman Cancer Res 2019",
    matchTokens: ["6Q25_RS140068132"],
  },
  {
    id: "mod_aldh2_adh1b",
    symbol: "ALDH2 (rs671) / ADH1B (rs1229984)",
    plainName: "Metabolismo del alcohol y prevención de cáncer de esófago",
    level: 2,
    hierarchyGrade: "B",
    levelLabel: "Grado B · Nivel 2 (Hábito preventivo real)",
    actionabilityPotential: "CONDICIONAL_MODIFICADOR",
    actionabilityLabel: "Condicional — Alto impacto preventivo si consumes alcohol",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Modificadores y hábitos prácticos",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 2,
    characteristicDefinition:
      "Enzimas que procesan el alcohol en dos pasos: ADH1B lo convierte en acetaldehído (sustancia cancerígena Grupo 1 IARC) y ALDH2 lo limpia.",
    clinicalSummary:
      "Portadores de ALDH2*2 que beben alcohol acumulan 5–6× más acetaldehído, multiplicando el riesgo de cáncer de esófago (3–12× social; >50× intenso) y pueden responder menos a nitroglicerina sublingual.",
    whyActionableDetail:
      "Consejería preventiva de daño cero (China Kadoorie Biobank; Brooks PLoS Med 2009): evitar alcohol y jamás usar antihistamínicos/famotidina para tapar el rubor facial.",
    whenNotActionable:
      "En abstemios de por vida solo queda como nota de pasaporte para nitroglicerina. Tener ALDH2 normal NO hace seguro el consumo excesivo de alcohol.",
    inheritanceOrMechanism: "Codominante (rs671 en ALDH2 + rs1229984 en ADH1B)",
    knownExamples: "Evitar alcohol y no tapar el rubor facial con Pepcid/famotidina o antihistamínicos",
    readableBy: "Chip comercial (orientativo), Panel médico, Exoma o Genoma Completo 30x.",
    techMatrix: { dtc: "ORIENTATIVO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "China Kadoorie Biobank (Lancet 2019) · Brooks PLoS Med 2009",
    matchTokens: ["ALDH2", "ADH1B"],
  },
  {
    id: "mod_lct",
    symbol: "LCT / MCM6",
    plainName: "Persistencia de lactasa (tolerancia digestiva a la lactosa)",
    level: 2,
    hierarchyGrade: "B",
    levelLabel: "Grado B · Nivel 2 (Ayuda dietética benigna)",
    actionabilityPotential: "CONDICIONAL_MODIFICADOR",
    actionabilityLabel: "Condicional — Guía práctica de confort digestivo sin perder calcio",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Modificadores y hábitos prácticos",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Región reguladora que mantiene activa la enzima lactasa en la edad adulta. No tener persistencia es la condición evolutiva normal de la mayoría de la humanidad, no una enfermedad.",
    clinicalSummary:
      "Útil para ajustar lácteos ante hinchazón o colon irritable (yogur, quesos curados, leche deslactosada) asegurando suficiente calcio y vitamina D.",
    whyActionableDetail:
      "Evita confundir intolerancia con alergia alimentaria y protege la masa ósea manteniendo 1.000–1.200 mg/día de calcio (Misselwitz Gut 2019).",
    whenNotActionable:
      "Solo 2 copias no persistentes indican baja lactasa (1 copia persistente ya tolera lácteos). Chips que solo miden rs4988235 fallan en África/Medio Oriente (-14010, -13915, -13907). No restringir lácteos si los toleras bien.",
    inheritanceOrMechanism: "Persistencia autosómica dominante (4 alelos pan-étnicos en MCM6)",
    knownExamples: "Yogur, quesos curados, leche sin lactosa o enzima lactasa manteniendo calcio",
    readableBy: "Genoma Completo 30x (chip solo-EUR falla en ancestría africana/árabe; exoma es ciego).",
    techMatrix: { dtc: "ORIENTATIVO", wes: "CIEGO", panel: "APTO", wgs: "APTO" },
    scientificSources: "Misselwitz et al., Gut 2019 · Tishkoff Nat Genet 2007",
    matchTokens: ["LCT"],
  },
  {
    id: "mod_hla_dq_celiac",
    symbol: "HLA-DQ2 / HLA-DQ8",
    plainName: "Descarte genético de enfermedad celíaca (alto valor negativo)",
    level: 2,
    hierarchyGrade: "B",
    levelLabel: "Grado B · Nivel 2 (Solo para descartar)",
    actionabilityPotential: "CONDICIONAL_MODIFICADOR",
    actionabilityLabel: "Condicional — Útil EXCLUSIVAMENTE cuando es negativo (>99 % VPN)",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Modificadores y hábitos prácticos",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    characteristicDefinition:
      "Variantes del sistema inmune necesarias para que se desarrolle enfermedad celíaca (presentes en ~30–40 % de la población sana).",
    clinicalSummary:
      "Su ausencia descarta celiaquía con >99 % de certeza; útil si ya dejaste el gluten antes de hacerte análisis de sangre o en dudas diagnósticas.",
    whyActionableDetail:
      "Guía ACG Celiac Disease 2023: evita biopsias o tamizajes repetidos de por vida en personas negativas de grupos de riesgo.",
    whenNotActionable:
      "UN POSITIVO TIENE VPP DE SOLO ~2–3 %: jamás diagnostica celiaquía ni justifica dejar el gluten antes de medir anticuerpos tTG-IgA + IgA total. Los chips con 2 tag-SNPs pierden DQ2.2.",
    inheritanceOrMechanism: "Haplotipos HLA-DQA1/DQB1 (DQ2.5, DQ2.2, DQ8) · Regla estricta solo-VPN",
    knownExamples: "Descarte definitivo en casos dudosos; nunca dieta sin gluten solo por ADN",
    readableBy: "Tipificación HLA médica (chip comercial de 2 tag-SNPs es insuficiente).",
    techMatrix: { dtc: "CIEGO", wes: "CIEGO", panel: "APTO", wgs: "APTO" },
    scientificSources: "ACG Celiac Disease Guideline (Am J Gastroenterol 2023)",
    matchTokens: ["HLA-DQ2", "HLA-DQ8"],
  },

  // =========================================================================
  // GRADO C (NIVEL 3) — ACCIONABLE EN CONTEXTO / EVIDENCIA MODERADA O DEBATIDA
  // =========================================================================
  {
    id: "mod_penetrance_5",
    symbol: "ATM, CHEK2, BARD1, RAD51C, RAD51D",
    plainName: "Genes de cáncer de penetrancia moderada (mama, ovario, colon o páncreas)",
    level: 3,
    hierarchyGrade: "C",
    levelLabel: "Grado C · Nivel 3 (Contexto clínico/familiar)",
    actionabilityPotential: "LIMITADO_CONTEXTO",
    actionabilityLabel: "Contextual — Se integra con CanRisk, historia familiar y pleiotropía",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios (penetrancia moderada)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 5,
    characteristicDefinition:
      "Genes reparadores del ADN con riesgo moderado (~2× en mama, más riesgos específicos en páncreas para ATM, colon para CHEK2 y ovario para RAD51C/D).",
    clinicalSummary:
      "Excluidos de ACMG SF v3.3 asintomático pero clínicamente útiles integrados con CanRisk, historia familiar y su efecto en otros órganos.",
    whyActionableDetail:
      "ClinGen AWG Moderate (9AB/12) y NCCN 2025: orientan resonancia mamaria personalizada, colonoscopía/páncreas según historia, o RRSO en RAD51C/D (45–50 años) + cascada 50 %.",
    whenNotActionable:
      "No confundir variantes de muy bajo riesgo (como CHEK2 p.Ile157Thr) con variantes truncantes. Un PRS mamario bajo puede modular imágenes de mama pero nunca borra la consejería familiar.",
    inheritanceOrMechanism: "Autosómica dominante (50 %) · Evaluar junto a CanRisk/BOADICEA v7",
    knownExamples: "Personalización de imágenes mamarias, vigilancia ovárica (RAD51C/D) y asesoramiento familiar",
    readableBy: "Solo Panel médico (+CNV; CHEK2 tiene pseudogenes en exones 10–14) o Genoma Completo 30x.",
    techMatrix: { dtc: "CIEGO", wes: "ORIENTATIVO", panel: "APTO", wgs: "APTO" },
    scientificSources: "NCCN 2025 · CanRisk / BOADICEA v7 · ClinGen AWG Moderate",
    matchTokens: ["ATM", "CHEK2", "BARD1", "RAD51C", "RAD51D"],
  },
  {
    id: "indication_cdh1",
    symbol: "CDH1 (fuera de ACMG SF v3.3 — solo por indicación)",
    plainName: "Gen CDH1 (cáncer gástrico difuso y mama lobulillar según historia familiar)",
    level: 3,
    hierarchyGrade: "C",
    levelLabel: "Grado C · Nivel 3 (Solo por indicación / IGCLC)",
    actionabilityPotential: "LIMITADO_CONTEXTO",
    actionabilityLabel: "Contextual — Manejo estricto por historia familiar (no tamizaje casual)",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios (indicación especializada)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    characteristicDefinition:
      "Gen de adhesión celular (E-cadherina). Aunque es de alto impacto en familias con cáncer gástrico difuso hereditario, ACMG SF v3.3 NO lo incluye en hallazgos secundarios incidentales.",
    clinicalSummary:
      "En hallazgos sin historia familiar la penetrancia gástrica real es menor a la histórica, por lo que las decisiones quirúrgicas jamás son automáticas y se estratifican por historia familiar + imagen mamaria.",
    whyActionableDetail:
      "Permite RMN mamaria temprana (cáncer lobulillar, ClinGen 10CC/12) y endoscopía/consejería especializada (IGCLC/NCCN) evitando gastrectomías profilácticas apresuradas sin contexto familiar (Ryan JAMA 2024).",
    whenNotActionable:
      "Nunca indicar gastrectomía profiláctica solo por un hallazgo incidental sin genética oncológica experta y confirmación clínica.",
    inheritanceOrMechanism: "Autosómica dominante · Estratificado por criterios IGCLC/NCCN",
    knownExamples: "Genética oncológica especializada, RMN mamaria, protocolo endoscópico",
    readableBy: "Solo Panel oncológico médico (+CNV) o Genoma Completo 30x.",
    techMatrix: { dtc: "CIEGO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "Ryan JAMA 2024 · Roberts JAMA Oncol 2019 · ClinGen AWG · IGCLC",
    matchTokens: ["CDH1"],
  },
  {
    id: "debated_mc1r",
    symbol: "MC1R",
    plainName: "Sensibilidad solar y riesgo de melanoma (MC1R)",
    level: 3,
    hierarchyGrade: "C",
    levelLabel: "Grado C · Nivel 3 (Evidencia debatida)",
    actionabilityPotential: "LIMITADO_CONTEXTO",
    actionabilityLabel: "Limitado — Motivación conductual (sin ventaja sobre fotoprotección estándar)",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Modificadores y rasgos debatidos",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    characteristicDefinition:
      "Receptor que regula el tipo de melanina de la piel; sus variantes aumentan la sensibilidad a la radiación ultravioleta incluso en personas que no son pelirrojas.",
    clinicalSummary:
      "En el mayor ensayo clínico (Australia 2022–2024), el desenlace objetivo de exposición UV por dosímetro fue nulo, aunque bajó 28 % las quemaduras autorreportadas.",
    whyActionableDetail:
      "Puede reforzar la adherencia a protector solar y chequeo dermatológico, pero no cambia las recomendaciones universales de fotoprotección.",
    whenNotActionable:
      "No justifica solicitar un estudio genético por sí solo ni exime de protección solar a quienes no tienen variantes.",
    inheritanceOrMechanism: "Polimorfismos comunes en MC1R",
    knownExamples: "Protector solar, sombra y revisión dermatológica anual",
    readableBy: "Genoma Completo 30x o secuenciación dirigida.",
    techMatrix: { dtc: "ORIENTATIVO", wes: "APTO", panel: "APTO", wgs: "APTO" },
    scientificSources: "Cust et al., RCT Australia 2022–2024",
    matchTokens: ["MC1R"],
  },
  {
    id: "debated_cyp1a2",
    symbol: "CYP1A2 (rs762551)",
    plainName: "Velocidad de eliminación de cafeína (CYP1A2)",
    level: 3,
    hierarchyGrade: "C",
    levelLabel: "Grado C · Nivel 3 (Evidencia debatida)",
    actionabilityPotential: "LIMITADO_CONTEXTO",
    actionabilityLabel: "Limitado — Biología real, pero prevalece tu tolerancia personal",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Modificadores y rasgos debatidos",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    characteristicDefinition:
      "Enzima del hígado que procesa la cafeína del café, té o mate (genotipo AA rápido vs. CC lento).",
    clinicalSummary:
      "La diferencia de velocidad es biológicamente real, pero UK Biobank (347.000 personas) no confirmó mayor riesgo cardíaco en lentos y en deporte la evidencia sigue siendo pequeña y contradictoria.",
    whyActionableDetail:
      "Solo ofrece curiosidad educativa sobre por qué un café de tarde te puede quitar el sueño; en medicina y deporte prevalece probar tu propia tolerancia.",
    whenNotActionable:
      "No justifica prohibir el café por miedo cardiovascular ni comprar suplementos deportivos por ADN.",
    inheritanceOrMechanism: "SNP común rs762551 (AA rápido vs AC/CC lento)",
    knownExamples: "Café, mate, té, bebidas energizantes",
    readableBy: "Chip comercial o Genoma Completo 30x (no pedir un examen solo por esto).",
    techMatrix: { dtc: "APTO", wes: "CIEGO", panel: "CIEGO", wgs: "APTO" },
    scientificSources: "Zhou & Hyppönen AJCN 2019 (UK Biobank) · Barreto MSSE 2024",
    matchTokens: ["CYP1A2"],
  },

  // =========================================================================
  // GRADO D (NIVEL 4) — BIOLOGÍA REAL, SOLO DESCRIPTIVO (FUTURA CAPA EXPLORATORIA)
  // =========================================================================
  {
    id: "desc_traits_5",
    symbol: "HERC2/OCA2, ABCC11, TAS2R38, OR6A2, OR2M7",
    plainName: "Rasgos descriptivos reales (ojos, cerumen/olor, sabor amargo, cilantro, espárragos)",
    level: 4,
    hierarchyGrade: "D",
    levelLabel: "Grado D · Nivel 4 (Solo descriptivo)",
    actionabilityPotential: "NULO_DESCRIPTIVO",
    actionabilityLabel: "Nulo — Biología interesante, cero uso médico",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Solo descriptivos (no médicos)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 5,
    characteristicDefinition:
      "Rasgos humanos cotidianos con variantes genéticas bien replicadas en estudios GWAS (pigmentación del iris, tipo de cerumen/transpiración, receptores gustativos y olfativos).",
    clinicalSummary:
      "Científicamente ciertos y divertidos de explorar en una futura capa educativa, pero completamente ajenos a decisiones médicas o preventivas.",
    whyActionableDetail:
      "Potencial accionable clínico = 0 %. Sirven únicamente como educación sobre cómo los genes influyen en rasgos visibles sin ser un destino médico.",
    whenNotActionable:
      "Nunca mezclar en historia clínica, alertas de farmacia ni decisiones de salud.",
    inheritanceOrMechanism: "GWAS replicados de alta heredabilidad (uso estrictamente descriptivo)",
    knownExamples: "Color de ojos, cerumen seco/húmedo, sabor jabonoso del cilantro",
    readableBy: "Chip comercial o Genoma Completo 30x (solo exploración educativa).",
    techMatrix: { dtc: "APTO", wes: "ORIENTATIVO", panel: "CIEGO", wgs: "APTO" },
    scientificSources: "GWAS Catalog replicados (sin guías clínicas)",
    matchTokens: ["HERC2", "ABCC11", "TAS2R38", "OR6A2", "OR2M7"],
  },
  {
    id: "desc_abo_dtc",
    symbol: "ABO / RHD en chip comercial",
    plainName: "Inferencia de grupo sanguíneo desde prueba casera",
    level: 4,
    hierarchyGrade: "D",
    levelLabel: "Grado D · Nivel 4 (NO apto para clínica)",
    actionabilityPotential: "NULO_DESCRIPTIVO",
    actionabilityLabel: "Nulo — Prohibido en transfusiones o embarazo",
    category: "DESCARTADOS_SIN_VALIDEZ",
    categoryLabel: "Filtrados / No usar clínicamente",
    engineStatus: "FILTRADO_AUTOMATICAMENTE",
    variableCount: 1,
    characteristicDefinition:
      "Intento de adivinar el grupo sanguíneo (A/B/O y Rh+/−) usando unas pocas sondas de un chip comercial casero.",
    clinicalSummary:
      "Los chips fallan en deleciones estructurales del gen RHD y subgrupos raros; un error aquí pone vidas en riesgo.",
    whyActionableDetail:
      "Accionable SOLO como advertencia de seguridad: usar siempre tipificación serológica de banco de sangre.",
    whenNotActionable:
      "Nunca anotar en carnets de emergencia, cirugías ni control prenatal basándose en un archivo DTC.",
    inheritanceOrMechanism: "Reordenamientos estructurales RHD no legibles por microarray",
    knownExamples: "Siempre usar análisis de sangre de grupo y factor",
    readableBy: "No usar ADN comercial (usar serología directa).",
    techMatrix: { dtc: "NO_REPETIR", wes: "NO_REPETIR", panel: "NO_REPETIR", wgs: "NO_REPETIR" },
    scientificSources: "AABB · Consensos de Medicina Transfusional",
    matchTokens: ["ABO_RHD_DTC", "ABO", "RHD"],
  },

  // =========================================================================
  // GRADO E (NIVEL 5) — EXPLÍCITAMENTE REFUTADO / MARKETING (SUPRIMIDOS)
  // =========================================================================
  {
    id: "noise_mthfr",
    symbol: "MTHFR (C677T / A1298C)",
    plainName: "Gen MTHFR (refutado para trombosis, embarazo y suplementos especiales)",
    level: 5,
    hierarchyGrade: "E",
    levelLabel: "Grado E · Nivel 5 (Refutado · NO actuar)",
    actionabilityPotential: "REFUTADO_NO_ACTUAR",
    actionabilityLabel: "Descartado — Prohibido repetir ADN o gastar en suplementos",
    category: "DESCARTADOS_SIN_VALIDEZ",
    categoryLabel: "Descartados sin validez clínica",
    engineStatus: "FILTRADO_AUTOMATICAMENTE",
    variableCount: 1,
    characteristicDefinition:
      "Variante sumamente común en la población sana (30–50 % porta al menos una copia) frecuentemente exagerada en internet como causa de coágulos, abortos o fatiga.",
    clinicalSummary:
      "ACMG, ACOG y CDC recomiendan explícitamente NO testearlo: el ácido fólico estándar (400 µg/día) se procesa normalmente incluso en homocigotos TT.",
    whyActionableDetail:
      "Potencial accionable = NULO. Filtrarlo protege al paciente de ansiedad innecesaria y de comprar suplementos costosos ('metilfolato por ADN') sin sustento.",
    whenNotActionable:
      "Nunca es accionable por ADN: ante una sospecha clínica real de déficit o trombofilia se mide directamente homocisteína plasmática.",
    inheritanceOrMechanism: "Polimorfismo común benigno sin utilidad clínica predictiva",
    knownExamples: "No comprar suplementos especiales ni repetir pruebas genéticas por MTHFR",
    readableBy: "No requiere pruebas genéticas (descartado automáticamente por el Cubo).",
    techMatrix: { dtc: "NO_REPETIR", wes: "NO_REPETIR", panel: "NO_REPETIR", wgs: "NO_REPETIR" },
    scientificSources: "ACMG (2013/2020) · ACOG · CDC · Choosing Wisely",
    matchTokens: ["MTHFR"],
  },
  {
    id: "noise_sport_diet",
    symbol: "ACTN3, ACE, Dietas por ADN, Vitamina D (GC/CYP2R1)",
    plainName: "Genómica deportiva, dietas por ADN y paneles genéticos de vitaminas",
    level: 5,
    hierarchyGrade: "E",
    levelLabel: "Grado E · Nivel 5 (Refutado · NO actuar)",
    actionabilityPotential: "REFUTADO_NO_ACTUAR",
    actionabilityLabel: "Descartado — Refutado por ensayos clínicos aleatorizados",
    category: "DESCARTADOS_SIN_VALIDEZ",
    categoryLabel: "Descartados sin validez clínica",
    engineStatus: "FILTRADO_AUTOMATICAMENTE",
    variableCount: 4,
    characteristicDefinition:
      "Marcadores populares en pruebas comerciales de bienestar que prometen elegir dieta 'baja en grasas vs. carbohidratos', deporte ideal o dosis de vitaminas según el ADN.",
    clinicalSummary:
      "Refutados por ensayos clínicos (DIETFITS JAMA 2018, Food4Me) y consensos deportivos internacionales (COI/AIS/FIMS).",
    whyActionableDetail:
      "Potencial accionable = NULO. Un análisis de sangre económico (25-OH-Vitamina D, B12) siempre supera al ADN, y el entrenamiento/dieta sostenible supera cualquier genotipo.",
    whenNotActionable:
      "En ningún escenario clínico reemplazan evaluación nutricional, laboratorio directo ni entrenamiento progresivo.",
    inheritanceOrMechanism: "Asociaciones mínimas sin interacción probada con dieta ni ejercicio",
    knownExamples: "No elegir dietas ni rutinas deportivas por ADN",
    readableBy: "Descartados automáticamente (nunca repetir ADN).",
    techMatrix: { dtc: "NO_REPETIR", wes: "NO_REPETIR", panel: "NO_REPETIR", wgs: "NO_REPETIR" },
    scientificSources: "DIETFITS (JAMA 2018) · Food4Me · Consenso COI / AIS / FIMS / BJSM",
    matchTokens: ["ACTN3", "ACE", "NUTRIGENETICS_MACROS", "VITD_GC_CYP2R1"],
  },
  {
    id: "noise_pgx_c",
    symbol: "SLC6A4, HTR2A, COMT, OPRM1, ADRB1, ADRB2, GRK4, GRK5",
    plainName: "8 marcadores de medicamentos clasificados CPIC Nivel C (sin respaldo)",
    level: 5,
    hierarchyGrade: "E",
    levelLabel: "Grado E · Nivel 5 (CPIC Nivel C · NO actuar)",
    actionabilityPotential: "REFUTADO_NO_ACTUAR",
    actionabilityLabel: "Descartado — No cambiar recetas por estos genes",
    category: "DESCARTADOS_SIN_VALIDEZ",
    categoryLabel: "Descartados sin validez clínica",
    engineStatus: "FILTRADO_AUTOMATICAMENTE",
    variableCount: 8,
    characteristicDefinition:
      "Genes frecuentemente incluidos para 'inflar' paneles comerciales de psiquiatría, dolor y cardiología, pero sin respaldo clínico suficiente.",
    clinicalSummary:
      "Clasificados oficialmente como CPIC Nivel C (sin recomendación para guiar recetas) en antidepresivos, opioides o betabloqueantes distintos de metoprolol.",
    whyActionableDetail:
      "Potencial accionable = NULO. Filtrarlos evita que médicos o pacientes abandonen tratamientos que sí funcionan por alertas comerciales sin evidencia.",
    whenNotActionable:
      "No usarlos para elegir antidepresivos, analgésicos ni antihipertensivos (usar CYP2C19 y CYP2D6 que sí son Grado A).",
    inheritanceOrMechanism: "Evidencia insuficiente / inconsistente en estudios clínicos (CPIC Nivel C)",
    knownExamples: "No cambiar escitalopram, opioides ni betabloqueantes por estos marcadores",
    readableBy: "Descartados automáticamente por el Cubo.",
    techMatrix: { dtc: "NO_REPETIR", wes: "NO_REPETIR", panel: "NO_REPETIR", wgs: "NO_REPETIR" },
    scientificSources: "CPIC Nivel C (SSRI 2023 · Opioides 2021 · Betabloqueantes oct. 2024)",
    matchTokens: ["SLC6A4", "HTR2A", "COMT", "OPRM1", "ADRB1", "ADRB2", "GRK4", "GRK5"],
  },
  {
    id: "noise_prs_psych",
    symbol: "PRS Depresión (MDD), PRS Esquizofrenia (SCZ), PRS Alzheimer (no-APOE) y PGT-P",
    plainName: "Puntajes poligénicos psiquiátricos, Alzheimer no-APOE y selección embrionaria PGT-P",
    level: 5,
    hierarchyGrade: "E",
    levelLabel: "Grado E · Nivel 5 (Rechazado en clínica)",
    actionabilityPotential: "REFUTADO_NO_ACTUAR",
    actionabilityLabel: "Descartado — Bloqueado por riesgo de daño sin beneficio",
    category: "DESCARTADOS_SIN_VALIDEZ",
    categoryLabel: "Descartados sin validez clínica",
    engineStatus: "FILTRADO_AUTOMATICAMENTE",
    variableCount: 3,
    characteristicDefinition:
      "Puntajes estadísticos usados solo en investigación académica que explican una fracción mínima del riesgo individual en salud mental o se venden sin validez para seleccionar embriones (PGT-P).",
    clinicalSummary:
      "Poder predictivo individual bajísimo y riesgo real de estigma o ansiedad; PGT-P está expresamente rechazado por ACMG e ISPG.",
    whyActionableDetail:
      "Potencial accionable = NULO. Bloquearlos antes del análisis técnico protege la salud mental y evita decisiones reproductivas no validadas.",
    whenNotActionable:
      "Bloqueo absoluto en práctica clínica individual (distinguir del locus único APOE en terapia anti-amiloide).",
    inheritanceOrMechanism: "Multifactorial con bajísimo valor predictivo individual (VPP)",
    knownExamples: "Solo investigación científica, nunca uso diagnóstico ni reproductivo",
    readableBy: "Suprimidos automáticamente antes de mostrar resultados.",
    techMatrix: { dtc: "NO_REPETIR", wes: "NO_REPETIR", panel: "NO_REPETIR", wgs: "NO_REPETIR" },
    scientificSources: "ISPG · ACMG Statement on PGT-P (2024)",
    matchTokens: ["PRS_MDD", "PRS_SCZ", "PRS_AD_NON_APOE"],
  },
];

/**
 * Resolve any evaluated gene/domain symbol (from response.cells[].gene_or_domain)
 * to its rich EvidenceVariableEntry dossier in the Cube Hierarchy.
 */
export function resolveFeatureEvidenceEntry(geneOrDomain: string): EvidenceVariableEntry | null {
  const key = geneOrDomain.trim().toUpperCase();
  if (!key) return null;
  const exact = COMPLETE_EVIDENCE_VARIABLES.find((entry) =>
    entry.matchTokens.some((tok) => tok.toUpperCase() === key),
  );
  if (exact) return exact;
  // Catch HLA variants cleanly
  if (key.startsWith("HLA-B*57")) {
    return COMPLETE_EVIDENCE_VARIABLES.find((e) => e.id === "pgx_hla_b5701") || null;
  }
  if (key.startsWith("HLA-DQ")) {
    return COMPLETE_EVIDENCE_VARIABLES.find((e) => e.id === "mod_hla_dq_celiac") || null;
  }
  if (key.startsWith("HLA")) {
    return COMPLETE_EVIDENCE_VARIABLES.find((e) => e.id === "pgx_hla_skin") || null;
  }
  const escaped = key.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const tokenBoundaryRe = new RegExp(`(^|[^A-Z0-9])${escaped}([^A-Z0-9]|$)`);
  return (
    COMPLETE_EVIDENCE_VARIABLES.find(
      (entry) =>
        entry.id.toUpperCase() === key ||
        tokenBoundaryRe.test(entry.symbol.toUpperCase()),
    ) || null
  );
}
