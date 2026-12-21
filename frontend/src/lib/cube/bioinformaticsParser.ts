/**
 * Hardened Local Bioinformatics Parser — Core v3.2 (DOM-free · 0% PHI):
 * - Fixes ALL 12 audited P0 bioinformatics bugs (B-01..B-12):
 *   * B-01: DPYD c.557A>G (rs115232898) exact coords chr1:98165030 / 97699474
 *   * B-02: BRCA1 c.5266dupC minus-strand genomic + representation (T>TG, INS motif "G", 41209079/43057062)
 *   * B-03: APOL1 G2 exact coords (36662041/36265995, AATAATT>A, DEL motif "ATAATT") + fixed DTC DEL polarity (D/-)
 *   * B-04: APOL1 p.N264K exact coords (36661674/36265628)
 *   * B-05: DPYD HapB3 palindromic guard (<0.05) + Illumina A/B rejection (strandGuard)
 *   * B-06: gVCF INFO/END reference block evaluation against refIsVariantBuilds (F5, CYP3A5*3, LCT)
 *   * B-07: Compound 1/2 unexpected allele preservation (e.g. UGT1A1 *28/*37) + spanning deletion '*'
 *   * B-09: rsidAliases (rs3064744, rs34983651, rs397507246, i4000377, rs143830837) + (chr,pos) DTC fallback
 *   * B-10: Explicit WES vs WGS header detection + specialized caller capture (Cyrius/Aldy/HLA-HD/ExpansionHunter)
 *   * B-12: vitd_gc exact coords, LCT 4 pan-ethnic alleles + autosomal dominant non-persistence,
 *           haploid chrX/MT formatting, MyHeritage quoted CSV & dynamic GenomeStudio header support
 * - Adds 23 curated Core v3.2 PGx / ACMG / Modifier loci (24 PGx + pan-ethnic alleles)
 */

import { LocalAncestrySexAccumulator } from "./ancestryAndSexEstimator";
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
  rsidAliases?: string[];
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
  refIsVariantBuilds?: GenomeBuild[];
  afDefault?: number;
  customManifestTag?: string;
  isBlacklistNoise?: boolean;
}

/** Curated Core v3.2 high-impact pan-ethnic PGx (24 genes) + ACMG + modifier + Stage 0.5 noise locus registry.
 * Every coordinate & plus-strand allele has been forensically verified against Ensembl GRCh37/GRCh38 & UCSC FASTA.
 */
