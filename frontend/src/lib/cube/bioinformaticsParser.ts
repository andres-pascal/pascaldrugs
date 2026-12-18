/**
 * Hardened Local Bioinformatics Parser (DOM-free · 0% PHI):
 * - WGS Folder Unblocker (.fastq/.bam/.cram -> calm guidance to pick *.vcf.gz)
 * - DTC raw parser (tellmeGen GSA v3, 23andMe, Ancestry, GenomeStudio [Header]/[Data])
 *   with duplicate-probe accumulation, manifest custom-probe detection, strandGuard & Stage 0.5 markers.
 * - VCF/gVCF parser with 25-contig + RefSeq Build Gate, decomposed-record accumulation,
 *   MNV decomposition, cyclic tandem-repeat indel matching, GATK RGQ/PID/PGT & DRAGEN GQX/DPI,
 *   no null QC bypass (DP>=20, GQ>=30, mtDNA DP>=100 NUMT guard), and GRCh37 REF-inversion alerts.
 */

import { evaluateVcfBuildGate, normalizeContig } from "./contigs";
import { evaluateDtcStrandBatch } from "./strandGuard";
import type {
  EvidenceSource,
  GenomeBuild,
  LocusObservation,
  PlatformType,
} from "./types";
import { computeExactAlleleVaf, evaluateVcfAlleles } from "./variantNormalizer";

export interface WgsFolderGuidance {
  kind: "SUPPORTED_GENOMIC_RAW" | "SUPPORTED_REPORT_TEXT" | "WGS_ARCHIVE_UNBLOCKER" | "UNSUPPORTED";
  headline: string;
  explanation: string;
  nextStep: string;
}

/** WGS 50GB Folder Unblocker: guides Dante/Nebula/Sequencing.com buyers instead of showing a cold error. */
export function classifyDroppedFile(fileName: string, fileSizeBytes = 0): WgsFolderGuidance {
  const lower = fileName.trim().toLowerCase();
  const sizeGb = fileSizeBytes > 0 ? ` (${(fileSizeBytes / 1e9).toFixed(1)} GB)` : "";

  if (
    lower.endsWith(".fastq") ||
    lower.endsWith(".fastq.gz") ||
    lower.endsWith(".fq") ||
    lower.endsWith(".fq.gz") ||
    lower.endsWith(".bam") ||
    lower.endsWith(".cram") ||
    lower.endsWith(".bai") ||
    lower.endsWith(".crai")
  ) {
    return {
      kind: "WGS_ARCHIVE_UNBLOCKER",
      headline: `Archivo maestro de respaldo detectado${sizeGb} — NO necesitas subirlo aquí`,
      explanation:
        "Los archivos .fastq, .bam y .cram son tus lecturas brutas o alineamientos completos (15–50 GB). Guárdalos en un disco externo antes de que tu proveedor (ej. Dante Labs o Nebula) los mueva a almacenamiento en frío de pago.",
      nextStep:
        "Para analizar tu genoma en segundos y 100 % en privado en tu dispositivo, busca dentro de esa misma carpeta el archivo de variantes terminado en .vcf.gz, .snp.vcf.gz o .gvcf.gz (~0,2–1 GB).",
    };
  }

  if (
    lower.endsWith(".vcf") ||
    lower.endsWith(".vcf.gz") ||
    lower.endsWith(".gvcf") ||
    lower.endsWith(".gvcf.gz") ||
    lower.endsWith(".txt") ||
    lower.endsWith(".csv") ||
    lower.endsWith(".tsv") ||
    lower.endsWith(".zip")
  ) {
    return {
      kind: "SUPPORTED_GENOMIC_RAW",
      headline: "Archivo genómico soportado (procesamiento 100 % local en RAM)",
      explanation: "Ningún byte del archivo crudo sale de tu dispositivo.",
      nextStep: "Iniciar lectura local segura.",
    };
  }

  if (lower.endsWith(".pdf") || lower.endsWith(".png") || lower.endsWith(".jpg") || lower.endsWith(".jpeg")) {
    return {
      kind: "SUPPORTED_REPORT_TEXT",
      headline: "Informe clínico / texto detectado (redacción PII local antes de evaluar)",
      explanation: "Verificaremos automáticamente si corresponde a un laboratorio CLIA/CAP o a un PDF DTC comercial.",
      nextStep: "Extraer texto localmente.",
    };
  }

  return {
    kind: "UNSUPPORTED",
    headline: "Formato no reconocido",
    explanation: "Aceptamos archivos DTC (.txt/.csv/.zip), VCF/gVCF (.vcf/.vcf.gz) o informes de texto/PDF.",
    nextStep: "Selecciona un archivo .txt, .vcf.gz o pega el texto de tu informe clínico.",
  };
}

export interface TargetLocusSpec {
  id: string;
  gene: string;
  siteLabel: string;
  rsid: string;
  chr: string;
  pos37: number;
  pos38: number;
  normalPlus: string;
  variantPlus: string;
  isIndel?: boolean;
  indelKind?: "INS" | "DEL";
  indelMotif?: string;
  indelWindowBp?: number;
  grch37RefIsVariant?: boolean;
  afDefault?: number;
  customManifestTag?: string;
  isBlacklistNoise?: boolean;
}

