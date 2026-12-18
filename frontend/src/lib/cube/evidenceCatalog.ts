/**
 * Complete Portable Catalog of Genetic Variables by Scientific Evidence Level (2025-2026).
 * DOM-free · 0% PHI · Reusable identically in Web/PWA (Fase 1) and iOS/Android Expo (Fase 2).
 *
 * Covers the full global evidence consensus:
 * - Nivel 1 (Establecida): 84 genes ACMG SF v3.3 + 24 genes Farmacogenética (CPIC A/FDA/DPWG) + 113 Portadores ACMG Tier 3
 * - Nivel 2 (Emergente / Modificador): 10 PRS clínicos/piloto eMERGE IV + 7 modificadores prácticos/etiológicos
 * - Nivel 3 (Moderada / Debatida): 5 genes penetrancia moderada + MC1R + CYP1A2
 * - Nivel 4 (Biología real, NO accionable): 6 rasgos descriptivos representativos
 * - Nivel 5 (Refutada / Marketing): 17 marcadores vigilados y suprimidos automáticamente
 */

export type EvidenceLevel = 1 | 2 | 3 | 4 | 5;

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
  levelLabel: string;
  category: EvidenceCategory;
  categoryLabel: string;
  engineStatus: CubeEngineCoverage;
  /** Number of individual genes/markers represented by this entry (1 for single genes, N for grouped reference clusters). */
  variableCount: number;
  clinicalSummary: string;
  knownExamples: string;
  readableBy: string;
  scientificSources: string;
  /** Uppercase tokens matched against response.cells[].gene_or_domain to show "Evaluado en tu consulta hoy". */
  matchTokens: string[];
}

export interface EvidenceLevelSummary {
  level: EvidenceLevel;
  shortTitle: string;
  badgeText: string;
  consensusRule: string;
  totalActionableCountLabel: string;
  toneClass: string;
}

export const EVIDENCE_LEVEL_SUMMARIES: EvidenceLevelSummary[] = [
  {
    level: 1,
    shortTitle: "Nivel 1 · Evidencia clínica establecida",
    badgeText: "Nivel 1 · Actuar con tu médico",
    consensusRule:
      "Respaldo oficial de sociedades médicas (ACMG SF v3.3, CPIC Nivel A, FDA Sec. 1, DPWG, ACOG). Cambia medicamentos, prevención o planificación familiar tras confirmación clínica.",
    totalActionableCountLabel: "84 ACMG + 24 medicamentos + 113 portadores",
    toneClass: "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300",
  },
  {
    level: 2,
    shortTitle: "Nivel 2 · Emergente y modificadores prácticos",
    badgeText: "Nivel 2 · Apoyo / Modificador",
    consensusRule:
      "Útiles como apoyo preventivo junto a edad, ancestría y análisis clínicos (colesterol, calcio coronario, imagen o ferritina). Nunca reemplazan un diagnóstico ni una prueba clínica directa.",
    totalActionableCountLabel: "10 PRS (6 en Cubo + 4 piloto) + 8 modificadores",
    toneClass: "bg-sky-100 text-sky-950 ring-1 ring-sky-300",
  },
  {
    level: 3,
    shortTitle: "Nivel 3 · Evidencia moderada o debatida",
    badgeText: "Nivel 3 · Contexto y cautela",
    consensusRule:
      "Biología real, pero con consenso parcial o dependiente de historia familiar (genes de penetrancia moderada) o sin ventaja clara frente a prueba empírica (cafeína, sensibilidad solar).",
    totalActionableCountLabel: "5 genes moderados + 2 rasgos debatidos",
    toneClass: "bg-amber-100 text-amber-950 ring-1 ring-amber-300",
  },
  {
    level: 4,
    shortTitle: "Nivel 4 · Biología real, solo descriptivo",
    badgeText: "Nivel 4 · Curiosidad (no clínico)",
    consensusRule:
      "Asociaciones genéticas reales y replicadas, pero sin utilidad médica ni cambios recomendados en tu cuidado diario.",
    totalActionableCountLabel: "Rasgos descriptivos (ej. color ojos, sabor, cerumen)",
    toneClass: "bg-slate-100 text-slate-800 ring-1 ring-slate-300",
  },
  {
    level: 5,
    shortTitle: "Nivel 5 · Refutado o sin validez clínica",
    badgeText: "Nivel 5 · NO usar / Descartado",
    consensusRule:
      "Explícitamente refutados por ensayos clínicos o sociedades médicas (ACMG, ACOG, CPIC C, COI). El Cubo los filtra para que no gastes dinero en suplementos ni repitas pruebas.",
    totalActionableCountLabel: "17 marcadores vigilados y filtrados",
    toneClass: "bg-rose-100 text-rose-950 ring-1 ring-rose-300",
  },
];

