/**
 * Main-thread orchestrator for 100% On-Device Raw Genomic File Parsing
 * (tellmeGen, 23andMe, AncestryDNA, MyHeritage, FTDNA, LivingDNA + WES/WGS VCF/gVCF).
 *
 * Always runs inside an isolated same-origin Web Worker (`worker-src 'self'`) when
 * available in the browser and ALWAYS calls `worker.terminate()` in `finally` to release RAM.
 */

import {
  parseRawGenomicBlob,
  toExploratoryGenotypes,
  type DetectedRawProvider,
  type ExploratoryGeneFinding,
  type ObservedSiteDetail,
  type RawGenomicParseOptions,
  type RawGenomicParseResult,
} from "./pgxGenomicCore";
import type {
  GenomicWorkerOutgoing,
  WorkerParseRequest,
} from "../workers/pgxGenomicStream.worker";
import type { RawGenomicModality } from "./pgxVariantCatalog";

export {
  parseRawGenomicBlob,
  toExploratoryGenotypes,
  type DetectedRawProvider,
  type ExploratoryGeneFinding,
  type ObservedSiteDetail,
  type RawGenomicParseOptions,
  type RawGenomicParseResult,
};

export interface LocalRawGenomicRunOptions {
  overrideBuild?: "GRCh37" | "GRCh38" | null;
  overrideModality?: RawGenomicModality | null;
  selectedSampleIndex?: number | null;
  signal?: AbortSignal;
  onProgress?: (pct: number, linesScanned: number, stage: string) => void;
}

/**
 * Parse a raw DTC microarray or clinical WES/WGS VCF/gVCF file 100% locally in a dedicated
 * Web Worker (O(1) streaming RAM, zero network calls, zero disk persistence).
 */
export async function parseRawGenomicFileLocal(
  file: File,
  options: LocalRawGenomicRunOptions = {},
): Promise<RawGenomicParseResult> {
  if (typeof Worker === "undefined") {
    return parseRawGenomicBlob(file, file.name, {
      overrideBuild: options.overrideBuild,
      overrideModality: options.overrideModality,
      selectedSampleIndex: options.selectedSampleIndex,
      shouldCancel: () => Boolean(options.signal?.aborted),
      onProgress: options.onProgress,
    });
  }

  return new Promise<RawGenomicParseResult>((resolve, reject) => {
    let worker: Worker | null = null;
    let settled = false;

    const cleanup = () => {
      if (options.signal) {
        options.signal.removeEventListener("abort", onAbort);
      }
      if (worker) {
        try {
          worker.terminate();
        } catch {
          // ignore
        }
        worker = null;
      }
    };

    const onAbort = () => {
      if (settled) return;
      settled = true;
      try {
        worker?.postMessage({ type: "cancel" });
      } catch {
        // ignore
      }
      cleanup();
      reject(new Error("CANCELLED_BY_USER"));
    };

    if (options.signal?.aborted) {
      reject(new Error("CANCELLED_BY_USER"));
      return;
    }
    options.signal?.addEventListener("abort", onAbort, { once: true });

    try {
      worker = new Worker(
        new URL("../workers/pgxGenomicStream.worker.ts", import.meta.url),
        { type: "module" },
      );
    } catch {
      // Fallback if worker instantiation fails in restricted runtime
      cleanup();
      parseRawGenomicBlob(file, file.name, {
        overrideBuild: options.overrideBuild,
        overrideModality: options.overrideModality,
        selectedSampleIndex: options.selectedSampleIndex,
        shouldCancel: () => Boolean(options.signal?.aborted),
        onProgress: options.onProgress,
      }).then(resolve, reject);
      return;
    }

    worker.onmessage = (event: MessageEvent<GenomicWorkerOutgoing>) => {
      const data = event.data;
      if (!data) return;
      if (data.type === "progress") {
        options.onProgress?.(data.pct, data.linesScanned, data.stage);
      } else if (data.type === "result") {
        if (settled) return;
        settled = true;
        cleanup();
        resolve(data.result);
      } else if (data.type === "error") {
        if (settled) return;
        settled = true;
        cleanup();
        reject(new Error(data.message));
      }
    };

    worker.onerror = (err) => {
      if (settled) return;
      settled = true;
      cleanup();
      reject(new Error(err.message || "Error inesperado en el Web Worker genómico local."));
    };

    const payload: WorkerParseRequest = {
      type: "parse",
      file,
      fileName: file.name,
      overrideBuild: options.overrideBuild,
      overrideModality: options.overrideModality,
      selectedSampleIndex: options.selectedSampleIndex,
    };
    worker.postMessage(payload);
  });
}

export function getProviderDisplayLabel(
  provider: DetectedRawProvider,
  lang: "es" | "en" | "pt" = "es",
): string {
  const labels: Record<DetectedRawProvider, { es: string; en: string; pt: string }> = {
    tellmegen: { es: "tellmeGen (Microarray DTC)", en: "tellmeGen (DTC Array)", pt: "tellmeGen (Microarray DTC)" },
    "23andme": { es: "23andMe (Microarray DTC)", en: "23andMe (DTC Array)", pt: "23andMe (Microarray DTC)" },
    ancestrydna: { es: "AncestryDNA (Microarray DTC)", en: "AncestryDNA (DTC Array)", pt: "AncestryDNA (Microarray DTC)" },
    myheritage: { es: "MyHeritage (Microarray DTC)", en: "MyHeritage (DTC Array)", pt: "MyHeritage (Microarray DTC)" },
    ftdna: { es: "FTDNA (Microarray DTC)", en: "FTDNA (DTC Array)", pt: "FTDNA (Microarray DTC)" },
    livingdna: { es: "LivingDNA (Microarray DTC)", en: "LivingDNA (DTC Array)", pt: "LivingDNA (Microarray DTC)" },
    dtc_generic: { es: "Microarray DTC (Genotipado SNPs)", en: "DTC Genotyping Array", pt: "Microarray DTC (Genotipagem)" },
    vcf_wes: { es: "Exoma Clínico (WES VCF)", en: "Clinical Exome (WES VCF)", pt: "Exoma Clínico (WES VCF)" },
    vcf_wgs: { es: "Genoma Completo (WGS VCF)", en: "Whole Genome (WGS VCF)", pt: "Genoma Completo (WGS VCF)" },
    vcf_gvcf: { es: "gVCF Clínico (con bloques ref.)", en: "Clinical gVCF (with ref blocks)", pt: "gVCF Clínico (com blocos ref.)" },
    unknown: { es: "Archivo genómico local", en: "Local genomic file", pt: "Arquivo genômico local" },
  };
  return labels[provider][lang];
}