/** Curated Cube v3.1 high-impact pan-ethnic + ACMG + modifier + Stage 0.5 noise locus registry. */
export const CUBE_V31_LOCI: TargetLocusSpec[] = [
  // Pan-ethnic PGx
  { id: "cyp2c19_2", gene: "CYP2C19", siteLabel: "*2", rsid: "rs4244285", chr: "10", pos37: 96541616, pos38: 94781859, normalPlus: "G", variantPlus: "A", afDefault: 0.15 },
  { id: "cyp2c19_3", gene: "CYP2C19", siteLabel: "*3", rsid: "rs4986893", chr: "10", pos37: 96540410, pos38: 94780653, normalPlus: "G", variantPlus: "A", afDefault: 0.05 },
  { id: "cyp2c19_17", gene: "CYP2C19", siteLabel: "*17", rsid: "rs12248560", chr: "10", pos37: 96521657, pos38: 94761900, normalPlus: "C", variantPlus: "T", afDefault: 0.21 },
  { id: "cyp2c9_2", gene: "CYP2C9", siteLabel: "*2", rsid: "rs1799853", chr: "10", pos37: 96702047, pos38: 94942290, normalPlus: "C", variantPlus: "T", afDefault: 0.11 },
  { id: "cyp2c9_3", gene: "CYP2C9", siteLabel: "*3", rsid: "rs1057910", chr: "10", pos37: 96741053, pos38: 94981296, normalPlus: "A", variantPlus: "C", afDefault: 0.06 },
  { id: "cyp2c9_8", gene: "CYP2C9", siteLabel: "*8", rsid: "rs7900194", chr: "10", pos37: 96702066, pos38: 94942309, normalPlus: "G", variantPlus: "A", afDefault: 0.05 },
  { id: "vkorc1_1639", gene: "VKORC1", siteLabel: "-1639G>A", rsid: "rs9923231", chr: "16", pos37: 31107689, pos38: 31096368, normalPlus: "C", variantPlus: "T", afDefault: 0.40 },
  { id: "slco1b1_5", gene: "SLCO1B1", siteLabel: "*5", rsid: "rs4149056", chr: "12", pos37: 21331549, pos38: 21178615, normalPlus: "T", variantPlus: "C", afDefault: 0.14 },
  { id: "abcg2_421", gene: "ABCG2", siteLabel: "c.421C>A", rsid: "rs2231142", chr: "4", pos37: 89052323, pos38: 88131171, normalPlus: "G", variantPlus: "T", afDefault: 0.14 },
  { id: "nudt15_3", gene: "NUDT15", siteLabel: "*3", rsid: "rs116855232", chr: "13", pos37: 48619855, pos38: 48045719, normalPlus: "C", variantPlus: "T", afDefault: 0.06, customManifestTag: "NUDT15*3" },
  { id: "nudt15_2_6", gene: "NUDT15", siteLabel: "*2/*6", rsid: "rs746071566", chr: "13", pos37: 48611918, pos38: 48037782, normalPlus: "A", variantPlus: "AGGAGTC", isIndel: true, indelKind: "INS", indelMotif: "GGAGTC", indelWindowBp: 14, afDefault: 0.03 },
  { id: "ugt1a1_6", gene: "UGT1A1", siteLabel: "*6", rsid: "rs4148323", chr: "2", pos37: 234669144, pos38: 233760498, normalPlus: "G", variantPlus: "A", afDefault: 0.14 },
  { id: "ugt1a1_28", gene: "UGT1A1", siteLabel: "*28", rsid: "rs8175347", chr: "2", pos37: 234668879, pos38: 233760233, normalPlus: "C", variantPlus: "CAT", isIndel: true, indelKind: "INS", indelMotif: "TA", indelWindowBp: 16, afDefault: 0.30 },
  { id: "ugt1a1_tag", gene: "UGT1A1", siteLabel: "rs887829_tag", rsid: "rs887829", chr: "2", pos37: 234668570, pos38: 233759924, normalPlus: "C", variantPlus: "T", afDefault: 0.32 },
  { id: "dpyd_2a", gene: "DPYD", siteLabel: "*2A", rsid: "rs3918290", chr: "1", pos37: 97915614, pos38: 97450058, normalPlus: "C", variantPlus: "T", afDefault: 0.008, customManifestTag: "DPYD*2A" },
  { id: "dpyd_2846", gene: "DPYD", siteLabel: "c.2846A>T", rsid: "rs67376798", chr: "1", pos37: 97547947, pos38: 97082391, normalPlus: "T", variantPlus: "A", afDefault: 0.005 },
  { id: "dpyd_hapb3", gene: "DPYD", siteLabel: "HapB3", rsid: "rs75017182", chr: "1", pos37: 98045449, pos38: 97579893, normalPlus: "G", variantPlus: "C", afDefault: 0.02 },
  { id: "dpyd_557", gene: "DPYD", siteLabel: "c.557A>G", rsid: "rs115232898", chr: "1", pos37: 98165091, pos38: 97699535, normalPlus: "T", variantPlus: "C", afDefault: 0.022 },
  { id: "tpmt_3b", gene: "TPMT", siteLabel: "*3B", rsid: "rs1800460", chr: "6", pos37: 18139228, pos38: 18138997, normalPlus: "C", variantPlus: "T", afDefault: 0.035 },
  { id: "tpmt_3c", gene: "TPMT", siteLabel: "*3C", rsid: "rs1142345", chr: "6", pos37: 18130918, pos38: 18130687, normalPlus: "T", variantPlus: "C", afDefault: 0.045 },
  { id: "cyp3a5_3", gene: "CYP3A5", siteLabel: "*3", rsid: "rs776746", chr: "7", pos37: 99270539, pos38: 99672916, normalPlus: "T", variantPlus: "C", grch37RefIsVariant: true, afDefault: 0.85 },
  { id: "cyp3a5_7", gene: "CYP3A5", siteLabel: "*7", rsid: "rs41303343", chr: "7", pos37: 99250393, pos38: 99652770, normalPlus: "T", variantPlus: "TA", isIndel: true, indelKind: "INS", indelMotif: "A", indelWindowBp: 8, afDefault: 0.10 },
  { id: "g6pd_med", gene: "G6PD", siteLabel: "G6PD_Med_rs5030868", rsid: "rs5030868", chr: "X", pos37: 153762634, pos38: 154534419, normalPlus: "G", variantPlus: "A", afDefault: 0.035, customManifestTag: "G6PD_Med_rs5030868" },
  { id: "g6pd_a_minus", gene: "G6PD", siteLabel: "A-", rsid: "rs1050828", chr: "X", pos37: 153764217, pos38: 154536002, normalPlus: "C", variantPlus: "T", afDefault: 0.12 },
  { id: "mtrnr1_1555", gene: "MT-RNR1", siteLabel: "m.1555A>G", rsid: "rs267606617", chr: "MT", pos37: 1555, pos38: 1555, normalPlus: "A", variantPlus: "G", afDefault: 0.002, customManifestTag: "MT-RNR1_m1555AG" },
  // Etiologic modifiers & ACMG hotspots
  { id: "f5_leiden", gene: "F5", siteLabel: "Leiden", rsid: "rs6025", chr: "1", pos37: 169519049, pos38: 169549811, normalPlus: "C", variantPlus: "T", grch37RefIsVariant: true, afDefault: 0.04 },
  { id: "f2_20210", gene: "F2", siteLabel: "G20210A", rsid: "rs1799963", chr: "11", pos37: 46761055, pos38: 46739505, normalPlus: "G", variantPlus: "A", afDefault: 0.02 },
  { id: "hfe_c282y", gene: "HFE", siteLabel: "C282Y", rsid: "rs1800562", chr: "6", pos37: 26093141, pos38: 26092913, normalPlus: "G", variantPlus: "A", afDefault: 0.06 },
  { id: "apoe_e4", gene: "APOE", siteLabel: "rs429358", rsid: "rs429358", chr: "19", pos37: 45411941, pos38: 44908684, normalPlus: "T", variantPlus: "C", afDefault: 0.14, customManifestTag: "APOE_rs429358" },
  { id: "apol1_g1", gene: "APOL1", siteLabel: "G1", rsid: "rs73885319", chr: "22", pos37: 36661906, pos38: 36265860, normalPlus: "A", variantPlus: "G", afDefault: 0.20 },
  { id: "apol1_g2", gene: "APOL1", siteLabel: "G2", rsid: "rs71785313", chr: "22", pos37: 36662034, pos38: 36265988, normalPlus: "ATTATAA", variantPlus: "A", isIndel: true, indelKind: "DEL", indelMotif: "TTATAA", indelWindowBp: 10, afDefault: 0.14 },
  { id: "apol1_n264k", gene: "APOL1", siteLabel: "p.N264K", rsid: "rs73885316", chr: "22", pos37: 36661717, pos38: 36265671, normalPlus: "C", variantPlus: "A", afDefault: 0.025 },
  { id: "aldh2_2", gene: "ALDH2", siteLabel: "rs671", rsid: "rs671", chr: "12", pos37: 112241766, pos38: 111803962, normalPlus: "G", variantPlus: "A", afDefault: 0.24 },
  { id: "lct_13910", gene: "LCT", siteLabel: "rs4988235", rsid: "rs4988235", chr: "2", pos37: 136608646, pos38: 135851076, normalPlus: "A", variantPlus: "G", afDefault: 0.50 },
  { id: "brca1_5266", gene: "BRCA1", siteLabel: "c.5266dupC", rsid: "rs80357906", chr: "17", pos37: 41209080, pos38: 43057063, normalPlus: "G", variantPlus: "GC", isIndel: true, indelKind: "INS", indelMotif: "C", indelWindowBp: 10, afDefault: 0.00018 },
  // Stage 0.5 Pre-QC Blacklist Noise Markers (captured so UI can educate & suppress without re-testing!)
  { id: "mthfr_677", gene: "MTHFR", siteLabel: "C677T", rsid: "rs1801133", chr: "1", pos37: 11856378, pos38: 11796321, normalPlus: "G", variantPlus: "A", afDefault: 0.35, isBlacklistNoise: true },
  { id: "actn3_r577x", gene: "ACTN3", siteLabel: "R577X", rsid: "rs1815739", chr: "11", pos37: 66328095, pos38: 66560624, normalPlus: "C", variantPlus: "T", afDefault: 0.42, isBlacklistNoise: true },
  { id: "comt_val158", gene: "COMT", siteLabel: "Val158Met", rsid: "rs4680", chr: "22", pos37: 19951271, pos38: 19963748, normalPlus: "G", variantPlus: "A", afDefault: 0.48, isBlacklistNoise: true },
  { id: "oprm1_a118g", gene: "OPRM1", siteLabel: "A118G", rsid: "rs1799971", chr: "6", pos37: 154360797, pos38: 154039662, normalPlus: "A", variantPlus: "G", afDefault: 0.16, isBlacklistNoise: true },
  { id: "vitd_gc", gene: "VITD_GC_CYP2R1", siteLabel: "rs2282679", rsid: "rs2282679", chr: "4", pos37: 72618323, pos38: 71752606, normalPlus: "T", variantPlus: "G", afDefault: 0.28, isBlacklistNoise: true },
];

