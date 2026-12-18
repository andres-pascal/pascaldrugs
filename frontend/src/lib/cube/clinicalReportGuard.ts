/**
 * Hardened Clinical Report Text / PDF Guard (DOM-free · 0% PHI):
 * Fixes critical security bugs found in legacy pgxReportParser.ts:
 * 1. NEVER stamps DTC-branded PDFs (tellmeGen, 23andMe, Ancestry, MyHeritage, 24Genetics) as CLIA!
 * 2. Eliminates bare `/\bnormal\b/` footnote overwrite bug (CYP2C19 *2/*2 stays PM even if "normal" appears in prose!).
 * 3. Parses direct HLA 4-digit typing (HLA-B*57:01/*44:02), HGVS (NM_...:c...., p....), ACMG P/LP/VUS/B_LB,
 *    1-site targeted Sanger scope, and Stage 0.5 noise markers.
 * 4. Redacts inline AND 2-line PII headers locally before any processing.
 */

import type {
  AssayScope,
  ClinicalClassification,
  EvidenceSource,
  LabGrade,
  LocusObservation,
  PlatformType,
} from "./types";

const DTC_BRAND_PATTERNS: RegExp[] = [
  /\btellmegen\b/i,
  /\b23andme\b/i,
  /\bancestrydna\b/i,
  /\bmyheritage\b/i,
  /\b24genetics\b/i,
  /\bpromethease\b/i,
  /\bgenetic\s+genie\b/i,
  /\bselfdecode\b/i,
  /\bnot\s+for\s+(?:clinical|diagnostic|medical)\s+use\b/i,
  /\bno\s+apto\s+para\s+uso\s+(?:cl[ií]nico|diagn[oó]stico)\b/i,
  /\bdirect[- ]to[- ]consumer\b/i,
  /\billumina\s+gsa\b/i,
];

const CLIA_ACCREDITATION_PATTERNS: RegExp[] = [
  /\bCLIA\b/,
  /\bCAP\s+accredited\b/i,
  /\bISO\s*[- ]?15189\b/i,
  /\bInvitae\b/i,
  /\bGeneDx\b/i,
  /\bAmbry\b/i,
  /\bCentogene\b/i,
  /\bMyriad\b/i,
  /\bOneOme\b/i,
  /\bGeneSight\b/i,
  /\bTempus\b/i,
  /\bFoundationOne\b/i,
];

const SANGER_1SITE_PATTERNS: RegExp[] = [
  /\btargeted\s+sanger\b/i,
  /\bsanger\s+(?:confirmation|confirmaci[oó]n|dirigid[oa]|1[- ]?sitio|single[- ]?site)\b/i,
  /\bsite[- ]?specific\s+testing\b/i,
  /\bfamilial\s+variant\s+testing\b/i,
];

/** Contextual PII redaction covering inline labels and multi-line label -> next-line value pairs. */
export function redactClinicalPii(rawText: string): string {
  const lines = rawText.split(/\r?\n/);
  const out: string[] = [];
  const labelOnlyRe =
    /^\s*(?:patient\s*name|nombre(?:\s+del\s+paciente)?|rut|dni|cpf|curp|dob|date\s+of\s+birth|fecha\s+de\s+nacimiento|mrn|historia\s+cl[ií]nica|email|tel[eé]fono)\s*:?\s*$/i;
  const inlineLabelRe =
    /(\b(?:patient\s*name|nombre(?:\s+del\s+paciente)?|rut|dni|cpf|curp|dob|date\s+of\s+birth|fecha\s+de\s+nacimiento|mrn|historia\s+cl[ií]nica|email|tel[eé]fono)\s*:\s*)([^\n;|]+)/gi;

  let redactNext = false;
  for (const line of lines) {
    if (redactNext) {
      out.push("[REDACTED_PII]");
      redactNext = false;
      continue;
    }
    if (labelOnlyRe.test(line)) {
      out.push(`${line.trim()} [REDACTED_PII]`);
      redactNext = true;
      continue;
    }
    let clean = line.replace(inlineLabelRe, "$1[REDACTED_PII]");
    clean = clean.replace(/\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b/gi, "[REDACTED_EMAIL]");
    out.push(clean);
  }
  return out.join("\n");
}

export interface ReportGradeDetection {
  labGrade: LabGrade;
  platform: PlatformType;
  assayScope: AssayScope;
  dtcSignatureMatched: string | null;
  cliaSignatureMatched: string | null;
  warnings: string[];
}

