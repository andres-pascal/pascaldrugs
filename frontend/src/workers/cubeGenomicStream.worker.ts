/// <reference lib="webworker" />
/**
 * O(1) RAM Streaming WebWorker for Query & Action Cube v3.1 (0% PHI).
 * Streams multi-GB `.vcf.gz` / `.gvcf.gz` / `.vcf` / DTC `.txt` / `.csv` files in 1 MB slices
 * using `fflate.Gunzip` streaming, filtering only header + target Cube v3.1 loci lines in RAM,
 * and delegates final clinical/bioinformatics parsing to the portable `frontend/src/lib/cube/` engine.
 */

import { Gunzip } from "fflate";
import {
  CUBE_V31_LOCI,
  normalizeContig,
  parseDtcRawText,
  parseVcfText,
  type EvidenceSource,
  type GenomeBuild,
} from "../lib/cube";

interface StreamWorkerRequest {
  file: File;
  explicitBuildOverride?: GenomeBuild | null;
  isCliaClinical?: boolean;
}

type StreamWorkerMessage =
  | { type: "progress"; pct: number; mbRead: number; linesScanned: number }
  | { type: "done"; source: EvidenceSource; linesScanned: number }
  | { type: "error"; message: string };

const TARGET_RSIDS = new Set(CUBE_V31_LOCI.map((l) => l.rsid.toLowerCase()));
const TARGET_CHRS = new Set(CUBE_V31_LOCI.map((l) => l.chr));
const TARGET_WINDOWS_BY_CHR = new Map<string, Array<{ pos37: number; pos38: number; margin: number }>>();

for (const loc of CUBE_V31_LOCI) {
  const arr = TARGET_WINDOWS_BY_CHR.get(loc.chr) || [];
  arr.push({ pos37: loc.pos37, pos38: loc.pos38, margin: loc.isIndel ? (loc.indelWindowBp ?? 16) + 2 : 12 });
  TARGET_WINDOWS_BY_CHR.set(loc.chr, arr);
}

function shouldKeepVcfDataLine(line: string): boolean {
  const t1 = line.indexOf("\t");
  if (t1 <= 0) return false;
  const rawChr = line.slice(0, t1);
  const normChr = normalizeContig(rawChr).canonical;
  if (!normChr || !TARGET_CHRS.has(normChr)) return false;

  const t2 = line.indexOf("\t", t1 + 1);
  if (t2 <= t1) return false;
  const pos = Number(line.slice(t1 + 1, t2));
  if (!Number.isFinite(pos)) return false;

  const windows = TARGET_WINDOWS_BY_CHR.get(normChr);
  if (!windows) return false;
  for (const w of windows) {
    if (Math.abs(pos - w.pos37) <= w.margin || Math.abs(pos - w.pos38) <= w.margin) {
      return true;
    }
  }
  return false;
}

function shouldKeepDtcDataLine(line: string): boolean {
  const lower = line.slice(0, 40).toLowerCase();
  const rsMatch = lower.match(/(rs\d+)/);
  if (!rsMatch) return false;
  return TARGET_RSIDS.has(rsMatch[1]);
}

self.onmessage = async (event: MessageEvent<StreamWorkerRequest>) => {
  const { file, explicitBuildOverride, isCliaClinical } = event.data;
  const lowerName = (file.name || "").toLowerCase();
  const isGzip = lowerName.endsWith(".gz");
  const isVcfByName = lowerName.includes(".vcf") || lowerName.includes(".gvcf");

  const keptLines: string[] = [];
  let isVcfDetected = isVcfByName;
  let detectedKindLocked = isVcfByName;
  let linesScanned = 0;
  let bytesRead = 0;
  let carry = "";
  let lastProgressTs = 0;

  const decoder = new TextDecoder("utf-8", { fatal: false });

  const processLine = (rawLine: string) => {
    const line = rawLine.endsWith("\r") ? rawLine.slice(0, -1) : rawLine;
    if (!line) return;
    linesScanned++;

    if (!detectedKindLocked) {
      if (line.startsWith("##fileformat=VCF") || line.startsWith("#CHROM\tPOS")) {
        isVcfDetected = true;
        detectedKindLocked = true;
      } else if (!line.startsWith("#") && linesScanned > 5) {
        detectedKindLocked = true;
      }
    }

    if (line.startsWith("#") || line === "[Data]") {
      // Keep headers (cap huge contig lists reasonably at 2,500 lines)
      if (keptLines.length < 2500 || line.startsWith("#CHROM")) {
        keptLines.push(line);
      }
      return;
    }

    if (isVcfDetected) {
      if (shouldKeepVcfDataLine(line)) {
        keptLines.push(line);
      }
    } else if (shouldKeepDtcDataLine(line)) {
      keptLines.push(line);
    }
  };

  const ingestTextChunk = (text: string) => {
    const combined = carry + text;
    const parts = combined.split("\n");
    carry = parts.pop() || "";
    for (const p of parts) {
      processLine(p);
    }
  };

  try {
    const reader = file.stream().getReader();
    let gunzipper: Gunzip | null = null;
    if (isGzip) {
      gunzipper = new Gunzip((chunk, final) => {
        const text = decoder.decode(chunk, { stream: !final });
        ingestTextChunk(text);
        chunk.fill(0);
      });
    }

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      if (!value) continue;
      bytesRead += value.byteLength;

      if (gunzipper) {
        gunzipper.push(value, false);
      } else {
        ingestTextChunk(decoder.decode(value, { stream: true }));
      }
      value.fill(0);

      const now = Date.now();
      if (now - lastProgressTs > 150) {
        lastProgressTs = now;
        const pct = file.size > 0 ? Math.min(96, Math.round((bytesRead / file.size) * 96)) : 50;
        const msg: StreamWorkerMessage = {
          type: "progress",
          pct,
          mbRead: Math.round((bytesRead / (1024 * 1024)) * 10) / 10,
          linesScanned,
        };
        self.postMessage(msg);
      }
    }

    if (gunzipper) {
      gunzipper.push(new Uint8Array(0), true);
    } else {
      ingestTextChunk(decoder.decode());
    }
    if (carry) {
      processLine(carry);
      carry = "";
    }

    const compactText = keptLines.join("\n");
    const source: EvidenceSource = isVcfDetected
      ? parseVcfText(compactText, file.name, {
          explicitBuildOverride: explicitBuildOverride ?? null,
          isCliaClinical: Boolean(isCliaClinical),
        })
      : parseDtcRawText(compactText, file.name);

    const doneMsg: StreamWorkerMessage = { type: "done", source, linesScanned };
    self.postMessage(doneMsg);
  } catch (err) {
    const errMsg: StreamWorkerMessage = {
      type: "error",
      message: err instanceof Error ? err.message : "Error de streaming local del archivo genómico.",
    };
    self.postMessage(errMsg);
  }
};