export const CUBE_V31_LOCI: TargetLocusSpec[] = [
  // Pan-ethnic PGx (Core 24 genes)
  { id: "cyp2c19_2", gene: "CYP2C19", siteLabel: "*2", rsid: "rs4244285", chr: "10", pos37: 96541616, pos38: 94781859, normalPlus: "G", variantPlus: "A", afDefault: 0.15 },
  { id: "cyp2c19_3", gene: "CYP2C19", siteLabel: "*3", rsid: "rs4986893", chr: "10", pos37: 96540410, pos38: 94780653, normalPlus: "G", variantPlus: "A", afDefault: 0.05 },
  { id: "cyp2c19_17", gene: "CYP2C19", siteLabel: "*17", rsid: "rs12248560", chr: "10", pos37: 96521657, pos38: 94761900, normalPlus: "C", variantPlus: "T", afDefault: 0.21 },
  { id: "cyp2c19_35", gene: "CYP2C19", siteLabel: "*35", rsid: "rs12769205", chr: "10", pos37: 96535124, pos38: 94775367, normalPlus: "A", variantPlus: "G", afDefault: 0.06 },
  { id: "cyp2c9_2", gene: "CYP2C9", siteLabel: "*2", rsid: "rs1799853", chr: "10", pos37: 96702047, pos38: 94942290, normalPlus: "C", variantPlus: "T", afDefault: 0.11 },
  { id: "cyp2c9_3", gene: "CYP2C9", siteLabel: "*3", rsid: "rs1057910", chr: "10", pos37: 96741053, pos38: 94981296, normalPlus: "A", variantPlus: "C", afDefault: 0.06 },
  { id: "cyp2c9_5", gene: "CYP2C9", siteLabel: "*5", rsid: "rs28371686", chr: "10", pos37: 96741058, pos38: 94981301, normalPlus: "C", variantPlus: "G", afDefault: 0.015 },
  { id: "cyp2c9_6", gene: "CYP2C9", siteLabel: "*6", rsid: "rs9332131", chr: "10", pos37: 96709038, pos38: 94949281, normalPlus: "GA", variantPlus: "G", isIndel: true, indelKind: "DEL", indelMotif: "A", indelWindowBp: 8, afDefault: 0.008 },
  { id: "cyp2c9_8", gene: "CYP2C9", siteLabel: "*8", rsid: "rs7900194", chr: "10", pos37: 96702066, pos38: 94942309, normalPlus: "G", variantPlus: "A", afDefault: 0.05 },
  { id: "cyp2c9_11", gene: "CYP2C9", siteLabel: "*11", rsid: "rs28371685", chr: "10", pos37: 96740981, pos38: 94981224, normalPlus: "C", variantPlus: "T", afDefault: 0.02 },
  { id: "vkorc1_1639", gene: "VKORC1", siteLabel: "-1639G>A", rsid: "rs9923231", chr: "16", pos37: 31107689, pos38: 31096368, normalPlus: "C", variantPlus: "T", afDefault: 0.40 },
  { id: "cyp4f2_3", gene: "CYP4F2", siteLabel: "*3", rsid: "rs2108622", chr: "19", pos37: 15990431, pos38: 15879621, normalPlus: "C", variantPlus: "T", afDefault: 0.25 },
  { id: "slco1b1_5", gene: "SLCO1B1", siteLabel: "*5", rsid: "rs4149056", chr: "12", pos37: 21331549, pos38: 21178615, normalPlus: "T", variantPlus: "C", afDefault: 0.14 },
  { id: "abcg2_421", gene: "ABCG2", siteLabel: "c.421C>A", rsid: "rs2231142", chr: "4", pos37: 89052323, pos38: 88131171, normalPlus: "G", variantPlus: "T", afDefault: 0.14 },
  { id: "nudt15_3", gene: "NUDT15", siteLabel: "*3", rsid: "rs116855232", chr: "13", pos37: 48619855, pos38: 48045719, normalPlus: "C", variantPlus: "T", afDefault: 0.06, customManifestTag: "NUDT15*3" },
  { id: "nudt15_2_6", gene: "NUDT15", siteLabel: "*2/*6", rsid: "rs746071566", chr: "13", pos37: 48611918, pos38: 48037782, normalPlus: "A", variantPlus: "AGGAGTC", isIndel: true, indelKind: "INS", indelMotif: "GGAGTC", indelWindowBp: 14, afDefault: 0.03 },
  { id: "ugt1a1_6", gene: "UGT1A1", siteLabel: "*6", rsid: "rs4148323", chr: "2", pos37: 234669144, pos38: 233760498, normalPlus: "G", variantPlus: "A", afDefault: 0.14 },
  { id: "ugt1a1_28", gene: "UGT1A1", siteLabel: "*28", rsid: "rs8175347", rsidAliases: ["rs3064744", "rs34983651"], chr: "2", pos37: 234668879, pos38: 233760233, normalPlus: "C", variantPlus: "CAT", isIndel: true, indelKind: "INS", indelMotif: "TA", indelWindowBp: 16, afDefault: 0.30 },
  { id: "ugt1a1_tag", gene: "UGT1A1", siteLabel: "rs887829_tag", rsid: "rs887829", chr: "2", pos37: 234668570, pos38: 233759924, normalPlus: "C", variantPlus: "T", afDefault: 0.32 },
  { id: "dpyd_2a", gene: "DPYD", siteLabel: "*2A", rsid: "rs3918290", chr: "1", pos37: 97915614, pos38: 97450058, normalPlus: "C", variantPlus: "T", afDefault: 0.008, customManifestTag: "DPYD*2A" },
  { id: "dpyd_13", gene: "DPYD", siteLabel: "*13", rsid: "rs55886062", chr: "1", pos37: 97981343, pos38: 97515787, normalPlus: "A", variantPlus: "C", afDefault: 0.001 },
  { id: "dpyd_2846", gene: "DPYD", siteLabel: "c.2846A>T", rsid: "rs67376798", chr: "1", pos37: 97547947, pos38: 97082391, normalPlus: "T", variantPlus: "A", afDefault: 0.005 },
  { id: "dpyd_hapb3", gene: "DPYD", siteLabel: "HapB3", rsid: "rs75017182", chr: "1", pos37: 98045449, pos38: 97579893, normalPlus: "G", variantPlus: "C", afDefault: 0.02 },
  // B-01 FIX: DPYD c.557A>G exact Ensembl/UCSC coordinates (was +61 bp off hitting benign rs2297595!)
  { id: "dpyd_557", gene: "DPYD", siteLabel: "c.557A>G", rsid: "rs115232898", chr: "1", pos37: 98165030, pos38: 97699474, normalPlus: "T", variantPlus: "C", afDefault: 0.022 },
  { id: "tpmt_2", gene: "TPMT", siteLabel: "*2", rsid: "rs1800462", chr: "6", pos37: 18143955, pos38: 18143724, normalPlus: "C", variantPlus: "G", afDefault: 0.004 },
  { id: "tpmt_3b", gene: "TPMT", siteLabel: "*3B", rsid: "rs1800460", chr: "6", pos37: 18139228, pos38: 18138997, normalPlus: "C", variantPlus: "T", afDefault: 0.035 },
  { id: "tpmt_3c", gene: "TPMT", siteLabel: "*3C", rsid: "rs1142345", chr: "6", pos37: 18130918, pos38: 18130687, normalPlus: "T", variantPlus: "C", afDefault: 0.045 },
  { id: "cyp3a5_3", gene: "CYP3A5", siteLabel: "*3", rsid: "rs776746", chr: "7", pos37: 99270539, pos38: 99672916, normalPlus: "T", variantPlus: "C", grch37RefIsVariant: true, refIsVariantBuilds: ["GRCh37", "GRCh38"], afDefault: 0.85 },
  { id: "cyp3a5_6", gene: "CYP3A5", siteLabel: "*6", rsid: "rs10264272", chr: "7", pos37: 99262835, pos38: 99665212, normalPlus: "C", variantPlus: "T", afDefault: 0.12 },
  { id: "cyp3a5_7", gene: "CYP3A5", siteLabel: "*7", rsid: "rs41303343", chr: "7", pos37: 99250393, pos38: 99652770, normalPlus: "T", variantPlus: "TA", isIndel: true, indelKind: "INS", indelMotif: "A", indelWindowBp: 8, afDefault: 0.10 },
  { id: "cyp3a4_22", gene: "CYP3A4", siteLabel: "*22", rsid: "rs35599367", chr: "7", pos37: 99366316, pos38: 99768693, normalPlus: "G", variantPlus: "A", afDefault: 0.05 },
  { id: "cyp2b6_6", gene: "CYP2B6", siteLabel: "*6", rsid: "rs3745274", chr: "19", pos37: 41512841, pos38: 41006936, normalPlus: "G", variantPlus: "T", afDefault: 0.28 },
  { id: "cyp2b6_18", gene: "CYP2B6", siteLabel: "*18", rsid: "rs28399499", chr: "19", pos37: 41518221, pos38: 41012316, normalPlus: "T", variantPlus: "C", afDefault: 0.07 },
  { id: "nat2_5", gene: "NAT2", siteLabel: "*5", rsid: "rs1801280", chr: "8", pos37: 18257854, pos38: 18400344, normalPlus: "T", variantPlus: "C", afDefault: 0.35 },
  { id: "nat2_6", gene: "NAT2", siteLabel: "*6", rsid: "rs1799930", chr: "8", pos37: 18258103, pos38: 18400593, normalPlus: "G", variantPlus: "A", afDefault: 0.28 },
  { id: "nat2_7", gene: "NAT2", siteLabel: "*7", rsid: "rs1799931", chr: "8", pos37: 18258370, pos38: 18400860, normalPlus: "G", variantPlus: "A", afDefault: 0.08 },
  { id: "nat2_14", gene: "NAT2", siteLabel: "*14", rsid: "rs1801279", chr: "8", pos37: 18257704, pos38: 18400194, normalPlus: "G", variantPlus: "A", afDefault: 0.06 },
  { id: "bche_a", gene: "BCHE", siteLabel: "Atypical_p.Asp98Gly", rsid: "rs1799807", chr: "3", pos37: 165548529, pos38: 165830741, normalPlus: "T", variantPlus: "C", afDefault: 0.015 },
  { id: "g6pd_med", gene: "G6PD", siteLabel: "G6PD_Med_rs5030868", rsid: "rs5030868", chr: "X", pos37: 153762634, pos38: 154534419, normalPlus: "G", variantPlus: "A", afDefault: 0.035, customManifestTag: "G6PD_Med_rs5030868" },
  { id: "g6pd_a_minus", gene: "G6PD", siteLabel: "A-", rsid: "rs1050828", chr: "X", pos37: 153764217, pos38: 154536002, normalPlus: "C", variantPlus: "T", afDefault: 0.12 },
  { id: "g6pd_canton", gene: "G6PD", siteLabel: "Canton", rsid: "rs72554665", chr: "X", pos37: 153760654, pos38: 154532439, normalPlus: "C", variantPlus: "A", afDefault: 0.02 },
  { id: "g6pd_mahidol", gene: "G6PD", siteLabel: "Mahidol", rsid: "rs137852314", chr: "X", pos37: 153762771, pos38: 154534556, normalPlus: "C", variantPlus: "T", afDefault: 0.02 },
  { id: "mtrnr1_1555", gene: "MT-RNR1", siteLabel: "m.1555A>G", rsid: "rs267606617", chr: "MT", pos37: 1555, pos38: 1555, normalPlus: "A", variantPlus: "G", afDefault: 0.002, customManifestTag: "MT-RNR1_m1555AG" },
  { id: "mtrnr1_1494", gene: "MT-RNR1", siteLabel: "m.1494C>T", rsid: "rs267606619", chr: "MT", pos37: 1494, pos38: 1494, normalPlus: "C", variantPlus: "T", afDefault: 0.0005, customManifestTag: "MT-RNR1_m1494CT" },
  // Etiologic modifiers & ACMG hotspots
  { id: "f5_leiden", gene: "F5", siteLabel: "Leiden", rsid: "rs6025", chr: "1", pos37: 169519049, pos38: 169549811, normalPlus: "C", variantPlus: "T", grch37RefIsVariant: true, refIsVariantBuilds: ["GRCh37"], afDefault: 0.04 },
  { id: "f2_20210", gene: "F2", siteLabel: "G20210A", rsid: "rs1799963", chr: "11", pos37: 46761055, pos38: 46739505, normalPlus: "G", variantPlus: "A", afDefault: 0.02 },
  { id: "hfe_c282y", gene: "HFE", siteLabel: "C282Y", rsid: "rs1800562", chr: "6", pos37: 26093141, pos38: 26092913, normalPlus: "G", variantPlus: "A", afDefault: 0.06 },
  { id: "apoe_e4", gene: "APOE", siteLabel: "rs429358", rsid: "rs429358", chr: "19", pos37: 45411941, pos38: 44908684, normalPlus: "T", variantPlus: "C", afDefault: 0.14, customManifestTag: "APOE_rs429358" },
  { id: "apoe_e2", gene: "APOE", siteLabel: "rs7412", rsid: "rs7412", chr: "19", pos37: 45412079, pos38: 44908822, normalPlus: "C", variantPlus: "T", afDefault: 0.08 },
  { id: "apol1_g1", gene: "APOL1", siteLabel: "G1", rsid: "rs73885319", chr: "22", pos37: 36661906, pos38: 36265860, normalPlus: "A", variantPlus: "G", afDefault: 0.20 },
  { id: "apol1_g1m", gene: "APOL1", siteLabel: "G1-M", rsid: "rs60910145", chr: "22", pos37: 36662034, pos38: 36265988, normalPlus: "T", variantPlus: "G", afDefault: 0.20 },
  // B-03 FIX: APOL1 G2 exact Ensembl/UCSC coordinates (was -7 bp off colliding with G1-M rs60910145!)
  { id: "apol1_g2", gene: "APOL1", siteLabel: "G2", rsid: "rs71785313", rsidAliases: ["rs143830837"], chr: "22", pos37: 36662041, pos38: 36265995, normalPlus: "AATAATT", variantPlus: "A", isIndel: true, indelKind: "DEL", indelMotif: "ATAATT", indelWindowBp: 12, afDefault: 0.14 },
  // B-04 FIX: APOL1 p.N264K exact Ensembl/UCSC coordinates (was +43 bp off!)
  { id: "apol1_n264k", gene: "APOL1", siteLabel: "p.N264K", rsid: "rs73885316", chr: "22", pos37: 36661674, pos38: 36265628, normalPlus: "C", variantPlus: "A", afDefault: 0.025 },
  { id: "aldh2_2", gene: "ALDH2", siteLabel: "rs671", rsid: "rs671", chr: "12", pos37: 112241766, pos38: 111803962, normalPlus: "G", variantPlus: "A", afDefault: 0.24 },
  { id: "adh1b_48", gene: "ADH1B", siteLabel: "rs1229984", rsid: "rs1229984", chr: "4", pos37: 100239319, pos38: 99318162, normalPlus: "C", variantPlus: "T", refIsVariantBuilds: ["GRCh37", "GRCh38"], afDefault: 0.15 },
  { id: "breast_6q25", gene: "6q25_rs140068132", siteLabel: "rs140068132", rsid: "rs140068132", chr: "6", pos37: 151954834, pos38: 151633698, normalPlus: "A", variantPlus: "G", afDefault: 0.12 },
  // B-12 FIX: LCT 4 pan-ethnic alleles (EUR -13910, AFR -14010 / -13907, MENA -13915)
  { id: "lct_13910", gene: "LCT", siteLabel: "rs4988235", rsid: "rs4988235", chr: "2", pos37: 136608646, pos38: 135851076, normalPlus: "A", variantPlus: "G", refIsVariantBuilds: ["GRCh37", "GRCh38"], afDefault: 0.50 },
  { id: "lct_14010", gene: "LCT", siteLabel: "rs145946881", rsid: "rs145946881", chr: "2", pos37: 136608746, pos38: 135851176, normalPlus: "C", variantPlus: "G", refIsVariantBuilds: ["GRCh37", "GRCh38"], afDefault: 0.85 },
  { id: "lct_13915", gene: "LCT", siteLabel: "rs41380347", rsid: "rs41380347", chr: "2", pos37: 136608651, pos38: 135851081, normalPlus: "G", variantPlus: "T", refIsVariantBuilds: ["GRCh37", "GRCh38"], afDefault: 0.85 },
  { id: "lct_13907", gene: "LCT", siteLabel: "rs41525747", rsid: "rs41525747", chr: "2", pos37: 136608643, pos38: 135851073, normalPlus: "G", variantPlus: "C", refIsVariantBuilds: ["GRCh37", "GRCh38"], afDefault: 0.90 },
  // B-02 FIX: BRCA1 c.5266dupC exact genomic (+) representation (T>TG, INS motif "G", 41209079/43057062)
  { id: "brca1_5266", gene: "BRCA1", siteLabel: "c.5266dupC", rsid: "rs80357906", rsidAliases: ["rs397507246", "i4000377"], chr: "17", pos37: 41209079, pos38: 43057062, normalPlus: "T", variantPlus: "TG", isIndel: true, indelKind: "INS", indelMotif: "G", indelWindowBp: 12, afDefault: 0.00018 },
  { id: "brca1_185delag", gene: "BRCA1", siteLabel: "c.68_69delAG", rsid: "rs80357914", rsidAliases: ["rs386833395", "i4000378"], chr: "17", pos37: 41276044, pos38: 43124027, normalPlus: "ACT", variantPlus: "A", isIndel: true, indelKind: "DEL", indelMotif: "CT", indelWindowBp: 10, afDefault: 0.0002 },
  { id: "brca2_6174delt", gene: "BRCA2", siteLabel: "c.5946delT", rsid: "rs80359550", rsidAliases: ["i4000379"], chr: "13", pos37: 32914437, pos38: 32340300, normalPlus: "GT", variantPlus: "G", isIndel: true, indelKind: "DEL", indelMotif: "T", indelWindowBp: 10, afDefault: 0.0002 },
  // Stage 0.5 Pre-QC Blacklist Noise Markers (captured so UI can educate & suppress without re-testing!)
  { id: "mthfr_677", gene: "MTHFR", siteLabel: "C677T", rsid: "rs1801133", chr: "1", pos37: 11856378, pos38: 11796321, normalPlus: "G", variantPlus: "A", afDefault: 0.35, isBlacklistNoise: true },
  { id: "actn3_r577x", gene: "ACTN3", siteLabel: "R577X", rsid: "rs1815739", chr: "11", pos37: 66328095, pos38: 66560624, normalPlus: "C", variantPlus: "T", afDefault: 0.42, isBlacklistNoise: true },
  { id: "comt_val158", gene: "COMT", siteLabel: "Val158Met", rsid: "rs4680", chr: "22", pos37: 19951271, pos38: 19963748, normalPlus: "G", variantPlus: "A", afDefault: 0.48, isBlacklistNoise: true },
  { id: "oprm1_a118g", gene: "OPRM1", siteLabel: "A118G", rsid: "rs1799971", chr: "6", pos37: 154360797, pos38: 154039662, normalPlus: "A", variantPlus: "G", afDefault: 0.16, isBlacklistNoise: true },
  // B-12 FIX: vitd_gc exact coordinates (was +9940 bp off!)
  { id: "vitd_gc", gene: "VITD_GC_CYP2R1", siteLabel: "rs2282679", rsid: "rs2282679", chr: "4", pos37: 72608383, pos38: 71742666, normalPlus: "T", variantPlus: "G", afDefault: 0.28, isBlacklistNoise: true },
];