const LOCI_BY_RSID = new Map<string, TargetLocusSpec>(
  CUBE_V31_LOCI.map((l) => [l.rsid.toLowerCase(), l]),
);

function normalizeDtcRsid(rawId: string): string {
  const clean = rawId.trim().toLowerCase();
  const rsMatch = clean.match(/(rs\d+)/);
  return rsMatch ? rsMatch[1] : clean;
}

function splitDtcAlleles(rawGt: string, col4?: string, col5?: string): string[] {
  if (col4 !== undefined && col5 !== undefined) {
    const a1 = col4.trim().toUpperCase();
    const a2 = col5.trim().toUpperCase();
    return [a1, a2].filter((a) => a && a !== "-" && a !== "0" && a !== "N" && a !== ".");
  }
  const clean = rawGt.trim().toUpperCase();
  if (!clean || clean === "--" || clean === "00" || clean === "NC" || clean === "./.") return [];
  if (clean.includes("/") || clean.includes("|")) {
    return clean
      .split(/[\/|]/)
      .map((x) => x.trim())
      .filter((a) => a && a !== "-" && a !== "0" && a !== ".");
  }
  if (clean.length === 2) return [clean[0], clean[1]];
  return [clean];
}

/**
 * Parse raw DTC microarray text (tellmeGen GSA v3, 23andMe, Ancestry, GenomeStudio [Header]/[Data]).
 * Fixes duplicate probe overwrite, manifest probe tracking, strandGuard, and Stage 0.5 noise detection.
 */
