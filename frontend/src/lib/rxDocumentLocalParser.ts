/**
 * 100% Local On-Device Prescription / Pharmacy Receipt / Box OCR Extractor & 0%-PHI Redactor.
 *
 * GOVERNANCE & PRIVACY LOCK (0% PHI · Strictly Local Browser RAM · CSP 'self'):
 * - NEVER performs network calls. NEVER sends images, PDFs, or unredacted text off-device.
 * - Uses self-hosted `/pdfjs/pdf.worker.min.mjs` (via Uint8Array, never blob: URLs) and
 *   self-hosted `/tesseract/*` (`workerBlobURL: false`) compliant with Gate 8E.
 * - Strips patient identity, national IDs (RUT/DNI/NIE/CPF/CURP/RFC/CUIT/SSN), prescriber/clinic
 *   metadata, insurer IDs, fiscal receipt totals, prices, masked card numbers, and barcodes locally
 *   BEFORE any cleaned medication line is passed to `POST /api/v1/drugs/match-box-text`.
 * - Zeroes typed arrays (`bytes.fill(0)`) and canvas backing stores (`width = 0; height = 0`) in `finally`.
 */

export type DetectedRxDocumentKind = "box" | "prescription" | "receipt";

export interface LocalRedactionStats {
  rawLines: number;
  keptLines: number;
  piiLinesDropped: number;
  fiscalLinesDropped: number;
  inlineTokensRedacted: number;
  avgOcrConfidence: number | null;
  likelyHandwritten: boolean;
  usedPdfTextLayer: boolean;
  usedOcr: boolean;
}

export interface LocalRxExtractionResult {
  sanitizedText: string;
  detectedDocKind: DetectedRxDocumentKind;
  stats: LocalRedactionStats;
}

const MAX_RX_FILE_BYTES = 25 * 1024 * 1024; // 25 MB local cap
const MAX_OCR_CANVAS_DIM = 2200; // Crisp readability for A4 prescriptions & 80mm thermal receipts

const HAS_DOSE_UNIT_RE =
  /\b\d+(?:[.,]\d+)?\s*(?:\/\s*\d+(?:[.,]\d+)?\s*)?(?:mcg|µg|ug|mg|g|ui|iu|ml)\b/i;

const RECEIPT_HINT_RE =
  /\b(boleta|factura|nf-?e|nfc-?e|cfdi|subtotal|total\s+a\s+pagar|iva\b|igv\b|icms\b|vuelto|efectivo|transbank|redcompra|tarjeta|cajero|sucursal|cruz\s+verde|salcobrand|ahumada|drogasil|raia|farmacity|inkafarma|mifarma|guadalajara|benavides|fybeca)\b/i;

const RX_HINT_RE =
  /\b(receta|rx\b|rp\.?|prescripci[óo]n|indicaciones|posolog[íi]a|tomar\s+\d|cada\s+\d{1,2}\s*h|c\/\d{1,2}h|en\s+ayunas|en\s+la\s+noche|1\s+vez\s+al\s+d[íi]a|dr\.|dra\.|m[ée]dico)\b/i;

/** Stage A1: Lines whose primary purpose is patient/prescriber/clinic identity (drop entire line unless it clearly carries a drug dose). */
const PII_LINE_RE =
  /(?:^\s*|\b)(?:paciente|patient|nombre(?:\s+completo)?|apellidos?|cliente|beneficiario|titular|asegurado|rut|run|dni|nie|nif|cip|tsi|cpf|rg\b|cns\b|curp|rfc\b|nss\b|cuil|cuit|c[ée]dula(?:\s+prof)?|pasaporte|mrn|nhc|historia\s+cl[íi]nica|n[°º]?\s*ficha|fecha\s+de\s+nac|nacimiento|dob\b|edad\s*:|sexo\s*:|domicilio|direcci[óo]n|address|tel[ée]fono|tel\.|cel\.|celular|m[óo]vil|whatsapp|correo|e-?mail|dr\.|dra\.|m[ée]dico\s+tratante|prescriptor|firma(?:\s+y\s+timbre)?|sello|timbre|colegiado|n[°º]?\s*col|crm\b|rmn\b|reg\.\s*m[ée]d|npi\b|dea\b|cl[íi]nica|hospital|consultorio|cesfam|centro\s+m[ée]dico|previsi[óo]n|isapre|fonasa|eps\b|obra\s+social|imss\b|issste\b|p[óo]liza|autorizaci[óo]n\s+n|diagn[óo]stico\s*:|cie-?10|icd-?10)\b/i;