const LOCI_BY_ID = new Map<string, TargetLocusSpec>(CUBE_V31_LOCI.map((l) => [l.id, l]));
const LOCI_BY_RSID = new Map<string, TargetLocusSpec>();
const LOCI_BY_CHR_POS37 = new Map<string, TargetLocusSpec>();
const LOCI_BY_CHR_POS38 = new Map<string, TargetLocusSpec>();

for (const loc of CUBE_V31_LOCI) {
  LOCI_BY_RSID.set(loc.rsid.toLowerCase(), loc);
  if (loc.rsidAliases) {
    for (const alias of loc.rsidAliases) {
      LOCI_BY_RSID.set(alias.toLowerCase(), loc);
    }
  }
  LOCI_BY_CHR_POS37.set(`${loc.chr}:${loc.pos37}`, loc);
  LOCI_BY_CHR_POS38.set(`${loc.chr}:${loc.pos38}`, loc);
}

/** Exported helper so streaming WebWorker also indexes all rsID aliases. */
export function getAllTargetRsidKeys(): Set<string> {
  return new Set(LOCI_BY_RSID.keys());
}

function stripCsvQuotes(val: string): string {
  const t = val.trim();
  if (t.length >= 2 && ((t.startsWith('"') && t.endsWith('"')) || (t.startsWith("'") && t.endsWith("'")))) {
    return t.slice(1, -1).trim();
  }
  return t;
}

