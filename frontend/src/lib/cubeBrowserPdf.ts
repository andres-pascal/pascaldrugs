/**
 * Browser-only local PDF text extractor for Cube v3.1 (0% PHI · zero external CDN).
 * Uses self-hosted `/pdfjs/pdf.worker.min.mjs`, reconstructs rows by Y-coordinate,
 * scans up to 60 pages (no 12-page truncation), and wipes raw bytes in `finally`.
 */

import { parseClinicalReportText, type EvidenceSource } from "./cube";

const MAX_PDF_BYTES = 50 * 1024 * 1024;
const MAX_PDF_PAGES = 60;

interface PdfTextItem {
  str?: string;
  hasEOL?: boolean;
  transform?: number[];
}

export async function extractCubePdfLocally(
  file: File,
  userAttestedClia: boolean,
  onProgress?: (pct: number, msg: string) => void,
): Promise<EvidenceSource> {
  if (file.size > MAX_PDF_BYTES) {
    throw new Error("El archivo PDF supera el límite seguro de 50 MB en navegador.");
  }

  onProgress?.(10, "Cargando PDF en RAM local…");
  const ab = await file.arrayBuffer();
  const bytes = new Uint8Array(ab);

  type LocalPdfDoc = {
    numPages: number;
    getPage: (n: number) => Promise<{
      getTextContent: () => Promise<{ items: PdfTextItem[] }>;
    }>;
    destroy: () => Promise<void>;
  };

  let pdfDoc: LocalPdfDoc | null = null;
  try {
    const pdfjs = await import("pdfjs-dist");
    if (pdfjs.GlobalWorkerOptions) {
      pdfjs.GlobalWorkerOptions.workerSrc = "/pdfjs/pdf.worker.min.mjs";
    }
    const task = pdfjs.getDocument({ data: bytes });
    pdfDoc = (await task.promise) as unknown as LocalPdfDoc;

    const totalPages = Math.min(pdfDoc.numPages, MAX_PDF_PAGES);
    const allLines: string[] = [];

    for (let p = 1; p <= totalPages; p += 1) {
      onProgress?.(15 + Math.round((p / totalPages) * 75), `Leyendo página ${p}/${totalPages} localmente…`);
      const page = await pdfDoc.getPage(p);
      const tc = await page.getTextContent();

      // Reconstruct table rows by Y coordinate (bucketed to 2pt) sorted left-to-right by X
      const rowsByY = new Map<number, Array<{ x: number; text: string }>>();
      for (const item of tc.items) {
        const text = (item.str || "").trim();
        if (!text) continue;
        const x = item.transform?.[4] ?? 0;
        const y = Math.round((item.transform?.[5] ?? 0) / 2) * 2;
        const row = rowsByY.get(y) || [];
        row.push({ x, text });
        rowsByY.set(y, row);
      }

      const sortedYs = Array.from(rowsByY.keys()).sort((a, b) => b - a);
      for (const y of sortedYs) {
        const row = rowsByY.get(y)!;
        row.sort((a, b) => a.x - b.x);
        allLines.push(row.map((r) => r.text).join(" "));
      }
    }

    onProgress?.(95, "Redactando PII y verificando acreditación CLIA vs DTC…");
    const fullText = allLines.join("\n");
    if (fullText.trim().length < 20) {
      throw new Error(
        "El PDF parece ser una imagen escaneada sin capa de texto; pega el texto del informe o selecciona un PDF digital.",
      );
    }
    const source = parseClinicalReportText(fullText, file.name, userAttestedClia);
    if (pdfDoc.numPages > MAX_PDF_PAGES) {
      source.warnings.push(`PDF extenso (${pdfDoc.numPages} págs): se analizaron las primeras ${MAX_PDF_PAGES} páginas.`);
    }
    onProgress?.(100, "PDF procesado 100 % en local.");
    return source;
  } finally {
    bytes.fill(0);
    if (pdfDoc) {
      try {
        await pdfDoc.destroy();
      } catch {
        // ignore cleanup error
      }
    }
  }
}
