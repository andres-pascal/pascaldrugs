/**
 * Clean-Room CPIC (CC0) Client-Side Diplotype & Pharmacogene Reference Helper.
 *
 * Strictly 0% PHI · Strictly No-SaMD:
 * - Static bibliographic lookup tables derived from public-domain CPIC (CC0),
 *   FDA Table of Pharmacogenetic Associations (Public Domain), and AEMPS MUH 16/2024 (RISP).
 * - Unknown alleles ALWAYS return null (never silently default to NM).
 * - Always subordinate to the validated laboratory report and clinician judgment.
 */

import type { PgxSourceContext, PhenotypeCode } from "./types";

export interface ClientDiplotypeResolution {
  gene: string;
  normalizedDiplotype: string;
  phenotype: PhenotypeCode;
  activityScore: number | null;
  citationEs: string;
}

export interface SupportedPgxGeneMeta {
  gene: string;
  shortRoleEs: string;
  shortRoleEn: string;
  shortRolePt: string;
  validPhenotypes: PhenotypeCode[];
  exampleDiplotypes: string[];
  isBinaryCarrier?: boolean;
  exampleDrugsKeywords: string[];
}

export interface NonActionableGeneNotice {
  gene: string;
  reasonEs: string;
  reasonEn: string;
  reasonPt: string;
}

const GENE_ALIASES: Record<string, string> = {
  "HLA-B*5701": "HLA-B*57:01",
  "HLAB*57:01": "HLA-B*57:01",
  HLAB5701: "HLA-B*57:01",
  "HLA-B5701": "HLA-B*57:01",
  "HLA-B*5801": "HLA-B*58:01",
  "HLAB*58:01": "HLA-B*58:01",
  HLAB5801: "HLA-B*58:01",
  "HLA-B5801": "HLA-B*58:01",
  "HLA-B*1502": "HLA-B*15:02",
  "HLAB*15:02": "HLA-B*15:02",
  HLAB1502: "HLA-B*15:02",
  "HLA-B1502": "HLA-B*15:02",
  "HLA-A*3101": "HLA-A*31:01",
  "HLAA*31:01": "HLA-A*31:01",
  HLAA3101: "HLA-A*31:01",
  "HLA-A3101": "HLA-A*31:01",
  OATP1B1: "SLCO1B1",
  "SLCO1B1/OATP1B1": "SLCO1B1",
  BCRP: "ABCG2",
  "ABCG2/BCRP": "ABCG2",
  DPD: "DPYD",
  MTRNR1: "MT-RNR1",
  MT_RNR1: "MT-RNR1",
  "FACTOR V": "F5",
  "FACTOR V LEIDEN": "F5",
  "F5 LEIDEN": "F5",
  FVL: "F5",
};