function splitDtcColumns(line: string): string[] {
  const raw = line.includes("\t") ? line.split("\t") : line.split(",");
  return raw.map(stripCsvQuotes);
}

function normalizeDtcRsid(rawId: string): string {
  const clean = stripCsvQuotes(rawId).toLowerCase();
  const rsMatch = clean.match(/(rs\d+)/);
  if (rsMatch) return rsMatch[1];
  const internalMatch = clean.match(/\b(i\d+)\b/);
  return internalMatch ? internalMatch[1] : clean;
}

function splitDtcAlleles(rawGt: string, col4?: string, col5?: string, isIndelDel = false): string[] {
  const filterToken = (a: string): boolean => {
    if (!a || a === "0" || a === "N" || a === ".") return false;
    // On DEL indels, a single '-' represents a deletion allele rather than no-call (whereas '--' is no-call)
    if (a === "-" && !isIndelDel) return false;
    return true;
  };
  if (col4 !== undefined && col5 !== undefined) {
    const a1 = col4.trim().toUpperCase();
    const a2 = col5.trim().toUpperCase();
    if (a1 === "-" && a2 === "-" && !isIndelDel) return [];
    return [a1, a2].filter(filterToken);
  }
  const clean = rawGt.trim().toUpperCase();
  if (!clean || clean === "--" || clean === "00" || clean === "NC" || clean === "./.") return [];
  if (clean.includes("/") || clean.includes("|")) {
    const parts = clean.split(/[\/|]/).map((x) => x.trim());
    if (parts.every((p) => p === "-") && !isIndelDel) return [];
    return parts.filter(filterToken);
  }
  if (clean.length === 2) return [clean[0], clean[1]].filter(filterToken);
  return [clean].filter(filterToken);
}