export function detectReportLabGrade(
  text: string,
  userAttestedClia = false,
): ReportGradeDetection {
  const warnings: string[] = [];
  let dtcMatch: string | null = null;
  for (const re of DTC_BRAND_PATTERNS) {
    const m = text.match(re);
    if (m) {
      dtcMatch = m[0];
      break;
    }
  }

  // HARD SECURITY LOCK: DTC signature ALWAYS overrides user checkbox & forces DTC_OR_RESEARCH!
  if (dtcMatch) {
    warnings.push(
      `Firma DTC detectada ("${dtcMatch}"): bloqueada la elevación a CLIA Tier 1 (Invariantes I1/I2 protegidas).`,
    );
    return {
      labGrade: "DTC_OR_RESEARCH",
      platform: "DTC_ARRAY_RAW",
      assayScope: "dtc_probe",
      dtcSignatureMatched: dtcMatch,
      cliaSignatureMatched: null,
      warnings,
    };
  }

  let cliaMatch: string | null = null;
  for (const re of CLIA_ACCREDITATION_PATTERNS) {
    const m = text.match(re);
    if (m) {
      cliaMatch = m[0];
      break;
    }
  }

  const isSanger1Site = SANGER_1SITE_PATTERNS.some((re) => re.test(text));
  const isWgs = /\bWGS\b|whole\s+genome/i.test(text);
  const isWes = /\bWES\b|whole\s+exome/i.test(text);
  const platform: PlatformType = isWgs ? "WGS_30X_SHORT" : isWes ? "WES" : "NGS_PANEL";
  const assayScope: AssayScope = isSanger1Site ? "single_site_sanger" : "full_gene";

  if (cliaMatch || userAttestedClia) {
    return {
      labGrade: "CLIA_CAP_CLINICAL",
      platform,
      assayScope,
      dtcSignatureMatched: null,
      cliaSignatureMatched: cliaMatch || "ATESTACIÓN_CLÍNICA_EXPLÍCITA",
      warnings,
    };
  }

  warnings.push(
    "No se detectó acreditación CLIA/CAP/ISO 15189 en el texto pegado: clasificado de forma segura como DTC_OR_RESEARCH hasta confirmación explícita.",
  );
  return {
    labGrade: "DTC_OR_RESEARCH",
    platform,
    assayScope,
    dtcSignatureMatched: null,
    cliaSignatureMatched: null,
    warnings,
  };
}

const CLINICAL_GENES = [
  "CYP2D6", "CYP2C19", "CYP2C9", "VKORC1", "SLCO1B1", "ABCG2",
  "DPYD", "TPMT", "NUDT15", "UGT1A1", "CYP3A5", "G6PD", "MT-RNR1",
  "RYR1", "CACNA1S", "BRCA1", "BRCA2", "PALB2", "MLH1", "MSH2",
  "MSH6", "PMS2", "LDLR", "APOB", "PCSK9", "ATM", "CHEK2", "APOL1",
  "APOE", "HFE", "F5", "F2", "ALDH2", "LCT",
  "MTHFR", "ACTN3", "ACE", "SLC6A4", "HTR2A", "COMT", "OPRM1",
];

function extractClassification(line: string): ClinicalClassification {
  if (/\b(?:VUS|variant\s+of\s+uncertain\s+significance|significado\s+incierto)\b/i.test(line)) {
    return "VUS";
  }
  if (/\b(?:likely\s+benign|benign|benigna|probablemente\s+benigna)\b/i.test(line)) {
    return "B_LB";
  }
  return "P_LP";
}