export const SUPPORTED_PGX_GENES_META: SupportedPgxGeneMeta[] = [
  {
    gene: "CYP2C19",
    shortRoleEs: "Clopidogrel, omeprazol/IBP, citalopram, escitalopram, sertralina, voriconazol",
    shortRoleEn: "Clopidogrel, PPIs (omeprazole), citalopram, escitalopram, sertraline, voriconazole",
    shortRolePt: "Clopidogrel, IBP (omeprazol), citalopram, escitalopram, sertralina, voriconazol",
    validPhenotypes: ["PM", "IM", "NM", "RM", "UM"],
    exampleDiplotypes: ["*1/*1", "*1/*2", "*2/*2", "*1/*17", "*17/*17"],
    exampleDrugsKeywords: ["clopidogrel", "plavix", "omeprazol", "esomeprazol", "lansoprazol", "pantoprazol", "citalopram", "escitalopram", "sertralin", "amitriptilin", "voriconazol", "clobazam", "abrocitinib", "cilostazol", "brivaracetam", "dexlansoprazol"],
  },
  {
    gene: "CYP2D6",
    shortRoleEs: "Codeína, tramadol, tamoxifeno, metoprolol, antidepresivos, antipsicóticos, atomoxetina",
    shortRoleEn: "Codeine, tramadol, tamoxifen, metoprolol, antidepressants, antipsychotics, atomoxetine",
    shortRolePt: "Codeína, tramadol, tamoxifeno, metoprolol, antidepressivos, antipsicóticos, atomoxetina",
    validPhenotypes: ["PM", "IM", "NM", "UM"],
    exampleDiplotypes: ["*1/*1", "*1/*4", "*4/*4", "*1/*10", "*1x2/*1"],
    exampleDrugsKeywords: ["codein", "tramadol", "tamoxifen", "metoprolol", "paroxetin", "fluoxetin", "venlafaxin", "amitriptilin", "nortriptilin", "risperidon", "aripiprazol", "haloperidol", "clozapin", "atomoxetin", "ondansetron", "flecainid", "propafenon", "vortioxetin", "brexpiprazol", "pimozid", "eliglustat", "tetrabenazin", "valbenazin", "pitolisant", "metoclopramid", "fluvoxamin"],
  },
  {
    gene: "CYP2C9",
    shortRoleEs: "Warfarina, acenocumarol, fenitoína, siponimod, celecoxib/meloxicam/ibuprofeno",
    shortRoleEn: "Warfarin, acenocoumarol, phenytoin, siponimod, celecoxib/meloxicam/ibuprofen",
    shortRolePt: "Varfarina, acenocumarol, fenitoína, siponimode, celecoxibe/meloxicam/ibuprofeno",
    validPhenotypes: ["PM", "IM", "NM"],
    exampleDiplotypes: ["*1/*1", "*1/*2", "*1/*3", "*2/*3", "*3/*3"],
    exampleDrugsKeywords: ["warfarin", "varfarin", "acenocumarol", "sintrom", "fenprocoum", "phenprocoum", "fenitoin", "phenytoin", "siponimod", "celecoxib", "meloxicam", "piroxicam", "tenoxicam", "flurbiprofen", "ibuprofen", "fluvastatin"],
  },
  {
    gene: "SLCO1B1",
    shortRoleEs: "Estatinas (simvastatina, atorvastatina, rosuvastatina, pravastatina, fluvastatina)",
    shortRoleEn: "Statins (simvastatin, atorvastatin, rosuvastatin, pravastatin, fluvastatin)",
    shortRolePt: "Estatinas (sinvastatina, atorvastatina, rosuvastatina, pravastatina, fluvastatina)",
    validPhenotypes: ["PM", "IM", "NM"],
    exampleDiplotypes: ["*1/*1", "*1/*5", "*5/*5", "*1/*15", "rs4149056 T/C"],
    exampleDrugsKeywords: ["simvastatin", "sinvastatin", "atorvastatin", "rosuvastatin", "pravastatin", "pitavastatin", "fluvastatin", "lovastatin"],
  },
  {
    gene: "ABCG2",
    shortRoleEs: "Rosuvastatina (transporte BCRP y riesgo de miopatía)",
    shortRoleEn: "Rosuvastatin (BCRP efflux transporter & myopathy risk)",
    shortRolePt: "Rosuvastatina (transportador BCRP e risco de miopatia)",
    validPhenotypes: ["PM", "IM", "NM"],
    exampleDiplotypes: ["rs2231142 C/C", "rs2231142 C/A", "rs2231142 A/A"],
    exampleDrugsKeywords: ["rosuvastatin"],
  },
  {
    gene: "VKORC1",
    shortRoleEs: "Sensibilidad a warfarina, acenocumarol y fenprocumón",
    shortRoleEn: "Warfarin, acenocoumarol & phenprocoumon sensitivity",
    shortRolePt: "Sensibilidade a varfarina, acenocumarol e femprocumona",
    validPhenotypes: ["HIGH", "IM", "NM"],
    exampleDiplotypes: ["-1639G>A G/G", "-1639G>A G/A", "-1639G>A A/A"],
    exampleDrugsKeywords: ["warfarin", "varfarin", "acenocumarol", "sintrom", "phenprocoum"],
  },
  {
    gene: "CYP4F2",
    shortRoleEs: "Requerimiento complementario de dosis de warfarina",
    shortRoleEn: "Complementary warfarin dose requirement modifier",
    shortRolePt: "Modulador complementar de dose de varfarina",
    validPhenotypes: ["NM", "RM"],
    exampleDiplotypes: ["*1/*1", "*1/*3", "*3/*3"],
    exampleDrugsKeywords: ["warfarin", "varfarin"],
  },
  {
    gene: "HLA-B*57:01",
    shortRoleEs: "Abacavir (hipersensibilidad grave) y flucloxacilina",
    shortRoleEn: "Abacavir (severe hypersensitivity) & flucloxacillin",
    shortRolePt: "Abacavir (hipersensibilidade grave) e flucloxacilina",
    validPhenotypes: ["POS", "NEG"],
    exampleDiplotypes: ["Positivo", "Negativo"],
    isBinaryCarrier: true,
    exampleDrugsKeywords: ["abacavir", "triumeq", "kivexa", "epzicom", "flucloxacilin"],
  },
  {
    gene: "HLA-B*58:01",
    shortRoleEs: "Alopurinol (reacciones cutáneas graves SJS/TEN/DRESS)",
    shortRoleEn: "Allopurinol (severe cutaneous reactions SJS/TEN/DRESS)",
    shortRolePt: "Alopurinol (reações cutâneas graves SJS/TEN/DRESS)",
    validPhenotypes: ["POS", "NEG"],
    exampleDiplotypes: ["Positivo", "Negativo"],
    isBinaryCarrier: true,
    exampleDrugsKeywords: ["alopurinol", "allopurinol"],
  },
  {
    gene: "HLA-B*15:02",
    shortRoleEs: "Carbamazepina, oxcarbazepina, eslicarbazepina, fenitoína, lamotrigina",
    shortRoleEn: "Carbamazepine, oxcarbazepine, eslicarbazepine, phenytoin, lamotrigine",
    shortRolePt: "Carbamazepina, oxcarbazepina, eslicarbazepina, fenitoína, lamotrigina",
    validPhenotypes: ["POS", "NEG"],
    exampleDiplotypes: ["Positivo", "Negativo"],
    isBinaryCarrier: true,
    exampleDrugsKeywords: ["carbamazepin", "tegretol", "oxcarbazepin", "trileptal", "eslicarbazepin", "fenitoin", "phenytoin", "lamotrigin"],
  },
  {
    gene: "HLA-A*31:01",
    shortRoleEs: "Carbamazepina (riesgo de DRESS y reacciones cutáneas)",
    shortRoleEn: "Carbamazepine (DRESS & cutaneous reaction risk)",
    shortRolePt: "Carbamazepina (risco de DRESS e reações cutâneas)",
    validPhenotypes: ["POS", "NEG"],
    exampleDiplotypes: ["Positivo", "Negativo"],
    isBinaryCarrier: true,
    exampleDrugsKeywords: ["carbamazepin", "tegretol"],
  },
  {
    gene: "DPYD",
    shortRoleEs: "Capecitabina, 5-fluorouracilo y flucitosina (toxicidad hematológica grave)",
    shortRoleEn: "Capecitabine, 5-fluorouracil & flucytosine (severe hematologic toxicity)",
    shortRolePt: "Capecitabina, 5-fluorouracila e flucitosina (toxicidade hematológica grave)",
    validPhenotypes: ["PM", "IM", "NM"],
    exampleDiplotypes: ["*1/*1", "*1/*2A", "*1/HapB3", "*2A/*2A"],
    exampleDrugsKeywords: ["capecitabin", "xeloda", "fluorouracil", "5-fu", "flucitosin", "flucytosin"],
  },
  {
    gene: "TPMT",
    shortRoleEs: "Azatioprina, 6-mercaptopurina y tioguanina (mielotoxicidad)",
    shortRoleEn: "Azathioprine, 6-mercaptopurine & thioguanine (myelosuppression)",
    shortRolePt: "Azatioprina, 6-mercaptopurina e tioguanina (mielotoxicidade)",
    validPhenotypes: ["PM", "IM", "NM"],
    exampleDiplotypes: ["*1/*1", "*1/*3A", "*3A/*3A", "*1/*3C"],
    exampleDrugsKeywords: ["azatioprin", "azathioprin", "imuran", "mercaptopurin", "tioguanin", "thioguanin"],
  },
  {
    gene: "NUDT15",
    shortRoleEs: "Azatioprina, 6-mercaptopurina y tioguanina (crítico en LATAM y Asia)",
    shortRoleEn: "Azathioprine, 6-mercaptopurine & thioguanine (key in LATAM & Asian ancestry)",
    shortRolePt: "Azatioprina, 6-mercaptopurina e tioguanina (chave na América Latina e Ásia)",
    validPhenotypes: ["PM", "IM", "NM"],
    exampleDiplotypes: ["*1/*1", "*1/*3", "*3/*3"],
    exampleDrugsKeywords: ["azatioprin", "azathioprin", "imuran", "mercaptopurin", "tioguanin", "thioguanin"],
  },
  {
    gene: "UGT1A1",
    shortRoleEs: "Irinotecán y atazanavir (bilirrubina / neutropenia)",
    shortRoleEn: "Irinotecan & atazanavir (hyperbilirubinemia / neutropenia)",
    shortRolePt: "Irinotecano e atazanavir (hiperbilirrubinemia / neutropenia)",
    validPhenotypes: ["PM", "IM", "NM"],
    exampleDiplotypes: ["*1/*1", "*1/*28", "*28/*28", "*6/*6"],
    exampleDrugsKeywords: ["irinotecan", "atazanavir"],
  },
  {
    gene: "CYP3A5",
    shortRoleEs: "Tacrolimus (expresores requieren mayor dosis inicial con control C0)",
    shortRoleEn: "Tacrolimus (expressers need higher starting dose guided by C0 trough)",
    shortRolePt: "Tacrolimo (expressores exigem maior dose inicial guiada por nível C0)",
    validPhenotypes: ["PM", "IM", "NM"],
    exampleDiplotypes: ["*3/*3", "*1/*3", "*1/*1"],
    exampleDrugsKeywords: ["tacrolimus", "tacrolimo", "prograf", "advagraf"],
  },
  {
    gene: "CYP2B6",
    shortRoleEs: "Efavirenz y sertralina",
    shortRoleEn: "Efavirenz & sertraline",
    shortRolePt: "Efavirenz e sertralina",
    validPhenotypes: ["PM", "IM", "NM", "RM", "UM"],
    exampleDiplotypes: ["*1/*1", "*1/*6", "*6/*6"],
    exampleDrugsKeywords: ["efavirenz", "atripla", "sertralin"],
  },
  {
    gene: "G6PD",
    shortRoleEs: "Primaquina, tafenoquina, dapsona, rasburicasa, azul de metileno, fenazopiridina",
    shortRoleEn: "Primaquine, tafenoquine, dapsone, rasburicase, methylene blue, phenazopyridine",
    shortRolePt: "Primaquina, tafenoquina, dapsona, rasburicase, azul de metileno, fenazopiridina",
    validPhenotypes: ["PM", "IM", "NM"],
    exampleDiplotypes: ["Normal", "Deficiente (<30%)", "Intermedio"],
    exampleDrugsKeywords: ["primaquin", "tafenoquin", "dapson", "rasburicas", "azul de metileno", "methylthioninium", "fenazopiridin", "phenazopyridin", "nitrofurantoin"],
  },
  {
    gene: "MT-RNR1",
    shortRoleEs: "Aminoglucósidos sistémicos (gentamicina, amikacina, tobramicina, estreptomicina)",
    shortRoleEn: "Systemic aminoglycosides (gentamicin, amikacin, tobramycin, streptomycin)",
    shortRolePt: "Aminoglicosídeos sistêmicos (gentamicina, amicacina, tobramicina, estreptomicina)",
    validPhenotypes: ["POS", "NEG"],
    exampleDiplotypes: ["m.1555A>G Positivo", "Negativo"],
    isBinaryCarrier: true,
    exampleDrugsKeywords: ["gentamicin", "amikacin", "amicacin", "tobramicin", "estreptomicin", "streptomycin", "neomicin", "neomycin"],
  },
  {
    gene: "POLG",
    shortRoleEs: "Ácido valproico (contraindicación por hepatotoxicidad mitocondrial)",
    shortRoleEn: "Valproic acid (contraindicated due to mitochondrial hepatotoxicity)",
    shortRolePt: "Ácido valproico (contraindicado por hepatotoxicidade mitocondrial)",
    validPhenotypes: ["POS", "NEG"],
    exampleDiplotypes: ["Variante patogénica", "Negativo"],
    isBinaryCarrier: true,
    exampleDrugsKeywords: ["valpro", "depakote", "depakine"],
  },
  {
    gene: "F5",
    shortRoleEs: "Factor V Leiden: anticonceptivos con estrógeno / etinilestradiol (riesgo TEV)",
    shortRoleEn: "Factor V Leiden: estrogen contraceptives / ethinyl estradiol (VTE risk)",
    shortRolePt: "Fator V de Leiden: anticoncepcionais com estrógeno (risco de TEV)",
    validPhenotypes: ["POS", "NEG"],
    exampleDiplotypes: ["Factor V Leiden Positivo", "Negativo"],
    isBinaryCarrier: true,
    exampleDrugsKeywords: ["anticonceptiv", "contraceptive", "etinilestradiol", "ethinyl", "yasmin", "diane", "estradiol"],
  },
  {
    gene: "CFTR",
    shortRoleEs: "Moduladores CFTR en fibrosis quística (ivacaftor, elexacaftor, tezacaftor)",
    shortRoleEn: "CFTR modulators in cystic fibrosis (ivacaftor, elexacaftor, tezacaftor)",
    shortRolePt: "Moduladores CFTR na fibrose cística (ivacaftor, elexacaftor, tezacaftor)",
    validPhenotypes: ["POS", "NEG"],
    exampleDiplotypes: ["F508del", "G551D"],
    isBinaryCarrier: true,
    exampleDrugsKeywords: ["ivacaftor", "elexacaftor", "tezacaftor", "trikafta", "kaftrio"],
  },
  {
    gene: "NAT2",
    shortRoleEs: "Isoniazida, hidralazina y sulfasalazina (acetilador lento)",
    shortRoleEn: "Isoniazid, hydralazine & sulfasalazine (slow acetylator)",
    shortRolePt: "Isoniazida, hidralazina e sulfassalazina (acetilador lento)",
    validPhenotypes: ["PM", "IM", "NM"],
    exampleDiplotypes: ["*4/*4", "*4/*5", "*5/*6"],
    exampleDrugsKeywords: ["isoniazid", "hidralazin", "hydralazin", "sulfasalazin", "sulfassalazin"],
  },
  {
    gene: "CYP3A4",
    shortRoleEs: "Quetiapina (*22/*22 — AEMPS MUH 16/2024)",
    shortRoleEn: "Quetiapine (*22/*22 — AEMPS MUH 16/2024)",
    shortRolePt: "Quetiapina (*22/*22 — AEMPS MUH 16/2024)",
    validPhenotypes: ["PM", "IM", "NM"],
    exampleDiplotypes: ["*1/*1", "*1/*22", "*22/*22"],
    exampleDrugsKeywords: ["quetiapin", "seroquel"],
  },
];

