/// <reference lib="webworker" />
/**
 * O(1) RAM Streaming WebWorker for Query & Action Cube Core v3.2 (0% PHI).
 * Streams multi-GB `.vcf.gz` / `.gvcf.gz` / `.vcf` / DTC `.txt` / `.csv` files in 1 MB slices
 * using `fflate.Gunzip` streaming:
 * - Filters header + target Cube loci lines (including rsID aliases & gVCF END blocks covering targets)
 * - Simultaneously computes 100%-local EM Ancestry (42 high-Fst AIMs) + Chromosomal Sex (X/Y) in O(1) RAM
 * - Zero raw bytes ever leave the user's device.
 */

import { Gunzip } from "fflate";
import {
  CUBE_V31_LOCI,
  getAllTargetRsidKeys,
  LocalAncestrySexAccumulator,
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

const TARGET_RSIDS = getAllTargetRsidKeys();
const TARGET_CHRS = new Set(CUBE_V31_LOCI.map((l) => l.chr));
const TARGET_WINDOWS_BY_CHR = new Map<string, Array<{ pos37: number; pos38: number; margin: number }>>();
const TARGET_POS_BY_CHR = new Map<string, Set<number>>();

for (const loc of CUBE_V31_LOCI) {
  const arr = TARGET_WINDOWS_BY_CHR.get(loc.chr) || [];
  arr.push({ pos37: loc.pos37, pos38: loc.pos38, margin: loc.isIndel ? (loc.indelWindowBp ?? 16) + 2 : 12 });
  TARGET_WINDOWS_BY_CHR.set(loc.chr, arr);

  const posSet = TARGET_POS_BY_CHR.get(loc.chr) || new Set<number>();
  posSet.add(loc.pos37);
  posSet.add(loc.pos38);
  TARGET_POS_BY_CHR.set(loc.chr, posSet);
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

  // B-06: Also keep gVCF INFO/END reference blocks that span a target locus!
  const endMatch = line.match(/(?:^|[;\t])END=(\d+)/);
  if (endMatch) {
    const endPos = Number(endMatch[1]);
    if (Number.isFinite(endPos) && endPos >= pos) {
      for (const w of windows) {
        if ((pos <= w.pos37 && w.pos37 <= endPos) || (pos <= w.pos38 && w.pos38 <= endPos)) {
          return true;
        }
      }
    }
  }

  for (const w of windows) {
    if (Math.abs(pos - w.pos37) <= w.margin || Math.abs(pos - w.pos38) <= w.margin) {
      return true;
    }
  }
  return false;
}

function stripQuotes(s: string): string {
  const t = s.trim();
  return t.length >= 2 && ((t.startsWith('"') && t.endsWith('"')) || (t.startsWith("'") && t.endsWith("'")))
    ? t.slice(1, -1).trim()
    : t;
}

function parseDtcLineFast(line: string): { id: string; chr: string; pos: number; alleles: string[] } | null {
  const cols = (line.includes("\t") ? line.split("\t") : line.split(",")).map(stripQuotes);
  if (cols.length < 4) return null;
  const h0 = cols[0].toLowerCase();
  if (h0 === "rsid" || h0 === "snp name" || h0 === "name" || h0 === "marker") return null;
  const pos = Number(cols[2]);
  let alleles: string[];
  if (cols.length >= 5) {
    alleles = [cols[3].toUpperCase(), cols[4].toUpperCase()].filter(
      (a) => a && a !== "-" && a !== "0" && a !== "N" && a !== ".",
    );
  } else {
    const gt = cols[3].toUpperCase();
    if (!gt || gt === "--" || gt === "00" || gt === "NC" || gt === "./.") {
      alleles = [];
    } else if (gt.includes("/") || gt.includes("|")) {
      alleles = gt.split(/[\/|]/).filter((a) => a && a !== "-" && a !== "0" && a !== ".");
    } else if (gt.length === 2) {
      alleles = [gt[0], gt[1]];
    } else {
      alleles = [gt];
    }
  }
  return { id: cols[0], chr: cols[1], pos, alleles };
}

function shouldKeepDtcDataLine(line: string, parsedFast: { id: string; chr: string; pos: number } | null): boolean {
  const head = line.slice(0, 60).toLowerCase();
  if (head.startsWith("rsid") || head.startsWith("snp name") || head.startsWith('"rsid')) {
    return true;
  }
  const rsMatch = head.match(/(rs\d+|\bi\d+\b)/);
  if (rsMatch && TARGET_RSIDS.has(rsMatch[1])) return true;
  if (parsedFast) {
    const normChr = normalizeContig(parsedFast.chr).canonical;
    if (normChr && Number.isFinite(parsedFast.pos)) {
      const posSet = TARGET_POS_BY_CHR.get(normChr);
      if (posSet && posSet.has(parsedFast.pos)) return true;
    }
  }
  return false;
}

self.onmessage = async (event: MessageEvent<StreamWorkerRequest>) => {
  const { file, explicitBuildOverride, isCliaClinical } = event.data;
  const lowerName = (file.name || "").toLowerCase();
  const isGzip = lowerName.endsWith(".gz");
  const isVcfByName = lowerName.includes(".vcf") || lowerName.includes(".gvcf");

  const keptLines: string[] = [];
  const ancSexAcc = new LocalAncestrySexAccumulator();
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
      if (keptLines.length < 2500 || line.startsWith("#CHROM")) {
        keptLines.push(line);
      }
      return;
    }

    if (isVcfDetected) {
      // Feed every VCF line to O(1)-RAM local Ancestry (AIMs) & Chromosomal Sex estimator
      ancSexAcc.feedVcfLine(line);
      if (shouldKeepVcfDataLine(line)) {
        keptLines.push(line);
      }
    } else {
      const fast = parseDtcLineFast(line);
      if (fast && fast.alleles.length > 0 && !fast.alleles.includes("B")) {
        ancSexAcc.feedDtcRow(fast.id, fast.chr, fast.pos, fast.alleles);
      }
      if (shouldKeepDtcDataLine(line, fast)) {
        keptLines.push(line);
      }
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

    // Attach full-file streamed Ancestry & Chromosomal Sex inference (computed across ALL lines in O(1) RAM)
    const fullAnc = ancSexAcc.finalizeAncestry();
    const fullSex = ancSexAcc.finalizeSex();
    source.inferredAncestry = fullAnc.confidence !== "INSUFICIENTE" ? fullAnc : source.inferredAncestry;
    source.inferredSex = fullSex.inferredSex !== "INDETERMINATE" ? fullSex : source.inferredSex;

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