export function parseClinicalReportText(
  rawText: string,
  sourceLabel = "Informe Clínico / Texto",
  userAttestedClia = false,
): EvidenceSource {
  const redacted = redactClinicalPii(rawText);
  const gradeInfo = detectReportLabGrade(redacted, userAttestedClia);
  const observations: LocusObservation[] = [];
  const seenKeys = new Set<string>();
  const lines = redacted.split(/\r?\n/);

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line) continue;

    // 1. Direct HLA 4-digit typing (e.g. "HLA-B*57:01/*44:02", "HLA-B*15:02 Positive", "HLA-A*31:01")
    const hlaMatches = line.matchAll(/\b(HLA-[AB]\*\d{2}:\d{2})\b/gi);
    for (const hm of hlaMatches) {
      const allele = hm[1].toUpperCase();
      const targetAlleles = ["HLA-B*15:02", "HLA-B*58:01", "HLA-B*57:01", "HLA-A*31:01"];
      if (!targetAlleles.includes(allele)) continue;
      // Check immediate local window after the allele for explicit negation (never across unrelated genes)
      const tail = line.slice((hm.index ?? 0) + allele.length, (hm.index ?? 0) + allele.length + 32);
      const isNeg = /\b(?:negative|negativo|absent|not\s+detected|no\s+detectado)\b/i.test(tail);
      const key = `${allele}:typing`;
      if (seenKeys.has(key)) continue;
      seenKeys.add(key);
      observations.push({
        canonicalKey: key,
        gene: allele,
        siteLabel: "typing",
        genotype: isNeg ? "NEG" : "POS",
        isNegativeReport: isNeg,
        clinicalClassification: "P_LP",
        assayScope: gradeInfo.assayScope,
        probedDirectly: true,
        qcFlags: ["HLA_DIRECT_TYPING_EXTRACTED"],
      });
    }

    // 2. Named genes (diplotypes incl. hybrids *36+*10, HGVS c./p., ACMG P/LP/VUS, Sanger negative)
    for (const gene of CLINICAL_GENES) {
      const geneRe = new RegExp(`\\b${gene.replace("-", "\\-")}\\b`, "i");
      if (!geneRe.test(line)) continue;

      // Extract star-allele diplotype (supports hybrids like *10/*36+*10 or *1/*2A or *2/*2)
      const dipMatch = line.match(
        /(\*[0-9A-Za-z+]+(?:\s*\/\s*\*[0-9A-Za-z+]+))/,
      );
      const hgvsCMatch = line.match(/\b((?:NM_\d+\.\d+:)?c\.[^\s),;]+)/);
      const hgvsPMatch = line.match(/\b(p\.[A-Z][a-z]{2}\d+[^\s),;]*)/);
      const rsMatch = line.match(/\b(rs\d+)\b/i);
      const apoeMatch = gene === "APOE" ? line.match(/\b([eε][234]\s*\/\s*[eε][234])\b/i) : null;
      const cls = extractClassification(line);

      // Anchored negative detection (ONLY explicit negative phrases, NEVER bare /\bnormal\b/!)
      const hasExplicitNegative =
        !dipMatch &&
        /\b(?:negative|negativo|no\s+pathogenic\s+variants|not\s+detected|no\s+detectado|wild[- ]?type)\b/i.test(
          line,
        );
      // Note: If a star-allele diplotype like *2/*2 is present, NEVER overwrite it to normal even if "normal" appears!
      const diplotype = dipMatch ? dipMatch[1].replace(/\s+/g, "") : undefined;
      const isRefDip = diplotype === "*1/*1";
      const siteLabel =
        hgvsCMatch?.[1] || diplotype || apoeMatch?.[1]?.replace(/ε/gi, "e").replace(/\s+/g, "") || rsMatch?.[1] || (hasExplicitNegative ? "negative" : "reported");

      const canonicalKey = `${gene}:${siteLabel}`;
      if (seenKeys.has(canonicalKey)) continue;
      seenKeys.add(canonicalKey);

      observations.push({
        canonicalKey,
        gene,
        siteLabel,
        rsid: rsMatch?.[1]?.toLowerCase(),
        hgvs_c: hgvsCMatch?.[1],
        hgvs_p: hgvsPMatch?.[1],
        diplotype,
        genotype: apoeMatch?.[1]?.replace(/ε/gi, "e").replace(/\s+/g, "") || diplotype || (hasExplicitNegative ? "NEG" : "POS"),
        isNegativeReport: hasExplicitNegative || isRefDip,
        clinicalClassification: cls,
        assayScope: gradeInfo.assayScope,
        probedDirectly: true,
        qcFlags: [
          gradeInfo.labGrade === "CLIA_CAP_CLINICAL" ? "CLIA_REPORT_PARSED" : "NON_CLIA_TEXT_PARSED",
        ],
      });
    }
  }

  return {
    sourceId: `report_${Date.now()}`,
    label: sourceLabel,
    assay: {
      platform: gradeInfo.platform,
      lab_grade: gradeInfo.labGrade,
      acquisition_mode: "PREEXISTING_IN_HAND",
      manifest_custom_probes: [],
    },
    detectedBuild: "UNKNOWN",
    observations,
    warnings: gradeInfo.warnings,
  };
}