export const SUPPORTED_PGX_GENES_BY_CODE: Record<string, SupportedPgxGeneMeta> = Object.fromEntries(
  SUPPORTED_PGX_GENES_META.map((m) => [m.gene, m]),
);

export const NON_ACTIONABLE_COMMERCIAL_GENES: Record<string, NonActionableGeneNotice> = {
  MTHFR: {
    gene: "MTHFR",
    reasonEs: "MTHFR (C677T/A1298C) no cuenta con guías CPIC accionables para ajustar dosis de medicamentos comunes.",
    reasonEn: "MTHFR (C677T/A1298C) has no actionable CPIC dosing guidelines for routine medications.",
    reasonPt: "MTHFR (C677T/A1298C) não possui diretrizes CPIC acionáveis para ajustar medicamentos comuns.",
  },
  COMT: {
    gene: "COMT",
    reasonEs: "COMT (Val158Met) tiene evidencia insuficiente (CPIC Nivel C/D) para modificar opioides o psicofármacos.",
    reasonEn: "COMT (Val158Met) has insufficient evidence (CPIC Level C/D) to alter opioid or psychotropic therapy.",
    reasonPt: "COMT (Val158Met) tem evidência insuficiente (CPIC Nível C/D) para alterar opioides ou psicofármacos.",
  },
  SLC6A4: {
    gene: "SLC6A4",
    reasonEs: "SLC6A4 no respalda cambios de ISRS en guías CPIC (Nivel C/D).",
    reasonEn: "SLC6A4 does not support SSRI switches in CPIC guidelines (Level C/D).",
    reasonPt: "SLC6A4 não sustenta trocas de ISRS nas diretrizes CPIC (Nível C/D).",
  },
  HTR2A: {
    gene: "HTR2A",
    reasonEs: "HTR2A tiene evidencia insuficiente en CPIC (Nivel C/D) para guiar selección de antidepresivos.",
    reasonEn: "HTR2A has insufficient CPIC evidence (Level C/D) to guide antidepressant choice.",
    reasonPt: "HTR2A tem evidência insuficiente no CPIC (Nível C/D) para orientar antidepressivos.",
  },
  OPRM1: {
    gene: "OPRM1",
    reasonEs: "OPRM1 (A118G) no modifica recomendaciones CPIC de analgesia opioide.",
    reasonEn: "OPRM1 (A118G) does not change CPIC opioid analgesia recommendations.",
    reasonPt: "OPRM1 (A118G) não altera recomendações CPIC para analgesia opioide.",
  },
  DRD2: {
    gene: "DRD2",
    reasonEs: "DRD2 no cuenta con recomendaciones accionables CPIC para antipsicóticos.",
    reasonEn: "DRD2 has no actionable CPIC recommendations for antipsychotics.",
    reasonPt: "DRD2 não possui recomendações acionáveis CPIC para antipsicóticos.",
  },
};

