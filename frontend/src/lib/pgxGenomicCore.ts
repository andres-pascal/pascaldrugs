/**
 * 100% Local Streaming Bioinformatic Pre-Filter & Exploratory PGx Marker Evaluator
 * (Zero Network · O(1) Memory · 0% PHI · Strictly Non-Diagnostic / Lane 2 Exploratory)
 *
 * Supports:
 * - DTC Microarrays: tellmeGen (.zip/.csv/.txt/.tsv), 23andMe, AncestryDNA (5-col),
 *   MyHeritage, FTDNA, LivingDNA.
 * - Clinical Sequencing VCF/gVCF: WES VCF, WGS VCF, gVCF (.vcf, .vcf.gz BGZF/GZIP, .gvcf.gz).
 * - Blocks raw alignment/read formats (.fastq, .fq, .bam, .cram, .sam, .bed, .bcf).
 *
 * Uses `fflate` (MIT license) streaming Gunzip/Inflate to handle clinical multi-member BGZF
 * `.vcf.gz` files (which fail on native WHATWG DecompressionStream('gzip') after the first 64 KB block)
 * and Central-Directory streaming extraction for DTC `.zip` archives without loading whole files in RAM.
 */

import { Gunzip, Inflate } from "fflate";
import {
  CONTIG_LENGTH_SIGNATURES,
  MT_LEGACY_HG19_YORUBAN_LENGTH,
  MT_RCRS_LENGTH,
  PGX_MARKERS_BY_GENE,
  PGX_VARIANT_MARKERS,
  type GenomicBuild,
  type PgxVariantMarkerSpec,
  type RawGenomicModality,
} from "./pgxVariantCatalog";
import type {
  KnownGenotypeInput,
  PgxCoverageCompleteness,
  PgxSourceContext,
  PhenotypeCode,
} from "./types";

export type DetectedRawProvider =
  | "tellmegen"
  | "23andme"
  | "ancestrydna"
  | "myheritage"
  | "ftdna"
  | "livingdna"
  | "dtc_generic"
  | "vcf_wes"
  | "vcf_wgs"
  | "vcf_gvcf"
  | "unknown";

export type SiteObservationStatus =
  | "CONFIRMED_VARIANT"
  | "CONFIRMED_REF"
  | "LOW_QUAL_FILTERED"
  | "MISSING_OR_NO_CALL"
  | "STRAND_BLOCKED"
  | "COMPLEX_SPANNING_DEL";

export interface ObservedSiteDetail {
  markerId: string;
  gene: string;
  rsid: string;
  starAllele: string;
  hgvsShort: string;
  chr: string;
  pos: number | null;
  status: SiteObservationStatus;
  /** Literal genomic '+' strand bases (e.g. "G/A", "T/T", "G|A") */
  genotypePlus: string | null;
  /** Variant allele dosage (0, 1, or 2; null when not called or low-qual) */
  variantCopies: 0 | 1 | 2 | null;
  isPhased: boolean;
  phaseSet: string | null;
  filter: string | null;
  dp: number | null;
  gq: number | null;
  vaf: number | null;
  notes: string[];
}

export interface ExploratoryGeneFinding {
  id: string;
  gene: string;
  /** Exploratory phenotype signal, or null when gene is not evaluable / variant-only absent. */
  phenotype: PhenotypeCode | null;
  diplotype: string | null;
  activityScore: number | null;
  /** Only true when a positive actionable signal was observed and the gene is selectable for Lane 2. */
  selectable: boolean;
  selected: boolean;
  isPositiveSignal: boolean;
  /** True when user should see non-exculpatory notice rather than a positive alert. */
  isNonExculpatoryNegative: boolean;
  phasingAmbiguous: boolean;
  coverageCompleteness: PgxCoverageCompleteness;
  observedMarkersSummary: string;
  confidenceBadge: "exploratory_high" | "exploratory_partial" | "tag_only" | "not_evaluable";
  /** Safe categorical local QC flags (never raw numeric DP/GQ/VAF sent to backend). */
  qcBorderlineDepthOrGq?: boolean;
  unfilteredVcf?: boolean;
  skewedVaf?: boolean;
  usedProxyTag?: boolean;
  rareOrIndelDtc?: boolean;
  summaryEs: string;
  summaryEn: string;
  summaryPt: string;
  limitationEs: string;
  limitationEn: string;
  limitationPt: string;
  siteDetails: ObservedSiteDetail[];
}

export interface RawGenomicParseResult {
  needsSampleSelection?: boolean;
  sampleCount?: number;
  /** Strictly anonymized column labels ("Muestra 1 (col 10)") — ZERO hospital SAMPLE_ID PII! */
  anonymizedSampleLabels?: string[];
  containerKind: "plain" | "zip" | "gzip" | "bgzf";
  detectedProvider: DetectedRawProvider;
  assayModality: RawGenomicModality;
  detectedBuild: GenomicBuild;
  buildConfidence: "contig_exact" | "header_and_anchors" | "anchors_only" | "ambiguous" | "conflict";
  mtGenomeKind: "rcrs_16569" | "legacy_16571_blocked" | "unknown";
  isGvcf: boolean;
  unfilteredVcfNotice: boolean;
  strandInversionDetected: boolean;
  linesScanned: number;
  bytesProcessed: number;
  markersObservedCount: number;
  markersTotalCount: number;
  warningsEs: string[];
  warningsEn: string[];
  warningsPt: string[];
  findings: ExploratoryGeneFinding[];
  allSiteDetails: ObservedSiteDetail[];
}

export interface RawGenomicParseOptions {
  overrideBuild?: "GRCh37" | "GRCh38" | null;
  overrideModality?: RawGenomicModality | null;
  selectedSampleIndex?: number | null;
  onProgress?: (pct: number, linesScanned: number, stage: string) => void;
  shouldCancel?: () => boolean;
}

const MAX_DTC_UNCOMPRESSED_BYTES = 500 * 1024 * 1024; // 500 MB anti-Zip-Bomb guard for dense/imputed DTC files
const MAX_SINGLE_LINE_CHARS = 2 * 1024 * 1024; // 2 MB single-line OOM guard

const COMPLEMENT: Record<string, string> = { A: "T", T: "A", C: "G", G: "C" };

function complementSeq(seq: string): string {
  let out = "";
  for (let i = 0; i < seq.length; i += 1) {
    out += COMPLEMENT[seq[i]] || seq[i];
  }
  return out;
}

export function normalizeChromosome(raw: string): string {
  const s = raw.trim().toUpperCase().replace(/^CHR/, "");
  if (s === "23") return "X";
  if (s === "24") return "Y";
  if (s === "25" || s === "XY") return "X";
  if (s === "26" || s === "M" || s === "MTDNA" || s === "MITO") return "MT";
  return s;
}

/** Parsimonious VCF indel normalization (trims shared suffix then shared prefix). */
function extractNetIndel(ref: string, alt: string): { kind: "del" | "ins"; seq: string } | null {
  let r = ref.toUpperCase();
  let a = alt.toUpperCase();
  if (r === a || !r || !a) return null;
  while (r.length > 0 && a.length > 0 && r[r.length - 1] === a[a.length - 1]) {
    r = r.slice(0, -1);
    a = a.slice(0, -1);
  }
  while (r.length > 0 && a.length > 0 && r[0] === a[0]) {
    r = r.slice(1);
    a = a.slice(1);
  }
  if (r.length === 0 && a.length > 0) return { kind: "ins", seq: a };
  if (a.length === 0 && r.length > 0) return { kind: "del", seq: r };
  return null;
}

function isNoCallDtc(tok: string): boolean {
  const t = tok.trim().toUpperCase();
  return (
    !t ||
    t === "--" ||
    t === "-" ||
    t === "00" ||
    t === "0" ||
    t === "NC" ||
    t === "NN" ||
    t === "??" ||
    t === "./." ||
    t === "."
  );
}

/** Locate tabular raw-DNA entry inside a ZIP archive by reading ONLY the Central Directory (O(1) RAM). */
async function extractZipDataSlice(file: Blob): Promise<{
  dataBlob: Blob;
  compressionMethod: number;
  entryName: string;
}> {
  const tailLen = Math.min(file.size, 65557);
  const tailBuf = new Uint8Array(await file.slice(file.size - tailLen, file.size).arrayBuffer());
  const tailView = new DataView(tailBuf.buffer, tailBuf.byteOffset, tailBuf.byteLength);

  // Find End of Central Directory signature 0x06054b50 from back
  let eocdOffset = -1;
  for (let i = tailBuf.length - 22; i >= 0; i -= 1) {
    if (
      tailBuf[i] === 0x50 &&
      tailBuf[i + 1] === 0x4b &&
      tailBuf[i + 2] === 0x05 &&
      tailBuf[i + 3] === 0x06
    ) {
      eocdOffset = i;
      break;
    }
  }
  if (eocdOffset < 0) {
    throw new Error("Archivo ZIP no válido o truncado (no se encontró directorio central).");
  }

  const cdEntries = tailView.getUint16(eocdOffset + 10, true);
  const cdSize = tailView.getUint32(eocdOffset + 12, true);
  const cdOffset = tailView.getUint32(eocdOffset + 16, true);
  tailBuf.fill(0);

  if (cdOffset + cdSize > file.size || cdSize > 10 * 1024 * 1024) {
    throw new Error("Directorio central ZIP fuera de rango o demasiado grande.");
  }

  const cdBuf = new Uint8Array(await file.slice(cdOffset, cdOffset + cdSize).arrayBuffer());
  const cdView = new DataView(cdBuf.buffer, cdBuf.byteOffset, cdBuf.byteLength);
  const decoder = new TextDecoder("utf-8", { fatal: false });

  let pos = 0;
  let bestEntry: {
    name: string;
    method: number;
    compSize: number;
    uncompSize: number;
    localHeaderOffset: number;
    score: number;
  } | null = null;

  for (let i = 0; i < cdEntries && pos + 46 <= cdBuf.length; i += 1) {
    if (cdView.getUint32(pos, true) !== 0x02014b50) break;
    const method = cdView.getUint16(pos + 10, true);
    const compSize = cdView.getUint32(pos + 20, true);
    const uncompSize = cdView.getUint32(pos + 24, true);
    const fnameLen = cdView.getUint16(pos + 28, true);
    const extraLen = cdView.getUint16(pos + 30, true);
    const commentLen = cdView.getUint16(pos + 32, true);
    const localHeaderOffset = cdView.getUint32(pos + 42, true);
    const name = decoder.decode(cdBuf.subarray(pos + 46, pos + 46 + fnameLen));
    pos += 46 + fnameLen + extraLen + commentLen;

    const low = name.toLowerCase();
    if (
      low.endsWith("/") ||
      low.includes("__macosx") ||
      low.includes("readme") ||
      low.endsWith(".pdf") ||
      low.endsWith(".html") ||
      low.endsWith(".png") ||
      low.endsWith(".jpg")
    ) {
      continue;
    }
    const extScore =
      low.endsWith(".vcf") || low.endsWith(".gvcf")
        ? 4
        : low.endsWith(".csv") || low.endsWith(".tsv") || low.endsWith(".txt")
          ? 3
          : 1;
    const score = extScore * 1_000_000_000 + uncompSize;
    if (!bestEntry || score > bestEntry.score) {
      bestEntry = { name, method, compSize, uncompSize, localHeaderOffset, score };
    }
  }
  cdBuf.fill(0);

  if (!bestEntry) {
    throw new Error("El archivo ZIP no contiene ningún archivo tabular (.csv/.txt/.tsv/.vcf) legible.");
  }
  if (bestEntry.method !== 0 && bestEntry.method !== 8) {
    throw new Error(`Método de compresión ZIP no soportado (método ${bestEntry.method}).`);
  }

  // Read 30-byte Local File Header to locate exact compressed payload offset
  const lhBuf = new Uint8Array(
    await file.slice(bestEntry.localHeaderOffset, bestEntry.localHeaderOffset + 30).arrayBuffer(),
  );
  const lhView = new DataView(lhBuf.buffer, lhBuf.byteOffset, lhBuf.byteLength);
  if (lhView.getUint32(0, true) !== 0x04034b50) {
    lhBuf.fill(0);
    throw new Error("Cabecera local ZIP inválida.");
  }
  const lhFnameLen = lhView.getUint16(26, true);
  const lhExtraLen = lhView.getUint16(28, true);
  lhBuf.fill(0);

  const dataStart = bestEntry.localHeaderOffset + 30 + lhFnameLen + lhExtraLen;
  return {
    dataBlob: file.slice(dataStart, dataStart + bestEntry.compSize),
    compressionMethod: bestEntry.method,
    entryName: bestEntry.name,
  };
}

/** Detect container format by inspecting ONLY the first 18 bytes. */
async function detectContainer(blob: Blob): Promise<"plain" | "zip" | "gzip" | "bgzf"> {
  const head = new Uint8Array(await blob.slice(0, 18).arrayBuffer());
  let kind: "plain" | "zip" | "gzip" | "bgzf" = "plain";
  if (head.length >= 4 && head[0] === 0x50 && head[1] === 0x4b && head[2] === 0x03 && head[3] === 0x04) {
    kind = "zip";
  } else if (head.length >= 3 && head[0] === 0x1f && head[1] === 0x8b && head[2] === 0x08) {
    // Check BGZF FEXTRA (bit 2) + SI1='B' (0x42), SI2='C' (0x43), SLEN=2
    const flg = head[3];
    if (
      head.length >= 16 &&
      (flg & 0x04) !== 0 &&
      head[12] === 0x42 &&
      head[13] === 0x43 &&
      head[14] === 0x02 &&
      head[15] === 0x00
    ) {
      kind = "bgzf";
    } else {
      kind = "gzip";
    }
  }
  head.fill(0);
  return kind;
}

/** Build fast lookup tables for O(1) line filtering. */
interface FastTargetIndex {
  byRsid: Map<string, PgxVariantMarkerSpec>;
  byChr37: Map<string, PgxVariantMarkerSpec[]>;
  byChr38: Map<string, PgxVariantMarkerSpec[]>;
  chrBounds37: Map<string, { min: number; max: number }>;
  chrBounds38: Map<string, { min: number; max: number }>;
  targetChrs: Set<string>;
}

function buildTargetIndex(): FastTargetIndex {
  const byRsid = new Map<string, PgxVariantMarkerSpec>();
  const byChr37 = new Map<string, PgxVariantMarkerSpec[]>();
  const byChr38 = new Map<string, PgxVariantMarkerSpec[]>();
  const chrBounds37 = new Map<string, { min: number; max: number }>();
  const chrBounds38 = new Map<string, { min: number; max: number }>();
  const targetChrs = new Set<string>();

  for (const m of PGX_VARIANT_MARKERS) {
    byRsid.set(m.rsid.toLowerCase(), m);
    targetChrs.add(m.chr);

    const l37 = byChr37.get(m.chr) || [];
    l37.push(m);
    byChr37.set(m.chr, l37);
    const b37 = chrBounds37.get(m.chr);
    chrBounds37.set(m.chr, {
      min: b37 ? Math.min(b37.min, m.pos37 - 5) : m.pos37 - 5,
      max: b37 ? Math.max(b37.max, m.pos37 + 5) : m.pos37 + 5,
    });

    const l38 = byChr38.get(m.chr) || [];
    l38.push(m);
    byChr38.set(m.chr, l38);
    const b38 = chrBounds38.get(m.chr);
    chrBounds38.set(m.chr, {
      min: b38 ? Math.min(b38.min, m.pos38 - 5) : m.pos38 - 5,
      max: b38 ? Math.max(b38.max, m.pos38 + 5) : m.pos38 + 5,
    });
  }
  return { byRsid, byChr37, byChr38, chrBounds37, chrBounds38, targetChrs };
}

