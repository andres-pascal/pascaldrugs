/**
 * Main-thread controller for the O(1) RAM `cubeGenomicStream.worker.ts` (0% PHI).
 * Supports progress reporting and instant cancellation (`worker.terminate()`).
 */

import type { EvidenceSource, GenomeBuild } from "./cube";

export interface StreamParseHandle {
  promise: Promise<{ source: EvidenceSource; linesScanned: number }>;
  cancel: () => void;
}

export function streamGenomicFileInWorker(params: {
  file: File;
  explicitBuildOverride?: GenomeBuild | null;
  isCliaClinical?: boolean;
  onProgress?: (pct: number, mbRead: number, linesScanned: number) => void;
}): StreamParseHandle {
  let worker: Worker | null = null;
  let rejectFn: ((reason?: unknown) => void) | null = null;

  const promise = new Promise<{ source: EvidenceSource; linesScanned: number }>((resolve, reject) => {
    rejectFn = reject;
    worker = new Worker(
      new URL("../workers/cubeGenomicStream.worker.ts", import.meta.url),
      { type: "module" },
    );

    worker.onmessage = (ev: MessageEvent) => {
      const msg = ev.data as
        | { type: "progress"; pct: number; mbRead: number; linesScanned: number }
        | { type: "done"; source: EvidenceSource; linesScanned: number }
        | { type: "error"; message: string };
      if (msg.type === "progress") {
        params.onProgress?.(msg.pct, msg.mbRead, msg.linesScanned);
      } else if (msg.type === "done") {
        worker?.terminate();
        worker = null;
        resolve({ source: msg.source, linesScanned: msg.linesScanned });
      } else if (msg.type === "error") {
        worker?.terminate();
        worker = null;
        reject(new Error(msg.message));
      }
    };

    worker.onerror = (ev) => {
      worker?.terminate();
      worker = null;
      reject(new Error(ev.message || "Error interno del WebWorker genómico."));
    };

    worker.postMessage({
      file: params.file,
      explicitBuildOverride: params.explicitBuildOverride ?? null,
      isCliaClinical: Boolean(params.isCliaClinical),
    });
  });

  return {
    promise,
    cancel: () => {
      if (worker) {
        worker.terminate();
        worker = null;
      }
      rejectFn?.(new Error("Lectura cancelada por el usuario."));
    },
  };
}