/** Stage A2: Pure fiscal/payment/store receipt lines (dropped unless carrying a drug dose). */
const FISCAL_LINE_RE =
  /(?:^\s*|\b)(?:boleta(?:\s+electr[óo]nica)?|factura(?:\s+electr[óo]nica)?|nf-?e\b|nfc-?e\b|cfdi\b|sii\b|sat\b|afip\b|dian\b|sunat\b|folio\s*n?|cajero|vendedor|sucursal|local\s*n|caja\s*n|subtotal|sub-?total|total\s+a\s+pagar|total\s*:|total\s+\$|monto\s+total|iva\s*\d|igv\s*\d|icms\b|afecto|neto\s*:|exento\s*:|descuento|dcto\b|ahorro\s*:|vuelto|cambio\s*:|efectivo|d[ée]bito|cr[ée]dito|visa\b|mastercard|amex\b|transbank|redcompra|tarjeta|cuotas\b|puntos\b|gracias\s+por\s+su\s+compra|conserve\s+su\s+boleta|copia\s+cliente|timbre\s+electr[óo]nico|res\.\s*ex\.)\b/i;

/** Stage B: Inline PII & fiscal token scrubbers applied to every surviving line. */
const INLINE_REDACTION_PATTERNS: readonly RegExp[] = [
  /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, // Emails
  /https?:\/\/\S+|www\.\S+/gi, // URLs
  /\b\d{1,2}\.\d{3}\.\d{3}-[\dkK]\b/g, // Chilean RUT formatted
  /\b\d{7,8}-[\dkK]\b/g, // Chilean RUT unformatted
  /\b\d{8}[A-Za-z]\b/g, // Spain DNI
  /\b[XYZ]\d{7}[A-Za-z]\b/gi, // Spain NIE
  /\b\d{3}\.\d{3}\.\d{3}-\d{2}\b/g, // Brazil CPF
  /\b[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z0-9]\d\b/gi, // Mexico CURP
  /\b\d{2}-\d{8}-\d\b/g, // Argentina CUIT/CUIL
  /\b\d{3}-\d{2}-\d{4}\b/g, // US SSN
  /(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)[\s.-]?)?\d{3,4}[\s.-]\d{4}\b/g, // Phones
  /(?:\*{4}|X{4})[\s-]?\d{4}\b/gi, // Masked card numbers
  /\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b/g, // Dates DD/MM/YYYY
  /\b\d{4}-\d{2}-\d{2}\b/g, // ISO dates
  /\b\d{1,2}:\d{2}(?::\d{2})?\b/g, // Timestamps on receipts
  /(?:R\$|US\$|S\/|\$|€|£)\s*\d[\d.,]*/gi, // Currency prices
  /\b\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{2})?\b/g, // Thousands-formatted prices (e.g. 4.990 or 12,450.00)
  /\b\d{8,14}\b/g, // Long EAN/SKU/folio barcodes
  /\b(?:rx|folio|boleta|ticket)\s*#?\s*\d+\b/gi, // Rx / ticket numbers
];

/**
 * Pure, synchronous 0%-PHI redactor & receipt-noise stripper.
 * Must ALWAYS run locally on-device before calling `/api/v1/drugs/match-box-text`.
 */
