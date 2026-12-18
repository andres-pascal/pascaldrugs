/**
 * Dedicated Isolated Web Worker for 100% On-Device O(1) Raw Genomic Streaming
 * (DTC microarrays: tellmeGen, 23andMe, AncestryDNA, MyHeritage, FTDNA, LivingDNA
 *  + clinical WES/WGS .vcf/.vcf.gz/.gvcf.gz).
 *
 * PRIVACY & SECURITY INVARIANTS (Verified by CI Gate 8E-2):
 * - ZERO network primitives (no HTTP requests, sockets, or beacons).
 * - ZERO browser disk persistence (no disk storage APIs).
 * - Reads File stream in constant O(1) RAM chunks, zeroes byte buffers immediately,
 *   retains ONLY whitelisted CPIC (CC0) pharmacogenomic loci (~46 sites), and returns
 *   strictly anonymous Lane 2 exploratory metadata back to the UI thread.
 */

import {
  parseRawGenomicBlob,
  type RawGenomicParseResult,
} from "../lib/pgxGenomicCore";
import type { RawGenomicModality } from "../lib/pgxVariantCatalog";

export interface WorkerParseRequest {
  type: "parse";
  file: File;
  fileName: string;
  overrideBuild?: "GRCh37" | "GRCh38" | null;
  overrideModality?: RawGenomicModality | null;
  selectedSampleIndex?: number | null;
}

export interface WorkerCancelRequest {
  type: "cancel";
}

export type GenomicWorkerIncoming = WorkerParseRequest | WorkerCancelRequest;

export type GenomicWorkerOutgoing =
  | { type: "progress"; pct: number; linesScanned: number; stage: string }
  | { type: "result"; result: RawGenomicParseResult }
  | { type: "error"; message: string };

let cancelled = false;

self.onmessage = async (event: MessageEvent<GenomicWorkerIncoming>) => {
  const msg = event.data;
  if (!msg) return;

  if (msg.type === "cancel") {
    cancelled = true;
    return;
  }

  if (msg.type === "parse") {
    cancelled = false;
    try {
      const result = await parseRawGenomicBlob(msg.file, msg.fileName, {
        overrideBuild: msg.overrideBuild,
        overrideModality: msg.overrideModality,
        selectedSampleIndex: msg.selectedSampleIndex,
        shouldCancel: () => cancelled,
        onProgress: (pct, linesScanned, stage) => {
          const out: GenomicWorkerOutgoing = {
            type: "progress",
            pct,
            linesScanned,
            stage,
          };
          self.postMessage(out);
        },
      });
      const out: GenomicWorkerOutgoing = { type: "result", result };
      self.postMessage(out);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Error al procesar el archivo genómico local.";
      const out: GenomicWorkerOutgoing = { type: "error", message };
      self.postMessage(out);
    }
  }
};
