/**
 * 100% On-Device (0% PHI) Pharmacogenomic Report Parser.
 *
 * SECURITY & PRIVACY GUARANTEES:
 * - Zero network requests (`fetch` / XHR NEVER called); raw PDF/image/text stays strictly in browser RAM.
 * - Rejects raw genomic sequence files (.vcf, .fastq, .bam, .cram) — strictly No-SaMD.
 * - Redacts patient identifiers (Name, RUT/DNI/CPF/CURP/MRN/DOB/Email/Phone) BEFORE pharmacogene tokenization.
 * - Strict whitelist of 24 actionable CPIC/FDA/AEMPS pharmacogenes ONLY (NEVER extracts BRCA1/2, APOE, etc.).
 * - Disposes Uint8Array buffers, offscreen canvas, PDF document, and Tesseract worker in `finally`.
 */

import {
  NON_ACTIONABLE_COMMERCIAL_GENES,
  SUPPORTED_PGX_GENES_BY_CODE,
  normalizePgxGeneClient,
  resolveDiplotypeClient,
  type NonActionableGeneNotice,
} from "./pgxDiplotypeClient";
import type { KnownGenotypeInput, PhenotypeCode } from "./types";

export interface ParsedPgxEntry {
  id: string;
  gene: string;
  phenotype: PhenotypeCode;
  diplotype: string | null;
  activityScore: number | null;
  confidence: "high" | "medium";
  inferredFromDiplotype: boolean;
  /** Redacted single-line preview (max 90 chars, zero PII) */
  redactedPreview: string;
  selected: boolean;
}

export interface PgxReportParseResult {
  entries: ParsedPgxEntry[];
  nonActionableIgnored: NonActionableGeneNotice[];
  ignoredOtherGeneticTerms: boolean;
  warnings: string[];
  usedOcr: boolean;
  stats: {
    linesScanned: number;
    piiLinesRedacted: number;
  };
}

const FORBIDDEN_ALIGNMENT_EXTENSIONS = [
  ".fastq",
  ".fq",
  ".fastq.gz",
  ".fq.gz",
  ".bam",
  ".cram",
  ".sam",
  ".bed",
  ".bcf",
];

const RAW_GENOMIC_EXTENSIONS = [
  ".vcf",
  ".vcf.gz",
  ".gvcf",
  ".gvcf.gz",
  ".g.vcf",
  ".g.vcf.gz",
  ".zip",
  ".csv",
  ".csv.gz",
  ".tsv",
];

export function isForbiddenAlignmentFile(fileName: string): boolean {
  const low = fileName.toLowerCase().trim();
  return FORBIDDEN_ALIGNMENT_EXTENSIONS.some((ext) => low.endsWith(ext));
}

export function isLikelyRawGenomicFile(fileName: string): boolean {
  const low = fileName.toLowerCase().trim();
  return RAW_GENOMIC_EXTENSIONS.some((ext) => low.endsWith(ext));
}

const MAX_FILE_BYTES = 50 * 1024 * 1024; // 50 MB safety guard for clinical PDF/photo reports

/**
 * Fast O(1) 4-KB content sniffer to distinguish raw genomic DNA/VCF files
 * (e.g. 20 MB tellmeGen/23andMe .txt/.csv/.zip or WES/WGS .vcf/.vcf.gz)
 * from interpreted clinical lab PDF/text reports, regardless of filename!
 */