export function sanitizePrescriptionOrReceiptTextLocal(
  rawText: string,
  meta?: { avgOcrConfidence?: number | null; usedPdfTextLayer?: boolean; usedOcr?: boolean },
): LocalRxExtractionResult {
  const detectedDocKind: DetectedRxDocumentKind = RECEIPT_HINT_RE.test(rawText)
    ? "receipt"
    : RX_HINT_RE.test(rawText)
      ? "prescription"
      : "box";

  const rawLines = rawText
    .split(/[\r\n]+/)
    .map((ln) => ln.trim())
    .filter(Boolean);

  let piiLinesDropped = 0;
  let fiscalLinesDropped = 0;
  let inlineTokensRedacted = 0;
  const kept: string[] = [];

  for (const line of rawLines) {
    const hasDose = HAS_DOSE_UNIT_RE.test(line);

    if (PII_LINE_RE.test(line) && !hasDose) {
      piiLinesDropped += 1;
      continue;
    }
    if (FISCAL_LINE_RE.test(line) && !hasDose) {
      fiscalLinesDropped += 1;
      continue;
    }

    let cleaned = line;
    for (const pat of INLINE_REDACTION_PATTERNS) {
      pat.lastIndex = 0;
      const before = cleaned;
      cleaned = cleaned.replace(pat, () => {
        inlineTokensRedacted += 1;
        return " ";
      });
      if (cleaned !== before) {
        pat.lastIndex = 0;
      }
    }

    // Strip leading receipt item qty ("1 X ", "2 UN ") & trailing pack-size noise ("X30", "C/60")
    cleaned = cleaned
      .replace(/^\s*\d{1,2}\s*[xX*]\s+/, "")
      .replace(/^\s*\d{1,2}[).:-]\s+/, "")
      .replace(/\b(?:c\/|x\s*)\d{1,3}\s*(?:comp|tab|caps|un|und|u)?\b/gi, " ")
      .replace(/\s+/g, " ")
      .trim();

    // Drop pure numeric / 1-2 char OCR garbage fragments
    if (cleaned.length < 3 || /^[\d\W_]+$/.test(cleaned)) {
      continue;
    }
    kept.push(cleaned);
    if (kept.length >= 120) break;
  }

  const sanitizedText = kept.join("\n").slice(0, 6000);
  const avgConf = meta?.avgOcrConfidence ?? null;
  const likelyHandwritten = Boolean(
    meta?.usedOcr &&
      ((avgConf !== null && avgConf < 55) || (rawLines.length >= 3 && kept.length === 0)),
  );

  return {
    sanitizedText,
    detectedDocKind,
    stats: {
      rawLines: rawLines.length,
      keptLines: kept.length,
      piiLinesDropped,
      fiscalLinesDropped,
      inlineTokensRedacted,
      avgOcrConfidence: avgConf !== null ? Math.round(avgConf) : null,
      likelyHandwritten,
      usedPdfTextLayer: Boolean(meta?.usedPdfTextLayer),
      usedOcr: Boolean(meta?.usedOcr),
    },
  };
}

function enhanceCanvasForOcr(canvas: HTMLCanvasElement): void {
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  if (!ctx) return;
  const imgData = ctx.getImageData(0, 0, canvas.width, canvas.height);
  const d = imgData.data;
  const contrast = 1.28;
  const intercept = 128 * (1 - contrast);
  for (let i = 0; i < d.length; i += 4) {
    const gray = 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
    const boosted = Math.max(0, Math.min(255, gray * contrast + intercept));
    d[i] = boosted;
    d[i + 1] = boosted;
    d[i + 2] = boosted;
  }
  ctx.putImageData(imgData, 0, 0);
}