export function normalizePgxGeneClient(raw: string): string {
  const clean = (raw || "").trim().toUpperCase().replace(/\s+/g, " ");
  return GENE_ALIASES[clean] || clean;
}

export function getRelevantGenesForMedicationNames(medications: string[]): string[] {
  const lowered = medications.map((m) => m.trim().toLowerCase()).filter(Boolean);
  if (lowered.length === 0) return [];
  const hits: string[] = [];
  for (const meta of SUPPORTED_PGX_GENES_META) {
    if (
      meta.exampleDrugsKeywords.some((kw) => lowered.some((med) => med.includes(kw)))
    ) {
      hits.push(meta.gene);
    }
  }
  return hits;
}

const CYP2D6_AF: Record<string, number> = {
  "*1": 1.0, "*2": 1.0, "*35": 1.0, "*45": 1.0, "*46": 1.0,
  "*9": 0.5, "*17": 0.5, "*29": 0.5, "*41": 0.5, "*59": 0.5,
  "*10": 0.25,
  "*3": 0.0, "*4": 0.0, "*5": 0.0, "*6": 0.0, "*7": 0.0, "*8": 0.0,
  "*11": 0.0, "*12": 0.0, "*14": 0.0, "*15": 0.0, "*19": 0.0, "*20": 0.0,
  "*21": 0.0, "*36": 0.0, "*40": 0.0, "*42": 0.0, "*56": 0.0, "*68": 0.0,
};