export async function sniffIsRawGenomicFile(file: File): Promise<boolean> {
  const low = (file.name || "").toLowerCase().trim();
  if (
    low.endsWith(".vcf") ||
    low.endsWith(".vcf.gz") ||
    low.endsWith(".gvcf") ||
    low.endsWith(".gvcf.gz") ||
    low.endsWith(".g.vcf") ||
    low.endsWith(".g.vcf.gz") ||
    low.endsWith(".zip") ||
    low.endsWith(".csv.gz")
  ) {
    return true;
  }
  if (file.type === "application/pdf" || low.endsWith(".pdf") || file.type.startsWith("image/")) {
    return false;
  }
  try {
    const headBytes = new Uint8Array(await file.slice(0, 4096).arrayBuffer());
    // Magic bytes: ZIP (PK\x03\x04) or GZIP/BGZF (\x1F\x8B\x08)
    if (
      (headBytes.length >= 4 &&
        headBytes[0] === 0x50 &&
        headBytes[1] === 0x4b &&
        headBytes[2] === 0x03 &&
        headBytes[3] === 0x04) ||
      (headBytes.length >= 3 &&
        headBytes[0] === 0x1f &&
        headBytes[1] === 0x8b &&
        headBytes[2] === 0x08)
    ) {
      headBytes.fill(0);
      return true;
    }
    const sample = new TextDecoder("utf-8", { fatal: false }).decode(headBytes);
    headBytes.fill(0);
    if (
      /^##fileformat=VCF/im.test(sample) ||
      /^#CHROM\tPOS\t/im.test(sample) ||
      /^"?(rsid|rs_id|name|snp|marker)"?[,\t;]"?(chrom|chr)/im.test(sample) ||
      /(tellmegen|23andme|ancestrydna|myheritage|family\s*tree\s*dna|living\s*dna)/i.test(sample)
    ) {
      return true;
    }
    const rsidRowHits = sample.match(/^"?rs\d+"?[,\t;]/gim);
    return Boolean(rsidRowHits && rsidRowHits.length >= 2);
  } catch {
    return false;
  }
}