export function parseDtcRawText(text: string, sourceLabel = "DTC Array Raw"): EvidenceSource {
  const lines = text.split(/\r?\n/);
  const warnings: string[] = [];
  let inDataSection = !text.includes("[Data]");
  let detectedBuild: GenomeBuild = "GRCh37";
  const manifestCustomProbes = new Set<string>();

  // Accumulate ALL replicate probes per locus (NO last-row-wins overwrite!)
  const probeAccum = new Map<
    string,
    Array<{ alleles: string[]; rawGt: string; chrMatch: boolean }>
  >();

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line) continue;
    if (line === "[Data]") {
      inDataSection = true;
      continue;
    }
    if (!inDataSection) continue;
    if (line.startsWith("#")) {
      const up = line.toUpperCase();
      if (up.includes("GRCH38") || up.includes("HG38") || up.includes("BUILD 38")) {
        detectedBuild = "GRCh38";
      } else if (up.includes("BUILD 36") || up.includes("NCBI36")) {
        detectedBuild = "NCBI36";
      }
      continue;
    }

    const cols = line.includes("\t") ? line.split("\t") : line.split(",");
    if (cols.length < 4) continue;
    const head0 = cols[0].trim().toLowerCase();
    if (head0 === "rsid" || head0 === "snp name" || head0 === "name") continue;

    const rsid = normalizeDtcRsid(cols[0]);
    const spec = LOCI_BY_RSID.get(rsid);
    if (!spec) continue;

    const normChr = normalizeContig(cols[1]).canonical;
    const chrMatch = !normChr || normChr === spec.chr;
    if (!chrMatch) {
      warnings.push(`Sonda ${spec.rsid} descartada por discordancia cromosómica (${cols[1]} vs ${spec.chr}).`);
      continue;
    }

    if (spec.customManifestTag) {
      manifestCustomProbes.add(spec.customManifestTag);
    }

    const alleles =
      cols.length >= 5
        ? splitDtcAlleles("", cols[3], cols[4])
        : splitDtcAlleles(cols[3]);

    const arr = probeAccum.get(spec.id) || [];
    arr.push({ alleles, rawGt: cols.length >= 5 ? `${cols[3]}/${cols[4]}` : cols[3], chrMatch });
    probeAccum.set(spec.id, arr);
  }

  // Reconcile replicate probes per locus & run strandGuard
  const resolvedPerSpec = new Map<
    string,
    { alleles: string[]; rawGt: string; discordant: boolean; noCallOnly: boolean }
  >();
  const strandInputs: Array<{
    markerId: string;
    normalPlus: string;
    variantPlus: string;
    observedAlleles: string[];
    afPopMatched: number;
  }> = [];

  for (const [specId, hits] of probeAccum.entries()) {
    const spec = CUBE_V31_LOCI.find((l) => l.id === specId)!;
    const calledHits = hits.filter((h) => h.alleles.length > 0);
    if (calledHits.length === 0) {
      resolvedPerSpec.set(specId, { alleles: [], rawGt: "--", discordant: false, noCallOnly: true });
      continue;
    }
    const canonicalSet = new Set(calledHits.map((h) => [...h.alleles].sort().join("/")));
    const discordant = canonicalSet.size > 1;
    const chosen = calledHits[0];
    resolvedPerSpec.set(specId, {
      alleles: chosen.alleles,
      rawGt: chosen.rawGt,
      discordant,
      noCallOnly: false,
    });
    if (!spec.isIndel) {
      strandInputs.push({
        markerId: spec.id,
        normalPlus: spec.normalPlus,
        variantPlus: spec.variantPlus,
        observedAlleles: chosen.alleles,
        afPopMatched: spec.afDefault ?? 0.05,
      });
    }
  }

  const strandEval = evaluateDtcStrandBatch(strandInputs);
  if (strandEval.mixedStrandDetected) {
    warnings.push(
      "Se detectó inversión de hebra en sondas no-palindrómicas: todos los SNPs palindrómicos (A/T, C/G) fueron bloqueados preventivamente.",
    );
  }

  const observations: LocusObservation[] = [];

  for (const spec of CUBE_V31_LOCI) {
    const rec = resolvedPerSpec.get(spec.id);
    if (!rec) continue;
    const qcFlags: string[] = [];

    if (rec.discordant) {
      qcFlags.push("REPLICATE_PROBE_DISCORDANT");
      warnings.push(`Sondas replicadas discordantes en ${spec.gene} (${spec.rsid}): bloqueado para confirmación CLIA.`);
      observations.push({
        canonicalKey: `${spec.gene}:${spec.siteLabel}`,
        gene: spec.gene,
        siteLabel: spec.siteLabel,
        rsid: spec.rsid,
        chrom: spec.chr,
        pos: detectedBuild === "GRCh38" ? spec.pos38 : spec.pos37,
        build: detectedBuild,
        genotype: rec.rawGt,
        isNegativeReport: true,
        clinicalClassification: "P_LP",
        assayScope: "dtc_probe",
        probedDirectly: true,
        qcFlags,
      });
      continue;
    }

    if (rec.noCallOnly) {
      qcFlags.push("PROBED_NO_CALL");
      continue;
    }

    const sRes = strandEval.results[spec.id];
    if (sRes?.qcFlag) qcFlags.push(sRes.qcFlag);

    if (
      sRes &&
      (sRes.strandStatus === "STRAND_AMBIGUOUS_BLOCKED" ||
        sRes.strandStatus === "STRAND_FLIP_SUSPECTED_RARE_HOM")
    ) {
      warnings.push(
        `Guardia de hebra/palindrómico bloqueó ${spec.gene} ${spec.siteLabel} (${spec.rsid}): ${sRes.strandStatus}.`,
      );
      observations.push({
        canonicalKey: `${spec.gene}:${spec.siteLabel}`,
        gene: spec.gene,
        siteLabel: spec.siteLabel,
        rsid: spec.rsid,
        chrom: spec.chr,
        pos: detectedBuild === "GRCh38" ? spec.pos38 : spec.pos37,
        build: detectedBuild,
        genotype: rec.rawGt,
        isNegativeReport: true,
        clinicalClassification: "P_LP",
        assayScope: "dtc_probe",
        probedDirectly: false,
        qcFlags,
        strandStatus: sRes.strandStatus,
      });
      continue;
    }

    const varCopies = sRes
      ? sRes.variantCopies
      : rec.alleles.filter((a) => a === "I" || a === spec.variantPlus).length;

    if (varCopies === 0 && !spec.isBlacklistNoise && spec.gene !== "MT-RNR1") {
      // Do not emit false-green negatives on DTC except when tracking MT-RNR1 asymmetric 0/0
      continue;
    }

    const dipOrGt =
      spec.siteLabel.startsWith("*")
        ? varCopies === 2
          ? `${spec.siteLabel}/${spec.siteLabel}`
          : varCopies === 1
            ? `*1/${spec.siteLabel}`
            : "*1/*1"
        : rec.alleles.join("/");

    observations.push({
      canonicalKey: `${spec.gene}:${spec.siteLabel}`,
      gene: spec.gene,
      siteLabel: spec.siteLabel,
      rsid: spec.rsid,
      chrom: spec.chr,
      pos: detectedBuild === "GRCh38" ? spec.pos38 : spec.pos37,
      build: detectedBuild,
      diplotype: spec.siteLabel.startsWith("*") ? dipOrGt : undefined,
      genotype: dipOrGt,
      isNegativeReport: varCopies === 0,
      clinicalClassification: "P_LP",
      assayScope: "dtc_probe",
      probedDirectly: true,
      homoplasmicAlt: spec.gene === "MT-RNR1" ? varCopies > 0 : null,
      rs887829TtCue: spec.id === "ugt1a1_tag" && varCopies === 2,
      qcFlags,
      strandStatus: sRes?.strandStatus ?? "OK",
    });
  }

  return {
    sourceId: `dtc_${Date.now()}`,
    label: sourceLabel,
    assay: {
      platform: "DTC_ARRAY_RAW",
      lab_grade: "DTC_OR_RESEARCH",
      acquisition_mode: "PREEXISTING_IN_HAND",
      manifest_custom_probes: Array.from(manifestCustomProbes),
      has_idat: false,
      has_physical_phasing: false,
    },
    detectedBuild,
    observations,
    warnings,
  };
}