const TARGET_INDEX = buildTargetIndex();

interface RawVcfHit {
  marker: PgxVariantMarkerSpec;
  buildMatched: "GRCh37" | "GRCh38";
  pos: number;
  ref: string;
  alt: string;
  filter: string;
  info: string;
  format: string;
  sampleVal: string;
  isGvcfBlock: boolean;
}

interface RawDtcHit {
  marker: PgxVariantMarkerSpec;
  chr: string;
  pos: number;
  rawGenotype: string;
}

/**
 * Core streaming parser executable identically in a Web Worker OR directly in Vitest!
 */
export async function parseRawGenomicBlob(
  file: Blob,
  fileName: string,
  options: RawGenomicParseOptions = {},
): Promise<RawGenomicParseResult> {
  const lowerName = (fileName || "").toLowerCase().trim();
  const forbidden = [".fastq", ".fq", ".fastq.gz", ".fq.gz", ".bam", ".cram", ".sam", ".bed", ".bcf"];
  if (forbidden.some((ext) => lowerName.endsWith(ext))) {
    throw new Error(
      "Los archivos de lecturas crudas o alineamiento (.fastq/.bam/.cram/.sam/.bed/.bcf) requieren un pipeline bioinformático externo (alineamiento/CNV) y no se procesan en el navegador.",
    );
  }

  options.onProgress?.(2, 0, "container");
  const containerKind = await detectContainer(file);

  // Mutable streaming state (constant O(1) RAM: max ~46 hits retained!)
  let isVcf = false;
  let isGvcf = false;
  const scanRef: {
    headerModalityHint: "wes" | "wgs" | null;
    headerBuildHint: GenomicBuild;
    contigBuild: GenomicBuild;
    mtGenomeKind: "rcrs_16569" | "legacy_16571_blocked" | "unknown";
  } = {
    headerModalityHint: null,
    headerBuildHint: "UNKNOWN",
    contigBuild: "UNKNOWN",
    mtGenomeKind: "unknown",
  };
  let detectedProvider: DetectedRawProvider = "unknown";
  let dtcDelimiter: "," | "\t" | ";" | null = null;
  let dtcIsFiveCol = false;
  let vcfSampleCount = 0;
  let vcfTargetColIdx = 9;
  const pauseRef: { value: { sampleCount: number; labels: string[] } | null } = { value: null };

  let linesScanned = 0;
  let bytesProcessed = 0;
  let uncompressedBytes = 0;
  let unfilteredVcfNotice = false;
  let anchorVotes37 = 0;
  let anchorVotes38 = 0;
  let totalVcfDataLines = 0;
  let gvcfBlockCount = 0;

  // Store only matched PGx markers (~46 max!)
  const vcfVariantHits = new Map<string, RawVcfHit>();
  const vcfRefBlockHits = new Map<string, RawVcfHit>();
  const dtcHits = new Map<string, RawDtcHit>();

  if (lowerName.includes("tellmegen")) detectedProvider = "tellmegen";
  else if (lowerName.includes("23andme")) detectedProvider = "23andme";
  else if (lowerName.includes("ancestry")) detectedProvider = "ancestrydna";
  else if (lowerName.includes("myheritage")) detectedProvider = "myheritage";
  else if (lowerName.includes("ftdna") || lowerName.includes("familyfinder")) detectedProvider = "ftdna";
  else if (lowerName.includes("livingdna")) detectedProvider = "livingdna";
  if (/\b(wes|exome|exoma)\b/i.test(lowerName)) scanRef.headerModalityHint = "wes";
  else if (/\b(wgs|genome|genoma)\b/i.test(lowerName)) scanRef.headerModalityHint = "wgs";
  if (lowerName.endsWith(".g.vcf") || lowerName.endsWith(".g.vcf.gz") || lowerName.endsWith(".gvcf") || lowerName.endsWith(".gvcf.gz")) {
    isGvcf = true;
  }

  const processLine = (rawLine: string) => {
    if (pauseRef.value) return;
    linesScanned += 1;
    let line = rawLine;
    if (linesScanned === 1 && line.charCodeAt(0) === 0xfeff) {
      line = line.slice(1);
    }
    if (!line || line.length > MAX_SINGLE_LINE_CHARS) return;

    // 1. Comment / Meta header lines
    if (line.charCodeAt(0) === 0x23 /* '#' */) {
      if (line.startsWith("##fileformat=VCF")) {
        isVcf = true;
        return;
      }
      if (line.startsWith("##ALT=<ID=NON_REF") || line.startsWith("##ALT=<ID=*")) {
        isVcf = true;
        isGvcf = true;
        return;
      }
      if (line.startsWith("##INFO=<ID=END,")) {
        isVcf = true;
        return;
      }
      if (line.startsWith("##contig=<")) {
        isVcf = true;
        const idM = /ID=([^,>]+)/i.exec(line);
        const lenM = /length=(\d+)/i.exec(line);
        if (idM && lenM) {
          const normChr = normalizeChromosome(idM[1]);
          const len = Number(lenM[1]);
          if (normChr === "MT") {
            if (len === MT_RCRS_LENGTH) scanRef.mtGenomeKind = "rcrs_16569";
            else if (len === MT_LEGACY_HG19_YORUBAN_LENGTH) scanRef.mtGenomeKind = "legacy_16571_blocked";
          } else {
            const sig = CONTIG_LENGTH_SIGNATURES[normChr];
            if (sig) {
              if (len === sig.grch37) scanRef.contigBuild = "GRCh37";
              else if (len === sig.grch38) scanRef.contigBuild = "GRCh38";
              else if (sig.chm13 && len === sig.chm13) scanRef.contigBuild = "CHM13";
            }
          }
        }
        return;
      }
      if (line.startsWith("#CHROM\t")) {
        isVcf = true;
        const cols = line.split("\t");
        vcfSampleCount = Math.max(0, cols.length - 9);
        if (vcfSampleCount > 1) {
          if (
            options.selectedSampleIndex !== undefined &&
            options.selectedSampleIndex !== null &&
            options.selectedSampleIndex >= 0 &&
            options.selectedSampleIndex < vcfSampleCount
          ) {
            vcfTargetColIdx = 9 + options.selectedSampleIndex;
          } else {
            // Pause immediately with strictly anonymized labels (ZERO SAMPLE_ID PII!)
            const labels: string[] = [];
            for (let s = 0; s < Math.min(vcfSampleCount, 24); s += 1) {
              labels.push(`Muestra ${s + 1} (col ${10 + s})`);
            }
            pauseRef.value = { sampleCount: vcfSampleCount, labels };
            return;
          }
        }
        return;
      }

      // Inspect generic header hints (provider, reference build, WES/WGS)
      const low = line.toLowerCase();
      if (low.includes("23andme")) detectedProvider = "23andme";
      else if (low.includes("ancestrydna")) detectedProvider = "ancestrydna";
      else if (low.includes("myheritage")) detectedProvider = "myheritage";
      else if (low.includes("tellmegen")) detectedProvider = "tellmegen";
      else if (low.includes("living dna") || low.includes("livingdna")) detectedProvider = "livingdna";
      else if (low.includes("family tree dna") || low.includes("ftdna")) detectedProvider = "ftdna";

      if (/\b(grch38|hg38|b38|build\s*38)\b/i.test(line)) scanRef.headerBuildHint = "GRCh38";
      else if (/\b(grch37|hg19|b37|build\s*37)\b/i.test(line)) scanRef.headerBuildHint = "GRCh37";
      else if (/\b(ncbi36|hg18|build\s*36)\b/i.test(line)) scanRef.headerBuildHint = "GRCh36";
      else if (/\b(chm13|t2t)\b/i.test(line)) scanRef.headerBuildHint = "CHM13";

      if (/\b(exome|exoma|wes\b|sureselect|twist\s*exome|xgen|truseq\s*exome)\b/i.test(line)) {
        scanRef.headerModalityHint = "wes";
      } else if (/\b(whole\s*genome|wgs\b|dragen\s*wgs|nebula|dante\s*labs)\b/i.test(line)) {
        scanRef.headerModalityHint = "wgs";
      }
      return;
    }

    // 2. VCF / gVCF Data Line — O(1) Fast Filter BEFORE full tab split!
    if (isVcf) {
      totalVcfDataLines += 1;
      const t1 = line.indexOf("\t");
      if (t1 < 1) return;
      const rawChr = line.slice(0, t1);
      const normChr = normalizeChromosome(rawChr);
      if (!TARGET_INDEX.targetChrs.has(normChr)) return;

      const t2 = line.indexOf("\t", t1 + 1);
      if (t2 < 0) return;
      const pos = Number.parseInt(line.slice(t1 + 1, t2), 10);
      if (!Number.isFinite(pos)) return;

      // Determine active build candidates for fast positional bounding
      const activeBuild: GenomicBuild =
        options.overrideBuild ||
        (scanRef.contigBuild !== "UNKNOWN"
          ? scanRef.contigBuild
          : scanRef.headerBuildHint !== "UNKNOWN"
            ? scanRef.headerBuildHint
            : "UNKNOWN");

      const check37 = activeBuild === "GRCh37" || activeBuild === "UNKNOWN";
      const check38 = activeBuild === "GRCh38" || activeBuild === "UNKNOWN";
      const b37 = TARGET_INDEX.chrBounds37.get(normChr);
      const b38 = TARGET_INDEX.chrBounds38.get(normChr);

      const inRange37 = check37 && b37 && pos >= b37.min - 100 && pos <= b37.max + 100;
      const inRange38 = check38 && b38 && pos >= b38.min - 100 && pos <= b38.max + 100;
      const maybeGvcfBlock =
        (isGvcf || line.includes("END=")) &&
        ((check37 && b37 && pos <= b37.max) || (check38 && b38 && pos <= b38.max));

      if (!inRange37 && !inRange38 && !maybeGvcfBlock) return;

      // Only split lines near our 46 PGx target positions!
      const cols = line.split("\t");
      if (cols.length < 10) return;
      const ref = cols[3].toUpperCase();
      const alt = cols[4].toUpperCase();
      const filter = cols[6];
      const info = cols[7];
      const format = cols[8];
      const sampleVal = cols[vcfTargetColIdx] || cols[9];

      if (filter === ".") unfilteredVcfNotice = true;

      // Check gVCF reference block (END=xxx)
      let blockEnd: number | null = null;
      if (info.includes("END=")) {
        const endM = /(?:^|;)END=(\d+)/.exec(info);
        if (endM) {
          blockEnd = Number.parseInt(endM[1], 10);
          if (alt.includes("NON_REF") || alt.includes("<*>") || alt === ".") {
            isGvcf = true;
            gvcfBlockCount += 1;
          }
        }
      }

      const tryMatchMarkers = (buildKey: "GRCh37" | "GRCh38", list: PgxVariantMarkerSpec[] | undefined) => {
        if (!list) return;
        for (const m of list) {
          const targetPos = buildKey === "GRCh37" ? m.pos37 : m.pos38;
          const expectedRef = buildKey === "GRCh37" ? m.ref37 : m.ref38;
          const margin = m.isIndel ? 2 : 0;

          if (Math.abs(pos - targetPos) <= margin) {
            // Confirm REF first base matches build (prevents false cross-build collision)
            const refMatches =
              m.isIndel ||
              ref === expectedRef ||
              (ref.length > 0 && expectedRef.length > 0 && ref[0] === expectedRef[0]);
            if (refMatches) {
              if (buildKey === "GRCh37") anchorVotes37 += 1;
              else anchorVotes38 += 1;
              const isRefBlockRecord =
                (alt === "<NON_REF>" || alt === "<*>" || alt === ".") && blockEnd !== null;
              if (isRefBlockRecord) {
                vcfRefBlockHits.set(`${buildKey}:${m.id}`, {
                  marker: m,
                  buildMatched: buildKey,
                  pos,
                  ref,
                  alt,
                  filter,
                  info,
                  format,
                  sampleVal,
                  isGvcfBlock: true,
                });
              } else {
                vcfVariantHits.set(`${buildKey}:${m.id}`, {
                  marker: m,
                  buildMatched: buildKey,
                  pos,
                  ref,
                  alt,
                  filter,
                  info,
                  format,
                  sampleVal,
                  isGvcfBlock: false,
                });
              }
            }
          } else if (blockEnd !== null && pos <= targetPos && targetPos <= blockEnd) {
            // gVCF reference block spans our PGx target coordinate!
            vcfRefBlockHits.set(`${buildKey}:${m.id}`, {
              marker: m,
              buildMatched: buildKey,
              pos,
              ref,
              alt,
              filter,
              info,
              format,
              sampleVal,
              isGvcfBlock: true,
            });
          }
        }
      };

      if (check37) tryMatchMarkers("GRCh37", TARGET_INDEX.byChr37.get(normChr));
      if (check38) tryMatchMarkers("GRCh38", TARGET_INDEX.byChr38.get(normChr));
      return;
    }

    // 3. DTC Tabular Line (tellmeGen, 23andMe, AncestryDNA, MyHeritage, FTDNA, LivingDNA)
    if (!dtcDelimiter) {
      const stripped = line.replace(/"/g, "");
      if (stripped.includes("\t")) dtcDelimiter = "\t";
      else if (stripped.includes(",")) dtcDelimiter = ",";
      else if (stripped.includes(";")) dtcDelimiter = ";";
      else return;
    }

    // Fast skip header row (`rsid,chromosome,position,genotype` / `RSID;CHROMOSOME;...` / `Name,Chromosome,...`)
    const firstChar = line.charCodeAt(0);
    if (
      (firstChar === 0x72 || firstChar === 0x52 || firstChar === 0x22 || firstChar === 0x4e || firstChar === 0x53 || firstChar === 0x73 || firstChar === 0x4d) &&
      /^"?(rsid|rs_id|name|snp|marker)"?[,\t;]"?(chrom|chr)/i.test(line)
    ) {
      const cols = line.replace(/"/g, "").split(dtcDelimiter);
      if (cols.length >= 5 && /allele1/i.test(cols[3])) {
        dtcIsFiveCol = true;
        if (detectedProvider === "unknown") detectedProvider = "ancestrydna";
      } else if (/^name$/i.test(cols[0])) {
        if (detectedProvider === "unknown") detectedProvider = "ftdna";
      } else if (/^RSID$/.test(cols[0]) && (dtcDelimiter === "," || dtcDelimiter === ";")) {
        if (detectedProvider === "unknown") detectedProvider = "myheritage";
      } else if (dtcDelimiter === "," || dtcDelimiter === ";") {
        if (detectedProvider === "unknown") detectedProvider = "tellmegen";
      } else if (detectedProvider === "unknown") {
        detectedProvider = "23andme";
      }
      return;
    }

    // Quick first-column extraction without allocating full split for >99.99% non-PGx rows!
    const dIdx = line.indexOf(dtcDelimiter);
    if (dIdx < 1) return;
    let col0 = line.slice(0, dIdx);
    if (col0.charCodeAt(0) === 0x22) col0 = col0.replace(/"/g, "");
    const rsidLower = col0.trim().toLowerCase();

    const markerByRs = TARGET_INDEX.byRsid.get(rsidLower);
    if (!markerByRs) {
      // Only check positional match for custom internal IDs (e.g. 23andMe i####### or missing rsID)
      if (rsidLower.startsWith("rs")) return;
      const cols = line.replace(/"/g, "").split(dtcDelimiter);
      if (cols.length < 4) return;
      const normChr = normalizeChromosome(cols[1]);
      if (!TARGET_INDEX.targetChrs.has(normChr)) return;
      const pos = Number.parseInt(cols[2], 10);
      if (!Number.isFinite(pos)) return;
      const list37 = TARGET_INDEX.byChr37.get(normChr) || [];
      const list38 = TARGET_INDEX.byChr38.get(normChr) || [];
      const found37 = list37.find((m) => m.pos37 === pos);
      const found38 = !found37 ? list38.find((m) => m.pos38 === pos) : undefined;
      const matched = found37 || found38;
      if (!matched) return;
      if (found37) anchorVotes37 += 1;
      if (found38) anchorVotes38 += 1;
      const rawGt =
        dtcIsFiveCol || cols.length >= 5
          ? `${(cols[3] || "").trim()}${(cols[4] || "").trim()}`
          : (cols[3] || "").trim();
      dtcHits.set(matched.id, { marker: matched, chr: normChr, pos, rawGenotype: rawGt });
      return;
    }

    const cols = line.replace(/"/g, "").split(dtcDelimiter);
    if (cols.length < 4) return;
    if (cols.length >= 5 && !dtcIsFiveCol && cols[3].trim().length === 1 && cols[4].trim().length === 1) {
      dtcIsFiveCol = true;
      if (detectedProvider === "unknown") detectedProvider = "ancestrydna";
    }
    const normChr = normalizeChromosome(cols[1]);
    const pos = Number.parseInt(cols[2], 10);
    if (Number.isFinite(pos)) {
      if (pos === markerByRs.pos37) anchorVotes37 += 1;
      else if (pos === markerByRs.pos38) anchorVotes38 += 1;
    }
    const rawGt =
      dtcIsFiveCol || cols.length >= 5
        ? `${(cols[3] || "").trim()}${(cols[4] || "").trim()}`
        : (cols[3] || "").trim();
    dtcHits.set(markerByRs.id, { marker: markerByRs, chr: normChr, pos: Number.isFinite(pos) ? pos : 0, rawGenotype: rawGt });
  };

  // Streaming UTF-8 line decoder (zero whole-file string allocation!)
  const textDecoder = new TextDecoder("utf-8", { fatal: false });
  let leftover = "";
  const feedDecompressedChunk = (chunk: Uint8Array) => {
    if (pauseRef.value) return;
    uncompressedBytes += chunk.byteLength;
    if (!isVcf && uncompressedBytes > MAX_DTC_UNCOMPRESSED_BYTES) {
      throw new Error("El archivo descomprimido supera el límite de seguridad de 500 MB para archivos DTC.");
    }
    const decoded = leftover + textDecoder.decode(chunk, { stream: true });
    let start = 0;
    for (let i = 0; i < decoded.length; i += 1) {
      const c = decoded.charCodeAt(i);
      if (c === 0x0a /* \n */) {
        const end = i > start && decoded.charCodeAt(i - 1) === 0x0d ? i - 1 : i;
        processLine(decoded.slice(start, end));
        start = i + 1;
        if (pauseRef.value) break;
      }
    }
    leftover = decoded.slice(start);
    if (leftover.length > MAX_SINGLE_LINE_CHARS) {
      leftover = "";
    }
  };

  const flushLeftover = () => {
    const tail = leftover + textDecoder.decode();
    if (tail.trim()) processLine(tail.replace(/\r$/, ""));
    leftover = "";
  };

  // Open source stream (ZIP Central Directory slice vs BGZF/GZIP vs plain)
  let sourceBlob: Blob = file;
  let zipMethod = 0;
  if (containerKind === "zip") {
    const zipInfo = await extractZipDataSlice(file);
    sourceBlob = zipInfo.dataBlob;
    zipMethod = zipInfo.compressionMethod;
    if (zipInfo.entryName.toLowerCase().includes("tellmegen")) detectedProvider = "tellmegen";
    else if (zipInfo.entryName.toLowerCase().includes("23andme")) detectedProvider = "23andme";
    else if (zipInfo.entryName.toLowerCase().includes("ancestry")) detectedProvider = "ancestrydna";
    else if (zipInfo.entryName.toLowerCase().includes("myheritage")) detectedProvider = "myheritage";
  }

  const totalBytes = Math.max(1, sourceBlob.size);
  let lastProgressPct = 2;

  const gunzip =
    containerKind === "gzip" || containerKind === "bgzf"
      ? new Gunzip((chunk) => {
          feedDecompressedChunk(chunk);
          chunk.fill(0);
        })
      : null;

  const inflate =
    containerKind === "zip" && zipMethod === 8
      ? new Inflate((chunk) => {
          feedDecompressedChunk(chunk);
          chunk.fill(0);
        })
      : null;

  const reader = sourceBlob.stream().getReader();
  try {
    while (true) {
      if (options.shouldCancel?.()) {
        throw new Error("CANCELLED_BY_USER");
      }
      const { value, done } = await reader.read();
      if (done) break;
      if (!value || value.byteLength === 0) continue;

      bytesProcessed += value.byteLength;
      if (gunzip) {
        gunzip.push(value, false);
      } else if (inflate) {
        inflate.push(value, false);
      } else {
        feedDecompressedChunk(value);
      }
      value.fill(0);

      if (pauseRef.value) {
        await reader.cancel();
        break;
      }

      const pct = Math.min(94, Math.max(3, Math.round((bytesProcessed / totalBytes) * 92)));
      if (pct >= lastProgressPct + 3) {
        lastProgressPct = pct;
        options.onProgress?.(pct, linesScanned, isVcf ? "streaming_vcf" : "streaming_dtc");
      }
    }

    if (!pauseRef.value) {
      if (gunzip) gunzip.push(new Uint8Array(0), true);
      if (inflate) inflate.push(new Uint8Array(0), true);
      flushLeftover();
    }
  } finally {
    try {
      reader.releaseLock();
    } catch {
      // ignore
    }
  }

  // Multi-sample VCF early pause return (0% PHI: only anonymized column indices)
  if (pauseRef.value) {
    return {
      needsSampleSelection: true,
      sampleCount: pauseRef.value.sampleCount,
      anonymizedSampleLabels: pauseRef.value.labels,
      containerKind,
      detectedProvider: isGvcf ? "vcf_gvcf" : "vcf_wgs",
      assayModality: isGvcf ? "clinical_gvcf" : "clinical_wgs_vcf",
      detectedBuild: scanRef.contigBuild !== "UNKNOWN" ? scanRef.contigBuild : scanRef.headerBuildHint,
      buildConfidence: scanRef.contigBuild !== "UNKNOWN" ? "contig_exact" : "ambiguous",
      mtGenomeKind: scanRef.mtGenomeKind,
      isGvcf,
      unfilteredVcfNotice,
      strandInversionDetected: false,
      linesScanned,
      bytesProcessed,
      markersObservedCount: 0,
      markersTotalCount: PGX_VARIANT_MARKERS.length,
      warningsEs: [],
      warningsEn: [],
      warningsPt: [],
      findings: [],
      allSiteDetails: [],
    };
  }

  options.onProgress?.(96, linesScanned, "evaluating");

  // Resolve final Genomic Build & detect conflicts
  let detectedBuild: GenomicBuild = "UNKNOWN";
  let buildConfidence: RawGenomicParseResult["buildConfidence"] = "ambiguous";
  const warningsEs: string[] = [];
  const warningsEn: string[] = [];
  const warningsPt: string[] = [];

  if (options.overrideBuild) {
    detectedBuild = options.overrideBuild;
    buildConfidence = "header_and_anchors";
  } else if (scanRef.contigBuild === "CHM13" || scanRef.headerBuildHint === "CHM13") {
    detectedBuild = "CHM13";
    buildConfidence = "contig_exact";
    warningsEs.push(
      "Se detectó referencia T2T-CHM13: las coordenadas PGx de Pascal están calibradas para GRCh37 (hg19) y GRCh38 (hg38). No se realizó inferencia automática.",
    );
    warningsEn.push(
      "T2T-CHM13 reference detected: Pascal PGx coordinates are calibrated for GRCh37 (hg19) and GRCh38 (hg38). Automated lookup halted.",
    );
    warningsPt.push(
      "Referência T2T-CHM13 detectada: coordenadas PGx do Pascal são calibradas para GRCh37 e GRCh38. Leitura automática bloqueada.",
    );
  } else if (scanRef.contigBuild === "GRCh37" || scanRef.contigBuild === "GRCh38") {
    detectedBuild = scanRef.contigBuild;
    buildConfidence = "contig_exact";
    if (
      (scanRef.contigBuild === "GRCh37" && anchorVotes38 > anchorVotes37 + 3) ||
      (scanRef.contigBuild === "GRCh38" && anchorVotes37 > anchorVotes38 + 3)
    ) {
      buildConfidence = "conflict";
    }
  } else if (anchorVotes37 > 0 || anchorVotes38 > 0) {
    detectedBuild = anchorVotes38 > anchorVotes37 ? "GRCh38" : "GRCh37";
    if (scanRef.headerBuildHint !== "UNKNOWN" && scanRef.headerBuildHint !== detectedBuild) {
      buildConfidence = "conflict";
    } else {
      buildConfidence = scanRef.headerBuildHint === detectedBuild ? "header_and_anchors" : "anchors_only";
    }
  } else if (scanRef.headerBuildHint === "GRCh37" || scanRef.headerBuildHint === "GRCh38") {
    detectedBuild = scanRef.headerBuildHint;
    buildConfidence = "header_and_anchors";
  } else if (!isVcf && dtcHits.size > 0) {
    // DTC arrays default to GRCh37 and match directly by rsID
    detectedBuild = scanRef.headerBuildHint === "GRCh36" ? "GRCh36" : "GRCh37";
    buildConfidence = "anchors_only";
  }

  if (scanRef.headerBuildHint === "GRCh36") {
    warningsEs.push(
      "Se detectó archivo DTC antiguo (Build 36 / hg18): se usó únicamente coincidencia directa por rsID.",
    );
    warningsEn.push("Legacy Build 36 (hg18) DTC file detected: matching strictly by rsID only.");
    warningsPt.push("Arquivo DTC antigo (Build 36 / hg18) detectado: correspondência apenas por rsID.");
  }

  if (buildConfidence === "conflict") {
    warningsEs.push(
      "Discrepancia detectada entre el genoma de referencia declarado en la cabecera y las coordenadas observadas. Verifica el selector GRCh37/GRCh38 antes de interpretar resultados.",
    );
    warningsEn.push(
      "Mismatch detected between header reference build and observed variant coordinates. Verify the GRCh37/GRCh38 selector before reviewing results.",
    );
    warningsPt.push(
      "Divergência detectada entre o genoma de referência no cabeçalho e as coordenadas observadas. Verifique o seletor GRCh37/GRCh38.",
    );
  }

  if (scanRef.mtGenomeKind === "legacy_16571_blocked") {
    warningsEs.push(
      "ADN mitocondrial detectado en formato legacy hg19 Yoruban (16.571 pb en lugar de rCRS 16.569 pb): las posiciones de MT-RNR1 se desplazan, por lo que MT-RNR1 quedó bloqueado por seguridad.",
    );
    warningsEn.push(
      "Legacy hg19 Yoruban mtDNA (16,571 bp instead of rCRS 16,569 bp) detected: MT-RNR1 positions shift, so MT-RNR1 was blocked for safety.",
    );
    warningsPt.push(
      "mtDNA legacy hg19 Yoruban (16.571 pb em vez de rCRS 16.569 pb) detectado: MT-RNR1 foi bloqueado por segurança.",
    );
  }

  // Evaluate sites (VCF/gVCF vs DTC)
  const siteMap = new Map<string, ObservedSiteDetail>();
  let strandInversionDetected = false;

  if (detectedBuild !== "CHM13") {
    if (isVcf) {
      const buildKey: "GRCh37" | "GRCh38" = detectedBuild === "GRCh38" ? "GRCh38" : "GRCh37";
      for (const m of PGX_VARIANT_MARKERS) {
        if (m.gene === "MT-RNR1" && scanRef.mtGenomeKind === "legacy_16571_blocked") {
          siteMap.set(m.id, makeMissingSite(m, "MT legacy 16571 pb bloqueado"));
          continue;
        }
        const vHit = vcfVariantHits.get(`${buildKey}:${m.id}`);
        const rHit = vcfRefBlockHits.get(`${buildKey}:${m.id}`);
        if (vHit) {
          siteMap.set(m.id, evaluateVcfVariantHit(vHit));
        } else if (rHit) {
          siteMap.set(m.id, evaluateVcfRefBlockHit(rHit));
        } else {
          siteMap.set(m.id, makeMissingSite(m));
        }
      }
    } else {
      // DTC strand-orientation check across non-palindromic markers
      let nonPalNormal = 0;
      let nonPalInverted = 0;
      for (const hit of dtcHits.values()) {
        const m = hit.marker;
        if (m.isPalindromic || m.isIndel) continue;
        const gt = hit.rawGenotype.trim().toUpperCase();
        if (isNoCallDtc(gt)) continue;
        const bases = gt.split("");
        const expectedSet = new Set([m.normalPlus, m.variantPlus]);
        const compSet = new Set([complementSeq(m.normalPlus), complementSeq(m.variantPlus)]);
        if (bases.every((b) => expectedSet.has(b))) nonPalNormal += 1;
        else if (bases.every((b) => compSet.has(b))) nonPalInverted += 1;
      }
      if (nonPalInverted >= 2 && nonPalInverted > nonPalNormal) {
        strandInversionDetected = true;
        warningsEs.push(
          "Se detectó inversión de hebra en marcadores del archivo DTC: por seguridad, los SNPs palindrómicos (A/T, C/G como DPYD c.2846A>T, DPYD HapB3, TPMT*2 y CYP2C9*5) fueron bloqueados.",
        );
        warningsEn.push(
          "Strand inversion detected in DTC file markers: palindromic SNPs (A/T, C/G such as DPYD c.2846A>T, DPYD HapB3, TPMT*2, CYP2C9*5) were blocked for safety.",
        );
        warningsPt.push(
          "Inversão de fita detectada no arquivo DTC: SNPs palindrômicos (A/T, C/G como DPYD c.2846A>T, TPMT*2, CYP2C9*5) foram bloqueados por segurança.",
        );
      }

      for (const m of PGX_VARIANT_MARKERS) {
        const hit = dtcHits.get(m.id);
        if (!hit) {
          siteMap.set(m.id, makeMissingSite(m));
          continue;
        }
        siteMap.set(m.id, evaluateDtcHit(hit, strandInversionDetected));
      }
    }
  }

  // Determine final Assay Modality (auto-distinguishing WES vs WGS vs gVCF vs DTC)
  let assayModality: RawGenomicModality;
  if (options.overrideModality) {
    assayModality = options.overrideModality;
  } else if (!isVcf) {
    assayModality = "dtc_genotyping_array";
    if (detectedProvider === "unknown") detectedProvider = "dtc_generic";
  } else if (isGvcf && gvcfBlockCount > 0) {
    // Check if promoter/intronic sites have confirmed reference coverage vs WES gVCF with 0x introns
    const wesBlindCovered = PGX_VARIANT_MARKERS.filter(
      (m) => m.wesBlindSpot && siteMap.get(m.id)?.status === "CONFIRMED_REF",
    ).length;
    if (scanRef.headerModalityHint === "wes" || (scanRef.headerModalityHint !== "wgs" && wesBlindCovered === 0)) {
      assayModality = "clinical_wes_vcf";
      detectedProvider = "vcf_wes";
    } else {
      assayModality = "clinical_gvcf";
      detectedProvider = "vcf_gvcf";
    }
  } else {
    const anyIntronicVariant = PGX_VARIANT_MARKERS.some(
      (m) => m.wesBlindSpot && siteMap.get(m.id)?.status === "CONFIRMED_VARIANT",
    );
    if (scanRef.headerModalityHint === "wes" || (!scanRef.headerModalityHint && !anyIntronicVariant && totalVcfDataLines < 250_000)) {
      assayModality = "clinical_wes_vcf";
      detectedProvider = "vcf_wes";
    } else {
      assayModality = "clinical_wgs_vcf";
      detectedProvider = "vcf_wgs";
    }
  }

  if (unfilteredVcfNotice && isVcf) {
    warningsEs.push(
      "El archivo VCF tiene FILTER='.' (sin filtros de calidad aplicados): verifica profundidad (DP) y calidad (GQ) antes de considerar cualquier señal.",
    );
    warningsEn.push(
      "VCF has FILTER='.' (unfiltered variant calls): verify depth (DP) and genotype quality (GQ) before considering any signal.",
    );
    warningsPt.push(
      "O VCF possui FILTER='.' (sem filtros aplicados): verifique profundidade (DP) e qualidade (GQ) antes de considerar qualquer sinal.",
    );
  }

  // Interpret each pharmacogene under the 10 Unbreakable Clinical Guardrails
  const allSiteDetails = Array.from(siteMap.values());
  const markersObservedCount = allSiteDetails.filter(
    (s) => s.status === "CONFIRMED_VARIANT" || s.status === "CONFIRMED_REF",
  ).length;

  const findings: ExploratoryGeneFinding[] =
    detectedBuild === "CHM13" || buildConfidence === "conflict"
      ? []
      : buildExploratoryGeneFindings(siteMap, assayModality, detectedBuild);

  options.onProgress?.(100, linesScanned, "done");

  return {
    containerKind,
    detectedProvider,
    assayModality,
    detectedBuild,
    buildConfidence,
    mtGenomeKind: scanRef.mtGenomeKind,
    isGvcf,
    unfilteredVcfNotice,
    strandInversionDetected,
    linesScanned,
    bytesProcessed,
    markersObservedCount,
    markersTotalCount: PGX_VARIANT_MARKERS.length,
    warningsEs,
    warningsEn,
    warningsPt,
    findings,
    allSiteDetails,
  };
}

function makeMissingSite(m: PgxVariantMarkerSpec, extraNote?: string): ObservedSiteDetail {
  return {
    markerId: m.id,
    gene: m.gene,
    rsid: m.rsid,
    starAllele: m.starAllele,
    hgvsShort: m.hgvsShort,
    chr: m.chr,
    pos: null,
    status: "MISSING_OR_NO_CALL",
    genotypePlus: null,
    variantCopies: null,
    isPhased: false,
    phaseSet: null,
    filter: null,
    dp: null,
    gq: null,
    vaf: null,
    notes: extraNote ? [extraNote] : [],
  };
}

function parseFormatMap(format: string, sampleVal: string): Record<string, string> {
  const keys = format.split(":");
  const vals = sampleVal.split(":");
  const map: Record<string, string> = {};
  for (let i = 0; i < keys.length; i += 1) {
    map[keys[i]] = vals[i] ?? ".";
  }
  return map;
}

function evaluateVcfVariantHit(hit: RawVcfHit): ObservedSiteDetail {
  const m = hit.marker;
  const notes: string[] = [];
  const fMap = parseFormatMap(hit.format, hit.sampleVal);
  const gtRaw = fMap.GT || "./.";
  const dp = fMap.DP && fMap.DP !== "." ? Number.parseInt(fMap.DP, 10) : null;
  const gq = fMap.GQ && fMap.GQ !== "." ? Number.parseInt(fMap.GQ, 10) : null;
  const ps = fMap.PS && fMap.PS !== "." ? fMap.PS : null;

  if (hit.filter !== "PASS" && hit.filter !== ".") {
    return {
      markerId: m.id,
      gene: m.gene,
      rsid: m.rsid,
      starAllele: m.starAllele,
      hgvsShort: m.hgvsShort,
      chr: m.chr,
      pos: hit.pos,
      status: "LOW_QUAL_FILTERED",
      genotypePlus: null,
      variantCopies: null,
      isPhased: false,
      phaseSet: ps,
      filter: hit.filter,
      dp,
      gq,
      vaf: null,
      notes: [`FILTER=${hit.filter} (excluido por control de calidad)`],
    };
  }

  if (gtRaw === "./." || gtRaw === ".|." || gtRaw === ".") {
    return makeMissingSite(m, "GT sin llamado (./.)");
  }

  const isPhased = gtRaw.includes("|");
  const idxTokens = gtRaw.split(/[|/]/);
  const alleleList = [hit.ref, ...hit.alt.split(",")];
  const resolvedAlleles: string[] = [];

  for (const tok of idxTokens) {
    if (tok === ".") return makeMissingSite(m, "Alelo parcial sin llamado");
    const idx = Number.parseInt(tok, 10);
    const seq = alleleList[idx];
    if (!seq) return makeMissingSite(m, "Índice alélico fuera de rango");
    if (seq === "*") {
      return {
        markerId: m.id,
        gene: m.gene,
        rsid: m.rsid,
        starAllele: m.starAllele,
        hgvsShort: m.hgvsShort,
        chr: m.chr,
        pos: hit.pos,
        status: "COMPLEX_SPANNING_DEL",
        genotypePlus: "*",
        variantCopies: null,
        isPhased,
        phaseSet: ps,
        filter: hit.filter,
        dp,
        gq,
        vaf: null,
        notes: ["Deleción solapante (*) en VCF: requiere revisión bioinformática"],
      };
    }
    resolvedAlleles.push(seq.toUpperCase());
  }

  // Compute allelic balance (VAF) if AD is provided
  let vaf: number | null = null;
  let altReads = 0;
  if (fMap.AD && fMap.AD !== ".") {
    const adNums = fMap.AD.split(",").map((x) => Number.parseInt(x, 10));
    const totalAd = adNums.reduce((s, n) => s + (Number.isFinite(n) ? n : 0), 0);
    if (totalAd > 0 && adNums.length >= 2) {
      altReads = adNums.slice(1).reduce((s, n) => s + (Number.isFinite(n) ? n : 0), 0);
      vaf = Math.round((altReads / totalAd) * 1000) / 1000;
    }
  }

  // Count literal '+' strand matches against marker.variantPlus / marker.indelDelta
  let varCount = 0;
  let normCount = 0;
  for (const al of resolvedAlleles) {
    if (m.isIndel && m.indelDelta) {
      if (al === hit.ref) {
        normCount += 1;
      } else {
        const net = extractNetIndel(hit.ref, al);
        if (net && net.kind === m.indelDelta.kind && net.seq === m.indelDelta.seq) {
          varCount += 1;
        } else if (al === m.variantPlus) {
          varCount += 1;
        }
      }
    } else if (al === m.variantPlus) {
      varCount += 1;
    } else if (al === m.normalPlus) {
      normCount += 1;
    }
  }

  // Special MT-RNR1 heteroplasmy rule: even if GT is 0/0 or 0/1, VAF >= 0.05 with >=5 alt reads flags heteroplasmy!
  if (m.gene === "MT-RNR1" && varCount === 0 && vaf !== null && vaf >= 0.05 && altReads >= 5) {
    varCount = 1;
    notes.push(`Heteroplasmia MT-RNR1 detectada (VAF ${(vaf * 100).toFixed(1)} %, ${altReads} lecturas)`);
  }

  // Enforce QC depth & quality thresholds (DP >= 10, GQ >= 20)
  if ((dp !== null && dp < 10) || (gq !== null && gq < 20)) {
    return {
      markerId: m.id,
      gene: m.gene,
      rsid: m.rsid,
      starAllele: m.starAllele,
      hgvsShort: m.hgvsShort,
      chr: m.chr,
      pos: hit.pos,
      status: "LOW_QUAL_FILTERED",
      genotypePlus: resolvedAlleles.join(isPhased ? "|" : "/"),
      variantCopies: null,
      isPhased,
      phaseSet: ps,
      filter: hit.filter,
      dp,
      gq,
      vaf,
      notes: [`Baja calidad QC (DP=${dp ?? "?"}, GQ=${gq ?? "?"}): excluido (mínimo DP>=10, GQ>=20)`],
    };
  }

  if (dp !== null && dp < 15) notes.push(`Profundidad limítrofe (DP=${dp} < 15)`);
  if (gq !== null && gq < 30) notes.push(`Calidad de genotipo moderada (GQ=${gq} < 30)`);
  if (vaf !== null && m.gene !== "MT-RNR1" && m.chr !== "X") {
    if (varCount === 1 && normCount === 1 && (vaf < 0.2 || vaf > 0.8)) {
      notes.push(`Balance alélico sesgado (VAF ${(vaf * 100).toFixed(0)} %): descartar artefacto/parálogo`);
    } else if (varCount === 2 && vaf < 0.85) {
      notes.push(`VAF homocigoto bajo (${(vaf * 100).toFixed(0)} %)`);
    }
  }

  const clampedCopies = (Math.min(2, varCount) as 0 | 1 | 2);
  const status: SiteObservationStatus = clampedCopies > 0 ? "CONFIRMED_VARIANT" : "CONFIRMED_REF";

  return {
    markerId: m.id,
    gene: m.gene,
    rsid: m.rsid,
    starAllele: m.starAllele,
    hgvsShort: m.hgvsShort,
    chr: m.chr,
    pos: hit.pos,
    status,
    genotypePlus: resolvedAlleles.join(isPhased ? "|" : "/"),
    variantCopies: clampedCopies,
    isPhased,
    phaseSet: ps,
    filter: hit.filter,
    dp,
    gq,
    vaf,
    notes,
  };
}

function evaluateVcfRefBlockHit(hit: RawVcfHit): ObservedSiteDetail {
  const m = hit.marker;
  const fMap = parseFormatMap(hit.format, hit.sampleVal);
  const gtRaw = fMap.GT || "./.";
  const minDp =
    fMap.MIN_DP && fMap.MIN_DP !== "."
      ? Number.parseInt(fMap.MIN_DP, 10)
      : fMap.DP && fMap.DP !== "."
        ? Number.parseInt(fMap.DP, 10)
        : null;
  const gq = fMap.GQ && fMap.GQ !== "." ? Number.parseInt(fMap.GQ, 10) : null;

  const isHomRefGt = gtRaw === "0/0" || gtRaw === "0|0" || gtRaw === "0";
  const passesFilter = hit.filter === "PASS" || hit.filter === ".";
  const passesQc = isHomRefGt && passesFilter && minDp !== null && minDp >= 10 && gq !== null && gq >= 20;

  if (!passesQc) {
    return {
      markerId: m.id,
      gene: m.gene,
      rsid: m.rsid,
      starAllele: m.starAllele,
      hgvsShort: m.hgvsShort,
      chr: m.chr,
      pos: hit.buildMatched === "GRCh37" ? m.pos37 : m.pos38,
      status: "LOW_QUAL_FILTERED",
      genotypePlus: null,
      variantCopies: null,
      isPhased: false,
      phaseSet: null,
      filter: hit.filter,
      dp: minDp,
      gq,
      vaf: null,
      notes: [
        `Bloque gVCF sin calidad suficiente (MIN_DP=${minDp ?? 0}, GQ=${gq ?? 0}): NO confirma secuencia normal`,
      ],
    };
  }

  // CRITICAL GRCh37 REF INVERSION CHECK ON gVCF 0/0 BLOCKS!
  // On GRCh37, 0/0 at CYP3A5 rs776746 means C/C (*3/*3) and 0/0 at F5 rs6025 means T/T (homozygous Leiden)!
  const refBase = hit.buildMatched === "GRCh37" ? m.ref37 : m.ref38;
  const isVariantOnRef = hit.buildMatched === "GRCh37" && Boolean(m.grch37RefIsVariant);

  return {
    markerId: m.id,
    gene: m.gene,
    rsid: m.rsid,
    starAllele: m.starAllele,
    hgvsShort: m.hgvsShort,
    chr: m.chr,
    pos: hit.buildMatched === "GRCh37" ? m.pos37 : m.pos38,
    status: isVariantOnRef ? "CONFIRMED_VARIANT" : "CONFIRMED_REF",
    genotypePlus: `${refBase}/${refBase}`,
    variantCopies: isVariantOnRef ? 2 : 0,
    isPhased: gtRaw.includes("|"),
    phaseSet: null,
    filter: hit.filter,
    dp: minDp,
    gq,
    vaf: null,
    notes: isVariantOnRef
      ? ["Bloque gVCF 0/0 en GRCh37 donde la referencia porta el alelo variante"]
      : [`Bloque referencia gVCF verificado (MIN_DP=${minDp}, GQ=${gq})`],
  };
}

function evaluateDtcHit(hit: RawDtcHit, globalStrandInverted: boolean): ObservedSiteDetail {
  const m = hit.marker;
  const raw = hit.rawGenotype.trim().toUpperCase();
  if (isNoCallDtc(raw)) {
    return makeMissingSite(m, "Sin llamado en chip (no-call)");
  }

  if (m.isPalindromic && globalStrandInverted) {
    return {
      markerId: m.id,
      gene: m.gene,
      rsid: m.rsid,
      starAllele: m.starAllele,
      hgvsShort: m.hgvsShort,
      chr: m.chr,
      pos: hit.pos || null,
      status: "STRAND_BLOCKED",
      genotypePlus: null,
      variantCopies: null,
      isPhased: false,
      phaseSet: null,
      filter: "DTC_ARRAY",
      dp: null,
      gq: null,
      vaf: null,
      notes: ["Bloqueado por ambigüedad de hebra en SNP palindrómico (A/T o C/G)"],
    };
  }

  // Indel DTC representation ("II", "DD", "DI", "ID")
  if (m.isIndel) {
    const tokens = raw.length === 2 ? [raw[0], raw[1]] : [raw];
    const varToks = new Set(m.dtcVariantTokens || []);
    const normToks = new Set(m.dtcNormalTokens || []);
    let varCount = 0;
    let normCount = 0;
    for (const t of tokens) {
      if (varToks.has(t)) varCount += 1;
      else if (normToks.has(t)) normCount += 1;
    }
    if (varCount + normCount === 0) {
      return makeMissingSite(m, `Codificación indel DTC no interpretable (${raw})`);
    }
    const copies = Math.min(2, varCount) as 0 | 1 | 2;
    return {
      markerId: m.id,
      gene: m.gene,
      rsid: m.rsid,
      starAllele: m.starAllele,
      hgvsShort: m.hgvsShort,
      chr: m.chr,
      pos: hit.pos || null,
      status: copies > 0 ? "CONFIRMED_VARIANT" : "CONFIRMED_REF",
      genotypePlus: tokens.join("/"),
      variantCopies: copies,
      isPhased: false,
      phaseSet: null,
      filter: "DTC_ARRAY",
      dp: null,
      gq: null,
      vaf: null,
      notes: ["Indel en chip DTC: baja confiabilidad, requiere confirmación clínica"],
    };
  }

  const alleles = raw.length === 1 ? [raw] : raw.length === 2 ? [raw[0], raw[1]] : raw.split(/[/|]/);
  const expectedSet = new Set([m.normalPlus, m.variantPlus]);
  const compSet = new Set([complementSeq(m.normalPlus), complementSeq(m.variantPlus)]);

  let normalizedAlleles = alleles;
  const notes: string[] = [];
  if (!alleles.every((a) => expectedSet.has(a))) {
    if (!m.isPalindromic && alleles.every((a) => compSet.has(a))) {
      normalizedAlleles = alleles.map((a) => complementSeq(a));
      notes.push("Hebra complementada automáticamente a orientación genómica (+)");
    } else {
      return makeMissingSite(m, `Genotipo inesperado (${raw})`);
    }
  }

  const varCount = normalizedAlleles.filter((a) => a === m.variantPlus).length;
  const copies = Math.min(2, varCount) as 0 | 1 | 2;

  return {
    markerId: m.id,
    gene: m.gene,
    rsid: m.rsid,
    starAllele: m.starAllele,
    hgvsShort: m.hgvsShort,
    chr: m.chr,
    pos: hit.pos || null,
    status: copies > 0 ? "CONFIRMED_VARIANT" : "CONFIRMED_REF",
    genotypePlus: normalizedAlleles.join("/"),
    variantCopies: copies,
    isPhased: false,
    phaseSet: null,
    filter: "DTC_ARRAY",
    dp: null,
    gq: null,
    vaf: null,
    notes,
  };
}

/** Check if two heterozygous sites are explicitly phased together on the same PS block. */
function checkUnphasedDoubleHet(a: ObservedSiteDetail | undefined, b: ObservedSiteDetail | undefined): boolean {
  if (!a || !b) return false;
  if (a.variantCopies !== 1 || b.variantCopies !== 1) return false;
  if (a.isPhased && b.isPhased && a.phaseSet && b.phaseSet && a.phaseSet === b.phaseSet) {
    return false;
  }
  return true;
}

function summarizeSitesCompact(sites: ObservedSiteDetail[]): string {
  const interesting = sites.filter((s) => s.status === "CONFIRMED_VARIANT");
  const list = (interesting.length > 0 ? interesting : sites.filter((s) => s.status === "CONFIRMED_REF")).slice(0, 4);
  if (list.length === 0) return "sin_marcadores_cubiertos";
  return list
    .map((s) => {
      const dpPart = s.dp !== null ? `:DP${s.dp}` : "";
      return `${s.rsid}(${s.genotypePlus || s.starAllele}${dpPart})`;
    })
    .join(";")
    .slice(0, 118);
}

function buildExploratoryGeneFindings(
  siteMap: Map<string, ObservedSiteDetail>,
  modality: RawGenomicModality,
  detectedBuild: GenomicBuild,
): ExploratoryGeneFinding[] {
  const isVariantOnlyVcf = modality === "clinical_wes_vcf" || modality === "clinical_wgs_vcf";
  const isWes = modality === "clinical_wes_vcf";
  const isDtc = modality === "dtc_genotyping_array";
  const out: ExploratoryGeneFinding[] = [];

  const getSite = (id: string) => siteMap.get(id);
  const vc = (id: string) => {
    const s = siteMap.get(id);
    return s && s.status === "CONFIRMED_VARIANT" ? s.variantCopies || 0 : 0;
  };
  const isRef = (id: string) => siteMap.get(id)?.status === "CONFIRMED_REF";

  const coverageFor = (gene: string): PgxCoverageCompleteness => {
    if (isVariantOnlyVcf) return "unverified_reference_sites";
    const sites = PGX_MARKERS_BY_GENE[gene] || [];
    const observed = sites.filter((m) => {
      const st = siteMap.get(m.id)?.status;
      return st === "CONFIRMED_VARIANT" || st === "CONFIRMED_REF";
    }).length;
    return observed === sites.length && modality === "clinical_gvcf" ? "complete_panel" : "partial_markers_only";
  };

  // Helper to push an exploratory gene card
  const pushGene = (
    gene: string,
    opts: {
      phenotype: PhenotypeCode | null;
      diplotype: string | null;
      activityScore?: number | null;
      isPositiveSignal: boolean;
      isNonExculpatoryNegative?: boolean;
      phasingAmbiguous?: boolean;
      confidenceBadge: ExploratoryGeneFinding["confidenceBadge"];
      summaryEs: string;
      summaryEn: string;
      summaryPt: string;
      limitationEs: string;
      limitationEn: string;
      limitationPt: string;
    },
  ) => {
    const markerSpecs = PGX_MARKERS_BY_GENE[gene] || [];
    const markerSpecById = new Map(markerSpecs.map((m) => [m.id, m]));
    const sites = markerSpecs
      .map((m) => siteMap.get(m.id))
      .filter((x): x is ObservedSiteDetail => Boolean(x));
    const anyObserved = sites.some((s) => s.status === "CONFIRMED_VARIANT" || s.status === "CONFIRMED_REF");
    if (!anyObserved && !opts.isPositiveSignal) return;

    const variantSites = sites.filter((s) => s.status === "CONFIRMED_VARIANT");
    const qcBorderlineDepthOrGq = variantSites.some(
      (s) => (s.dp !== null && s.dp < 15) || (s.gq !== null && s.gq < 30),
    );
    const unfilteredVcf = variantSites.some((s) => s.filter === ".");
    const skewedVaf = variantSites.some(
      (s) => s.variantCopies === 1 && s.vaf !== null && (s.vaf < 0.25 || s.vaf > 0.75),
    );
    const usedProxyTag =
      opts.confidenceBadge === "tag_only" ||
      variantSites.some((s) => Boolean(markerSpecById.get(s.markerId)?.isProxyTag));
    const rareOrIndelDtc =
      isDtc &&
      (variantSites.some((s) => Boolean(markerSpecById.get(s.markerId)?.isIndel)) ||
        gene === "DPYD" ||
        gene === "TPMT" ||
        gene === "NUDT15" ||
        gene === "MT-RNR1");

    const selectable = Boolean(opts.phenotype && opts.isPositiveSignal);
    out.push({
      id: `raw-${gene}`,
      gene,
      phenotype: opts.phenotype,
      diplotype: opts.diplotype,
      activityScore: opts.activityScore ?? null,
      selectable,
      selected: selectable,
      isPositiveSignal: opts.isPositiveSignal,
      isNonExculpatoryNegative: Boolean(opts.isNonExculpatoryNegative),
      phasingAmbiguous: Boolean(opts.phasingAmbiguous),
      coverageCompleteness: coverageFor(gene),
      observedMarkersSummary: summarizeSitesCompact(sites),
      confidenceBadge: opts.confidenceBadge,
      qcBorderlineDepthOrGq,
      unfilteredVcf,
      skewedVaf,
      usedProxyTag,
      rareOrIndelDtc,
      summaryEs: opts.summaryEs,
      summaryEn: opts.summaryEn,
      summaryPt: opts.summaryPt,
      limitationEs: opts.limitationEs,
      limitationEn: opts.limitationEn,
      limitationPt: opts.limitationPt,
      siteDetails: sites,
    });
  };

  // ---- 1. CYP2C19 ----
  {
    const c2 = vc("cyp2c19_star2");
    const c3 = vc("cyp2c19_star3");
    const c4 = vc("cyp2c19_star4");
    const c8 = vc("cyp2c19_star8");
    const c17 = vc("cyp2c19_star17");
    const c35Raw = vc("cyp2c19_star35");
    // rs12769205 co-occurs in cis with *2 (rs4244285); excess copies represent *35!
    const c35Net = Math.max(0, c35Raw - c2);
    const c4Overlaps17 = c4 > 0 && c17 > 0;
    const phasingAmb =
      (c2 === 1 && c35Raw === 1 && checkUnphasedDoubleHet(getSite("cyp2c19_star2"), getSite("cyp2c19_star35"))) ||
      (c4 === 1 && c17 === 1 && checkUnphasedDoubleHet(getSite("cyp2c19_star4"), getSite("cyp2c19_star17")));

    const noFnTotal = Math.min(2, c2 + c3 + c4 + c8 + c35Net);
    const incNet = c4Overlaps17 ? Math.max(0, c17 - c4) : c17;

    const alleles: string[] = [];
    for (let i = 0; i < c2; i += 1) alleles.push("*2");
    for (let i = 0; i < c3; i += 1) alleles.push("*3");
    for (let i = 0; i < c4; i += 1) alleles.push(c4Overlaps17 ? "*4B" : "*4");
    for (let i = 0; i < c8; i += 1) alleles.push("*8");
    for (let i = 0; i < c35Net; i += 1) alleles.push("*35");
    for (let i = 0; i < incNet; i += 1) alleles.push("*17");

    if (noFnTotal >= 2) {
      pushGene("CYP2C19", {
        phenotype: "PM",
        diplotype: alleles.slice(0, 2).join("/"),
        isPositiveSignal: true,
        phasingAmbiguous: phasingAmb,
        confidenceBadge: "exploratory_high",
        summaryEs: `2 alelos sin función detectados (${alleles.slice(0, 2).join("/")}) → posible Metabolizador Lento (PM).`,
        summaryEn: `2 no-function alleles detected (${alleles.slice(0, 2).join("/")}) → possible Poor Metabolizer (PM).`,
        summaryPt: `2 alelos sem função detectados (${alleles.slice(0, 2).join("/")}) → possível Metabolizador Lento (PM).`,
        limitationEs: isWes
          ? "WES es ciego a *17 (promotor) y parcial en *35; confirmar en laboratorio PGx clínico."
          : "Datos crudos sin validación clínica; confirmar antes de modificar clopidogrel/ISRS/IBP.",
        limitationEn: isWes
          ? "WES is blind to promoter *17 & partial on *35; confirm in clinical PGx lab."
          : "Unvalidated raw data; confirm clinically before changing clopidogrel/SSRI/PPI.",
        limitationPt: isWes
          ? "WES é cego a *17 (promotor) e parcial em *35; confirmar em laboratório PGx clínico."
          : "Dados brutos sem validação clínica; confirmar antes de ajustar clopidogrel/ISRS/IBP.",
      });
    } else if (noFnTotal === 1) {
      const dip = incNet >= 1 ? `${alleles[0]}/*17` : isVariantOnlyVcf ? `${alleles[0]}/?` : `${alleles[0]}/*1?`;
      pushGene("CYP2C19", {
        phenotype: "IM",
        diplotype: dip,
        isPositiveSignal: true,
        phasingAmbiguous: phasingAmb,
        confidenceBadge: isVariantOnlyVcf ? "exploratory_partial" : "exploratory_high",
        summaryEs: `Al menos 1 alelo sin función (${alleles[0]}) → posible Metabolizador Intermedio (IM).`,
        summaryEn: `At least 1 no-function allele (${alleles[0]}) → possible Intermediate Metabolizer (IM).`,
        summaryPt: `Pelo menos 1 alelo sem função (${alleles[0]}) → possível Metabolizador Intermediário (IM).`,
        limitationEs: isVariantOnlyVcf
          ? "VCF solo-variantes: el segundo alelo no fue verificado como normal (podría portar otra variante no cubierta)."
          : "Los datos crudos no cubren todos los alelos raros de CYP2C19; confirmar con ensayo clínico.",
        limitationEn: isVariantOnlyVcf
          ? "Variant-only VCF: second allele was not verified as normal."
          : "Raw data misses rare CYP2C19 alleles; confirm with clinical assay.",
        limitationPt: isVariantOnlyVcf
          ? "VCF somente variantes: o segundo alelo não foi verificado como normal."
          : "Dados brutos não cobrem alelos raros de CYP2C19; confirmar com exame clínico.",
      });
    } else if (incNet >= 2) {
      pushGene("CYP2C19", {
        phenotype: "UM",
        diplotype: "*17/*17",
        isPositiveSignal: true,
        confidenceBadge: "exploratory_high",
        summaryEs: "Homocigoto *17/*17 → posible Metabolizador Ultrarrápido (UM).",
        summaryEn: "Homozygous *17/*17 → possible Ultrarapid Metabolizer (UM).",
        summaryPt: "Homozigoto *17/*17 → possível Metabolizador Ultrarrápido (UM).",
        limitationEs: "Confirmar en laboratorio clínico; un alelo raro sin función en cis podría anular *17.",
        limitationEn: "Confirm in clinical lab; a rare cis no-function allele could override *17.",
        limitationPt: "Confirmar em laboratório clínico; alelo raro sem função em cis pode anular *17.",
      });
    } else if (incNet === 1) {
      pushGene("CYP2C19", {
        phenotype: "RM",
        diplotype: isVariantOnlyVcf ? "*17/?" : "*1?/*17",
        isPositiveSignal: true,
        confidenceBadge: "exploratory_partial",
        summaryEs: "Portador *17 → posible Metabolizador Rápido (RM).",
        summaryEn: "*17 carrier → possible Rapid Metabolizer (RM).",
        summaryPt: "Portador *17 → possível Metabolizador Rápido (RM).",
        limitationEs: "Sin secuenciación clínica completa no se descarta un alelo raro sin función en el otro cromosoma.",
        limitationEn: "Without full clinical testing a rare loss-of-function allele on the other chromosome cannot be excluded.",
        limitationPt: "Sem exame clínico completo não se descarta alelo raro sem função no outro cromossomo.",
      });
    } else if (!isVariantOnlyVcf && !isWes && isRef("cyp2c19_star2") && isRef("cyp2c19_star17")) {
      pushGene("CYP2C19", {
        phenotype: "NM",
        diplotype: null,
        isPositiveSignal: false,
        isNonExculpatoryNegative: true,
        confidenceBadge: "exploratory_partial",
        summaryEs: "Sin variantes detectadas en marcadores comunes evaluados (NO confirma *1/*1 clínico).",
        summaryEn: "No variants seen in common probed markers (does NOT confirm clinical *1/*1).",
        summaryPt: "Sem variantes nos marcadores comuns avaliados (NÃO confirma *1/*1 clínico).",
        limitationEs: "No descarta variantes raras de CYP2C19; nunca sustituye un examen clínico validado.",
        limitationEn: "Does not rule out rare CYP2C19 alleles; never replaces a validated clinical test.",
        limitationPt: "Não descarta variantes raras de CYP2C19; nunca substitui exame clínico validado.",
      });
    }
  }

  // ---- 2. CYP2C9 ----
  {
    const c2 = vc("cyp2c9_star2");
    const c3 = vc("cyp2c9_star3");
    const c5 = vc("cyp2c9_star5");
    const c6 = vc("cyp2c9_star6");
    const c8 = vc("cyp2c9_star8");
    const c11 = vc("cyp2c9_star11");
    const noFn = c3 + c6;
    const decFn = c2 + c5 + c8 + c11;
    const totalVar = noFn + decFn;
    if (totalVar > 0) {
      const alleles: string[] = [];
      for (let i = 0; i < c3; i += 1) alleles.push("*3");
      for (let i = 0; i < c6; i += 1) alleles.push("*6");
      for (let i = 0; i < c2; i += 1) alleles.push("*2");
      for (let i = 0; i < c5; i += 1) alleles.push("*5");
      for (let i = 0; i < c8; i += 1) alleles.push("*8");
      for (let i = 0; i < c11; i += 1) alleles.push("*11");
      const as =
        totalVar >= 2
          ? Math.max(0, (noFn >= 2 ? 0 : noFn === 1 && decFn >= 1 ? 0.5 : 1.0))
          : noFn === 1
            ? 1.0
            : 1.5;
      const pheno: PhenotypeCode = as <= 0.5 ? "PM" : "IM";
      const dip = totalVar >= 2 ? alleles.slice(0, 2).join("/") : `${alleles[0]}/${isVariantOnlyVcf ? "?" : "*1?"}`;
      pushGene("CYP2C9", {
        phenotype: pheno,
        diplotype: dip,
        activityScore: as,
        isPositiveSignal: true,
        confidenceBadge: isVariantOnlyVcf ? "exploratory_partial" : "exploratory_high",
        summaryEs: `Variante(s) CYP2C9 detectada(s) (${dip}) → posible ${pheno} (AS exploratorio ~${as}).`,
        summaryEn: `CYP2C9 variant(s) detected (${dip}) → possible ${pheno} (exploratory AS ~${as}).`,
        summaryPt: `Variante(s) CYP2C9 detectada(s) (${dip}) → possível ${pheno} (AS exploratório ~${as}).`,
        limitationEs: "Indel *6 pobre en chips DTC y alelos raros no evaluados; confirmar antes de ajustar warfarina/fenitoína/siponimod.",
        limitationEn: "*6 indel poorly captured on DTC chips & rare alleles omitted; confirm before altering warfarin/phenytoin/siponimod.",
        limitationPt: "Indel *6 pobre em chips DTC e alelos raros omitidos; confirmar antes de ajustar varfarina/fenitoína/siponimode.",
      });
    } else if (!isVariantOnlyVcf && isRef("cyp2c9_star2") && isRef("cyp2c9_star3")) {
      pushGene("CYP2C9", {
        phenotype: "NM",
        diplotype: null,
        isPositiveSignal: false,
        isNonExculpatoryNegative: true,
        confidenceBadge: "exploratory_partial",
        summaryEs: "Sin variantes en *2/*3 evaluados (NO confirma *1/*1 clínico).",
        summaryEn: "No variants in probed *2/*3 (does NOT confirm clinical *1/*1).",
        summaryPt: "Sem variantes em *2/*3 avaliados (NÃO confirma *1/*1 clínico).",
        limitationEs: "No descarta alelos raros (*5/*6/*8/*11); nunca exculpa siponimod sin examen clínico.",
        limitationEn: "Does not rule out rare alleles (*5/*6/*8/*11); never clears siponimod without clinical test.",
        limitationPt: "Não descarta alelos raros (*5/*6/*8/*11); nunca libera siponimode sem exame clínico.",
      });
    }
  }

  // ---- 3. SLCO1B1 ----
  {
    const c521 = vc("slco1b1_521");
    if (c521 > 0) {
      const pheno: PhenotypeCode = c521 >= 2 ? "PM" : "IM";
      const dip = c521 >= 2 ? "c.521C/C" : "c.521T/C";
      pushGene("SLCO1B1", {
        phenotype: pheno,
        diplotype: dip,
        isPositiveSignal: true,
        confidenceBadge: "exploratory_high",
        summaryEs: `Variante SLCO1B1 rs4149056 (${dip}) → posible función ${pheno === "PM" ? "pobre (PM)" : "disminuida (IM)"}.`,
        summaryEn: `SLCO1B1 rs4149056 (${dip}) → possible ${pheno === "PM" ? "Poor" : "Decreased"} Function (${pheno}).`,
        summaryPt: `Variante SLCO1B1 rs4149056 (${dip}) → possível função ${pheno === "PM" ? "pobre (PM)" : "diminuída (IM)"}.`,
        limitationEs: "Datos crudos sin validar; confirmar clínicamente si se evalúa cambio o ajuste de estatinas.",
        limitationEn: "Unvalidated raw data; confirm clinically before changing statin therapy.",
        limitationPt: "Dados brutos não validados; confirmar clinicamente antes de alterar estatinas.",
      });
    } else if (!isVariantOnlyVcf && isRef("slco1b1_521")) {
      pushGene("SLCO1B1", {
        phenotype: "NM",
        diplotype: null,
        isPositiveSignal: false,
        isNonExculpatoryNegative: true,
        confidenceBadge: "exploratory_partial",
        summaryEs: "Sin variante en c.521T>C (no descarta variantes raras).",
        summaryEn: "No variant at c.521T>C (does not rule out rare variants).",
        summaryPt: "Sem variante em c.521T>C (não descarta variantes raras).",
        limitationEs: "Solo se evaluaron marcadores comunes; no reemplaza informe PGx clínico.",
        limitationEn: "Common markers only; does not replace a clinical PGx report.",
        limitationPt: "Apenas marcadores comuns avaliados; não substitui laudo PGx clínico.",
      });
    }
  }

  // ---- 4. ABCG2 ----
  {
    const c421 = vc("abcg2_421");
    if (c421 > 0) {
      const pheno: PhenotypeCode = c421 >= 2 ? "PM" : "IM";
      pushGene("ABCG2", {
        phenotype: pheno,
        diplotype: c421 >= 2 ? "c.421A/A" : "c.421C/A",
        isPositiveSignal: true,
        confidenceBadge: "exploratory_high",
        summaryEs: `ABCG2 c.421C>A (${c421 >= 2 ? "homocigoto" : "heterocigoto"}) → posible función ${pheno === "PM" ? "pobre" : "disminuida"} (rosuvastatina).`,
        summaryEn: `ABCG2 c.421C>A (${c421 >= 2 ? "homozygous" : "heterozygous"}) → possible ${pheno === "PM" ? "Poor" : "Decreased"} Function (rosuvastatin).`,
        summaryPt: `ABCG2 c.421C>A (${c421 >= 2 ? "homozigoto" : "heterozigoto"}) → possível função ${pheno === "PM" ? "pobre" : "diminuída"} (rosuvastatina).`,
        limitationEs: "Dato crudo orientativo; confirmar clínicamente antes de ajustar estatinas.",
        limitationEn: "Exploratory raw signal; confirm clinically before adjusting statins.",
        limitationPt: "Sinal bruto orientativo; confirmar clinicamente antes de ajustar estatinas.",
      });
    }
  }

  // ---- 5. VKORC1 (BLIND ON WES!) ----
  {
    const c1639 = vc("vkorc1_1639");
    if (c1639 > 0) {
      const dip = c1639 >= 2 ? "A/A" : "G/A";
      pushGene("VKORC1", {
        phenotype: "HIGH",
        diplotype: dip,
        isPositiveSignal: true,
        confidenceBadge: "exploratory_high",
        summaryEs: `VKORC1 -1639G>A (${dip}) → posible alta sensibilidad a warfarina/acenocumarol.`,
        summaryEn: `VKORC1 -1639G>A (${dip}) → possible high sensitivity to warfarin/acenocoumarol.`,
        summaryPt: `VKORC1 -1639G>A (${dip}) → possível alta sensibilidade à varfarina/acenocumarol.`,
        limitationEs: "Requiere confirmación clínica y control estrecho de INR; no evalúa mutaciones raras de resistencia.",
        limitationEn: "Requires clinical confirmation & close INR monitoring; excludes rare resistance variants.",
        limitationPt: "Requer confirmação clínica e monitoramento de INR; exclui mutações raras de resistência.",
      });
    }
  }

  // ---- 6. CYP4F2 ----
  {
    const c3 = vc("cyp4f2_star3");
    if (c3 > 0) {
      pushGene("CYP4F2", {
        phenotype: "RM",
        diplotype: c3 >= 2 ? "*3/*3" : "*1?/*3",
        isPositiveSignal: true,
        confidenceBadge: "exploratory_partial",
        summaryEs: `CYP4F2*3 detectado (${c3 >= 2 ? "*3/*3" : "portador *3"}) → posible requerimiento mayor de warfarina.`,
        summaryEn: `CYP4F2*3 detected (${c3 >= 2 ? "*3/*3" : "*3 carrier"}) → possible higher warfarin dose requirement.`,
        summaryPt: `CYP4F2*3 detectado (${c3 >= 2 ? "*3/*3" : "portador *3"}) → possível maior necessidade de varfarina.`,
        limitationEs: "Dato crudo orientativo; dosis siempre guiada por INR clínico.",
        limitationEn: "Exploratory raw data; always guide dosing by clinical INR.",
        limitationPt: "Dado bruto orientativo; dose sempre guiada pelo INR clínico.",
      });
    }
  }

  // ---- 7. CYP3A5 (BLIND ON WES + GRCh37 REF=*3 INVERSION HANDLED!) ----
  {
    const c3 = vc("cyp3a5_star3");
    const c6 = vc("cyp3a5_star6");
    const c7 = vc("cyp3a5_star7");
    const s3 = getSite("cyp3a5_star3");
    // In CYP3A5, functional *1 (normalPlus = 'T') is the ACTIONABLE expresser phenotype for tacrolimus!
    if (s3 && (s3.status === "CONFIRMED_REF" || s3.status === "CONFIRMED_VARIANT")) {
      const noFnTotal = Math.min(2, c3 + c6 + c7);
      if (noFnTotal === 0 && s3.status === "CONFIRMED_REF") {
        pushGene("CYP3A5", {
          phenotype: "NM",
          diplotype: "*1/*1?",
          isPositiveSignal: true,
          confidenceBadge: "exploratory_partial",
          summaryEs: "Posible CYP3A5 expresor (*1/*1) → puede requerir mayor dosis inicial de tacrolimus guiada por C0.",
          summaryEn: "Possible CYP3A5 expresser (*1/*1) → may need higher initial tacrolimus dose guided by C0.",
          summaryPt: "Possível CYP3A5 expressor (*1/*1) → pode precisar de maior dose inicial de tacrolimo guiada por C0.",
          limitationEs: "Confirmar en laboratorio PGx y ajustar tacrolimus exclusivamente por niveles valle (C0).",
          limitationEn: "Confirm in clinical PGx lab and guide tacrolimus strictly by C0 trough levels.",
          limitationPt: "Confirmar em laboratório PGx e ajustar tacrolimo exclusivamente por níveis C0.",
        });
      } else if (noFnTotal === 1) {
        pushGene("CYP3A5", {
          phenotype: "IM",
          diplotype: "*1/*3?",
          isPositiveSignal: true,
          confidenceBadge: "exploratory_partial",
          summaryEs: "Posible CYP3A5 expresor intermedio (*1/*3) → valorar confirmación antes de ajustar tacrolimus.",
          summaryEn: "Possible CYP3A5 intermediate expresser (*1/*3) → confirm clinically before adjusting tacrolimus.",
          summaryPt: "Possível CYP3A5 expressor intermediário (*1/*3) → confirmar clinicamente antes de ajustar tacrolimo.",
          limitationEs: "Indel *7 tiene baja captura en DTC; tacrolimus se ajusta siempre por niveles C0.",
          limitationEn: "*7 indel poorly captured on DTC; always guide tacrolimus by C0 levels.",
          limitationPt: "Indel *7 mal capturado em DTC; ajustar tacrolimo sempre por níveis C0.",
        });
      }
    }
  }

  // ---- 8. CYP3A4 (BLIND ON WES!) ----
  {
    const c22 = vc("cyp3a4_star22");
    if (c22 > 0) {
      pushGene("CYP3A4", {
        phenotype: c22 >= 2 ? "PM" : "IM",
        diplotype: c22 >= 2 ? "*22/*22" : "*1?/*22",
        isPositiveSignal: true,
        confidenceBadge: "exploratory_partial",
        summaryEs: `CYP3A4*22 detectado (${c22 >= 2 ? "*22/*22" : "portador *22"}) → posible metabolismo reducido.`,
        summaryEn: `CYP3A4*22 detected (${c22 >= 2 ? "*22/*22" : "*22 carrier"}) → possible reduced metabolism.`,
        summaryPt: `CYP3A4*22 detectado (${c22 >= 2 ? "*22/*22" : "portador *22"}) → possível metabolismo reduzido.`,
        limitationEs: "Intrón 6 ciego en WES; dato crudo orientativo que requiere confirmación clínica.",
        limitationEn: "Intron 6 blind on WES; exploratory signal requiring clinical confirmation.",
        limitationPt: "Íntron 6 cego em WES; sinal exploratório que requer confirmação clínica.",
      });
    }
  }

  // ---- 9. DPYD (FATAL TOXICITY — NEVER EXCULPATORY + PHASING GUARD!) ----
  {
    const c2a = vc("dpyd_star2a");
    const c13 = vc("dpyd_star13");
    const c2846 = vc("dpyd_2846");
    const cHapCausal = vc("dpyd_hapb3_causal");
    const cHapTag = vc("dpyd_hapb3_tag");
    const cHap = cHapCausal > 0 ? cHapCausal : cHapTag;
    const c557 = vc("dpyd_557");

    const positiveIds = [
      c2a > 0 ? "dpyd_star2a" : null,
      c13 > 0 ? "dpyd_star13" : null,
      c2846 > 0 ? "dpyd_2846" : null,
      cHapCausal > 0 ? "dpyd_hapb3_causal" : cHapTag > 0 ? "dpyd_hapb3_tag" : null,
      c557 > 0 ? "dpyd_557" : null,
    ].filter((x): x is string => Boolean(x));

    let phasingAmb = false;
    if (positiveIds.length >= 2) {
      phasingAmb = checkUnphasedDoubleHet(getSite(positiveIds[0]), getSite(positiveIds[1]));
    }

    const noFn = c2a + c13;
    const decFn = c2846 + cHap + c557;
    if (noFn + decFn > 0) {
      const as = Math.max(0, 2.0 - noFn * 1.0 - decFn * 0.5);
      const pheno: PhenotypeCode = as <= 0.5 ? "PM" : "IM";
      const labels: string[] = [];
      if (c2a) labels.push("*2A");
      if (c13) labels.push("*13");
      if (c2846) labels.push("c.2846A>T");
      if (cHapCausal) labels.push("HapB3");
      else if (cHapTag) labels.push("HapB3-tag");
      if (c557) labels.push("c.557A>G");
      pushGene("DPYD", {
        phenotype: pheno,
        diplotype: labels.slice(0, 2).join("/"),
        activityScore: as,
        isPositiveSignal: true,
        phasingAmbiguous: phasingAmb,
        confidenceBadge: cHapTag > 0 && cHapCausal === 0 ? "tag_only" : "exploratory_partial",
        summaryEs: `ALERTA EXPLORATORIA DPYD (${labels.join(" + ")}) → posible ${pheno} (AS ~${as}). Exige panel DPYD clínico antes de 5-FU/capecitabina.`,
        summaryEn: `EXPLORATORY DPYD ALERT (${labels.join(" + ")}) → possible ${pheno} (AS ~${as}). Clinical DPYD assay mandatory before 5-FU/capecitabine.`,
        summaryPt: `ALERTA EXPLORATÓRIO DPYD (${labels.join(" + ")}) → possível ${pheno} (AS ~${as}). Painel DPYD clínico obrigatório antes de 5-FU/capecitabina.`,
        limitationEs: phasingAmb
          ? "≥2 variantes DPYD sin faseado molecular (cis vs trans): no se descarta deficiencia severa (PM). Confirmar urgente en laboratorio clínico."
          : isDtc
            ? "Los chips DTC tienen riesgo de falsos positivos en alelos raros (*13) y no cubren todo DPYD; confirmar con ensayo clínico certificado."
            : "En WES HapB3 intrónico es ciego (solo proxy exónico c.1236G>A); confirmar siempre en laboratorio clínico.",
        limitationEn: phasingAmb
          ? "≥2 unphased DPYD variants (cis vs trans): severe PM deficiency cannot be ruled out. Confirm clinically."
          : isDtc
            ? "DTC chips carry false-positive risk on rare alleles (*13) and miss variants; confirm with certified clinical assay."
            : "On WES intronic HapB3 is blind (exonic proxy c.1236G>A only); confirm clinically.",
        limitationPt: phasingAmb
          ? "≥2 variantes DPYD sem faseamento (cis vs trans): deficiência grave (PM) não pode ser descartada. Confirmar clinicamente."
          : isDtc
            ? "Chips DTC têm risco de falsos positivos em alelos raros e cobertura incompleta; confirmar com ensaio clínico."
            : "Em WES HapB3 intrônico é cego (apenas proxy exônico); confirmar clinicamente.",
      });
    } else if (!isVariantOnlyVcf && isRef("dpyd_star2a")) {
      pushGene("DPYD", {
        phenotype: "NM",
        diplotype: null,
        isPositiveSignal: false,
        isNonExculpatoryNegative: true,
        confidenceBadge: "exploratory_partial",
        summaryEs: "Sin variantes en los puntos DPYD revisados — NO descarta toxicidad por 5-FU/capecitabina.",
        summaryEn: "No variants in checked DPYD markers — does NOT clear 5-FU/capecitabine.",
        summaryPt: "Sem variantes nos pontos DPYD revisados — NÃO libera 5-FU/capecitabina.",
        limitationEs: "Guardrail anti-Falso-Verde: datos crudos jamás sustituyen la prueba clínica DPYD obligatoria pre-prescripción.",
        limitationEn: "Anti-False-Green guardrail: raw genomic data never replaces mandatory pre-Rx clinical DPYD testing.",
        limitationPt: "Trava anti-Falso-Verde: dados brutos jamais substituem o exame clínico DPYD pré-prescrição.",
      });
    }
  }

  // ---- 10. TPMT (CRITICAL CIS/TRANS PHASING GUARD!) ----
  {
    const c2 = vc("tpmt_star2");
    const c3b = vc("tpmt_star3b");
    const c3c = vc("tpmt_star3c");
    const total = c2 + c3b + c3c;
    if (total > 0) {
      const doubleHet3b3c = c3b === 1 && c3c === 1;
      const unphased3b3c = doubleHet3b3c && checkUnphasedDoubleHet(getSite("tpmt_star3b"), getSite("tpmt_star3c"));
      let pheno: PhenotypeCode;
      let dip: string;
      if (doubleHet3b3c) {
        if (unphased3b3c) {
          // Conservative warning: cannot distinguish *1/*3A (IM) from *3B/*3C (PM fatal)!
          pheno = "PM";
          dip = "*1/*3A o *3B/*3C?";
        } else {
          // Phased! Check literal allele order in `a|b`
          const s3b = getSite("tpmt_star3b")!;
          const s3c = getSite("tpmt_star3c")!;
          const p3b = (s3b.genotypePlus || "").split("|");
          const p3c = (s3c.genotypePlus || "").split("|");
          const inCis =
            (p3b[0] === "T" && p3c[0] === "C") || (p3b[1] === "T" && p3c[1] === "C");
          pheno = inCis ? "IM" : "PM";
          dip = inCis ? "*1/*3A" : "*3B/*3C";
        }
      } else {
        pheno = total >= 2 ? "PM" : "IM";
        const alleles: string[] = [];
        for (let i = 0; i < c2; i += 1) alleles.push("*2");
        for (let i = 0; i < c3b; i += 1) alleles.push("*3B");
        for (let i = 0; i < c3c; i += 1) alleles.push("*3C");
        dip = alleles.length >= 2 ? alleles.slice(0, 2).join("/") : `${alleles[0]}/${isVariantOnlyVcf ? "?" : "*1?"}`;
      }
      pushGene("TPMT", {
        phenotype: pheno,
        diplotype: dip,
        isPositiveSignal: true,
        phasingAmbiguous: unphased3b3c,
        confidenceBadge: unphased3b3c ? "exploratory_partial" : "exploratory_high",
        summaryEs: unphased3b3c
          ? "ALERTA DE FASE TPMT (rs1800460 + rs1142345 sin fase |): puede ser *1/*3A (IM) en cis o *3B/*3C (PM letal) en trans."
          : `Señal exploratoria TPMT (${dip}) → posible ${pheno}. Confirmar en laboratorio antes de tiopurinas.`,
        summaryEn: unphased3b3c
          ? "TPMT PHASING ALERT (unphased rs1800460 + rs1142345): could be cis *1/*3A (IM) or trans *3B/*3C (fatal PM)."
          : `Exploratory TPMT signal (${dip}) → possible ${pheno}. Confirm clinically before thiopurines.`,
        summaryPt: unphased3b3c
          ? "ALERTA DE FASE TPMT (rs1800460 + rs1142345 sem fase |): pode ser *1/*3A (IM) em cis ou *3B/*3C (PM fatal) em trans."
          : `Sinal exploratório TPMT (${dip}) → possível ${pheno}. Confirmar clinicamente antes de tiopurinas.`,
        limitationEs: unphased3b3c
          ? "Sin faseado molecular (|) no se distingue *1/*3A de *3B/*3C; se señala escenario conservador PM hasta confirmación clínica."
          : "Datos crudos no descartan variantes raras; confirmar TPMT/NUDT15 en laboratorio antes de azatioprina/mercaptopurina.",
        limitationEn: unphased3b3c
          ? "Without molecular phasing (|), cis *1/*3A cannot be separated from trans *3B/*3C; conservative PM alert shown until clinical confirmation."
          : "Raw data misses rare alleles; confirm TPMT/NUDT15 in clinical lab before thiopurines.",
        limitationPt: unphased3b3c
          ? "Sem faseamento molecular (|), não se distingue *1/*3A de *3B/*3C; alerta conservador PM até confirmação clínica."
          : "Dados brutos não descartam variantes raras; confirmar TPMT/NUDT15 em laboratório antes de tiopurinas.",
      });
    } else if (!isVariantOnlyVcf && isRef("tpmt_star3b") && isRef("tpmt_star3c")) {
      pushGene("TPMT", {
        phenotype: "NM",
        diplotype: null,
        isPositiveSignal: false,
        isNonExculpatoryNegative: true,
        confidenceBadge: "exploratory_partial",
        summaryEs: "Sin variantes en *3B/*3C revisados — NO descarta toxicidad por tiopurinas.",
        summaryEn: "No variants in checked *3B/*3C — does NOT clear thiopurines.",
        summaryPt: "Sem variantes em *3B/*3C revisados — NÃO libera tiopurinas.",
        limitationEs: "Guardrail anti-Falso-Verde: requiere ensayo clínico TPMT/NUDT15 + hemograma seriado.",
        limitationEn: "Anti-False-Green guardrail: clinical TPMT/NUDT15 testing + serial CBC still required.",
        limitationPt: "Trava anti-Falso-Verde: exame clínico TPMT/NUDT15 + hemograma seriado obrigatórios.",
      });
    }
  }

  // ---- 11. NUDT15 ----
  {
    const c3 = vc("nudt15_star3");
    const c26 = vc("nudt15_star2_6");
    if (c3 + c26 > 0) {
      const phasingAmb = c3 === 1 && c26 === 1 && checkUnphasedDoubleHet(getSite("nudt15_star3"), getSite("nudt15_star2_6"));
      const pheno: PhenotypeCode = c3 >= 2 || (c3 >= 1 && c26 >= 2) ? "PM" : "IM";
      const dip = c3 >= 2 ? "*3/*3" : c3 === 1 && c26 >= 1 ? "*1/*2?" : c3 === 1 ? "*1?/*3" : "*1?/*6";
      pushGene("NUDT15", {
        phenotype: pheno,
        diplotype: dip,
        isPositiveSignal: true,
        phasingAmbiguous: phasingAmb,
        confidenceBadge: "exploratory_partial",
        summaryEs: `Señal exploratoria NUDT15 (${dip}) → posible ${pheno}. Confirmar en laboratorio antes de tiopurinas.`,
        summaryEn: `Exploratory NUDT15 signal (${dip}) → possible ${pheno}. Confirm clinically before thiopurines.`,
        summaryPt: `Sinal exploratório NUDT15 (${dip}) → possível ${pheno}. Confirmar clinicamente antes de tiopurinas.`,
        limitationEs: "Indel 6 pb *2/*6 ciego en chips DTC y sujeto a faseado; exige confirmación clínica pre-Rx.",
        limitationEn: "6-bp *2/*6 indel blind on DTC chips & requires phasing; clinical confirmation mandatory.",
        limitationPt: "Indel 6 pb *2/*6 cego em chips DTC e sujeito a faseamento; confirmação clínica obrigatória.",
      });
    }
  }

  // ---- 12. CYP2B6 ----
  {
    const c9 = vc("cyp2b6_star9");
    const c4 = vc("cyp2b6_star4");
    const c18 = vc("cyp2b6_star18");
    const c22 = vc("cyp2b6_star22");
    if (c9 + c18 + c22 > 0) {
      const phasingAmb = c9 === 1 && c4 === 1 && checkUnphasedDoubleHet(getSite("cyp2b6_star9"), getSite("cyp2b6_star4"));
      const decNo = c9 + c18;
      const pheno: PhenotypeCode = decNo >= 2 ? "PM" : decNo === 1 ? "IM" : "RM";
      const dip =
        c9 >= 2
          ? c4 >= 2
            ? "*6/*6"
            : "*9/*9"
          : c9 === 1 && c18 === 1
            ? "*6/*18?"
            : c9 === 1 && c4 === 1
              ? "*1/*6?"
              : c18 >= 2
                ? "*18/*18"
                : c18 === 1
                  ? "*1?/*18"
                  : c9 === 1
                    ? "*1?/*9"
                    : "*1?/*22";
      pushGene("CYP2B6", {
        phenotype: pheno,
        diplotype: dip,
        isPositiveSignal: true,
        phasingAmbiguous: phasingAmb,
        confidenceBadge: "exploratory_partial",
        summaryEs: `Señal exploratoria CYP2B6 (${dip}) → posible ${pheno}.`,
        summaryEn: `Exploratory CYP2B6 signal (${dip}) → possible ${pheno}.`,
        summaryPt: `Sinal exploratório CYP2B6 (${dip}) → possível ${pheno}.`,
        limitationEs: "Exón 5 afectado por parálogo CYP2B7P y promotor *22 ciego en WES; confirmar clínicamente.",
        limitationEn: "Exon 5 affected by CYP2B7P paralog & promoter *22 blind on WES; confirm clinically.",
        limitationPt: "Éxon 5 afetado pelo parálogo CYP2B7P e promotor *22 cego em WES; confirmar clinicamente.",
      });
    }
  }

  // ---- 13. UGT1A1 (NEVER NEG FROM STR; LABEL *80 AS PROXY!) ----
  {
    const c28 = vc("ugt1a1_star28_str");
    const c80 = vc("ugt1a1_star80_proxy");
    const c6 = vc("ugt1a1_star6");
    const eff28 = c28 > 0 ? c28 : c80;
    if (eff28 + c6 > 0) {
      const total = eff28 + c6;
      const pheno: PhenotypeCode = total >= 2 ? "PM" : "IM";
      const label28 = c28 > 0 ? "*28" : "*80(proxy*28)";
      const dip =
        eff28 >= 2
          ? `${label28}/${label28}`
          : eff28 === 1 && c6 === 1
            ? `${label28}/*6`
            : c6 >= 2
              ? "*6/*6"
              : eff28 === 1
                ? `*1?/${label28}`
                : "*1?/*6";
      pushGene("UGT1A1", {
        phenotype: pheno,
        diplotype: dip,
        isPositiveSignal: true,
        confidenceBadge: c28 === 0 && c80 > 0 ? "tag_only" : "exploratory_partial",
        summaryEs: `Señal exploratoria UGT1A1 (${dip}) → posible ${pheno} (irinotecán/atazanavir).`,
        summaryEn: `Exploratory UGT1A1 signal (${dip}) → possible ${pheno} (irinotecan/atazanavir).`,
        summaryPt: `Sinal exploratório UGT1A1 (${dip}) → possível ${pheno} (irinotecano/atazanavir).`,
        limitationEs:
          c28 === 0 && c80 > 0
            ? "Basado en proxy LD *80 (rs887829), NO medición directa del repetido STR (TA)n *28. Confirmar clínicamente."
            : "El repetido promotor STR *28 es propenso a error en VCF short-read; confirmar con ensayo clínico.",
        limitationEn:
          c28 === 0 && c80 > 0
            ? "Based on LD proxy *80 (rs887829), NOT direct measurement of the *28 (TA)n STR. Confirm clinically."
            : "*28 promoter STR is error-prone on short-read VCF; confirm clinically.",
        limitationPt:
          c28 === 0 && c80 > 0
            ? "Baseado no proxy LD *80 (rs887829), NÃO medição direta da repetição STR *28. Confirmar clinicamente."
            : "Repetição promotora STR *28 sujeita a erro em VCF short-read; confirmar clinicamente.",
      });
    }
  }

  // ---- 14. CYP2D6 (HARD GUARDRAIL: NEVER NM, NEVER UM! ONLY FLAG OBSERVED VARIANTS WITH CNV WARNING!) ----
  {
    const c4 = vc("cyp2d6_star4");
    const c3 = vc("cyp2d6_star3");
    const c10 = vc("cyp2d6_star10");
    const c41 = vc("cyp2d6_star41");
    const c17 = vc("cyp2d6_star17");
    const noFn = c4 + c3;
    const decFn = Math.max(0, c10 - c4) + c41 + c17;
    if (noFn + decFn > 0) {
      const pheno: PhenotypeCode = noFn >= 2 ? "PM" : "IM";
      const alleles: string[] = [];
      for (let i = 0; i < c4; i += 1) alleles.push("*4");
      for (let i = 0; i < c3; i += 1) alleles.push("*3");
      for (let i = 0; i < Math.max(0, c10 - c4); i += 1) alleles.push("*10");
      for (let i = 0; i < c41; i += 1) alleles.push("*41");
      for (let i = 0; i < c17; i += 1) alleles.push("*17");
      pushGene("CYP2D6", {
        phenotype: pheno,
        diplotype: alleles.slice(0, 2).join("/") + " (sin CNV)",
        isPositiveSignal: true,
        confidenceBadge: "exploratory_partial",
        summaryEs: `Variante(s) CYP2D6 observada(s) (${alleles.slice(0, 2).join("/")}) — SIN evaluación de número de copias (CNV *5/*xN) ni híbridos CYP2D7.`,
        summaryEn: `CYP2D6 variant(s) observed (${alleles.slice(0, 2).join("/")}) — WITHOUT copy-number (*5/*xN) or CYP2D7 hybrid assessment.`,
        summaryPt: `Variante(s) CYP2D6 observada(s) (${alleles.slice(0, 2).join("/")}) — SEM avaliação de número de cópias (CNV *5/*xN) nem híbridos CYP2D7.`,
        limitationEs: "Límite crítico CYP2D6: deleción *5, duplicación *xN (UM letal con codeína/tramadol) e híbridos CYP2D7 son 100 % invisibles en arrays DTC y VCF estándar.",
        limitationEn: "Critical CYP2D6 limit: *5 deletion, *xN duplication (fatal UM with codeine/tramadol) & CYP2D7 hybrids are 100% invisible in DTC arrays & standard VCF.",
        limitationPt: "Limite crítico CYP2D6: deleção *5, duplicação *xN (UM fatal com codeína/tramadol) e híbridos CYP2D7 são 100% invisíveis em arrays DTC e VCF padrão.",
      });
    } else {
      // Explicitly show CYP2D6 as NOT EVALUABLE (disabled checkbox) whenever any CYP2D6 site was inspected
      pushGene("CYP2D6", {
        phenotype: null,
        diplotype: null,
        isPositiveSignal: false,
        confidenceBadge: "not_evaluable",
        summaryEs: "CYP2D6 NO EVALUABLE desde datos crudos (CNVs *5/*xN e híbridos CYP2D7 invisibles; nunca confirma NM ni UM).",
        summaryEn: "CYP2D6 NOT EVALUABLE from raw files (*5/*xN CNVs & CYP2D7 hybrids invisible; never confirms NM or UM).",
        summaryPt: "CYP2D6 NÃO AVALIÁVEL em dados brutos (CNVs *5/*xN e híbridos CYP2D7 invisíveis; nunca confirma NM nem UM).",
        limitationEs: "Requiere ensayo PGx clínico con análisis de número de copias (CNV) o caller especializado sobre BAM/CRAM.",
        limitationEn: "Requires clinical PGx assay with copy-number (CNV) analysis or dedicated BAM/CRAM structural caller.",
        limitationPt: "Requer ensaio PGx clínico com análise de número de cópias (CNV) ou caller estrutural sobre BAM/CRAM.",
      });
    }
  }

  // ---- 15. NAT2 ----
  {
    const c5 = vc("nat2_star5");
    const c6 = vc("nat2_star6");
    const c7 = vc("nat2_star7");
    const c14 = vc("nat2_star14");
    const slowTotal = c5 + c6 + c7 + c14;
    if (slowTotal >= 2) {
      const posIds = [
        c5 === 1 ? "nat2_star5" : null,
        c6 === 1 ? "nat2_star6" : null,
        c7 === 1 ? "nat2_star7" : null,
        c14 === 1 ? "nat2_star14" : null,
      ].filter((x): x is string => Boolean(x));
      const phasingAmb = posIds.length >= 2 && checkUnphasedDoubleHet(getSite(posIds[0]), getSite(posIds[1]));
      pushGene("NAT2", {
        phenotype: "PM",
        diplotype: "2 alelos lentos",
        isPositiveSignal: true,
        phasingAmbiguous: phasingAmb,
        confidenceBadge: "exploratory_partial",
        summaryEs: "2 variantes NAT2 lentas detectadas → posible Acetilador Lento (PM; riesgo neuro/hepatotoxicidad con isoniazida/hidralazina).",
        summaryEn: "2 slow NAT2 variants detected → possible Slow Acetylator (PM; isoniazid/hydralazine toxicity risk).",
        summaryPt: "2 variantes NAT2 lentas detectadas → possível Acetilador Lento (PM; risco com isoniazida/hidralazina).",
        limitationEs: phasingAmb
          ? "Dobles heterocigotos sin faseado molecular; confirmar clínicamente."
          : "Dato crudo orientativo; confirmar clínicamente.",
        limitationEn: phasingAmb ? "Unphased double heterozygote; confirm clinically." : "Exploratory raw data; confirm clinically.",
        limitationPt: phasingAmb ? "Duplo heterozigoto sem faseamento; confirmar clinicamente." : "Dado bruto orientativo; confirmar clinicamente.",
      });
    }
  }

  // ---- 16. F5 Factor V Leiden (GRCh37 REF=T INVERSION GUARDED!) ----
  {
    const cLeiden = vc("f5_leiden");
    if (cLeiden > 0) {
      pushGene("F5", {
        phenotype: "POS",
        diplotype: cLeiden >= 2 ? "Leiden/Leiden" : "WT/Leiden",
        isPositiveSignal: true,
        confidenceBadge: "exploratory_high",
        summaryEs: `Señal exploratoria Factor V Leiden rs6025 (${cLeiden >= 2 ? "homocigoto" : "heterocigoto"}) → posible riesgo trombótico con estrógenos.`,
        summaryEn: `Exploratory Factor V Leiden rs6025 signal (${cLeiden >= 2 ? "homozygous" : "heterozygous"}) → possible VTE risk with estrogens.`,
        summaryPt: `Sinal exploratório Fator V Leiden rs6025 (${cLeiden >= 2 ? "homozigoto" : "heterozigoto"}) → possível risco trombótico com estrogênios.`,
        limitationEs:
          detectedBuild === "GRCh37"
            ? "Verificado corrigiendo la inversión de referencia GRCh37 (REF=T); confirmar con ensayo clínico de trombofilia."
            : "Dato crudo orientativo; confirmar con prueba clínica de Factor V Leiden.",
        limitationEn:
          detectedBuild === "GRCh37"
            ? "Checked with GRCh37 reference-inversion correction (REF=T); confirm via clinical thrombophilia assay."
            : "Exploratory raw data; confirm with clinical Factor V Leiden assay.",
        limitationPt:
          detectedBuild === "GRCh37"
            ? "Verificado com correção da inversão de referência GRCh37 (REF=T); confirmar com exame clínico."
            : "Dado bruto orientativo; confirmar com teste clínico de Fator V Leiden.",
      });
    }
  }

  // ---- 17. MT-RNR1 (NEVER NEG; rCRS 16569 ONLY!) ----
  {
    const c1555 = vc("mtrnr1_1555");
    const c1494 = vc("mtrnr1_1494");
    const c1095 = vc("mtrnr1_1095");
    if (c1555 + c1494 + c1095 > 0) {
      const hitLbl = c1555 ? "m.1555A>G" : c1494 ? "m.1494C>T" : "m.1095T>C";
      pushGene("MT-RNR1", {
        phenotype: "POS",
        diplotype: hitLbl,
        isPositiveSignal: true,
        confidenceBadge: "exploratory_partial",
        summaryEs: `ALERTA EXPLORATORIA MT-RNR1 (${hitLbl}) → posible riesgo de ototoxicidad irreversible por aminoglucósidos.`,
        summaryEn: `EXPLORATORY MT-RNR1 ALERT (${hitLbl}) → possible irreversible aminoglycoside ototoxicity risk.`,
        summaryPt: `ALERTA EXPLORATÓRIO MT-RNR1 (${hitLbl}) → possível risco de ototoxicidade irreversível por aminoglicosídeos.`,
        limitationEs: "ADN mitocondrial sujeto a heteroplasmia; confirmar en laboratorio clínico y evitar aminoglucósidos si hay alternativa segura.",
        limitationEn: "Mitochondrial DNA subject to heteroplasmy; confirm clinically and avoid aminoglycosides if safe alternatives exist.",
        limitationPt: "DNA mitocondrial sujeito a heteroplasmia; confirmar clinicamente e evitar aminoglicosídeos se houver alternativa.",
      });
    }
  }

  // ---- 18. G6PD (NEVER NM — >200 ALLELES + X-LINKED LYONIZATION!) ----
  {
    const c202 = vc("g6pd_202");
    const cMed = vc("g6pd_med");
    if (c202 + cMed > 0) {
      const lbl = cMed > 0 ? "Mediterranean (563C>T)" : "A- (202G>A)";
      pushGene("G6PD", {
        phenotype: "PM",
        diplotype: lbl,
        isPositiveSignal: true,
        confidenceBadge: "exploratory_partial",
        summaryEs: `Señal exploratoria G6PD (${lbl}) → posible deficiencia G6PD (riesgo hemólisis con primaquina/rasburicasa/dapsona).`,
        summaryEn: `Exploratory G6PD signal (${lbl}) → possible G6PD deficiency (hemolysis risk with primaquine/rasburicase/dapsone).`,
        summaryPt: `Sinal exploratório G6PD (${lbl}) → possível deficiência G6PD (risco de hemólise com primaquina/rasburicase/dapsona).`,
        limitationEs: "Gen ligado al X (>200 variantes); confirmar siempre con cuantificación enzimática de G6PD en sangre.",
        limitationEn: "X-linked gene (>200 variants); always confirm via quantitative blood G6PD enzyme assay.",
        limitationPt: "Gene ligado ao X (>200 variantes); confirmar sempre com dosagem enzimática sanguínea de G6PD.",
      });
    }
  }

  // ---- 19–22. HLA-* TAG SNPs (HARD GUARDRAIL: NEVER NEG! ONLY POSITIVE TAG ALERT!) ----
  const hlaSpecs: Array<{ gene: string; siteId: string; drugHint: string }> = [
    { gene: "HLA-B*57:01", siteId: "hla_b5701_tag", drugHint: "abacavir" },
    { gene: "HLA-B*58:01", siteId: "hla_b5801_tag", drugHint: "alopurinol" },
    { gene: "HLA-A*31:01", siteId: "hla_a3101_tag", drugHint: "carbamazepina" },
    { gene: "HLA-B*15:02", siteId: "hla_b1502_tag", drugHint: "carbamazepina/fenitoína" },
  ];
  for (const h of hlaSpecs) {
    const copies = vc(h.siteId);
    if (copies > 0) {
      pushGene(h.gene, {
        phenotype: "POS",
        diplotype: "Tag SNP (+)",
        isPositiveSignal: true,
        confidenceBadge: "tag_only",
        summaryEs: `ALERTA DE TAG SNP POSITIVO (${h.gene}) → posible portador; confirmar mediante tipificación HLA clínica de 4 dígitos antes de ${h.drugHint}.`,
        summaryEn: `POSITIVE TAG SNP ALERT (${h.gene}) → possible carrier; confirm with 4-digit clinical HLA typing before ${h.drugHint}.`,
        summaryPt: `ALERTA DE TAG SNP POSITIVO (${h.gene}) → possível portador; confirmar por tipagem HLA clínica de 4 dígitos antes de ${h.drugHint}.`,
        limitationEs: "Los microarrays y VCF estándar NO tipifican HLA (solo tag SNPs dependientes de ancestría). Confirmación HLA clínica obligatoria.",
        limitationEn: "Microarrays and standard VCFs do NOT type HLA (ancestry-dependent tag SNPs only). Clinical HLA typing mandatory.",
        limitationPt: "Microarrays e VCF padrão NÃO tipificam HLA (apenas tag SNPs dependentes de ancestralidade). Tipagem HLA clínica obrigatória.",
      });
    } else if (isRef(h.siteId)) {
      // Explicitly record as NOT EVALUABLE (NEVER emit NEG!)
      pushGene(h.gene, {
        phenotype: null,
        diplotype: null,
        isPositiveSignal: false,
        confidenceBadge: "not_evaluable",
        summaryEs: `Tag SNP negativo NO descarta ${h.gene} (requiere tipificación HLA clínica de 4 dígitos).`,
        summaryEn: `Negative tag SNP does NOT rule out ${h.gene} (4-digit clinical HLA typing required).`,
        summaryPt: `Tag SNP negativo NÃO descarta ${h.gene} (requer tipagem HLA clínica de 4 dígitos).`,
        limitationEs: "Guardrail anti-Falso-Verde: Pascal jamás emite HLA NEG desde arrays DTC o VCF estándar.",
        limitationEn: "Anti-False-Green guardrail: Pascal never emits HLA NEG from DTC arrays or standard VCFs.",
        limitationPt: "Trava anti-Falso-Verde: o Pascal jamais emite HLA NEG a partir de arrays DTC ou VCF padrão.",
      });
    }
  }

  return out;
}

export function modalityToSourceContext(modality: RawGenomicModality): PgxSourceContext {
  switch (modality) {
    case "dtc_genotyping_array":
      return "dtc_raw_array";
    case "clinical_wes_vcf":
      return "vcf_wes_local";
    case "clinical_wgs_vcf":
      return "vcf_wgs_local";
    case "clinical_gvcf":
      return "vcf_gvcf_local";
  }
}

/**
 * Convert user-selected exploratory raw findings into STRICT Lane 2 KnownGenotypeInput[] (RAM-only).
 * Never emits clinical_confirmed; never emits non-selectable / not-evaluable genes.
 */
export function toExploratoryGenotypes(
  findings: ExploratoryGeneFinding[],
  modality: RawGenomicModality,
): KnownGenotypeInput[] {
  const src = modalityToSourceContext(modality);
  return findings
    .filter((f) => f.selected && f.selectable && f.phenotype)
    .map((f) => {
      const cleanDip = f.diplotype
        ? f.diplotype
            .replace(/[^A-Za-z0-9*:/+\->. ]/g, "")
            .replace(/\s+/g, " ")
            .trim()
            .slice(0, 32)
        : "";
      const cleanObs = f.observedMarkersSummary
        .replace(/[^A-Za-z0-9:;,/|+_.\- ()\[\]=<>]/g, "")
        .trim()
        .slice(0, 120);
      return {
        gene: f.gene,
        phenotype: f.phenotype as PhenotypeCode,
        diplotype: cleanDip.length >= 2 ? cleanDip : undefined,
        activity_score: f.activityScore ?? undefined,
        source_context: src,
        assay_modality: modality,
        evidence_status: "exploratory_raw_unconfirmed",
        coverage_completeness: f.coverageCompleteness,
        phasing_ambiguous: f.phasingAmbiguous,
        observed_markers_summary: cleanObs || undefined,
        ...(f.qcBorderlineDepthOrGq ? { qc_borderline_depth_or_gq: true } : {}),
        ...(f.unfilteredVcf ? { unfiltered_vcf: true } : {}),
        ...(f.skewedVaf ? { skewed_vaf: true } : {}),
        ...(f.usedProxyTag ? { used_proxy_tag: true } : {}),
        ...(f.rareOrIndelDtc ? { rare_or_indel_dtc: true } : {}),
      };
    });
}