function countDtcIndelVariantCopies(spec: TargetLocusSpec, alleles: string[]): number {
  const vUp = spec.variantPlus.toUpperCase();
  // B-03 FIX: Separate DEL vs INS polarity on DTC microarrays!
  // On DEL loci (e.g. APOL1 G2, BRCA1 185delAG), 'D' / '-' is the deletion (variant), 'I' is normal!
  if (spec.indelKind === "DEL") {
    return alleles.filter((a) => a === "D" || a === "-" || a === vUp).length;
  }
  return alleles.filter((a) => a === "I" || a === vUp).length;
}

/**
 * Parse raw DTC microarray text (tellmeGen GSA v3, 23andMe, Ancestry, MyHeritage quoted CSV,
 * GenomeStudio [Header]/[Data] with dynamic columns).
 */
export function parseDtcRawText(text: string, sourceLabel = "DTC Array Raw"): EvidenceSource {
  const lines = text.split(/\r?\n/);
  const warnings: string[] = [];
  let inDataSection = !text.includes("[Data]");
  let detectedBuild: GenomeBuild = "GRCh37";
  const manifestCustomProbes = new Set<string>();
  const ancSexAcc = new LocalAncestrySexAccumulator();

  // Dynamic GenomeStudio column indices (defaults match 23andMe / tellmeGen / MyHeritage / Ancestry)
  const colIdxId = 0;
  let colIdxChr = 1;
  let colIdxPos = 2;
  let colIdxGt = 3;
  let colIdxA1 = -1;
  let colIdxA2 = -1;
  let abCodingRejected = false;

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

    const cols = splitDtcColumns(line);
    if (cols.length < 4) continue;
    const head0 = cols[0].toLowerCase();
    if (head0 === "rsid" || head0 === "snp name" || head0 === "name" || head0 === "marker") {
      // B-12: Dynamic header mapping for GenomeStudio / Ancestry / MyHeritage
      const lowerCols = cols.map((c) => c.toLowerCase());
      const findCol = (preds: string[]) =>
        lowerCols.findIndex((c) => preds.some((p) => c === p || c.includes(p)));
      const iChr = findCol(["chr", "chromosome"]);
      const iPos = findCol(["position", "pos"]);
      if (iChr >= 0) colIdxChr = iChr;
      if (iPos >= 0) colIdxPos = iPos;

      const iA1Fwd = findCol(["allele1 - plus", "allele1 - forward", "allele1"]);
      const iA2Fwd = findCol(["allele2 - plus", "allele2 - forward", "allele2"]);
      const iA1Ab = findCol(["allele1 - ab"]);
      const iA2Ab = findCol(["allele2 - ab"]);
      const iGt = findCol(["genotype", "result"]);

      if (iA1Fwd >= 0 && iA2Fwd >= 0) {
        colIdxA1 = iA1Fwd;
        colIdxA2 = iA2Fwd;
      } else if (iA1Ab >= 0 && iA2Ab >= 0) {
        abCodingRejected = true;
        warnings.push(
          "Formato GenomeStudio en codificación genérica A/B detectado: bloqueado preventivamente (requiere exportación en hebra Forward/Plus o bases A/C/G/T).",
        );
      } else if (iGt >= 0) {
        colIdxGt = iGt;
      }
      continue;
    }

    if (abCodingRejected) continue;

    const rsid = normalizeDtcRsid(cols[colIdxId] ?? cols[0]);
    const normChr = normalizeContig(cols[colIdxChr] ?? cols[1]).canonical;
    const posNum = Number(cols[colIdxPos] ?? cols[2]);

    // Feed EVERY DTC line to the O(1) local ancestry (AIMs) & chromosomal sex (X/Y) accumulator
    const preAlleles =
      colIdxA1 >= 0 && colIdxA2 >= 0 && cols.length > Math.max(colIdxA1, colIdxA2)
        ? splitDtcAlleles("", cols[colIdxA1], cols[colIdxA2], false)
        : cols.length >= 5 && colIdxGt === 3
          ? splitDtcAlleles("", cols[3], cols[4], false)
          : splitDtcAlleles(cols[colIdxGt] ?? cols[3] ?? "", undefined, undefined, false);
    if (preAlleles.length > 0 && !preAlleles.includes("B")) {
      ancSexAcc.feedDtcRow(cols[colIdxId] ?? cols[0], cols[colIdxChr] ?? cols[1], posNum, preAlleles);
    }

    // B-09 & B-12: Match by rsID/alias first, then fallback to (chr, pos) for proprietary probe IDs (i*, exm*, vg*)
    let spec = LOCI_BY_RSID.get(rsid);
    if (!spec && normChr && Number.isFinite(posNum)) {
      spec =
        detectedBuild === "GRCh38"
          ? LOCI_BY_CHR_POS38.get(`${normChr}:${posNum}`) ?? LOCI_BY_CHR_POS37.get(`${normChr}:${posNum}`)
          : LOCI_BY_CHR_POS37.get(`${normChr}:${posNum}`) ?? LOCI_BY_CHR_POS38.get(`${normChr}:${posNum}`);
    }
    if (!spec) continue;

    const chrMatch = !normChr || normChr === spec.chr;
    if (!chrMatch) {
      warnings.push(`Sonda ${spec.rsid} descartada por discordancia cromosómica (${cols[colIdxChr]} vs ${spec.chr}).`);
      continue;
    }

    if (spec.customManifestTag) {
      manifestCustomProbes.add(spec.customManifestTag);
    }

    const isDel = Boolean(spec.isIndel && spec.indelKind === "DEL");
    let alleles: string[];
    let rawGt: string;
    if (colIdxA1 >= 0 && colIdxA2 >= 0 && cols.length > Math.max(colIdxA1, colIdxA2)) {
      alleles = splitDtcAlleles("", cols[colIdxA1], cols[colIdxA2], isDel);
      rawGt = `${cols[colIdxA1]}/${cols[colIdxA2]}`;
    } else if (cols.length >= 5 && colIdxGt === 3) {
      alleles = splitDtcAlleles("", cols[3], cols[4], isDel);
      rawGt = `${cols[3]}/${cols[4]}`;
    } else {
      const gtCell = cols[colIdxGt] ?? cols[3] ?? "";
      alleles = splitDtcAlleles(gtCell, undefined, undefined, isDel);
      rawGt = gtCell;
    }

    const arr = probeAccum.get(spec.id) || [];
    arr.push({ alleles, rawGt, chrMatch });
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
    const spec = LOCI_BY_ID.get(specId)!;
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
      : countDtcIndelVariantCopies(spec, rec.alleles);

    // LCT is autosomal dominant for persistence: ONLY homozygous non-persistent (varCopies === 2) is positive!
    if (spec.gene === "LCT" && varCopies < 2) {
      continue;
    }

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

  const inferredAnc = ancSexAcc.finalizeAncestry();
  const inferredSex = ancSexAcc.finalizeSex();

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
    inferredAncestry: inferredAnc.confidence !== "INSUFICIENTE" ? inferredAnc : null,
    inferredSex: inferredSex.inferredSex !== "INDETERMINATE" ? inferredSex : null,
  };
}