const CYP2C19_FN: Record<string, "normal" | "increased" | "no" | "decreased"> = {
  "*1": "normal", "*38": "normal",
  "*17": "increased",
  "*2": "no", "*3": "no", "*4": "no", "*5": "no", "*6": "no", "*7": "no", "*8": "no", "*35": "no",
  "*9": "decreased", "*10": "decreased", "*16": "decreased", "*26": "decreased",
};

const CYP2C9_AF: Record<string, number> = {
  "*1": 1.0,
  "*2": 0.5, "*5": 0.5, "*8": 0.5, "*11": 0.5, "*14": 0.5,
  "*3": 0.0, "*6": 0.0, "*13": 0.0,
};

const DPYD_AF: Record<string, number> = {
  "*1": 1.0, "*4": 1.0, "*5": 1.0, "*6": 1.0, "*9A": 1.0,
  "HAPB3": 0.5, "C.1129-5923C>G": 0.5, "C.1236G>A": 0.5, "C.2846A>T": 0.5, "C.557A>G": 0.5,
  "*2A": 0.0, "C.1905+1G>A": 0.0, "*13": 0.0, "C.1679T>G": 0.0, "*7": 0.0,
};

const SLCO1B1_FN: Record<string, "normal" | "no"> = {
  "*1": "normal", "*1A": "normal", "*1B": "normal", "*37": "normal", "*14": "normal", "*20": "normal", "T": "normal",
  "*5": "no", "*15": "no", "*17": "no", "*9": "no", "*23": "no", "*31": "no", "C": "no",
};