async function renderImageFileToCanvas(file: File): Promise<HTMLCanvasElement> {
  const canvas = document.createElement("canvas");
  // Prefer createImageBitmap (auto-strips EXIF metadata & respects EXIF orientation)
  if (typeof createImageBitmap === "function") {
    let bitmap: ImageBitmap | null = null;
    try {
      bitmap = await createImageBitmap(file);
      const scale = Math.min(1, MAX_OCR_CANVAS_DIM / Math.max(bitmap.width || 1, bitmap.height || 1));
      canvas.width = Math.max(1, Math.round((bitmap.width || 1) * scale));
      canvas.height = Math.max(1, Math.round((bitmap.height || 1) * scale));
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      if (ctx) {
        ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
        enhanceCanvasForOcr(canvas);
      }
      return canvas;
    } catch {
      // Fall through to HTMLImageElement fallback
    } finally {
      bitmap?.close();
    }
  }

  const objectUrl = URL.createObjectURL(file);
  try {
    const img = await new Promise<HTMLImageElement>((resolve, reject) => {
      const el = new window.Image();
      el.onload = () => resolve(el);
      el.onerror = () => reject(new Error("image_decode_failed"));
      el.src = objectUrl;
    });
    const scale = Math.min(1, MAX_OCR_CANVAS_DIM / Math.max(img.naturalWidth || 1, img.naturalHeight || 1));
    canvas.width = Math.max(1, Math.round((img.naturalWidth || 1) * scale));
    canvas.height = Math.max(1, Math.round((img.naturalHeight || 1) * scale));
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    if (ctx) {
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      enhanceCanvasForOcr(canvas);
    }
    return canvas;
  } finally {
    URL.revokeObjectURL(objectUrl);
  }
}

async function runSelfHostedTesseractOnCanvas(
  canvas: HTMLCanvasElement,
  locale: "es" | "en" | "pt",
  onProgress?: (pct: number) => void,
): Promise<{ text: string; confidence: number | null }> {
  const { createWorker } = await import("tesseract.js");
  const tessLang = locale === "pt" ? "por" : locale === "en" ? "eng" : "spa";
  const worker = await createWorker(tessLang, 1, {
    workerPath: "/tesseract/worker.min.js",
    corePath: "/tesseract/tesseract-core-lstm.wasm.js",
    langPath: "/tesseract/lang",
    workerBlobURL: false,
    logger: (m) => {
      if (typeof m?.progress === "number") {
        onProgress?.(Math.max(10, Math.min(98, Math.round(m.progress * 100))));
      }
    },
  });
  try {
    const result = await worker.recognize(canvas);
    const text = (result?.data?.text || "").trim();
    const confidence =
      typeof result?.data?.confidence === "number" && Number.isFinite(result.data.confidence)
        ? result.data.confidence
        : null;
    return { text, confidence };
  } finally {
    await worker.terminate();
  }
}

/**
 * Extract & locally redact text from a medication box photo, medical prescription (photo/PDF),
 * or pharmacy receipt (photo/PDF) 100% inside browser RAM.
 */