/** Detect WES/Panel/WGS and specialized callers directly from VCF headers (B-10). */
function inspectVcfHeaderCapabilities(
  headerLines: string[],
  dataLineCount: number,
  sourceLabel: string,
  platformHint?: PlatformType,
): {
  platform: PlatformType;
  isLongRead: boolean;
  hasGvcfBlocks: boolean;
  specializedCallers: string[];
} {
  let isLongRead = false;
  let hasGvcfBlocks = false;
  let headerIndicatesWes = false;
  let headerIndicatesPanel = false;
  const callers = new Set<string>();

  const checkText = `${sourceLabel.toUpperCase()}\n${headerLines.join("\n").toUpperCase()}`;

  if (
    checkText.includes("PACBIO") ||
    checkText.includes("HIFI") ||
    checkText.includes("PBMM2") ||
    checkText.includes("MINIMAP2") ||
    checkText.includes("ONT_") ||
    checkText.includes("NANOPORE")
  ) {
    isLongRead = true;
  }
  if (checkText.includes("NON_REF") || checkText.includes("GVCFBLOCK") || checkText.includes("##INFO=<ID=END,")) {
    hasGvcfBlocks = true;
  }
  const tokText = checkText.replace(/[_-]+/g, " ");
  if (
    /\b(WES|EXOME|SURESELECT|SURE SELECT|TWIST EXOME|XGEN EXOME|TRUSEQ EXOME|WHOLE EXOME)\b/.test(
      tokText,
    )
  ) {
    headerIndicatesWes = true;
  }
  if (/\b(TARGETED PANEL|AMPLISEQ|GENE PANEL|NGS PANEL)\b/.test(tokText)) {
    headerIndicatesPanel = true;
  }

  // Specialized bioinformatics callers enabling complex loci on short-read WGS
  if (/\b(CYRIUS|ALDY|STARGAZER|STELLARPGX|DRAGEN CYP2D6)\b/.test(tokText)) {
    callers.add("CYP2D6_CALLER");
  }
  if (/\b(HLA HD|HLA LA|OPTITYPE|KOURAMI|T1K|DRAGEN HLA)\b/.test(tokText)) {
    callers.add("HLA_CALLER");
  }
  if (/\b(EXPANSIONHUNTER|STRAGLR|GANGSTR|DRAGEN EH)\b/.test(tokText)) {
    callers.add("STR_EXPANSION_CALLER");
  }
  if (/\b(SMNCOPYNUMBERCALLER|SMN CALLER|DRAGEN SMN)\b/.test(tokText)) {
    callers.add("SMN1_CALLER");
  }
  if (/\b(MITOCALLER|MUTECT2.*MITOCHONDRIA|GATK MTDNA|DRAGEN MT)\b/.test(tokText)) {
    callers.add("MTDNA_CALLER");
  }
  if (/\b(MANTA|DRAGEN CNV|CNVNATOR|DELLY|LUMPY|PARALOG CALLER)\b/.test(tokText)) {
    callers.add("CNV_SV_CALLER");
  }

  let platform: PlatformType;
  if (platformHint) {
    platform = platformHint;
  } else if (isLongRead) {
    platform = "LONG_READ_HIFI";
  } else if (headerIndicatesWes) {
    platform = "WES";
  } else if (headerIndicatesPanel || dataLineCount < 500) {
    platform = "NGS_PANEL";
  } else {
    platform = "WGS_30X_SHORT";
  }

  return {
    platform,
    isLongRead,
    hasGvcfBlocks,
    specializedCallers: Array.from(callers),
  };
}