const TPMT_FN: Record<string, "normal" | "no"> = {
  "*1": "normal",
  "*2": "no", "*3A": "no", "*3B": "no", "*3C": "no", "*4": "no", "*11": "no",
};

const NUDT15_FN: Record<string, "normal" | "no"> = {
  "*1": "normal",
  "*2": "no", "*3": "no", "*9": "no",
};

const UGT1A1_FN: Record<string, "normal" | "decreased"> = {
  "*1": "normal", "*36": "normal",
  "*6": "decreased", "*28": "decreased", "*37": "decreased", "*27": "decreased",
};

const CYP3A5_FN: Record<string, "normal" | "no"> = {
  "*1": "normal",
  "*3": "no", "*6": "no", "*7": "no",
};

const CYP2B6_FN: Record<string, "normal" | "increased" | "decreased" | "no"> = {
  "*1": "normal", "*2": "normal", "*5": "normal",
  "*4": "increased", "*22": "increased",
  "*6": "decreased", "*7": "decreased", "*9": "decreased", "*19": "decreased",
  "*18": "no", "*28": "no",
};

const NAT2_FN: Record<string, "normal" | "slow"> = {
  "*4": "normal", "*12": "normal", "*13": "normal",
  "*5": "slow", "*6": "slow", "*7": "slow", "*14": "slow",
};

function parseAllelePair(raw: string): [string, string] | null {
  let clean = (raw || "").trim().toUpperCase().replace(/\s+/g, "");
  clean = clean.replace(/^RS\d+[:\s]*/i, "").replace(/^-1639G>A[:\s]*/i, "");
  if (clean.includes("/")) {
    const parts = clean.split("/");
    if (parts.length === 2 && parts[0] && parts[1]) return [parts[0], parts[1]];
    return null;
  }
  if (clean.length === 2 && /^[ACGT]{2}$/.test(clean)) {
    return [clean[0], clean[1]];
  }
  return null;
}

/**
 * Clean-Room CPIC (CC0) client-side diplotype -> phenotype lookup.
 * Unknown or unlisted alleles ALWAYS return null.
 */