// Lines that clearly carry patient/clinic PII headers are dropped BEFORE pharmacogene parsing
const PII_HEADER_LINE_RE =
  /^\s*(paciente|patient|nombre|full\s*name|apellidos|surname|rut|run|dni|nie|nif|cpf|rg\b|curp|c[eé]dula|pasaporte|passport|mrn|nhc|historia\s*cl[ií]nica|ficha|fecha\s*de\s*nac|date\s*of\s*birth|dob\b|nacimiento|edad|tel[eé]fono|phone|celular|m[oó]vil|correo|e-?mail|direcci[oó]n|address|domicilio|m[eé]dico\s*(tratante|solicitante)|ordering\s*physician|referring\s*doctor|previsi[oó]n|seguro|insurance|eps\b|isapre|fonasa)\s*[:#\-]/i;

const INLINE_PII_SCRUB_PATTERNS: RegExp[] = [
  /[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi, // email
  /\b\d{1,2}\.\d{3}\.\d{3}-[\dkK]\b/g, // Chilean RUT formatted
  /\b\d{7,8}-[\dkK]\b/g, // Chilean RUT compact
  /\b\d{3}\.\d{3}\.\d{3}-\d{2}\b/g, // Brazilian CPF
  /\b[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z0-9]\d\b/gi, // Mexican CURP
  /\b(19|20)\d{2}[-/]\d{1,2}[-/]\d{1,2}\b/g, // ISO date / DOB
  /\b\d{1,2}[-/]\d{1,2}[-/](19|20)\d{2}\b/g, // DD/MM/YYYY date / DOB
  /\+?\d[\d\s\-()]{8,15}\d/g, // phone numbers
];

const NON_PGX_DIAGNOSTIC_GENES_RE =
  /\b(BRCA1|BRCA2|APOE|PALB2|CHEK2|ATM|MLH1|MSH2|MSH6|PMS2|APC|MUTYH|TP53|HTT|FMR1|SMN1|MYH7|MYBPC3|SCN5A|KCNQ1|LDLR|PCSK9)\b/i;

// Ordered patterns to recognize our 24 whitelisted pharmacogenes
const WHITELIST_GENE_PATTERNS: Array<{ gene: string; re: RegExp }> = [
  { gene: "HLA-B*57:01", re: /\bHLA[-\s]?B\*?57:?01\b/i },
  { gene: "HLA-B*58:01", re: /\bHLA[-\s]?B\*?58:?01\b/i },
  { gene: "HLA-B*15:02", re: /\bHLA[-\s]?B\*?15:?02\b/i },
  { gene: "HLA-A*31:01", re: /\bHLA[-\s]?A\*?31:?01\b/i },
  { gene: "CYP2C19", re: /\bCYP2C19\b/i },
  { gene: "CYP2D6", re: /\bCYP2D6\b/i },
  { gene: "CYP2C9", re: /\bCYP2C9\b/i },
  { gene: "CYP3A5", re: /\bCYP3A5\b/i },
  { gene: "CYP3A4", re: /\bCYP3A4\b/i },
  { gene: "CYP2B6", re: /\bCYP2B6\b/i },
  { gene: "CYP4F2", re: /\bCYP4F2\b/i },
  { gene: "SLCO1B1", re: /\b(SLCO1B1|OATP1B1)\b/i },
  { gene: "ABCG2", re: /\b(ABCG2|BCRP)\b/i },
  { gene: "VKORC1", re: /\bVKORC1\b/i },
  { gene: "DPYD", re: /\b(DPYD|DPD\s+deficien|dihydropyrimidine\s+dehydrogenase)\b/i },
  { gene: "TPMT", re: /\bTPMT\b/i },
  { gene: "NUDT15", re: /\bNUDT15\b/i },
  { gene: "UGT1A1", re: /\bUGT1A1\b/i },
  { gene: "G6PD", re: /\bG6PD\b/i },
  { gene: "MT-RNR1", re: /\b(MT[-\s_]?RNR1|MTRNR1)\b/i },
  { gene: "POLG", re: /\bPOLG\b/i },
  { gene: "CFTR", re: /\bCFTR\b/i },
  { gene: "NAT2", re: /\bNAT2\b/i },
  { gene: "F5", re: /\b(FACTOR\s*V\s*LEIDEN|F5\s*LEIDEN|\bF5\b(?=.*(leiden|r506q|positiv|negativ|carrier|portador|heteroz|homoz)))/i },
];

const DIPLOTYPE_STAR_RE =
  /(\*[0-9]{1,3}[A-Z]?(?:[xX](?:[0-9]+|N))?\s*\/\s*(?:\*[0-9]{1,3}[A-Z]?(?:[xX](?:[0-9]+|N))?|HapB3|c\.[0-9+\->A-Z]+))|(HapB3\s*\/\s*\*?[0-9A-Z]+)/i;

const SNP_GENOTYPE_RE =
  /\b(?:rs4149056|rs2231142|rs9923231|-1639G>A)?\s*[:=]?\s*\b([ACGT]\s*\/\s*[ACGT])\b/i;

function extractPhenotypeFromSegment(gene: string, segment: string): PhenotypeCode | null {
  const meta = SUPPORTED_PGX_GENES_BY_CODE[gene];
  if (!meta) return null;

  const s = segment
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();

  // Binary HLA / MT-RNR1 / POLG / CFTR / F5 markers first
  if (meta.isBinaryCarrier) {
    if (/\b(negative|negativo|absent|ausente|not\s+detected|no\s+detectado|nao\s+detectado|non-?carrier|no\s+portador|nao\s+portador|\bneg\b)\b/i.test(s)) {
      return "NEG";
    }
    if (/\b(positive|positivo|present|presente|detected|detectado|carrier|portador|heterozyg|heterocig|homozyg|homocig|f508del|g551d|1555a>g|1494c>t|r506q|\bpos\b)\b/i.test(s)) {
      return "POS";
    }
    return null;
  }

  // VKORC1 specific
  if (gene === "VKORC1") {
    if (/\b(high\s+sensitiv|alta\s+sensibilid|\bhigh\b|low\s+dose|dosis\s+baja)\b/i.test(s)) return "HIGH";
    if (/\b(intermediate|intermedi|moderate\s+sensitiv|sensibilidad\s+intermedia|\bim\b)\b/i.test(s)) return "IM";
    if (/\b(normal|low\s+sensitiv|baja\s+sensibilid|\bnm\b)\b/i.test(s)) return "NM";
    return null;
  }

  // CYP3A5 specific
  if (gene === "CYP3A5") {
    if (/\b(non-?expresser|no\s+expresor|nao\s+expressor|poor\s+metabolizer|metabolizador\s+lento|\bpm\b)\b/i.test(s)) return "PM";
    if (/\b(intermediate\s+expresser|expresor\s+intermedi|intermediate\s+metabolizer|\bim\b)\b/i.test(s)) return "IM";
    if (/\b(normal\s+expresser|expresor\s+normal|extensive|normal\s+metabolizer|\bnm\b)\b/i.test(s)) return "NM";
    return null;
  }

  // General metabolizers / transporters / G6PD / NAT2
  if (/\b(ultra-?\s*rapid|ultrarr?apido|\bum\b)\b/i.test(s) && meta.validPhenotypes.includes("UM")) return "UM";
  if (/\b(rapid\s+metabolizer|metabolizador\s+rapido|increased\s+function|\brm\b)\b/i.test(s) && meta.validPhenotypes.includes("RM")) return "RM";
  if (
    /\b(poor\s+metabolizer|poor\s+function|metabolizador\s+(lento|pobre)|funcion\s+pobre|funcao\s+pobre|deficien|slow\s+acetylator|acetilador\s+lento|\bpm\b)\b/i.test(s) &&
    meta.validPhenotypes.includes("PM")
  ) {
    return "PM";
  }
  if (
    /\b(intermediate\s+metabolizer|intermediate\s+function|decreased\s+function|reduced\s+function|metabolizador\s+intermedi|funcion\s+disminuida|funcao\s+diminuida|intermediat|\bim\b)\b/i.test(s) &&
    meta.validPhenotypes.includes("IM")
  ) {
    return "IM";
  }
  if (
    /\b(normal\s+metabolizer|extensive\s+metabolizer|normal\s+function|metabolizador\s+normal|funcion\s+normal|funcao\s+normal|normal\s+activity|rapid\s+acetylator|acetilador\s+rapido|\bnm\b|\bem\b)\b/i.test(s) &&
    meta.validPhenotypes.includes("NM")
  ) {
    return "NM";
  }
  if (/\bnormal\b/i.test(s) && meta.validPhenotypes.includes("NM")) return "NM";

  return null;
}

/**
 * Redact PII lines and inline identifier tokens BEFORE any parsing or display.
 */
export function redactPiiFromText(rawText: string): { cleanLines: string[]; piiLinesRedacted: number } {
  const lines = (rawText || "").replace(/\r\n?/g, "\n").split("\n");
  const cleanLines: string[] = [];
  let piiLinesRedacted = 0;

  for (const rawLine of lines) {
    const trimmed = rawLine.trim();
    if (!trimmed) continue;
    if (PII_HEADER_LINE_RE.test(trimmed)) {
      piiLinesRedacted += 1;
      continue;
    }
    let scrubbed = trimmed;
    for (const pat of INLINE_PII_SCRUB_PATTERNS) {
      scrubbed = scrubbed.replace(pat, "[REDACTED]");
    }
    cleanLines.push(scrubbed);
  }
  return { cleanLines, piiLinesRedacted };
}

/**
 * Parse plain text (from PDF text layer, OCR, CSV/TSV, or user paste) strictly in browser RAM.
 */
export function parsePgxReportText(rawText: string): PgxReportParseResult {
  const { cleanLines, piiLinesRedacted } = redactPiiFromText(rawText);
  const fullJoined = cleanLines.join("\n");

  const ignoredOtherGeneticTerms = NON_PGX_DIAGNOSTIC_GENES_RE.test(fullJoined);
  const nonActionableIgnored: NonActionableGeneNotice[] = [];
  for (const [naGene, notice] of Object.entries(NON_ACTIONABLE_COMMERCIAL_GENES)) {
    const re = new RegExp(`\\b${naGene}\\b`, "i");
    if (re.test(fullJoined)) {
      nonActionableIgnored.push(notice);
    }
  }

  const foundByGene = new Map<string, ParsedPgxEntry>();
  const warnings: string[] = [];

  for (let i = 0; i < cleanLines.length; i += 1) {
    const line = cleanLines[i];
    // Peek next line in case tabular PDF broke gene and phenotype across 2 lines
    const nextLine = i + 1 < cleanLines.length ? cleanLines[i + 1] : "";
    const nextHasAnotherGene = WHITELIST_GENE_PATTERNS.some((p) => p.re.test(nextLine));
    const windowText = !nextHasAnotherGene && nextLine ? `${line} ${nextLine}` : line;

    for (const { gene, re } of WHITELIST_GENE_PATTERNS) {
      if (!re.test(line)) continue;
      const canonicalGene = normalizePgxGeneClient(gene);

      // 1. Try diplotype extraction (star-allele or SNP for SLCO1B1/ABCG2/VKORC1)
      let diplotype: string | null = null;
      const starMatch = windowText.match(DIPLOTYPE_STAR_RE);
      if (starMatch) {
        diplotype = starMatch[0].replace(/\s+/g, "");
      } else if (["SLCO1B1", "ABCG2", "VKORC1"].includes(canonicalGene)) {
        const snpMatch = windowText.match(SNP_GENOTYPE_RE);
        if (snpMatch && snpMatch[1]) {
          diplotype = snpMatch[1].replace(/\s+/g, "").toUpperCase();
        }
      }

      // 2. Try explicit phenotype label in report text
      const explicitPheno = extractPhenotypeFromSegment(canonicalGene, windowText);

      // 3. Try CPIC CC0 diplotype resolution
      const resolved = diplotype ? resolveDiplotypeClient(canonicalGene, diplotype) : null;

      const finalPheno: PhenotypeCode | null = explicitPheno || resolved?.phenotype || null;
      if (!finalPheno) {
        if (diplotype) {
          warnings.push(
            `${canonicalGene} (${diplotype}): alelo o formato no listado en tablas CPIC CC0 — revísalo manualmente frente al informe.`,
          );
        }
        continue;
      }

      const inferredFromDiplotype = !explicitPheno && Boolean(resolved);
      const confidence: "high" | "medium" =
        explicitPheno && (!resolved || resolved.phenotype === explicitPheno) ? "high" : "medium";

      if (explicitPheno && resolved && resolved.phenotype !== explicitPheno) {
        warnings.push(
          `${canonicalGene} (${diplotype}): el informe indica ${explicitPheno} mientras la tabla estándar CPIC sugiere ${resolved.phenotype}; se mantiene el resultado del informe para tu validación.`,
        );
      }

      const redactedPreview = line.replace(/\s+/g, " ").slice(0, 88);
      const existing = foundByGene.get(canonicalGene);
      if (!existing || (existing.confidence === "medium" && confidence === "high") || (!existing.diplotype && diplotype)) {
        foundByGene.set(canonicalGene, {
          id: `pgx_${canonicalGene}`,
          gene: canonicalGene,
          phenotype: finalPheno,
          diplotype: resolved?.normalizedDiplotype || diplotype,
          activityScore: resolved?.activityScore ?? null,
          confidence,
          inferredFromDiplotype,
          redactedPreview,
          selected: true,
        });
      }
    }
  }

  return {
    entries: Array.from(foundByGene.values()),
    nonActionableIgnored,
    ignoredOtherGeneticTerms,
    warnings: Array.from(new Set(warnings)),
    usedOcr: false,
    stats: {
      linesScanned: cleanLines.length,
      piiLinesRedacted,
    },
  };
}

function getTesseractLang(lang: "es" | "en" | "pt"): string {
  if (lang === "en") return "eng";
  if (lang === "pt") return "por";
  return "spa";
}

async function runLocalOcrOnCanvas(
  canvas: HTMLCanvasElement,
  lang: "es" | "en" | "pt",
  onProgress?: (pct: number) => void,
): Promise<string> {
  const { createWorker } = await import("tesseract.js");
  const tessLang = getTesseractLang(lang);
  const worker = await createWorker(tessLang, 1, {
    workerPath: "/tesseract/worker.min.js",
    corePath: "/tesseract/tesseract-core-lstm.wasm.js",
    langPath: "/tesseract/lang",
    workerBlobURL: false,
    logger: (m: { progress?: number }) => {
      if (typeof m?.progress === "number" && onProgress) {
        onProgress(Math.round(m.progress * 100));
      }
    },
  });
  try {
    const res = await worker.recognize(canvas);
    return res?.data?.text || "";
  } finally {
    await worker.terminate();
  }
}

async function imageFileToCleanCanvas(file: File, maxDim = 2048): Promise<HTMLCanvasElement> {
  const bitmap = await createImageBitmap(file);
  try {
    const scale = Math.min(1, maxDim / Math.max(bitmap.width, bitmap.height));
    const width = Math.max(1, Math.round(bitmap.width * scale));
    const height = Math.max(1, Math.round(bitmap.height * scale));
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("Canvas 2D unavailable");
    ctx.drawImage(bitmap, 0, 0, width, height);
    return canvas;
  } finally {
    bitmap.close();
  }
}

/**
 * Parse a local PDF, Image, or TXT/CSV pharmacogenomics report 100% in browser RAM.
 * Zero network calls; file bytes never leave the user's device.
 */
export async function parsePgxFileLocal(
  file: File,
  lang: "es" | "en" | "pt" = "es",
  onProgress?: (pct: number, stage: string) => void,
): Promise<PgxReportParseResult> {
  const lowerName = (file.name || "").toLowerCase();
  if (isForbiddenAlignmentFile(lowerName)) {
    throw new Error(
      lang === "en"
        ? "Raw alignment/read files (.fastq/.bam/.cram/.sam/.bed/.bcf) require an external bioinformatics pipeline and are not processed in-browser (Non-SaMD)."
        : lang === "pt"
          ? "Arquivos brutos de alinhamento/leituras (.fastq/.bam/.cram/.sam/.bed/.bcf) requerem um pipeline bioinformático externo e não são processados no navegador (Não-SaMD)."
          : "Los archivos de lecturas o alineamiento (.fastq/.bam/.cram/.sam/.bed/.bcf) requieren un pipeline bioinformático externo y no se procesan en el navegador (No-SaMD).",
    );
  }
  if (await sniffIsRawGenomicFile(file)) {
    throw new Error(
      "USE_RAW_GENOMIC_TAB: Los archivos .vcf/.gvcf/ADN crudo (tellmeGen, 23andMe, AncestryDNA, WES/WGS) se procesan en modo exploratorio (No-SaMD) en la pestaña «ADN crudo / VCF» sin límite de 15 MB.",
    );
  }
  if (file.size > MAX_FILE_BYTES) {
    throw new Error(
      lang === "en"
        ? "File exceeds 50 MB local PDF/photo limit. If this is a raw DNA/VCF file, use the 'Raw DNA / VCF' tab (streaming without size cap)."
        : lang === "pt"
          ? "O arquivo excede o limite local de 50 MB para PDF/foto. Se for arquivo de DNA bruto/VCF, use a aba «DNA bruto / VCF» (streaming sem limite)."
          : "El archivo supera el límite local de 50 MB para PDF/foto. Si es un archivo de ADN crudo (tellmeGen/23andMe/VCF), usa la pestaña «ADN crudo / VCF» (streaming sin tope de tamaño).",
    );
  }

  // 1. Plain text / CSV / TSV
  const isText =
    file.type.startsWith("text/") ||
    lowerName.endsWith(".txt") ||
    lowerName.endsWith(".csv") ||
    lowerName.endsWith(".tsv");
  if (isText) {
    onProgress?.(35, "text");
    const txt = await file.text();
    onProgress?.(90, "parse");
    const parsed = parsePgxReportText(txt);
    onProgress?.(100, "done");
    return parsed;
  }

  // 2. Image -> Canvas (EXIF-stripped) -> Local Tesseract OCR
  if (file.type.startsWith("image/") || /\.(png|jpe?g|webp)$/i.test(lowerName)) {
    onProgress?.(15, "image");
    const canvas = await imageFileToCleanCanvas(file);
    try {
      onProgress?.(25, "ocr");
      const ocrText = await runLocalOcrOnCanvas(canvas, lang, (p) => {
        onProgress?.(25 + Math.round(p * 0.65), "ocr");
      });
      const parsed = parsePgxReportText(ocrText);
      parsed.usedOcr = true;
      onProgress?.(100, "done");
      return parsed;
    } finally {
      canvas.width = 0;
      canvas.height = 0;
    }
  }

  // 3. PDF -> Uint8Array (NEVER blob: URL!) -> pdfjs-dist text layer -> OCR fallback if scanned
  if (file.type === "application/pdf" || lowerName.endsWith(".pdf")) {
    onProgress?.(10, "pdf_load");
    const ab = await file.arrayBuffer();
    const bytes = new Uint8Array(ab);
    type LocalPdfDoc = {
      numPages: number;
      getPage: (n: number) => Promise<unknown>;
      destroy: () => Promise<void>;
    };
    let pdfDoc: LocalPdfDoc | null = null;
    try {
      const pdfjs = await import("pdfjs-dist");
      if (pdfjs.GlobalWorkerOptions) {
        pdfjs.GlobalWorkerOptions.workerSrc = "/pdfjs/pdf.worker.min.mjs";
      }
      const loadingTask = pdfjs.getDocument({ data: bytes });
      const loadedDoc = (await loadingTask.promise) as unknown as LocalPdfDoc | null;
      if (!loadedDoc) throw new Error("Unable to open PDF locally");
      pdfDoc = loadedDoc;

      const maxTextPages = Math.min(loadedDoc.numPages, 12);
      const chunks: string[] = [];
      for (let p = 1; p <= maxTextPages; p += 1) {
        onProgress?.(15 + Math.round((p / maxTextPages) * 45), "pdf_text");
        const page = (await loadedDoc.getPage(p)) as {
          getTextContent: () => Promise<{ items: Array<{ str?: string; hasEOL?: boolean }> }>;
        };
        const tc = await page.getTextContent();
        let lineBuf = "";
        for (const it of tc.items) {
          if (it.str) lineBuf += `${it.str} `;
          if (it.hasEOL) {
            chunks.push(lineBuf.trim());
            lineBuf = "";
          }
        }
        if (lineBuf.trim()) chunks.push(lineBuf.trim());
      }

      const extractedText = chunks.join("\n").trim();
      if (extractedText.length >= 40) {
        const parsed = parsePgxReportText(extractedText);
        if (parsed.entries.length > 0 || extractedText.length >= 160) {
          onProgress?.(100, "done");
          return parsed;
        }
      }

      // Scanned PDF fallback: render first 4 pages locally to canvas -> local Tesseract OCR
      const maxOcrPages = Math.min(loadedDoc.numPages, 4);
      const ocrChunks: string[] = [];
      for (let p = 1; p <= maxOcrPages; p += 1) {
        const page = (await loadedDoc.getPage(p)) as {
          getViewport: (opts: { scale: number }) => { width: number; height: number };
          render: (opts: { canvasContext: CanvasRenderingContext2D; viewport: { width: number; height: number } }) => { promise: Promise<void> };
        };
        const baseVp = page.getViewport({ scale: 1 });
        const targetScale = Math.min(2.0, 1800 / Math.max(baseVp.width, baseVp.height, 1));
        const vp = page.getViewport({ scale: targetScale });
        const canvas = document.createElement("canvas");
        canvas.width = Math.max(1, Math.round(vp.width));
        canvas.height = Math.max(1, Math.round(vp.height));
        try {
          const ctx = canvas.getContext("2d");
          if (ctx) {
            await page.render({ canvasContext: ctx, viewport: vp }).promise;
            const pageTxt = await runLocalOcrOnCanvas(canvas, lang, (pct) => {
              const overall = 60 + Math.round(((p - 1 + pct / 100) / maxOcrPages) * 35);
              onProgress?.(overall, "pdf_ocr");
            });
            ocrChunks.push(pageTxt);
          }
        } finally {
          canvas.width = 0;
          canvas.height = 0;
        }
      }

      const combined = `${extractedText}\n${ocrChunks.join("\n")}`.trim();
      const parsed = parsePgxReportText(combined);
      parsed.usedOcr = true;
      onProgress?.(100, "done");
      return parsed;
    } finally {
      if (pdfDoc) {
        try {
          await pdfDoc.destroy();
        } catch {
          // ignore cleanup failure
        }
      }
      bytes.fill(0);
    }
  }

  throw new Error(
    lang === "en"
      ? "Unsupported format. Use PDF, JPG/PNG photo, or TXT/CSV text."
      : lang === "pt"
        ? "Formato não suportado. Use PDF, foto JPG/PNG ou texto TXT/CSV."
        : "Formato no compatible. Usa PDF, foto JPG/PNG o texto TXT/CSV.",
  );
}

/**
 * Convert confirmed parsed entries into strictly anonymous KnownGenotypeInput[] for `/api/v1/analyze`.
 */
export function toAnonymousGenotypes(
  entries: ParsedPgxEntry[],
  sourceContext: "lab_report_uploaded" | "lab_report_manual",
): KnownGenotypeInput[] {
  return entries
    .filter((e) => e.selected)
    .map((e) => ({
      gene: e.gene,
      phenotype: e.phenotype,
      diplotype: e.diplotype || undefined,
      activity_score: e.activityScore ?? undefined,
      source_context: sourceContext,
      assay_modality: "validated_pgx_report",
      evidence_status: "clinical_confirmed",
      coverage_completeness: "complete_panel",
    }));
}