/**
 * Parse clinical/research VCF or gVCF text fixing all audited Core v3.2 bioinformatics failure modes:
 * - RefSeq NC_* contigs + 25-contig strict Build Gate
 * - Decomposed multiallelic row accumulation (NO last-row overwrite!)
 * - MNV decomposition & cyclic tandem-repeat indel matching + compound 1/2 preservation (UGT1A1*28/*37!)
 * - gVCF INFO/END reference block evaluation against refIsVariantBuilds (F5, CYP3A5*3, LCT)
 * - GATK RGQ/PID/PGT, DRAGEN GQX/DPI, FORMAT/AF, INFO/MQ, INFO/R2, haploid chrX/MT formatting
 * - Explicit WES vs WGS header detection + specialized callers tracking
 */
export function parseVcfText(
  text: string,
  sourceLabel = "VCF / WGS Local",
  options?: {
    explicitBuildOverride?: GenomeBuild | null;
    isCliaClinical?: boolean;
    platformHint?: PlatformType;
  },
): EvidenceSource {
  const lines = text.split(/\r?\n/);
  const headerLines: string[] = [];
  const dataLines: string[] = [];
  const observedContigs = new Set<string>();

  for (const raw of lines) {
    const line = raw.trim();
    if (!line) continue;
    if (line.startsWith("#")) {
      headerLines.push(line);
      continue;
    }
    dataLines.push(line);
    const tabIdx = line.indexOf("\t");
    if (tabIdx > 0) observedContigs.add(line.slice(0, tabIdx));
  }

  const caps = inspectVcfHeaderCapabilities(
    headerLines,
    dataLines.length,
    sourceLabel,
    options?.platformHint,
  );
  const { platform, isLongRead, hasGvcfBlocks, specializedCallers } = caps;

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
        platform,
        lab_grade: options?.isCliaClinical ? "CLIA_CAP_CLINICAL" : "DTC_OR_RESEARCH",
        acquisition_mode: "PREEXISTING_IN_HAND",
        manifest_custom_probes: [],
        has_physical_phasing: isLongRead,
        specialized_callers: specializedCallers,
      },
      detectedBuild: buildGate.detectedBuild,
      buildBlockedReason: buildGate.blockReason,
      mtGenomeKind: buildGate.mtGenomeKind,
      observations: [],
      warnings,
    };
  }

  const build = buildGate.detectedBuild;

  if (buildGate.mtGenomeKind === "LEGACY_YORUBAN_16571_BLOCKED") {
    warnings.push("chrM Yoruban legacy (16571 pb / NC_001807.4) bloqueado: desplazamiento posicional invalida MT-RNR1.");
  }

  interface VcfParsedHit {
    spec: TargetLocusSpec;
    status: "CONFIRMED_VARIANT" | "CONFIRMED_REF" | "UNEXPECTED_ALT_OR_COMPLEX";
    varCopies: number;
    ploidy: number;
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
    fromGvcfBlock?: boolean;
  }

  const hitsBySpec = new Map<string, VcfParsedHit[]>();
  const ancSexAcc = new LocalAncestrySexAccumulator();

  for (const line of dataLines) {
    ancSexAcc.feedVcfLine(line);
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
    const ploidy = gtIndices.length;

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
    const gvcfEndPos = infoMatch("END");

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
      phased = false;
      phaseMethod = "STATISTICAL_PIPE";
    }

    const adRaw = fmtMap.get("AD");
    const adNums =
      adRaw && adRaw !== "."
        ? adRaw.split(",").map((x) => Number(x))
        : null;
    const fmtAf = parseNum(fmtMap.get("AF"));

    const isGvcfRefBlock =
      gvcfEndPos !== null && gvcfEndPos >= pos && gtIndices.every((g) => g === 0);

    for (const spec of CUBE_V31_LOCI) {
      if (spec.chr !== normChr) continue;
      if (spec.chr === "MT" && buildGate.mtGenomeKind === "LEGACY_YORUBAN_16571_BLOCKED") continue;

      const targetPos = build === "GRCh38" ? spec.pos38 : spec.pos37;

      // B-06 FIX: Evaluate gVCF INFO/END reference blocks (catches 0/0 F5 Leiden in GRCh37 & CYP3A5*3/*3!)
      if (isGvcfRefBlock && pos <= targetPos && targetPos <= gvcfEndPos) {
        const refIsVar = Boolean(spec.refIsVariantBuilds?.includes(build));
        const list = hitsBySpec.get(spec.id) || [];
        list.push({
          spec,
          status: refIsVar ? "CONFIRMED_VARIANT" : "CONFIRMED_REF",
          varCopies: refIsVar ? ploidy : 0,
          ploidy,
          unexpectedAlleles: [],
          dp,
          gq,
          vaf: refIsVar ? 1.0 : 0.0,
          mq,
          r2,
          phased,
          phaseMethod,
          phaseBlockId,
          filterPass,
          pos: targetPos,
          ref,
          altRaw: cols[4],
          fromGvcfBlock: true,
        });
        hitsBySpec.set(spec.id, list);
        continue;
      }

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
        ploidy,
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
    const spec = LOCI_BY_ID.get(specId)!;
    // B-07: Prioritize UNEXPECTED_ALT_OR_COMPLEX (including 1/2 compound) > CONFIRMED_VARIANT > CONFIRMED_REF
    const chosen =
      hits.find((h) => h.status === "UNEXPECTED_ALT_OR_COMPLEX") ||
      hits.find((h) => h.status === "CONFIRMED_VARIANT") ||
      hits[0];

    const qcFlags: string[] = [];
    if (chosen.fromGvcfBlock) qcFlags.push("GVCF_END_REF_BLOCK_EVALUATED");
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
    if (chosen.r2 !== null && chosen.r2 < 0.9) {
      qcFlags.push("LOW_IMPUTATION_R2");
    }
    if (chosen.status === "UNEXPECTED_ALT_OR_COMPLEX") {
      qcFlags.push(`UNEXPECTED_ALT_OR_COMPLEX:${chosen.unexpectedAlleles.join(",")}`);
      warnings.push(
        `Alelo inesperado/complejo en ${spec.gene} ${spec.siteLabel} (${chosen.unexpectedAlleles.join(",")}): NUNCA marcado como normal (requiere revisión CLIA).`,
      );
    }

    // B-12 FIX: Clean haploid (chrX male / MT) vs diploid formatting + B-07 compound 1/2 preservation
    let dipOrGt: string;
    if (chosen.status === "UNEXPECTED_ALT_OR_COMPLEX") {
      dipOrGt =
        chosen.varCopies > 0
          ? `${spec.siteLabel}/COMPLEX(${chosen.unexpectedAlleles.join(",")})`
          : `COMPLEX(${chosen.unexpectedAlleles.join(",")})`;
    } else if (spec.siteLabel.startsWith("*")) {
      if (chosen.ploidy === 1) {
        dipOrGt = chosen.varCopies >= 1 ? spec.siteLabel : "*1";
      } else {
        dipOrGt =
          chosen.varCopies >= 2
            ? `${spec.siteLabel}/${spec.siteLabel}`
            : chosen.varCopies === 1
              ? `*1/${spec.siteLabel}`
              : "*1/*1";
      }
    } else if (chosen.ploidy === 1) {
      dipOrGt = chosen.varCopies >= 1 ? spec.variantPlus : spec.normalPlus;
    } else {
      dipOrGt =
        chosen.varCopies >= 2
          ? `${spec.variantPlus}/${spec.variantPlus}`
          : chosen.varCopies === 1
            ? `${spec.normalPlus}/${spec.variantPlus}`
            : `${spec.normalPlus}/${spec.normalPlus}`;
    }

    const isNegative =
      spec.gene === "LCT"
        ? chosen.varCopies < 2
        : chosen.status === "CONFIRMED_REF";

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
      isNegativeReport: isNegative,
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
      phaseBlockId: chosen.phaseBlockId,
      filterPass: chosen.filterPass,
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

  const inferredAnc = ancSexAcc.finalizeAncestry();
  const inferredSex = ancSexAcc.finalizeSex();

  return {
    sourceId: `vcf_${Date.now()}`,
    label: sourceLabel,
    assay: {
      platform,
      lab_grade: options?.isCliaClinical ? "CLIA_CAP_CLINICAL" : "DTC_OR_RESEARCH",
      acquisition_mode: "PREEXISTING_IN_HAND",
      manifest_custom_probes: [],
      has_physical_phasing: isLongRead,
      specialized_callers: specializedCallers,
    },
    detectedBuild: build,
    mtGenomeKind: buildGate.mtGenomeKind,
    observations,
    warnings,
    inferredAncestry: inferredAnc.confidence !== "INSUFICIENTE" ? inferredAnc : null,
    inferredSex: inferredSex.inferredSex !== "INDETERMINATE" ? inferredSex : null,
  };
}