export function resolveDiplotypeClient(
  rawGene: string,
  rawDiplotype: string,
): ClientDiplotypeResolution | null {
  const gene = normalizePgxGeneClient(rawGene);
  const raw = (rawDiplotype || "").trim();
  if (!raw) return null;

  // Binary markers
  if (["HLA-B*57:01", "HLA-B*58:01", "HLA-B*15:02", "HLA-A*31:01", "MT-RNR1", "POLG", "CFTR", "F5"].includes(gene)) {
    const low = raw.toLowerCase();
    if (/\b(neg|negativ|absent|ausente|not detected|no detectado|non-carrier|wild.?type|wt)\b/i.test(low)) {
      return { gene, normalizedDiplotype: raw, phenotype: "NEG", activityScore: null, citationEs: `Referencia CPIC/FDA (${gene})` };
    }
    if (/\b(pos|positiv|present|carrier|portador|detected|detectado|f508del|g551d|1555a>g|1494c>t|r506q|leiden)\b/i.test(low)) {
      return { gene, normalizedDiplotype: raw, phenotype: "POS", activityScore: null, citationEs: `Referencia CPIC/FDA (${gene})` };
    }
    return null;
  }

  const pair = parseAllelePair(raw);
  if (!pair) return null;
  const [a1, a2] = pair;
  const normDip = `${a1}/${a2}`;

  if (gene === "CYP2D6") {
    const scoreOne = (tok: string): number | null => {
      const m = tok.match(/^(\*\d+)X(\d+|N)$/);
      if (m) {
        const base = CYP2D6_AF[m[1]];
        if (base === undefined) return null;
        const copies = m[2] === "N" ? 2 : Math.max(2, Number(m[2]));
        return base * copies;
      }
      return CYP2D6_AF[tok] !== undefined ? CYP2D6_AF[tok] : null;
    };
    const s1 = scoreOne(a1);
    const s2 = scoreOne(a2);
    if (s1 === null || s2 === null) return null;
    const total = Math.round((s1 + s2) * 100) / 100;
    const phenotype: PhenotypeCode = total === 0 ? "PM" : total < 1.25 ? "IM" : total <= 2.25 ? "NM" : "UM";
    return { gene, normalizedDiplotype: normDip, phenotype, activityScore: total, citationEs: `CPIC CYP2D6 (AS=${total})` };
  }

  if (gene === "CYP2C19") {
    const f1 = CYP2C19_FN[a1];
    const f2 = CYP2C19_FN[a2];
    if (!f1 || !f2) return null;
    const fns = [f1, f2].sort().join("+");
    const map: Record<string, PhenotypeCode> = {
      "no+no": "PM", "decreased+no": "PM", "decreased+decreased": "IM",
      "no+normal": "IM", "decreased+normal": "IM", "increased+no": "IM", "decreased+increased": "IM",
      "normal+normal": "NM",
      "increased+normal": "RM",
      "increased+increased": "UM",
    };
    const phenotype = map[fns];
    if (!phenotype) return null;
    return { gene, normalizedDiplotype: normDip, phenotype, activityScore: null, citationEs: "CPIC CYP2C19 (CC0)" };
  }

  if (gene === "CYP2C9") {
    const s1 = CYP2C9_AF[a1];
    const s2 = CYP2C9_AF[a2];
    if (s1 === undefined || s2 === undefined) return null;
    const total = Math.round((s1 + s2) * 100) / 100;
    const phenotype: PhenotypeCode = total <= 0.5 ? "PM" : total <= 1.5 ? "IM" : "NM";
    return { gene, normalizedDiplotype: normDip, phenotype, activityScore: total, citationEs: `CPIC CYP2C9 (AS=${total})` };
  }

  if (gene === "DPYD") {
    const s1 = DPYD_AF[a1];
    const s2 = DPYD_AF[a2];
    if (s1 === undefined || s2 === undefined) return null;
    const total = Math.round((s1 + s2) * 100) / 100;
    const phenotype: PhenotypeCode = total <= 0.5 ? "PM" : total <= 1.5 ? "IM" : "NM";
    return { gene, normalizedDiplotype: normDip, phenotype, activityScore: total, citationEs: `CPIC DPYD (AS=${total})` };
  }

  if (gene === "SLCO1B1") {
    const f1 = SLCO1B1_FN[a1];
    const f2 = SLCO1B1_FN[a2];
    if (!f1 || !f2) return null;
    const phenotype: PhenotypeCode = f1 === "no" && f2 === "no" ? "PM" : f1 === "no" || f2 === "no" ? "IM" : "NM";
    return { gene, normalizedDiplotype: normDip, phenotype, activityScore: null, citationEs: "CPIC Estatinas 2022 SLCO1B1" };
  }

  if (gene === "ABCG2") {
    const set = [a1, a2].map((x) => (x === "A" || x === "T" ? "LOW" : x === "C" || x === "G" ? "NORM" : "UNK"));
    if (set.includes("UNK")) return null;
    const lowCount = set.filter((x) => x === "LOW").length;
    const phenotype: PhenotypeCode = lowCount === 2 ? "PM" : lowCount === 1 ? "IM" : "NM";
    return { gene, normalizedDiplotype: normDip, phenotype, activityScore: null, citationEs: "CPIC Estatinas 2022 ABCG2" };
  }

  if (gene === "VKORC1") {
    const set = [a1, a2].map((x) => (x === "A" || x === "T" ? "HIGH" : x === "G" || x === "C" ? "NORM" : "UNK"));
    if (set.includes("UNK")) return null;
    const hCount = set.filter((x) => x === "HIGH").length;
    const phenotype: PhenotypeCode = hCount === 2 ? "HIGH" : hCount === 1 ? "IM" : "NM";
    return { gene, normalizedDiplotype: normDip, phenotype, activityScore: null, citationEs: "CPIC Warfarina VKORC1" };
  }

  if (gene === "TPMT") {
    const f1 = TPMT_FN[a1];
    const f2 = TPMT_FN[a2];
    if (!f1 || !f2) return null;
    const phenotype: PhenotypeCode = f1 === "no" && f2 === "no" ? "PM" : f1 === "no" || f2 === "no" ? "IM" : "NM";
    return { gene, normalizedDiplotype: normDip, phenotype, activityScore: null, citationEs: "CPIC Tiopurinas TPMT" };
  }

  if (gene === "NUDT15") {
    const f1 = NUDT15_FN[a1];
    const f2 = NUDT15_FN[a2];
    if (!f1 || !f2) return null;
    const phenotype: PhenotypeCode = f1 === "no" && f2 === "no" ? "PM" : f1 === "no" || f2 === "no" ? "IM" : "NM";
    return { gene, normalizedDiplotype: normDip, phenotype, activityScore: null, citationEs: "CPIC Tiopurinas NUDT15" };
  }

  if (gene === "UGT1A1") {
    const f1 = UGT1A1_FN[a1];
    const f2 = UGT1A1_FN[a2];
    if (!f1 || !f2) return null;
    const phenotype: PhenotypeCode = f1 === "decreased" && f2 === "decreased" ? "PM" : f1 === "decreased" || f2 === "decreased" ? "IM" : "NM";
    return { gene, normalizedDiplotype: normDip, phenotype, activityScore: null, citationEs: "CPIC UGT1A1" };
  }

  if (gene === "CYP3A5") {
    const f1 = CYP3A5_FN[a1];
    const f2 = CYP3A5_FN[a2];
    if (!f1 || !f2) return null;
    const phenotype: PhenotypeCode = f1 === "no" && f2 === "no" ? "PM" : f1 === "no" || f2 === "no" ? "IM" : "NM";
    return { gene, normalizedDiplotype: normDip, phenotype, activityScore: null, citationEs: "CPIC Tacrolimus CYP3A5" };
  }

  if (gene === "CYP2B6") {
    const f1 = CYP2B6_FN[a1];
    const f2 = CYP2B6_FN[a2];
    if (!f1 || !f2) return null;
    const low = (f: string) => f === "no" || f === "decreased";
    const phenotype: PhenotypeCode =
      low(f1) && low(f2) ? "PM"
      : low(f1) || low(f2) ? "IM"
      : f1 === "increased" && f2 === "increased" ? "UM"
      : f1 === "increased" || f2 === "increased" ? "RM"
      : "NM";
    return { gene, normalizedDiplotype: normDip, phenotype, activityScore: null, citationEs: "CPIC CYP2B6" };
  }

  if (gene === "NAT2") {
    const f1 = NAT2_FN[a1];
    const f2 = NAT2_FN[a2];
    if (!f1 || !f2) return null;
    const phenotype: PhenotypeCode = f1 === "slow" && f2 === "slow" ? "PM" : f1 === "slow" || f2 === "slow" ? "IM" : "NM";
    return { gene, normalizedDiplotype: normDip, phenotype, activityScore: null, citationEs: "FDA/AEMPS NAT2" };
  }

  if (gene === "CYP3A4") {
    if (!["*1", "*22"].includes(a1) || !["*1", "*22"].includes(a2)) return null;
    const c22 = [a1, a2].filter((x) => x === "*22").length;
    const phenotype: PhenotypeCode = c22 === 2 ? "PM" : c22 === 1 ? "IM" : "NM";
    return { gene, normalizedDiplotype: normDip, phenotype, activityScore: null, citationEs: "AEMPS MUH 16/2024 CYP3A4" };
  }

  if (gene === "CYP4F2") {
    if (!["*1", "*3"].includes(a1) || !["*1", "*3"].includes(a2)) return null;
    const phenotype: PhenotypeCode = a1 === "*3" || a2 === "*3" ? "RM" : "NM";
    return { gene, normalizedDiplotype: normDip, phenotype, activityScore: null, citationEs: "CPIC Warfarina CYP4F2" };
  }

  return null;
}