export const COMPLETE_EVIDENCE_VARIABLES: EvidenceVariableEntry[] = [
  // =========================================================================
  // NIVEL 1 — FARMACOGENÉTICA (24 genes oficiales: 17 en Cubo v3.1 + 7 catálogo ampliado)
  // =========================================================================
  {
    id: "pgx_cyp2c19",
    symbol: "CYP2C19",
    plainName: "Enzima hepática CYP2C19 (activadora y limpiadora de fármacos)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Activa el antiplaquetario clopidogrel y elimina protectores del estómago, antidepresivos y antifúngicos.",
    knownExamples: "Clopidogrel (Plavix), omeprazol, pantoprazol, escitalopram, citalopram, sertralina, voriconazol",
    readableBy: "Chip comercial (sondas comunes *2/*3/*17 → confirmar en laboratorio), Panel médico o Genoma Completo 30x (exoma es ciego a *17).",
    scientificSources: "CPIC Nivel A (2022–2023) · FDA Sec. 1 · AHA 2024",
    matchTokens: ["CYP2C19"],
  },
  {
    id: "pgx_cyp2d6",
    symbol: "CYP2D6",
    plainName: "Enzima hepática CYP2D6 (analgésicos fuertes, corazón y ánimo)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Procesa ~25 % de los medicamentos comunes; activa codeína, tramadol y tamoxifeno, y regula metoprolol y antidepresivos.",
    knownExamples: "Codeína, tramadol (Tramal), tamoxifeno, metoprolol, ondansetrón, amitriptilina, venlafaxina, atomoxetina",
    readableBy: "Panel médico con conteo de copias (CNV), Genoma Completo 30x o Lectura Larga HiFi (chip comercial y exoma son CIEGOS a copias/híbridos).",
    scientificSources: "CPIC Nivel A (2018–2026) · FDA Sec. 1 · PharmVar",
    matchTokens: ["CYP2D6", "CYP2D6_DDI_PHENOCONVERSION"],
  },
  {
    id: "pgx_cyp2c9",
    symbol: "CYP2C9",
    plainName: "Enzima hepática CYP2C9 (antiinflamatorios y anticoagulantes)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Limpia antiinflamatorios populares, anticoagulantes clásicos y medicamentos neurológicos; si es lenta suben los sangrados.",
    knownExamples: "Ibuprofeno (Advil), naproxeno (Apronax), celecoxib (Celebrex), meloxicam, warfarina, fenitoína, siponimod",
    readableBy: "Panel médico pan-étnico o Genoma Completo 30x (chip comercial mide *2/*3 pero suele perder alelos africanos *5/*6/*8/*11).",
    scientificSources: "CPIC Nivel A (2017–2020) · FDA Sec. 1",
    matchTokens: ["CYP2C9"],
  },
  {
    id: "pgx_vkorc1",
    symbol: "VKORC1",
    plainName: "Sensibilidad a anticoagulantes clásicos (VKORC1)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Determina la sensibilidad biológica a warfarina/acenocumarol; orienta elegir anticoagulantes modernos o dosis iniciales muy bajas.",
    knownExamples: "Warfarina (Coumadin), acenocumarol (Sintrom)",
    readableBy: "Chip comercial (orientativo → confirmar), Panel médico rápido o Genoma Completo 30x (exoma es ciego a la zona promotora).",
    scientificSources: "CPIC Warfarin · Algoritmo IWPC (NEJM) · FDA Sec. 1",
    matchTokens: ["VKORC1"],
  },
  {
    id: "pgx_slco1b1",
    symbol: "SLCO1B1",
    plainName: "Transportador SLCO1B1 (tolerancia muscular a estatinas)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Introduce las estatinas al hígado; cuando trabaja lento aumenta el riesgo de dolor o daño muscular con simvastatina en dosis altas.",
    knownExamples: "Simvastatina (Zocor), atorvastatina (Lipitor), lovastatina, pitavastatina",
    readableBy: "Chip comercial (orientativo), Panel médico, Exoma o Genoma Completo 30x.",
    scientificSources: "CPIC Statins 2022 · FDA · DPWG",
    matchTokens: ["SLCO1B1"],
  },
  {
    id: "pgx_abcg2",
    symbol: "ABCG2",
    plainName: "Transportador ABCG2 (tolerancia a rosuvastatina)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Regula la absorción y salida de rosuvastatina (muy frecuente en Asia y Latinoamérica); duplica sus niveles en sangre si está reducido.",
    knownExamples: "Rosuvastatina (Crestor)",
    readableBy: "Chip comercial (orientativo), Panel médico, Exoma o Genoma Completo 30x.",
    scientificSources: "CPIC Statins 2022",
    matchTokens: ["ABCG2"],
  },
  {
    id: "pgx_dpyd",
    symbol: "DPYD",
    plainName: "Enzima DPYD (seguridad en quimioterapia 5-FU / capecitabina)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Elimina quimioterapias fluoropirimidinas; su déficit causa toxicidad grave evitable reduciendo dosis o cambiando esquema.",
    knownExamples: "Capecitabina (Xeloda), 5-fluorouracilo (5-FU), tegafur",
    readableBy: "Panel médico pan-étnico (incluyendo HapB3 y c.557A>G) o Genoma Completo 30x (chip casero y exoma son CIEGOS a variantes clave).",
    scientificSources: "CPIC Nivel A · FDA Boxed Warning 2025/2026 · AMP Tier 1",
    matchTokens: ["DPYD"],
  },
  {
    id: "pgx_ugt1a1",
    symbol: "UGT1A1",
    plainName: "Enzima hepática UGT1A1 (irinotecán y bilirrubina)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Elimina irinotecán y bilirrubina natural; previene diarrea grave y bajada severa de defensas en oncología.",
    knownExamples: "Irinotecán (Camptosar), sacituzumab govitecán, belinostat",
    readableBy: "Panel médico o Genoma Completo 30x (chip casero y exoma son CIEGOS a la repetición *28).",
    scientificSources: "DPWG · PMDA Japón · FDA Sec. 1",
    matchTokens: ["UGT1A1"],
  },
  {
    id: "pgx_nudt15_tpmt",
    symbol: "NUDT15 / TPMT",
    plainName: "Enzimas NUDT15 y TPMT (seguridad con azatioprina e inmunosupresores)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 2,
    clinicalSummary:
      "Inactivan tiopurinas usadas en enfermedad de Crohn, lupus o leucemia; su déficit puede provocar una bajada peligrosa de glóbulos blancos.",
    knownExamples: "Azatioprina (Imuran), 6-mercaptopurina, tioguanina",
    readableBy: "Panel médico rápido, Genoma Completo 30x o análisis enzimático en sangre (chip casero es incompleto).",
    scientificSources: "CPIC Nivel A (2025/2026) · FDA Sec. 1",
    matchTokens: ["NUDT15", "TPMT"],
  },
  {
    id: "pgx_hla_skin",
    symbol: "HLA-B*15:02 / HLA-A*31:01 / HLA-B*58:01",
    plainName: "Marcadores inmunológicos HLA (alergias graves en piel por medicamentos)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 3,
    clinicalSummary:
      "Predicen reacciones cutáneas severas potencialmente mortales ante anticonvulsivos aromáticos o alopurinol para la gota.",
    knownExamples: "Carbamazepina (Tegretol), oxcarbazepina, fenitoína, alopurinol (para gota)",
    readableBy: "Tipificación HLA médica (PCR-SSO / NGS) o Genoma Completo 30x con software HLA (chip casero NO es confiable).",
    scientificSources: "CPIC Nivel A · FDA Boxed Warning · ACR 2020",
    matchTokens: ["HLA-B*15:02", "HLA-A*31:01", "HLA-B*58:01"],
  },
  {
    id: "pgx_g6pd",
    symbol: "G6PD",
    plainName: "Enzima G6PD (glóbulos rojos y ajuste de prueba de diabetes)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Evita crisis de anemia por medicamentos oxidativos y habas, y advierte que la hemoglobina glicosilada (HbA1c) puede dar falsamente baja.",
    knownExamples: "Primaquina, tafenoquina, dapsona, rasburicasa, azul de metileno, habas",
    readableBy: "Genoma Completo 30x o actividad enzimática en sangre (indispensable en mujeres heterocigotas).",
    scientificSources: "CPIC G6PD 2022/2023 · FDA Sec. 1",
    matchTokens: ["G6PD"],
  },
  {
    id: "pgx_mtrnr1",
    symbol: "MT-RNR1",
    plainName: "Gen mitocondrial MT-RNR1 (protección del oído frente a antibióticos)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Previene sordera irreversible tras una sola dosis de antibióticos aminoglucósidos (herencia por línea materna).",
    knownExamples: "Gentamicina, amikacina, tobramicina, neomicina (incluyendo gotas óticas)",
    readableBy: "Panel médico mitocondrial o Genoma Completo 30x (un negativo en chip casero NO descarta riesgo).",
    scientificSources: "CPIC Nivel A (2021) · Ensayo PALOH (JAMA Pediatr 2022)",
    matchTokens: ["MT-RNR1"],
  },
  {
    id: "pgx_cyp3a5",
    symbol: "CYP3A5",
    plainName: "Enzima CYP3A5 (dosis de tacrolimus en trasplantes)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Guía la dosis inicial de tacrolimus para evitar rechazo agudo en personas que reciben un trasplante de órgano.",
    knownExamples: "Tacrolimus (Prograf)",
    readableBy: "Panel médico pan-étnico (*3/*6/*7) o Genoma Completo 30x (exoma es ciego a *3).",
    scientificSources: "CPIC Nivel A · FDA Sec. 1",
    matchTokens: ["CYP3A5"],
  },
  {
    id: "pgx_apoe_safety",
    symbol: "APOE (ε4/ε4)",
    plainName: "Gen APOE — Seguridad obligatoria para terapias anti-amiloide",
    level: 1,
    levelLabel: "Nivel 1 · Establecida (condicional)",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Protegido en bóveda en personas sanas; obligatorio antes de evaluar anticuerpos anti-amiloide por alto riesgo de inflamación o sangrado cerebral (ARIA).",
    knownExamples: "Lecanemab, donanemab (especialmente crítico si hay anticoagulación activa)",
    readableBy: "Análisis médico acreditado (qPCR CLIA) o Genoma Completo 30x.",
    scientificSources: "FDA Boxed Warning · Restricción EMA 2025",
    matchTokens: ["APOE"],
  },
  // --- +7 Official Nivel 1 Pharmacogenes outside current v3.1 engine (Expanded Reference Catalog) ---
  {
    id: "pgx_hla_b5701",
    symbol: "HLA-B*57:01",
    plainName: "Marcador HLA-B*57:01 (hipersensibilidad a abacavir)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    clinicalSummary:
      "Prueba obligatoria antes de prescribir el antirretroviral abacavir (VIH) para evitar una reacción de hipersensibilidad potencialmente mortal.",
    knownExamples: "Abacavir (Ziagen, Triumeq, Kivexa)",
    readableBy: "Tipificación HLA médica (PCR-SSO / NGS) o Genoma Completo 30x (no usar chip casero).",
    scientificSources: "CPIC Nivel A · FDA Sec. 1 (obligatorio)",
    matchTokens: ["HLA-B*57:01"],
  },
  {
    id: "pgx_cyp2b6",
    symbol: "CYP2B6",
    plainName: "Enzima hepática CYP2B6 (sertralina y efavirenz)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    clinicalSummary:
      "Incorporada en 2023 junto a CYP2C19 para ajustar dosis de sertralina (antidepresivo muy común) y reducir toxicidad neurológica de efavirenz.",
    knownExamples: "Sertralina (Zoloft), efavirenz",
    readableBy: "Panel médico farmacogenético o Genoma Completo 30x.",
    scientificSources: "CPIC Nivel A (SSRI 2023 & Efavirenz)",
    matchTokens: ["CYP2B6"],
  },
  {
    id: "pgx_nat2",
    symbol: "NAT2",
    plainName: "Enzima NAT2 (hidralazina para presión arterial)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida (nuevo 2025)",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    clinicalSummary:
      "Primera guía CPIC A de NAT2 (fines 2025): en acetiladores lentos aumenta el riesgo de lupus inducido por hidralazina (antihipertensivo).",
    knownExamples: "Hidralazina (nota: para isoniazida aún no es CPIC Nivel A)",
    readableBy: "Panel médico farmacogenético o Genoma Completo 30x.",
    scientificSources: "CPIC Nivel A (2025)",
    matchTokens: ["NAT2"],
  },
  {
    id: "pgx_cyp4f2",
    symbol: "CYP4F2",
    plainName: "Enzima CYP4F2 (modificador fino de dosis de warfarina)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    clinicalSummary:
      "Complementa a VKORC1 y CYP2C9: quienes tienen la variante *3 suelen necesitar ~5–10 % más dosis de warfarina.",
    knownExamples: "Warfarina (Coumadin)",
    readableBy: "Chip comercial (orientativo), Panel médico o Genoma Completo 30x.",
    scientificSources: "CPIC Warfarin 2017",
    matchTokens: ["CYP4F2"],
  },
  {
    id: "pgx_bche",
    symbol: "BCHE",
    plainName: "Enzima butirilcolinesterasa BCHE (anestesia en cirugía)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    clinicalSummary:
      "Su déficit provoca parálisis respiratoria prolongada tras recibir ciertos relajantes musculares en quirófano; avisar permite usar alternativas sin riesgo.",
    knownExamples: "Succinilcolina, mivacurio",
    readableBy: "Panel médico, Genoma Completo 30x o prueba enzimática en sangre.",
    scientificSources: "FDA Sec. 1 · DPWG",
    matchTokens: ["BCHE"],
  },
  {
    id: "pgx_cftr_pgx",
    symbol: "CFTR (moduladores)",
    plainName: "Gen CFTR (elegibilidad para moduladores de fibrosis quística)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    clinicalSummary:
      "Indica qué pacientes con fibrosis quística responden a terapias dirigidas modernas (moduladores de la proteína CFTR).",
    knownExamples: "Ivacaftor, elexacaftor/tezacaftor/ivacaftor (Trikafta)",
    readableBy: "Panel médico CFTR (≥100 variantes) o Genoma Completo 30x.",
    scientificSources: "CPIC Nivel A · FDA Sec. 1",
    matchTokens: ["CFTR"],
  },
  {
    id: "pgx_cyp3a4",
    symbol: "CYP3A4",
    plainName: "Enzima hepática CYP3A4 (antipsicóticos y quetiapina/inmunosupresores)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida (DPWG/FDA)",
    category: "MEDICAMENTOS",
    categoryLabel: "Medicamentos (Farmacogenética)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    clinicalSummary:
      "Procesa un gran número de fármacos; la variante *22 reduce su actividad y requiere ajuste en ciertos antipsicóticos e inmunosupresores según guías europeas DPWG.",
    knownExamples: "Quetiapina, tacrolimus, ciclosporina (además de interacciones con claritromicina/jugo de pomelo)",
    readableBy: "Panel médico farmacogenético o Genoma Completo 30x.",
    scientificSources: "DPWG · FDA Sec. 1",
    matchTokens: ["CYP3A4"],
  },

  // =========================================================================
  // NIVEL 1 — HEREDITARIOS DE ALTO IMPACTO ACMG SF v3.3 (84 genes oficiales)
  // =========================================================================
  {
    id: "acmg_hboc_core",
    symbol: "BRCA1, BRCA2, PALB2",
    plainName: "Cáncer hereditario de mama, ovario, páncreas y próstata (núcleo HBOC)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida (ACMG SF v3.3)",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 3,
    clinicalSummary:
      "Orientan resonancia mamaria temprana, vigilancia especializada, terapias dirigidas (inhibidores PARP) y estudio en cascada familiar (50 %).",
    knownExamples: "Resonancia mamaria anual desde 25–30 años, asesoramiento oncológico",
    readableBy: "Solo Panel médico (+CNV) o Genoma Completo 30x (NUNCA confiar en un chip comercial casero).",
    scientificSources: "ACMG SF v3.3 (2025) · CDC Tier 1 · NCCN",
    matchTokens: ["BRCA1", "BRCA2", "PALB2"],
  },
  {
    id: "acmg_lynch_core",
    symbol: "MLH1, MSH2, MSH6, PMS2",
    plainName: "Síndrome de Lynch (colon, endometrio y puente a inmunoterapia)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida (ACMG SF v3.3)",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 4,
    clinicalSummary:
      "Indican colonoscopías preventivas periódicas desde edades tempranas y, ante tumor activo, inmunoterapia moderna (PD-1) muy eficaz.",
    knownExamples: "Colonoscopía cada 1–2 años, pembrolizumab / nivolumab si tumor dMMR",
    readableBy: "Panel médico (+CNV) o Genoma Completo 30x (PMS2 requiere cuidado por pseudogén).",
    scientificSources: "ACMG SF v3.3 · CDC Tier 1 · NCCN Lynch 2025",
    matchTokens: ["MLH1", "MSH2", "MSH6", "PMS2"],
  },
  {
    id: "acmg_fh_core",
    symbol: "LDLR, APOB, PCSK9",
    plainName: "Hipercolesterolemia Familiar (colesterol LDL heredado muy alto)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida (ACMG SF v3.3)",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 3,
    clinicalSummary:
      "Causa elevación marcada del colesterol malo desde la juventud; tratar temprano con estatinas/ezetimiba/iPCSK9 previene infartos prematuros.",
    knownExamples: "Atorvastatina, rosuvastatina, ezetimiba, evolocumab/alirocumab",
    readableBy: "Panel médico (+CNV) o Genoma Completo 30x + perfil lipídico en sangre.",
    scientificSources: "ACMG SF v3.3 · CDC Tier 1 · ESC/AHA",
    matchTokens: ["LDLR", "APOB", "PCSK9"],
  },
  {
    id: "acmg_anesthesia_core",
    symbol: "RYR1, CACNA1S",
    plainName: "Hipertermia maligna en quirófano (seguridad anestésica)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida (ACMG SF v3.3)",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 2,
    clinicalSummary:
      "Exige usar anestesia intravenosa común (propofol) y prohibir gases anestésicos inhalados y succinilcolina en cualquier cirugía.",
    knownExamples: "Evitar sevoflurano, desflurano, isoflurano y succinilcolina → usar propofol",
    readableBy: "Panel médico o Genoma Completo 30x (chip casero es CIEGO).",
    scientificSources: "ACMG SF v3.3 · CPIC 2019 · MHAUS",
    matchTokens: ["RYR1", "CACNA1S"],
  },
  {
    id: "acmg_hfe_core",
    symbol: "HFE (p.C282Y homocigoto)",
    plainName: "Hemocromatosis hereditaria (acumulación tratable de hierro)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida (ACMG SF v3.3)",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Solo aplica si heredas dos copias de C282Y: vigilar ferritina en sangre previene por completo daño hepático o articular.",
    knownExamples: "Control de ferritina/transferrina, evitar suplementos de hierro y mariscos crudos si sube",
    readableBy: "Chip comercial (orientativo → confirmar), Panel médico o Genoma Completo 30x + análisis de ferritina.",
    scientificSources: "ACMG SF v3.3 · EASL 2022",
    matchTokens: ["HFE"],
  },
  {
    id: "acmg_cardio_core",
    symbol: "MYBPC3, MYH7, KCNQ1, SCN5A, CDH1, TP53",
    plainName: "Núcleo miocardiopatías, arritmias QT largo/Brugada y síndromes oncológicos mayores",
    level: 1,
    levelLabel: "Nivel 1 · Establecida (ACMG SF v3.3)",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 6,
    clinicalSummary:
      "Guían ecocardiogramas/electrocardiogramas periódicos, evitar fármacos que alargan el QT (CredibleMeds) y vigilancia oncológica intensiva.",
    knownExamples: "Control cardiológico, lista de medicamentos seguros para el ritmo cardíaco, RMN preventiva",
    readableBy: "Panel médico cardiológico/oncológico (+CNV) o Genoma Completo 30x.",
    scientificSources: "ACMG SF v3.3 · ClinGen Definitive",
    matchTokens: ["MYBPC3", "MYH7", "KCNQ1", "SCN5A", "CDH1", "TP53"],
  },
  // --- +65 remaining official ACMG SF v3.3 genes (searchable individually!) ---
  {
    id: "acmg_other_cancer_19",
    symbol: "APC, MUTYH, BMPR1A, SMAD4, STK11, PTEN, MEN1, RET, VHL, RB1, WT1, NF2, TSC1, TSC2, SDHB, SDHC, SDHD, SDHAF2, MAX, TMEM127",
    plainName: "Otros 19 genes oficiales de cáncer hereditario, poliposis y síndromes endocrinos",
    level: 1,
    levelLabel: "Nivel 1 · Establecida (ACMG SF v3.3)",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 19,
    clinicalSummary:
      "Incluye poliposis intestinal hereditaria (APC, MUTYH bialélico, Peutz-Jeghers), neoplasias endocrinas múltiples (MEN1, RET), Von Hippel-Lindau (VHL) y paragangliomas.",
    knownExamples: "Endoscopías dirigidas, estudios tiroideos/suprarrenales, derivación a genética clínica",
    readableBy: "Solo Panel médico NGS (+CNV) o Genoma Completo 30x clínico (chip casero NO sirve).",
    scientificSources: "ACMG SF v3.3 (Lee, Miller et al., Genet Med 2025)",
    matchTokens: ["APC", "MUTYH", "PTEN", "RET", "VHL", "MEN1", "STK11", "SDHB"],
  },
  {
    id: "acmg_other_cardio_34",
    symbol: "TNNT2, TNNI3, TPM1, MYL2, MYL3, ACTC1, PRKAG2, LMNA, FLNC, TTN, BAG3, DES, RBM20, TNNC1, PLN, PKP2, DSP, DSC2, DSG2, TMEM43, KCNH2, CALM1, CALM2, CALM3, RYR2, CASQ2, TRDN, FBN1, TGFBR1, TGFBR2, SMAD3, ACTA2, MYH11, COL3A1",
    plainName: "Otros 34 genes oficiales de miocardiopatías, arritmias y aneurismas de aorta",
    level: 1,
    levelLabel: "Nivel 1 · Establecida (ACMG SF v3.3)",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 34,
    clinicalSummary:
      "Previenen muerte súbita cardíaca y rotura aórtica (Marfan FBN1, Loeys-Dietz, Ehlers-Danlos vascular COL3A1, QT largo KCNH2, miocardiopatías TTN/LMNA/PLN añadido en 2025).",
    knownExamples: "Ecocardiograma, resonancia aórtica, betabloqueantes protectores, desfibrilador si indicado",
    readableBy: "Solo Panel cardiológico médico (+CNV) o Genoma Completo 30x clínico.",
    scientificSources: "ACMG SF v3.3 (agosto 2025 — añadió PLN)",
    matchTokens: ["KCNH2", "FBN1", "LMNA", "TTN", "PKP2", "PLN", "RYR2", "COL3A1"],
  },
  {
    id: "acmg_metabolic_misc_12",
    symbol: "GLA, OTC, GAA, BTD, ATP7B, ABCD1, CYP27A1, TTR, RPE65, HNF1A, ACVRL1, ENG",
    plainName: "Otros 12 genes oficiales metabólicos y tratables (Fabry, Wilson, amiloidosis, MODY3)",
    level: 1,
    levelLabel: "Nivel 1 · Establecida (ACMG SF v3.3)",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios de alto impacto (ACMG SF v3.3)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 12,
    clinicalSummary:
      "Enfermedades con tratamiento específico eficaz si se detectan a tiempo: Fabry (GLA), Wilson (ATP7B), Pompe (GAA), adrenoleucodistrofia (ABCD1, v3.3), CYP27A1 (v3.3), amiloidosis TTR, diabetes MODY3 (HNF1A → sulfonilureas), retinopatía RPE65 y HHT (ACVRL1/ENG).",
    knownExamples: "Terapia enzimática, quelantes de cobre, tafamidis (TTR), sulfonilureas en HNF1A",
    readableBy: "Solo Panel médico o Genoma Completo 30x clínico (nunca chip comercial).",
    scientificSources: "ACMG SF v3.3 (2025 — añadió ABCD1 y CYP27A1)",
    matchTokens: ["GLA", "ATP7B", "TTR", "HNF1A", "ABCD1", "CYP27A1", "GAA"],
  },

  // =========================================================================
  // NIVEL 1 — PORTADORES REPRODUCTIVOS (113 genes ACMG Tier 3)
  // =========================================================================
  {
    id: "carrier_acog_core",
    symbol: "CFTR, SMN1, HBB, HBA1/HBA2, FMR1",
    plainName: "Núcleo esencial de portadores para planificación familiar (ACOG / ACMG)",
    level: 1,
    levelLabel: "Nivel 1 · Reproductivo establecido",
    category: "PORTADORES_REPRODUCTIVO",
    categoryLabel: "Portadores (planificación familiar)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 5,
    clinicalSummary:
      "No enferman al portador sano, pero si ambos miembros de la pareja portan la misma condición hay 25 % de riesgo en cada embarazo (fibrosis quística CFTR, atrofia muscular espinal SMN1, talasemias/drepanocitosis HBB/HBA, síndrome X frágil FMR1).",
    knownExamples: "Asesoramiento preconcepcional de pareja",
    readableBy: "Panel médico de portadores + ensayos especiales obligatorios (CNV para SMN1/HBA y TP-PCR para FMR1). Chip casero NO sirve.",
    scientificSources: "ACMG Carrier Screening Tier 3 · ACOG · ACMG CFTR 100-variant (2023)",
    matchTokens: ["CFTR", "SMN1", "HBB", "FMR1"],
  },
  {
    id: "carrier_tier3_expanded",
    symbol: "108 genes restantes ACMG Tier 3 (ej. DMD, F8, F9, CYP21A2, HEXA, GBA1, PAH, GJB2…)",
    plainName: "Panel ampliado pan-étnico de portadores reproductivos (ACMG Tier 3 completo)",
    level: 1,
    levelLabel: "Nivel 1 · Reproductivo establecido",
    category: "PORTADORES_REPRODUCTIVO",
    categoryLabel: "Portadores (planificación familiar)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 108,
    clinicalSummary:
      "Cubre 97 condiciones autosómicas recesivas con frecuencia de portador ≥1/200 en cualquier ancestría + 16 ligadas al cromosoma X (distrofia muscular Duchenne, hemofilia A/B, hiperplasia suprarrenal, Tay-Sachs, Gaucher, fenilcetonuria, sordera GJB2).",
    knownExamples: "Estudio preconcepcional sin sesgo étnico (junto con la pareja)",
    readableBy: "Panel médico pan-étnico de portadores o Genoma Completo 30x con algoritmos específicos (SMN1/CYP21A2/GBA1 requieren métodos dedicados).",
    scientificSources: "ACMG Tier 3 (Gregg et al., Genet Med 2021)",
    matchTokens: ["DMD", "HEXA", "GBA1", "PAH", "GJB2", "CYP21A2"],
  },

  // =========================================================================
  // NIVEL 2 — PUNTAJES DE RIESGO ACUMULADO (PRS: 6 en Cubo + 4 piloto eMERGE IV)
  // =========================================================================
  {
    id: "prs_cad",
    symbol: "CAD (PRS Corazón)",
    plainName: "Riesgo acumulado de enfermedad coronaria (corazón)",
    level: 2,
    levelLabel: "Nivel 2 · Adjunto clínico maduro",
    category: "RIESGO_ACUMULADO_PRS",
    categoryLabel: "Riesgo acumulado (PRS)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Potenciador de riesgo en zonas limítrofes (junto a colesterol, Lipoproteína(a), calcio coronario y PREVENT) para decidir intensidad preventiva y estatinas.",
    knownExamples: "Calibrado con CalPred + ancestría + hábitos (-46 % riesgo relativo)",
    readableBy: "Genoma Completo 30x, Low-Pass WGS o chip comercial imputado (calibración obligatoria por ancestría; exoma NO sirve).",
    scientificSources: "Consenso ESC 2025 · Guías ACC/AHA 2026 · Khera NEJM",
    matchTokens: ["CAD"],
  },
  {
    id: "prs_breast",
    symbol: "BREAST (PRS Mama)",
    plainName: "Riesgo acumulado de cáncer de mama (integrado tipo CanRisk/WISDOM)",
    level: 2,
    levelLabel: "Nivel 2 · Adjunto clínico maduro",
    category: "RIESGO_ACUMULADO_PRS",
    categoryLabel: "Riesgo acumulado (PRS)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Combinado con edad, densidad mamaria e historia familiar ayuda a personalizar la frecuencia y tipo de imagen mamaria (nunca sustituye secuenciar BRCA1/2).",
    knownExamples: "Mamografía digital / ecografía / resonancia según umbral de riesgo",
    readableBy: "Genoma Completo 30x o chip imputado calibrado por ancestría (exoma NO sirve).",
    scientificSources: "Ensayo WISDOM 1.0 (JAMA dic. 2025) · CanRisk / BOADICEA v7",
    matchTokens: ["BREAST"],
  },
  {
    id: "prs_prostate",
    symbol: "PROSTATE_BARCODE1",
    plainName: "Riesgo acumulado de cáncer de próstata (protocolo BARCODE1)",
    level: 2,
    levelLabel: "Nivel 2 · Ventana validada estricta",
    category: "RIESGO_ACUMULADO_PRS",
    categoryLabel: "Riesgo acumulado (PRS)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "En varones de 55–69 años con ancestría europea (≥80 %) en percentil ≥90 orienta PSA + resonancia multiparamétrica; fuera de esa ventana el Cubo lo bloquea para evitar sobrediagnóstico.",
    knownExamples: "PSA + resonancia prostática dirigida en ventana validada",
    readableBy: "Genoma Completo 30x o chip imputado (requiere PRS multi-ancestría fuera de población europea).",
    scientificSources: "Ensayo BARCODE1 (NEJM abr. 2025) · Chen Nat Genet 2023",
    matchTokens: ["PROSTATE_BARCODE1"],
  },
  {
    id: "prs_t2d_ckd_af",
    symbol: "T2D, CKD, AF (PRS metabólico / renal / arritmia)",
    plainName: "Riesgos acumulados de diabetes tipo 2, riñón (CKD) y fibrilación auricular",
    level: 2,
    levelLabel: "Nivel 2 · Piloto clínico (eMERGE IV)",
    category: "RIESGO_ACUMULADO_PRS",
    categoryLabel: "Riesgo acumulado (PRS)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 3,
    clinicalSummary:
      "Apoyan intensificar hábitos tempranos comprobados (baja de 5–7 % de peso reduce 58 % la diabetes) y tamizaje oportuno de glucosa, albúmina en orina o ritmo cardíaco.",
    knownExamples: "Glucosa/curva de glucosa, albúmina en orina (UACR), control de presión arterial y ECG",
    readableBy: "Genoma Completo 30x o chip imputado calibrado con banda de incertidumbre CalPred.",
    scientificSources: "Red eMERGE IV (Nat Med 2024 / AJHG 2026) · DPP NEJM",
    matchTokens: ["T2D", "CKD", "AF"],
  },
  {
    id: "prs_emerge_other_4",
    symbol: "Asma, Hipercolesterolemia poligénica, Obesidad (IMC), Diabetes tipo 1 (+ Colon en modelado)",
    plainName: "Otros 4 puntajes de riesgo piloto del consorcio eMERGE IV",
    level: 2,
    levelLabel: "Nivel 2 · Implementación piloto",
    category: "RIESGO_ACUMULADO_PRS",
    categoryLabel: "Riesgo acumulado (PRS)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 4,
    clinicalSummary:
      "Seleccionados en la red clínica eMERGE IV (23.840 participantes) junto a historia clínica; el cáncer colorrectal tiene modelos prometedores pero aún espera validación multi-ancestría.",
    knownExamples: "Apoyo preventivo en sistemas de salud (no diagnósticos)",
    readableBy: "Genoma Completo 30x o Low-Pass WGS multi-ancestría.",
    scientificSources: "eMERGE IV (Nat Med 2024; AJHG 2026)",
    matchTokens: ["ASTHMA", "T1D", "OBESITY", "CRC"],
  },

  // =========================================================================
  // NIVEL 2 — MODIFICADORES ETIOLÓGICOS Y CARACTERÍSTICAS PRÁCTICAS (7 variables)
  // =========================================================================
  {
    id: "mod_f5_f2",
    symbol: "F5 Leiden / F2 G20210A",
    plainName: "Factor V Leiden y Protrombina (coágulos ante estrógenos)",
    level: 2,
    levelLabel: "Nivel 2 · Condicionado a exposición",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Modificadores y hábitos prácticos",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 2,
    clinicalSummary:
      "Solo se activa si usas o planeas anticonceptivos con estrógenos o terapia hormonal oral (multiplica ~35× el riesgo de trombosis); sin hormonas no requiere tratamiento.",
    knownExamples: "Preferir DIU o métodos de solo progestágeno sin estrógenos",
    readableBy: "Chip comercial (alta concordancia → confirmar por PCR médica), Panel médico o Genoma Completo 30x.",
    scientificSources: "CDC MEC Categoría 4 · ASH Thrombophilia 2023 · DPWG",
    matchTokens: ["F5", "F2"],
  },
  {
    id: "mod_apol1",
    symbol: "APOL1 (G1/G2 + modificador protector p.N264K)",
    plainName: "Perfil renal APOL1 (protección frente a presión alta y AINEs)",
    level: 2,
    levelLabel: "Nivel 2 · Modificador etiológico",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Modificadores y hábitos prácticos",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Explica mayor vulnerabilidad renal en ancestría africana/afrolatina (neutralizada si coexiste p.N264K); orienta evitar ibuprofeno/naproxeno, controlar presión y medir albúmina en orina.",
    knownExamples: "Evitar antiinflamatorios de venta libre, control anual de orina y presión <120/80",
    readableBy: "Panel renal médico o Genoma Completo 30x (chip casero suele ser CIEGO a G2 y p.N264K).",
    scientificSources: "GUARDD-US 2026 · Hung JASN 2023 (rescate p.N264K)",
    matchTokens: ["APOL1"],
  },
  {
    id: "mod_6q25",
    symbol: "6q25 (rs140068132)",
    plainName: "Variante protectora mamaria 6q25 (enriquecida en Latinoamérica)",
    level: 2,
    levelLabel: "Nivel 2 · Modificador de riesgo",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Modificadores y hábitos prácticos",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Reduce ~37 % por copia el riesgo estimado de cáncer de mama en mujeres con ancestría indígena americana/latinoamericana (se integra en el cálculo calibrado de mama).",
    knownExamples: "Ajuste fino de riesgo mamario (nunca elimina mamografías de rutina)",
    readableBy: "Chip comercial o Genoma Completo 30x.",
    scientificSources: "Fejerman et al., Nature Communications 2014",
    matchTokens: ["6Q25_RS140068132"],
  },
  {
    id: "mod_aldh2_adh1b",
    symbol: "ALDH2 (rs671) / ADH1B (rs1229984)",
    plainName: "Metabolismo del alcohol y prevención de cáncer de esófago",
    level: 2,
    levelLabel: "Nivel 2 · Hábito preventivo real",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Modificadores y hábitos prácticos",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 2,
    clinicalSummary:
      "Portadores de ALDH2*2 acumulan acetaldehído (carcinógeno) al beber alcohol, multiplicando el riesgo de cáncer de esófago; también alerta menor efecto de nitroglicerina sublingual.",
    knownExamples: "Evitar alcohol y jamás usar antihistamínicos/famotidina para tapar el rubor facial",
    readableBy: "Chip comercial (orientativo), Panel médico o Genoma Completo 30x.",
    scientificSources: "China Kadoorie Biobank · Brooks PLoS Med",
    matchTokens: ["ALDH2", "ADH1B"],
  },
  {
    id: "mod_lct",
    symbol: "LCT / MCM6",
    plainName: "Persistencia de lactasa (tolerancia digestiva a la lactosa)",
    level: 2,
    levelLabel: "Nivel 2 · Ayuda dietética benigna",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Modificadores y hábitos prácticos",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 1,
    clinicalSummary:
      "Rasgo benigno útil para aliviar hinchazón eligiendo yogur, quesos curados o leche sin lactosa sin perder calcio (no es una alergia).",
    knownExamples: "Lácteos fermentados, leche deslactosada o lactasa manteniendo calcio",
    readableBy: "Genoma Completo 30x (ojo: chips que solo miden rs4988235 dan falsos negativos en ancestría africana, árabe o mestiza).",
    scientificSources: "Misselwitz et al., Gut 2019",
    matchTokens: ["LCT"],
  },
  {
    id: "mod_hla_dq_celiac",
    symbol: "HLA-DQ2 / HLA-DQ8",
    plainName: "Descarte genético de enfermedad celíaca (alto valor negativo)",
    level: 2,
    levelLabel: "Nivel 2 · Solo para descartar",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Modificadores y hábitos prácticos",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    clinicalSummary:
      "La ausencia de HLA-DQ2 y HLA-DQ8 descarta celiaquía con >99 % de certeza. En cambio, dar positivo es muy común en personas sanas (~30–40 % de la población) y JAMÁS justifica dejar el gluten sin análisis de sangre (tTG-IgA) ni médico.",
    knownExamples: "Descarte en casos dudosos; nunca dieta sin gluten solo por ADN",
    readableBy: "Tipificación HLA médica (chips con 2 tag-SNPs pierden DQ2.2 y fallan fuera de Europa).",
    scientificSources: "Guías ACG Celiac Disease 2023",
    matchTokens: ["HLA-DQ2", "HLA-DQ8"],
  },

  // =========================================================================
  // NIVEL 3 — EVIDENCIA MODERADA O DEBATIDA (7 variables)
  // =========================================================================
  {
    id: "mod_penetrance_5",
    symbol: "ATM, CHEK2, BARD1, RAD51C, RAD51D",
    plainName: "Genes de cáncer de penetrancia moderada (mama, ovario, colon o páncreas)",
    level: 3,
    levelLabel: "Nivel 3 · Moderada (contexto familiar)",
    category: "HEREDITARIO_ACMG",
    categoryLabel: "Hereditarios (penetrancia moderada)",
    engineStatus: "ACTIVO_EN_MOTOR_V31",
    variableCount: 5,
    clinicalSummary:
      "Excluidos de ACMG SF v3.3 asintomático pero clínicamente útiles integrados con CanRisk, historia familiar y pleiotropía (páncreas en ATM, colon en CHEK2, ovario en RAD51C/D).",
    knownExamples: "Personalización de imágenes y consejería familiar con genetista",
    readableBy: "Solo Panel médico (+CNV) o Genoma Completo 30x (chip casero NO sirve).",
    scientificSources: "NCCN 2025 · CanRisk / BOADICEA v7",
    matchTokens: ["ATM", "CHEK2", "BARD1", "RAD51C", "RAD51D"],
  },
  {
    id: "debated_mc1r",
    symbol: "MC1R",
    plainName: "Sensibilidad solar y riesgo de melanoma (MC1R)",
    level: 3,
    levelLabel: "Nivel 3 · Evidencia debatida",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Modificadores y hábitos prácticos",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    clinicalSummary:
      "Indica sensibilidad a rayos UV incluso en personas no pelirrojas; en ensayos clínicos redujo quemaduras autorreportadas (-28 %), aunque el desenlace objetivo con dosímetro UV fue nulo.",
    knownExamples: "Protector solar, sombra y chequeo dermatológico (útiles para todos igual)",
    readableBy: "Genoma Completo 30x o secuenciación dirigida.",
    scientificSources: "Cust et al., RCT Australia 2022–2024",
    matchTokens: ["MC1R"],
  },
  {
    id: "debated_cyp1a2",
    symbol: "CYP1A2 (rs762551)",
    plainName: "Velocidad de eliminación de cafeína (CYP1A2)",
    level: 3,
    levelLabel: "Nivel 3 · Evidencia debatida",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Modificadores y hábitos prácticos",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 1,
    clinicalSummary:
      "Farmacocinética real (rápido vs. lento), pero UK Biobank (347.000 personas) no confirmó mayor riesgo cardíaco y en deporte el consenso sigue prefiriendo observar tu propia tolerancia.",
    knownExamples: "Café, mate, té, bebidas energizantes",
    readableBy: "Chip comercial o Genoma Completo 30x (no justifica pedir un examen solo por esto).",
    scientificSources: "Zhou & Hyppönen AJCN 2019 (UK Biobank) · Barreto MSSE 2024",
    matchTokens: ["CYP1A2"],
  },

  // =========================================================================
  // NIVEL 4 — BIOLOGÍA REAL, SOLO DESCRIPTIVO / NO ACCIONABLE (6 ejemplos)
  // =========================================================================
  {
    id: "desc_traits_5",
    symbol: "HERC2/OCA2, ABCC11, TAS2R38, OR6A2, OR2M7",
    plainName: "Rasgos descriptivos reales (ojos, cerumen/olor, sabor amargo, cilantro, espárragos)",
    level: 4,
    levelLabel: "Nivel 4 · Solo curiosidad (no clínico)",
    category: "HABITOS_Y_MODIFICADORES",
    categoryLabel: "Solo descriptivos (no médicos)",
    engineStatus: "REFERENCIA_AMPLIADA",
    variableCount: 5,
    clinicalSummary:
      "Genética científicamente real y bien replicada, pero con cero implicancia médica, preventiva o terapéutica.",
    knownExamples: "Color de ojos, tipo de cerumen, sabor jabonoso del cilantro",
    readableBy: "Chip comercial o Genoma Completo 30x (solo entretenimiento educativo).",
    scientificSources: "GWAS replicados (sin guías clínicas)",
    matchTokens: ["HERC2", "ABCC11", "TAS2R38", "OR6A2"],
  },
  {
    id: "desc_abo_dtc",
    symbol: "ABO / RHD en chip comercial",
    plainName: "Inferencia de grupo sanguíneo desde prueba casera",
    level: 4,
    levelLabel: "Nivel 4 · NO apto para clínica",
    category: "DESCARTADOS_SIN_VALIDEZ",
    categoryLabel: "Filtrados / No usar clínicamente",
    engineStatus: "FILTRADO_AUTOMATICAMENTE",
    variableCount: 1,
    clinicalSummary:
      "Los chips caseros fallan en deleciones estructurales de RhD y variantes raras; JAMÁS reemplaza el análisis de sangre de grupo y factor antes de una transfusión o embarazo.",
    knownExamples: "Siempre usar serología de banco de sangre",
    readableBy: "No usar ADN comercial para grupo sanguíneo clínico.",
    scientificSources: "AABB / Consensos de Medicina Transfusional",
    matchTokens: ["ABO_RHD_DTC"],
  },

  // =========================================================================
  // NIVEL 5 — EXPLÍCITAMENTE REFUTADO / MARKETING (17 marcadores filtrados en Cubo v3.1)
  // =========================================================================
  {
    id: "noise_mthfr",
    symbol: "MTHFR (C677T / A1298C)",
    plainName: "Gen MTHFR (refutado para trombosis, embarazo y suplementos especiales)",
    level: 5,
    levelLabel: "Nivel 5 · Refutado (NO usar)",
    category: "DESCARTADOS_SIN_VALIDEZ",
    categoryLabel: "Descartados sin validez clínica",
    engineStatus: "FILTRADO_AUTOMATICAMENTE",
    variableCount: 1,
    clinicalSummary:
      "Las sociedades de genética y obstetricia recomiendan explícitamente NO testearlo: el ácido fólico común funciona normalmente incluso en personas TT. Si hubiera duda clínica real se mide homocisteína en sangre.",
    knownExamples: "No gastar en 'metilfolato por ADN' ni repetir pruebas genéticas",
    readableBy: "No requiere pruebas genéticas (descartado automáticamente por el Cubo).",
    scientificSources: "ACMG · ACOG · CDC · Choosing Wisely",
    matchTokens: ["MTHFR"],
  },
  {
    id: "noise_sport_diet",
    symbol: "ACTN3, ACE, Dietas por ADN, Vitamina D (GC/CYP2R1)",
    plainName: "Genómica deportiva, dietas por ADN y paneles genéticos de vitaminas",
    level: 5,
    levelLabel: "Nivel 5 · Refutado (NO usar)",
    category: "DESCARTADOS_SIN_VALIDEZ",
    categoryLabel: "Descartados sin validez clínica",
    engineStatus: "FILTRADO_AUTOMATICAMENTE",
    variableCount: 4,
    clinicalSummary:
      "Refutados por ensayos clínicos (DIETFITS JAMA, Food4Me) y consensos deportivos internacionales (COI/AIS/FIMS). Para vitaminas, un análisis de sangre barato siempre supera al ADN.",
    knownExamples: "No elegir dietas bajas en grasas/carbohidratos ni rutinas deportivas según ADN",
    readableBy: "Descartados automáticamente (nunca repetir ADN).",
    scientificSources: "DIETFITS (JAMA 2018) · Food4Me · Consenso FIMS / AIS / BJSM",
    matchTokens: ["ACTN3", "ACE", "NUTRIGENETICS_MACROS", "VITD_GC_CYP2R1"],
  },
  {
    id: "noise_pgx_c",
    symbol: "SLC6A4, HTR2A, COMT, OPRM1, ADRB1, ADRB2, GRK4, GRK5",
    plainName: "8 marcadores de medicamentos vendidos en paneles comerciales pero clasificados CPIC Nivel C",
    level: 5,
    levelLabel: "Nivel 5 · Sin evidencia accionable",
    category: "DESCARTADOS_SIN_VALIDEZ",
    categoryLabel: "Descartados sin validez clínica",
    engineStatus: "FILTRADO_AUTOMATICAMENTE",
    variableCount: 8,
    clinicalSummary:
      "Clasificados oficialmente como Nivel C (sin respaldo para guiar recetas) en antidepresivos, opioides o betabloqueantes distintos de metoprolol.",
    knownExamples: "No cambiar antidepresivos, analgésicos ni fármacos de presión por estos genes",
    readableBy: "Descartados automáticamente por el Cubo para evitar cambios de receta sin sustento.",
    scientificSources: "CPIC Nivel C (2023–2024) · FDA",
    matchTokens: ["SLC6A4", "HTR2A", "COMT", "OPRM1", "ADRB1", "ADRB2", "GRK4", "GRK5"],
  },
  {
    id: "noise_prs_psych",
    symbol: "PRS Depresión (MDD), PRS Esquizofrenia (SCZ), PRS Alzheimer (no-APOE) y PGT-P",
    plainName: "Puntajes poligénicos psiquiátricos, Alzheimer no-APOE y selección embrionaria PGT-P",
    level: 5,
    levelLabel: "Nivel 5 · Rechazado en clínica",
    category: "DESCARTADOS_SIN_VALIDEZ",
    categoryLabel: "Descartados sin validez clínica",
    engineStatus: "FILTRADO_AUTOMATICAMENTE",
    variableCount: 3,
    clinicalSummary:
      "Poder predictivo individual bajísimo y riesgo de ansiedad o estigma sin beneficio; la selección de embriones por PRS (PGT-P) está expresamente rechazada por ACMG e ISPG.",
    knownExamples: "Solo uso en investigación científica, nunca para diagnóstico personal",
    readableBy: "Suprimidos automáticamente antes de mostrar resultados.",
    scientificSources: "ISPG · ACMG Statement 2024",
    matchTokens: ["PRS_MDD", "PRS_SCZ", "PRS_AD_NON_APOE"],
  },
];