/**
 * Parse clinical/research VCF or gVCF text fixing all audited bioinformatics failure modes:
 * - RefSeq NC_* contigs + 25-contig strict Build Gate (never silently falls back UNKNOWN -> GRCh37)
 * - Decomposed multiallelic row accumulation (no last-row overwrite!)
 * - MNV decomposition & cyclic tandem-repeat indel matching + UNEXPECTED_ALT_OR_COMPLEX (UGT1A1*37!)
 * - GATK RGQ/PID/PGT, DRAGEN GQX/DPI, FORMAT/AF, INFO/MQ, INFO/R2
 * - Eliminates null DP/GQ QC bypass (Cube thresholds DP>=20, GQ>=30; mtDNA DP>=100 NUMT floor)
 * - GRCh37 REF-inversion blind-spot warnings (F5 rs6025, CYP3A5 rs776746)
 */
export function parseVcfText(
  text: string,
  sourceLabel = "VCF / WGS Local",
  options?: {
    explicitBuildOverride?: GenomeBuild | null;
    isCliaClinical?: boolean;
  },
): EvidenceSource {
  const lines = text.split(/\r?\n/);
  const headerLines: string[] = [];
  const dataLines: string[] = [];
  const observedContigs = new Set<string>();
  let isLongRead = false;
  let hasGvcfBlocks = false;

  for (const raw of lines) {
    const line = raw.trim();
    if (!line) continue;
    if (line.startsWith("#")) {
      headerLines.push(line);
      const up = line.toUpperCase();
      if (up.includes("PACBIO") || up.includes("HIFI") || up.includes("PBMM2") || up.includes("MINIMAP2")) {
        isLongRead = true;
      }
      if (up.includes("NON_REF") || up.includes("GVCFBLOCK")) {
        hasGvcfBlocks = true;
      }
      continue;
    }
    dataLines.push(line);
    const tabIdx = line.indexOf("\t");
    if (tabIdx > 0) observedContigs.add(line.slice(0, tabIdx));
  }

  const buildGate = evaluateVcfBuildGate(
    headerLines,
    Array.from(observedContigs),
    options?.explicitBuildOverride,
  );
  const warnings: string[] = [...buildGate.evidenceNotes];

  if (buildGate.blocked) {
    warnings.push(buildGate.blockReason || "Build genómico bloqueado.");
    return {
      sourceId: `vcf_${Date.now()}`,
      label: sourceLabel,
      assay: {
        platform: isLongRead ? "LONG_READ_HIFI" : "WGS_30X_SHORT",
        lab_grade: options?.isCliaClinical ? "CLIA_CAP_CLINICAL" : "DTC_OR_RESEARCH",
        acquisition_mode: "PREEXISTING_IN_HAND",
        manifest_custom_probes: [],
        has_physical_phasing: isLongRead,
      },
      detectedBuild: buildGate.detectedBuild,
      buildBlockedReason: buildGate.blockReason,
      mtGenomeKind: buildGate.mtGenomeKind,
      observations: [],
      warnings,
    };
  }

  const build = buildGate.detectedBuild;
  const platform: PlatformType = isLongRead
    ? "LONG_READ_HIFI"
    : dataLines.length < 500
      ? "NGS_PANEL"
      : "WGS_30X_SHORT";

  if (buildGate.mtGenomeKind === "LEGACY_YORUBAN_16571_BLOCKED") {
    warnings.push("chrM Yoruban legacy (16571 pb / NC_001807.4) bloqueado: desplazamiento posicional invalida MT-RNR1.");
  }

  // Group candidate records per target locus (NO overwriting decomposed multiallelic rows!)
  interface VcfParsedHit {
    spec: TargetLocusSpec;
    status: "CONFIRMED_VARIANT" | "CONFIRMED_REF" | "UNEXPECTED_ALT_OR_COMPLEX";
    varCopies: number;
    unexpectedAlleles: string[];
    dp: number | null;
    gq: number | null;
    vaf: number | null;
    mq: number | null;
    r2: number | null;
    phased: boolean;
    phaseMethod: "PS" | "GATK_PID_PGT" | "STATISTICAL_PIPE" | "UNPHASED";
    phaseBlockId: string | null;
    filterPass: boolean;
    pos: number;
    ref: string;
    altRaw: string;
  }

  const hitsBySpec = new Map<string, VcfParsedHit[]>();

  for (const line of dataLines) {
    const cols = line.split("\t");
    if (cols.length < 10) continue;
    const normChr = normalizeContig(cols[0]).canonical;
    if (!normChr) continue;
    const pos = Number(cols[1]);
    if (!Number.isFinite(pos)) continue;
    const ref = cols[3].toUpperCase();
    const alts = cols[4].split(",").map((a) => a.trim().toUpperCase());
    const filterPass = cols[6] === "PASS" || cols[6] === ".";
    const infoStr = cols[7];
    const fmtKeys = cols[8].split(":");
    const sampleVals = cols[9].split(":");
    const fmtMap = new Map<string, string>();
    for (let i = 0; i < fmtKeys.length; i++) {
      fmtMap.set(fmtKeys[i], sampleVals[i] ?? ".");
    }

    const gtRaw = fmtMap.get("GT") ?? "./.";
    if (gtRaw.includes(".")) continue;
    const isPipeGt = gtRaw.includes("|");
    const gtIndices = gtRaw.split(/[\/|]/).map((n) => Number(n));
    if (gtIndices.some((n) => !Number.isFinite(n))) continue;

    // Extract DP (FORMAT/DP ?? MIN_DP ?? DPI ?? INFO/DP) & GQ (FORMAT/GQ ?? GQX ?? RGQ)
    const parseNum = (v?: string): number | null => {
      if (!v || v === ".") return null;
      const num = Number(v.split(",")[0]);
      return Number.isFinite(num) ? num : null;
    };
    const infoMatch = (key: string): number | null => {
      const m = infoStr.match(new RegExp(`(?:^|;)${key}=([^;]+)`));
      return m ? parseNum(m[1]) : null;
    };

    const dp = parseNum(fmtMap.get("DP")) ?? parseNum(fmtMap.get("MIN_DP")) ?? parseNum(fmtMap.get("DPI")) ?? infoMatch("DP");
    const gq = parseNum(fmtMap.get("GQ")) ?? parseNum(fmtMap.get("GQX")) ?? parseNum(fmtMap.get("RGQ"));
    const mq = infoMatch("MQ");
    const r2 = infoMatch("R2") ?? infoMatch("DR2") ?? infoMatch("AR2");

    // Extract phasing (PS, GATK PID+PGT, or statistical pipe)
    const psVal = fmtMap.get("PS");
    const pidVal = fmtMap.get("PID");
    const pgtVal = fmtMap.get("PGT");
    let phased = false;
    let phaseMethod: VcfParsedHit["phaseMethod"] = "UNPHASED";
    let phaseBlockId: string | null = null;
    if (isPipeGt && psVal && psVal !== ".") {
      phased = true;
      phaseMethod = "PS";
      phaseBlockId = psVal;
    } else if (pidVal && pidVal !== "." && pgtVal && pgtVal.includes("|")) {
      phased = true;
      phaseMethod = "GATK_PID_PGT";
      phaseBlockId = pidVal;
    } else if (isPipeGt) {
      phased = false; // Statistical pipe without physical PS/PID is NOT physical phasing!
      phaseMethod = "STATISTICAL_PIPE";
    }

    const adRaw = fmtMap.get("AD");
    const adNums =
      adRaw && adRaw !== "."
        ? adRaw.split(",").map((x) => Number(x))
        : null;
    const fmtAf = parseNum(fmtMap.get("AF"));

    // Match candidate Cube loci on this chromosome (including MNV coverage & cyclic indel window)
    for (const spec of CUBE_V31_LOCI) {
      if (spec.chr !== normChr) continue;
      if (spec.chr === "MT" && buildGate.mtGenomeKind === "LEGACY_YORUBAN_16571_BLOCKED") continue;

      const targetPos = build === "GRCh38" ? spec.pos38 : spec.pos37;
      const win = spec.isIndel ? (spec.indelWindowBp ?? 12) : 0;
      const coversSnpViaMnv = !spec.isIndel && pos <= targetPos && targetPos < pos + ref.length;
      const withinIndelWindow = Boolean(spec.isIndel && Math.abs(pos - targetPos) <= win);
      if (!coversSnpViaMnv && !withinIndelWindow) continue;

      const evalRes = evaluateVcfAlleles({
        recordPos: pos,
        targetPos,
        ref,
        alts,
        gtIndices,
        isIndel: Boolean(spec.isIndel),
        expectedNormalBase: spec.normalPlus,
        expectedVariantBase: spec.variantPlus,
        expectedIndelKind: spec.indelKind,
        expectedIndelMotif: spec.indelMotif,
      });

      const vaf =
        fmtAf !== null
          ? fmtAf
          : computeExactAlleleVaf(adNums, evalRes.matchedAlleleIndices);

      const list = hitsBySpec.get(spec.id) || [];
      list.push({
        spec,
        status: evalRes.status,
        varCopies: evalRes.variantCopies,
        unexpectedAlleles: evalRes.unexpectedAlleles,
        dp,
        gq,
        vaf,
        mq,
        r2,
        phased,
        phaseMethod,
        phaseBlockId,
        filterPass,
        pos,
        ref,
        altRaw: cols[4],
      });
      hitsBySpec.set(spec.id, list);
    }
  }

  const observations: LocusObservation[] = [];

  for (const [specId, hits] of hitsBySpec.entries()) {
    const spec = CUBE_V31_LOCI.find((l) => l.id === specId)!;
    // Prioritize CONFIRMED_VARIANT or UNEXPECTED_ALT over 0/0 decomposed sibling rows!
    const chosen =
      hits.find((h) => h.status === "CONFIRMED_VARIANT") ||
      hits.find((h) => h.status === "UNEXPECTED_ALT_OR_COMPLEX") ||
      hits[0];

    const qcFlags: string[] = [];
    if (!chosen.filterPass) qcFlags.push("VCF_FILTER_NON_PASS");
    if (chosen.dp === null || chosen.gq === null) {
      qcFlags.push("QC_MISSING_DP_OR_GQ");
    } else if (chosen.dp < 20 || chosen.gq < 30) {
      qcFlags.push("NGS_LOW_DP_OR_GQ");
    }
    if (spec.chr === "MT") {
      if (buildGate.mtGenomeKind === "UNKNOWN_UNVERIFIED") {
        qcFlags.push("MT_CONTIG_LENGTH_UNVERIFIED");
      }
      if (chosen.dp === null || chosen.dp < 100) {
        qcFlags.push("LOW_MTDNA_DEPTH_NUMT_RISK");
      }
    }
    if (chosen.mq !== null && chosen.mq < 40) {
      qcFlags.push("LOW_MAPPING_QUALITY_PARALOG_RISK");
    }
    if (chosen.status === "UNEXPECTED_ALT_OR_COMPLEX") {
      qcFlags.push(`UNEXPECTED_ALT_OR_COMPLEX:${chosen.unexpectedAlleles.join(",")}`);
      warnings.push(
        `Alelo inesperado/complejo en ${spec.gene} ${spec.siteLabel} (${chosen.unexpectedAlleles.join(",")}): NUNCA marcado como normal (requiere revisión CLIA).`,
      );
    }

    const dipOrGt =
      chosen.status === "UNEXPECTED_ALT_OR_COMPLEX"
        ? `COMPLEX(${chosen.unexpectedAlleles.join(",")})`
        : spec.siteLabel.startsWith("*")
          ? chosen.varCopies === 2
            ? `${spec.siteLabel}/${spec.siteLabel}`
            : chosen.varCopies === 1
              ? `*1/${spec.siteLabel}`
              : "*1/*1"
          : chosen.varCopies === 2
            ? `${spec.variantPlus}/${spec.variantPlus}`
            : chosen.varCopies === 1
              ? `${spec.normalPlus}/${spec.variantPlus}`
              : `${spec.normalPlus}/${spec.normalPlus}`;

    observations.push({
      canonicalKey: `${spec.gene}:${spec.siteLabel}`,
      gene: spec.gene,
      siteLabel: spec.siteLabel,
      rsid: spec.rsid,
      chrom: spec.chr,
      pos: chosen.pos,
      build,
      diplotype: spec.siteLabel.startsWith("*") ? dipOrGt : undefined,
      genotype: dipOrGt,
      isNegativeReport: chosen.status === "CONFIRMED_REF",
      clinicalClassification: "P_LP",
      assayScope: "full_gene",
      probedDirectly: true,
      dp: chosen.dp,
      gq: chosen.gq,
      vaf: chosen.vaf,
      mq: chosen.mq,
      imputationR2: chosen.r2,
      formatPsPhased: chosen.phased,
      phaseMethod: chosen.phaseMethod,
      homoplasmicAlt: spec.chr === "MT" ? (chosen.vaf !== null ? chosen.vaf >= 0.85 : chosen.varCopies > 0) : null,
      qcFlags,
    });
  }

  // GRCh37 REF-inversion silent false-negative guard on variant-only VCFs (F5 rs6025, CYP3A5 rs776746)
  if (build === "GRCh37" && !hasGvcfBlocks) {
    for (const invSpec of CUBE_V31_LOCI.filter((l) => l.grch37RefIsVariant)) {
      if (!hitsBySpec.has(invSpec.id)) {
        warnings.push(
          `GRCH37_REF_IS_VARIANT_UNVERIFIABLE (${invSpec.gene} ${invSpec.rsid}): en GRCh37 el alelo de referencia ES la variante; un VCF solo-variantes omite homocigotos 0/0.`,
        );
      }
    }
  }

  return {
    sourceId: `vcf_${Date.now()}`,
    label: sourceLabel,
    assay: {
      platform,
      lab_grade: options?.isCliaClinical ? "CLIA_CAP_CLINICAL" : "DTC_OR_RESEARCH",
      acquisition_mode: "PREEXISTING_IN_HAND",
      manifest_custom_probes: [],
      has_physical_phasing: isLongRead,
    },
    detectedBuild: build,
    mtGenomeKind: buildGate.mtGenomeKind,
    observations,
    warnings,
  };
}