export function formatPgxSourceLabel(
  source: PgxSourceContext | null | undefined,
  lang: "es" | "en" | "pt" = "es",
): string {
  const map: Record<PgxSourceContext, { es: string; en: string; pt: string }> = {
    lab_report: {
      es: "Reporte de laboratorio PGx",
      en: "PGx lab report",
      pt: "Laudo laboratorial PGx",
    },
    lab_report_uploaded: {
      es: "Reporte PGx (leído localmente)",
      en: "PGx lab report (local parse)",
      pt: "Laudo PGx (lido localmente)",
    },
    lab_report_manual: {
      es: "Informe de laboratorio (ingreso manual)",
      en: "Lab report (manual entry)",
      pt: "Laudo laboratorial (manual)",
    },
    clinician_entered: {
      es: "Ingresado por profesional clínico",
      en: "Clinician entered",
      pt: "Inserido por profissional clínico",
    },
    clinician_record: {
      es: "Registro clínico / HCE",
      en: "Clinical record / EHR",
      pt: "Prontuário clínico",
    },
    patient_recalled: {
      es: "Recordado por paciente / cuidador",
      en: "Patient / caregiver recalled",
      pt: "Relatado por paciente / cuidador",
    },
    patient_verbal: {
      es: "Referido por paciente / cuidador",
      en: "Patient / caregiver reported",
      pt: "Informado por paciente / cuidador",
    },
    pending_test: {
      es: "Estudio PGx solicitado / pendiente",
      en: "PGx test pending",
      pt: "Teste PGx pendente",
    },
    dtc_raw_array: {
      es: "Microarray DTC (orientativo · sin confirmar)",
      en: "DTC genotyping array (exploratory · unconfirmed)",
      pt: "Microarray DTC (orientativo · não confirmado)",
    },
    vcf_wes_local: {
      es: "VCF Exoma WES local (sin confirmar)",
      en: "Local WES VCF (unconfirmed)",
      pt: "VCF Exoma WES local (não confirmado)",
    },
    vcf_wgs_local: {
      es: "VCF Genoma WGS local (sin confirmar)",
      en: "Local WGS VCF (unconfirmed)",
      pt: "VCF Genoma WGS local (não confirmado)",
    },
    vcf_gvcf_local: {
      es: "gVCF clínico local (sin confirmar)",
      en: "Local clinical gVCF (unconfirmed)",
      pt: "gVCF clínico local (não confirmado)",
    },
    unknown: {
      es: "Origen no especificado",
      en: "Source unspecified",
      pt: "Origem não especificada",
    },
  };
  const key: PgxSourceContext = source && source in map ? source : "unknown";
  return map[key][lang];
}