export async function extractAndRedactRxDocumentLocal(
  file: File,
  locale: "es" | "en" | "pt" = "es",
  onProgress?: (pct: number, stage: "pdf_text" | "ocr" | "redacting") => void,
): Promise<LocalRxExtractionResult> {
  const lower = file.name.toLowerCase();
  if (/\.(vcf|vcf\.gz|gvcf|gvcf\.gz|bam|cram|fastq|fq)$/.test(lower)) {
    throw new Error("GENOMIC_FILE_WRONG_MODAL");
  }
  if (file.size > MAX_RX_FILE_BYTES) {
    throw new Error("RX_FILE_TOO_LARGE");
  }

  // 1. Electronic or scanned PDF prescription / pharmacy receipt (self-hosted pdfjs-dist)
  if (file.type === "application/pdf" || lower.endsWith(".pdf")) {
    onProgress?.(10, "pdf_text");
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
      if (!loadedDoc) throw new Error("pdf_open_failed");
      pdfDoc = loadedDoc;

      const maxTextPages = Math.min(loadedDoc.numPages, 6);
      const textChunks: string[] = [];
      for (let p = 1; p <= maxTextPages; p += 1) {
        onProgress?.(15 + Math.round((p / maxTextPages) * 40), "pdf_text");
        const page = (await loadedDoc.getPage(p)) as {
          getTextContent: () => Promise<{ items: Array<{ str?: string; hasEOL?: boolean }> }>;
        };
        const tc = await page.getTextContent();
        let lineBuf = "";
        for (const it of tc.items) {
          if (it.str) lineBuf += `${it.str} `;
          if (it.hasEOL) {
            textChunks.push(lineBuf.trim());
            lineBuf = "";
          }
        }
        if (lineBuf.trim()) textChunks.push(lineBuf.trim());
      }

      const directText = textChunks.join("\n").trim();
      if (directText.length >= 40) {
        onProgress?.(92, "redacting");
        return sanitizePrescriptionOrReceiptTextLocal(directText, {
          avgOcrConfidence: null,
          usedPdfTextLayer: true,
          usedOcr: false,
        });
      }

      // Scanned PDF fallback: render up to 4 pages locally -> self-hosted Tesseract OCR
      const maxOcrPages = Math.min(loadedDoc.numPages, 4);
      const ocrChunks: string[] = [];
      const confScores: number[] = [];
      for (let p = 1; p <= maxOcrPages; p += 1) {
        const page = (await loadedDoc.getPage(p)) as {
          getViewport: (opts: { scale: number }) => { width: number; height: number };
          render: (opts: {
            canvasContext: CanvasRenderingContext2D;
            viewport: { width: number; height: number };
          }) => { promise: Promise<void> };
        };
        const baseVp = page.getViewport({ scale: 1 });
        const targetScale = Math.min(2.2, MAX_OCR_CANVAS_DIM / Math.max(baseVp.width, baseVp.height, 1));
        const vp = page.getViewport({ scale: targetScale });
        const canvas = document.createElement("canvas");
        canvas.width = Math.max(1, Math.round(vp.width));
        canvas.height = Math.max(1, Math.round(vp.height));
        try {
          const ctx = canvas.getContext("2d", { willReadFrequently: true });
          if (ctx) {
            await page.render({ canvasContext: ctx, viewport: vp }).promise;
            enhanceCanvasForOcr(canvas);
            const res = await runSelfHostedTesseractOnCanvas(canvas, locale, (pct) => {
              const overall = 55 + Math.round(((p - 1 + pct / 100) / maxOcrPages) * 38);
              onProgress?.(overall, "ocr");
            });
            if (res.text) ocrChunks.push(res.text);
            if (res.confidence !== null) confScores.push(res.confidence);
          }
        } finally {
          canvas.width = 0;
          canvas.height = 0;
        }
      }

      const avgConf =
        confScores.length > 0
          ? confScores.reduce((a, b) => a + b, 0) / confScores.length
          : null;
      onProgress?.(95, "redacting");
      return sanitizePrescriptionOrReceiptTextLocal(`${directText}\n${ocrChunks.join("\n")}`.trim(), {
        avgOcrConfidence: avgConf,
        usedPdfTextLayer: directText.length > 0,
        usedOcr: true,
      });
    } finally {
      if (pdfDoc) {
        try {
          await pdfDoc.destroy();
        } catch {
          // ignore
        }
      }
      bytes.fill(0);
    }
  }

  // 2. Photo / Image (box label, printed/handwritten prescription, or pharmacy thermal receipt)
  onProgress?.(10, "ocr");
  const canvas = await renderImageFileToCanvas(file);
  try {
    const res = await runSelfHostedTesseractOnCanvas(canvas, locale, (pct) => {
      onProgress?.(Math.min(92, pct), "ocr");
    });
    onProgress?.(95, "redacting");
    return sanitizePrescriptionOrReceiptTextLocal(res.text, {
      avgOcrConfidence: res.confidence,
      usedPdfTextLayer: false,
      usedOcr: true,
    });
  } finally {
    canvas.width = 0;
    canvas.height = 0;
  }
}
