/**
 * Local 0%-PHI Ancestry Admixture (EM/MLE over High-Fst AIMs) & Chromosomal Sex (XX/XY) Estimator.
 * DOM-free · O(1) RAM streamable · Runs identically in WebWorker (Fase 1) and React Native Expo (Fase 2).
 *
 * Scientific design:
 * - 42 curated high-Fst Ancestry Informative Markers (1000 Genomes Phase 3 / HGDP / Kidd-55 panel)
 *   overlapping Illumina GSA v3 (tellmeGen / 23andMe / Ancestry) and WGS/WES.
 * - Supervised Expectation-Maximization (Alexander/ADMIXTURE) across {EUR, AMR, AFR, EAS, SAS, MENA}.
 * - Strict anti-bias safeguard: refuses to run admixture on variant-only VCFs lacking 0/0 reference calls
 *   (which would otherwise bias toward whichever population has higher ALT allele frequency).
 * - Chromosomal sex inference using non-PAR chrX heterozygosity rate + non-PAR chrY call count.
 */

import { normalizeContig } from "./contigs";
import { COMPLEMENT_BASE, isPalindromicPair } from "./strandGuard";
import type { InferredAncestryResult, InferredSexResult } from "./types";

export const ANCESTRY_CODES = ["EUR", "AMR", "AFR", "EAS", "SAS", "MENA"] as const;
export type AncestryCode = (typeof ANCESTRY_CODES)[number];

export interface AimSpec {
  rsid: string;
  chr: string;
  pos37: number;
  pos38: number;
  refPlus: string;
  altPlus: string;
  /** Published reference allele frequencies of altPlus across 6 super-populations. */
  af: Record<AncestryCode, number>;
}

/** 42 canonical high-Fst AIMs (Kidd-55 / Kosoy / 1000G Phase 3 / HGDP) present on GSA v3 & WGS. */
export const CORE_ANCESTRY_AIMS: AimSpec[] = [
  // Iconic high-Fst continental anchors
  { rsid: "rs2814778", chr: "1", pos37: 159174683, pos38: 159204893, refPlus: "T", altPlus: "C", af: { EUR: 0.005, AMR: 0.07, AFR: 0.96, EAS: 0.005, SAS: 0.005, MENA: 0.14 } },
  { rsid: "rs1426654", chr: "15", pos37: 48426484, pos38: 48134287, refPlus: "G", altPlus: "A", af: { EUR: 0.99, AMR: 0.45, AFR: 0.05, EAS: 0.02, SAS: 0.85, MENA: 0.94 } },
  { rsid: "rs16891982", chr: "5", pos37: 33951693, pos38: 33951588, refPlus: "C", altPlus: "G", af: { EUR: 0.94, AMR: 0.42, AFR: 0.02, EAS: 0.01, SAS: 0.14, MENA: 0.68 } },
  { rsid: "rs3827760", chr: "2", pos37: 109513601, pos38: 108897145, refPlus: "A", altPlus: "G", af: { EUR: 0.01, AMR: 0.48, AFR: 0.005, EAS: 0.91, SAS: 0.05, MENA: 0.02 } },
  { rsid: "rs17822931", chr: "16", pos37: 48258198, pos38: 48224287, refPlus: "C", altPlus: "T", af: { EUR: 0.12, AMR: 0.46, AFR: 0.01, EAS: 0.88, SAS: 0.25, MENA: 0.16 } },
  { rsid: "rs12913832", chr: "15", pos37: 28365618, pos38: 28120472, refPlus: "A", altPlus: "G", af: { EUR: 0.65, AMR: 0.18, AFR: 0.01, EAS: 0.005, SAS: 0.05, MENA: 0.20 } },
  { rsid: "rs4988235", chr: "2", pos37: 136608646, pos38: 135851076, refPlus: "G", altPlus: "A", af: { EUR: 0.68, AMR: 0.22, AFR: 0.03, EAS: 0.005, SAS: 0.28, MENA: 0.16 } },
  { rsid: "rs671", chr: "12", pos37: 112241766, pos38: 111803962, refPlus: "G", altPlus: "A", af: { EUR: 0.002, AMR: 0.002, AFR: 0.002, EAS: 0.22, SAS: 0.01, MENA: 0.002 } },
  { rsid: "rs1229984", chr: "4", pos37: 100239319, pos38: 99318162, refPlus: "C", altPlus: "T", af: { EUR: 0.04, AMR: 0.05, AFR: 0.005, EAS: 0.72, SAS: 0.03, MENA: 0.28 } },
  { rsid: "rs1871534", chr: "8", pos37: 145639681, pos38: 144415398, refPlus: "C", altPlus: "G", af: { EUR: 0.005, AMR: 0.04, AFR: 0.88, EAS: 0.005, SAS: 0.005, MENA: 0.08 } },
  // Kidd-55 / Kosoy continental & intra-Eurasian/AMR/SAS discriminators
  { rsid: "rs10497191", chr: "2", pos37: 158667217, pos38: 157810705, refPlus: "C", altPlus: "T", af: { EUR: 0.16, AMR: 0.62, AFR: 0.74, EAS: 0.88, SAS: 0.44, MENA: 0.25 } },
  { rsid: "rs1800414", chr: "15", pos37: 28197037, pos38: 27951891, refPlus: "T", altPlus: "C", af: { EUR: 0.005, AMR: 0.03, AFR: 0.005, EAS: 0.60, SAS: 0.02, MENA: 0.005 } },
  { rsid: "rs3811801", chr: "4", pos37: 100244319, pos38: 99323162, refPlus: "G", altPlus: "A", af: { EUR: 0.005, AMR: 0.01, AFR: 0.005, EAS: 0.56, SAS: 0.02, MENA: 0.01 } },
  { rsid: "rs260690", chr: "2", pos37: 109579738, pos38: 108963282, refPlus: "A", altPlus: "C", af: { EUR: 0.06, AMR: 0.45, AFR: 0.02, EAS: 0.84, SAS: 0.16, MENA: 0.08 } },
  { rsid: "rs174570", chr: "11", pos37: 61597212, pos38: 61829740, refPlus: "C", altPlus: "T", af: { EUR: 0.14, AMR: 0.68, AFR: 0.02, EAS: 0.56, SAS: 0.22, MENA: 0.10 } },
  { rsid: "rs9522149", chr: "13", pos37: 111827167, pos38: 111174817, refPlus: "T", altPlus: "C", af: { EUR: 0.52, AMR: 0.78, AFR: 0.04, EAS: 0.86, SAS: 0.64, MENA: 0.46 } },
  { rsid: "rs2899826", chr: "15", pos37: 51573060, pos38: 51280863, refPlus: "G", altPlus: "A", af: { EUR: 0.14, AMR: 0.68, AFR: 0.86, EAS: 0.34, SAS: 0.45, MENA: 0.22 } },
  { rsid: "rs1876482", chr: "2", pos37: 17362568, pos38: 17180054, refPlus: "G", altPlus: "A", af: { EUR: 0.03, AMR: 0.58, AFR: 0.02, EAS: 0.36, SAS: 0.12, MENA: 0.05 } },
  { rsid: "rs12498138", chr: "3", pos37: 121459589, pos38: 121740742, refPlus: "G", altPlus: "A", af: { EUR: 0.12, AMR: 0.52, AFR: 0.03, EAS: 0.86, SAS: 0.28, MENA: 0.14 } },
  { rsid: "rs4833103", chr: "4", pos37: 38815508, pos38: 38813887, refPlus: "C", altPlus: "A", af: { EUR: 0.68, AMR: 0.28, AFR: 0.06, EAS: 0.20, SAS: 0.40, MENA: 0.54 } },
  { rsid: "rs10007810", chr: "4", pos37: 100229017, pos38: 99307860, refPlus: "G", altPlus: "A", af: { EUR: 0.22, AMR: 0.60, AFR: 0.84, EAS: 0.12, SAS: 0.42, MENA: 0.30 } },
  { rsid: "rs7657799", chr: "4", pos37: 105375423, pos38: 104454266, refPlus: "T", altPlus: "G", af: { EUR: 0.03, AMR: 0.18, AFR: 0.78, EAS: 0.02, SAS: 0.05, MENA: 0.14 } },
  { rsid: "rs870347", chr: "6", pos37: 6845035, pos38: 6844802, refPlus: "T", altPlus: "G", af: { EUR: 0.08, AMR: 0.32, AFR: 0.10, EAS: 0.74, SAS: 0.28, MENA: 0.12 } },
  { rsid: "rs7722456", chr: "5", pos37: 170237479, pos38: 170810478, refPlus: "T", altPlus: "C", af: { EUR: 0.14, AMR: 0.56, AFR: 0.04, EAS: 0.70, SAS: 0.38, MENA: 0.22 } },
  { rsid: "rs917115", chr: "7", pos37: 28172586, pos38: 28132967, refPlus: "C", altPlus: "T", af: { EUR: 0.76, AMR: 0.36, AFR: 0.10, EAS: 0.20, SAS: 0.54, MENA: 0.64 } },
  { rsid: "rs2196051", chr: "8", pos37: 122124302, pos38: 121112062, refPlus: "G", altPlus: "A", af: { EUR: 0.28, AMR: 0.65, AFR: 0.14, EAS: 0.80, SAS: 0.46, MENA: 0.36 } },
  { rsid: "rs4918664", chr: "10", pos37: 94921065, pos38: 93161308, refPlus: "A", altPlus: "G", af: { EUR: 0.14, AMR: 0.64, AFR: 0.06, EAS: 0.84, SAS: 0.26, MENA: 0.18 } },
  { rsid: "rs1079597", chr: "11", pos37: 113296286, pos38: 113425569, refPlus: "C", altPlus: "T", af: { EUR: 0.14, AMR: 0.44, AFR: 0.08, EAS: 0.42, SAS: 0.26, MENA: 0.18 } },
  { rsid: "rs10891536", chr: "11", pos37: 113298645, pos38: 113427928, refPlus: "C", altPlus: "T", af: { EUR: 0.18, AMR: 0.52, AFR: 0.82, EAS: 0.44, SAS: 0.34, MENA: 0.28 } },
  { rsid: "rs735480", chr: "15", pos37: 45152371, pos38: 44860173, refPlus: "T", altPlus: "C", af: { EUR: 0.08, AMR: 0.48, AFR: 0.06, EAS: 0.72, SAS: 0.24, MENA: 0.12 } },
  { rsid: "rs200354", chr: "14", pos37: 99375321, pos38: 98909004, refPlus: "G", altPlus: "T", af: { EUR: 0.34, AMR: 0.12, AFR: 0.82, EAS: 0.08, SAS: 0.22, MENA: 0.40 } },
  { rsid: "rs12629908", chr: "3", pos37: 16248996, pos38: 16207498, refPlus: "G", altPlus: "A", af: { EUR: 0.06, AMR: 0.24, AFR: 0.74, EAS: 0.04, SAS: 0.10, MENA: 0.18 } },
  { rsid: "rs310644", chr: "20", pos37: 62159504, pos38: 63528151, refPlus: "T", altPlus: "C", af: { EUR: 0.04, AMR: 0.16, AFR: 0.84, EAS: 0.02, SAS: 0.06, MENA: 0.16 } },
  { rsid: "rs1572018", chr: "13", pos37: 41715308, pos38: 41141171, refPlus: "C", altPlus: "T", af: { EUR: 0.80, AMR: 0.38, AFR: 0.14, EAS: 0.16, SAS: 0.58, MENA: 0.66 } },
  { rsid: "rs3737576", chr: "1", pos37: 101709563, pos38: 101244007, refPlus: "T", altPlus: "C", af: { EUR: 0.04, AMR: 0.52, AFR: 0.02, EAS: 0.18, SAS: 0.08, MENA: 0.06 } },
  { rsid: "rs7554936", chr: "1", pos37: 151122489, pos38: 151150013, refPlus: "C", altPlus: "T", af: { EUR: 0.68, AMR: 0.34, AFR: 0.08, EAS: 0.86, SAS: 0.52, MENA: 0.56 } },
  { rsid: "rs1834619", chr: "2", pos37: 17901485, pos38: 17718971, refPlus: "G", altPlus: "A", af: { EUR: 0.04, AMR: 0.56, AFR: 0.02, EAS: 0.24, SAS: 0.08, MENA: 0.06 } },
  { rsid: "rs385194", chr: "2", pos37: 145617173, pos38: 144859605, refPlus: "C", altPlus: "T", af: { EUR: 0.44, AMR: 0.20, AFR: 0.86, EAS: 0.14, SAS: 0.30, MENA: 0.48 } },
  { rsid: "rs7997709", chr: "13", pos37: 34847768, pos38: 34273631, refPlus: "T", altPlus: "C", af: { EUR: 0.26, AMR: 0.68, AFR: 0.82, EAS: 0.64, SAS: 0.56, MENA: 0.38 } },
  { rsid: "rs2042762", chr: "18", pos37: 35277622, pos38: 37697658, refPlus: "T", altPlus: "C", af: { EUR: 0.10, AMR: 0.60, AFR: 0.06, EAS: 0.78, SAS: 0.24, MENA: 0.14 } },
  // SAS / MENA vs EUR discriminators
  { rsid: "rs2065160", chr: "1", pos37: 204532006, pos38: 204562878, refPlus: "T", altPlus: "C", af: { EUR: 0.14, AMR: 0.42, AFR: 0.08, EAS: 0.64, SAS: 0.68, MENA: 0.32 } },
  { rsid: "rs4411548", chr: "6", pos37: 30689234, pos38: 30721457, refPlus: "C", altPlus: "T", af: { EUR: 0.30, AMR: 0.24, AFR: 0.08, EAS: 0.14, SAS: 0.72, MENA: 0.42 } },
];

const AIM_BY_RSID = new Map<string, AimSpec>(
  CORE_ANCESTRY_AIMS.map((a) => [a.rsid.toLowerCase(), a]),
);
const AIM_BY_CHR_POS37 = new Map<string, AimSpec>(
  CORE_ANCESTRY_AIMS.map((a) => [`${a.chr}:${a.pos37}`, a]),
);
const AIM_BY_CHR_POS38 = new Map<string, AimSpec>(
  CORE_ANCESTRY_AIMS.map((a) => [`${a.chr}:${a.pos38}`, a]),
);

const ANCESTRY_PLAIN_NAMES: Record<AncestryCode, string> = {
  EUR: "Europea",
  AMR: "Latinoamericana / Indígena",
  AFR: "Africana",
  EAS: "Asia del Este",
  SAS: "Asia del Sur",
  MENA: "Medio Oriente / Norte África",
};

export function getAimRsidSet(): Set<string> {
  return new Set(AIM_BY_RSID.keys());
}

/** Check if a chr+pos matches any AIM in either GRCh37 or GRCh38 (for O(1)-RAM WebWorker streaming). */
export function lookupAimByChrPos(normChr: string, pos: number): AimSpec | undefined {
  return AIM_BY_CHR_POS38.get(`${normChr}:${pos}`) ?? AIM_BY_CHR_POS37.get(`${normChr}:${pos}`);
}

/**
 * Supervised Expectation-Maximization (EM) Admixture Estimator across 6 super-populations.
 * Input: array of { spec, altCopies (0 | 1 | 2) }.
 */
export function estimateAdmixtureEM(
  observations: Array<{ spec: AimSpec; altCopies: 0 | 1 | 2 }>,
  options?: { hasReferenceCalls?: boolean },
): InferredAncestryResult {
  const markersTotal = CORE_ANCESTRY_AIMS.length;
  const markersUsed = observations.length;

  // Safeguard against variant-only VCF bias (all observed rows are 0/1 or 1/1 with 0 reference rows)
  const hasRefCalls =
    options?.hasReferenceCalls ?? observations.some((o) => o.altCopies === 0);

  if (markersUsed < 6 || !hasRefCalls) {
    return {
      weights: { EUR: 1.0 },
      dominant: "EUR",
      markersUsed,
      markersTotal,
      confidence: "INSUFICIENTE",
      methodLabel: "EM local sobre marcadores informativos de ancestría (AIMs)",
      plainSummary:
        markersUsed < 6
          ? `Solo se leyeron ${markersUsed} marcadores de ancestría (mínimo 6): probablemente es un panel pequeño o informe dirigido. Selecciona tu ancestría manualmente.`
          : "El archivo VCF solo contiene filas con variantes (sin bloques 0/0 de referencia), por lo que inferir mezcla genética desde este VCF podría sesgarse. Selecciona tu ancestría manualmente o usa tu archivo gVCF / chip completo.",
    };
  }

  // Initialize uniform prior q_k = 1/6
  const K = ANCESTRY_CODES.length;
  const q = new Array<number>(K).fill(1 / K);

  // Precompute bounded allele frequencies p_{i,k} in [0.005, 0.995]
  const P: number[][] = observations.map((o) =>
    ANCESTRY_CODES.map((code) => Math.min(0.995, Math.max(0.005, o.spec.af[code]))),
  );

  // 80 EM iterations converge smoothly for K=6
  for (let iter = 0; iter < 80; iter++) {
    const nextQ = new Array<number>(K).fill(0);
    for (let i = 0; i < markersUsed; i++) {
      const g = observations[i].altCopies;
      const pi = P[i];
      let denomAlt = 0;
      let denomRef = 0;
      for (let k = 0; k < K; k++) {
        denomAlt += q[k] * pi[k];
        denomRef += q[k] * (1 - pi[k]);
      }
      if (denomAlt < 1e-12) denomAlt = 1e-12;
      if (denomRef < 1e-12) denomRef = 1e-12;
      for (let k = 0; k < K; k++) {
        if (g > 0) nextQ[k] += (g * q[k] * pi[k]) / denomAlt;
        if (g < 2) nextQ[k] += ((2 - g) * q[k] * (1 - pi[k])) / denomRef;
      }
    }
    const normFactor = 2 * markersUsed;
    for (let k = 0; k < K; k++) {
      q[k] = nextQ[k] / normFactor;
    }
  }

  // Prune tiny <3% noise components and renormalize cleanly to 1.000
  const pruned = q.map((val) => (val >= 0.03 ? val : 0));
  const sumPruned = pruned.reduce((a, b) => a + b, 0);
  const finalVec = sumPruned > 0 ? pruned.map((v) => v / sumPruned) : q;

  const weights: Record<string, number> = {};
  let dominant: AncestryCode = "EUR";
  let maxW = -1;
  for (let k = 0; k < K; k++) {
    const rounded = Math.round(finalVec[k] * 1000) / 1000;
    if (rounded > 0) {
      weights[ANCESTRY_CODES[k]] = rounded;
    }
    if (finalVec[k] > maxW) {
      maxW = finalVec[k];
      dominant = ANCESTRY_CODES[k];
    }
  }

  // Ensure exact sum = 1.0 on dominant component
  const wSum = Object.values(weights).reduce((a, b) => a + b, 0);
  if (wSum > 0 && Math.abs(wSum - 1.0) > 0.0001) {
    weights[dominant] = Math.round((weights[dominant] + (1.0 - wSum)) * 1000) / 1000;
  }

  const confidence: InferredAncestryResult["confidence"] =
    markersUsed >= 24 ? "ALTA" : markersUsed >= 12 ? "MEDIA" : "BAJA";

  const topParts = Object.entries(weights)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 3)
    .map(([code, w]) => `${Math.round(w * 100)} % ${ANCESTRY_PLAIN_NAMES[code as AncestryCode] || code}`);

  return {
    weights,
    dominant,
    markersUsed,
    markersTotal,
    confidence,
    methodLabel: `EM local (${markersUsed}/${markersTotal} AIMs · 0 % PHI)`,
    plainSummary: `Ancestría estimada localmente desde tu archivo: ${topParts.join(" · ")} (confianza ${confidence.toLowerCase()}, ${markersUsed} marcadores informativos).`,
  };
}

/**
 * Streaming O(1)-RAM accumulator for Ancestry (AIMs) + Chromosomal Sex (non-PAR chrX/chrY).
 * Feed lines one-by-one from WebWorker OR directly from parseDtcRawText / parseVcfText.
 */
export class LocalAncestrySexAccumulator {
  private aimCalls = new Map<string, 0 | 1 | 2>();
  private sawRefCall = false;
  private xCalled = 0;
  private xHetCount = 0;
  private yCalled = 0;

  private recordAimAlleles(spec: AimSpec, a1: string, a2: string) {
    const r = spec.refPlus.toUpperCase();
    const v = spec.altPlus.toUpperCase();
    let u1 = a1.toUpperCase();
    let u2 = a2.toUpperCase();
    const expected = new Set([r, v]);

    if (!expected.has(u1) || !expected.has(u2)) {
      if (isPalindromicPair(r, v)) return;
      const c1 = COMPLEMENT_BASE[u1];
      const c2 = COMPLEMENT_BASE[u2];
      if (c1 && c2 && expected.has(c1) && expected.has(c2)) {
        u1 = c1;
        u2 = c2;
      } else {
        return;
      }
    }

    const altCopies = ((u1 === v ? 1 : 0) + (u2 === v ? 1 : 0)) as 0 | 1 | 2;
    if (altCopies === 0) this.sawRefCall = true;
    this.aimCalls.set(spec.rsid, altCopies);
  }

  /** Feed one raw DTC row (tellmeGen / 23andMe / Ancestry / MyHeritage / GenomeStudio). */
  feedDtcRow(rawId: string, rawChr: string, rawPos: number, alleles: string[]) {
    if (alleles.length === 0) return;
    const normChr = normalizeContig(rawChr).canonical;

    // 1. Chromosomal sex counters (non-PAR X: 2.7 Mb .. 154.9 Mb; non-PAR Y: 2.65 Mb .. 28.8 Mb)
    if (normChr === "X" && Number.isFinite(rawPos) && rawPos >= 2_700_000 && rawPos <= 154_900_000) {
      this.xCalled += 1;
      if (alleles.length >= 2 && alleles[0] !== alleles[1]) {
        this.xHetCount += 1;
      }
    } else if (normChr === "Y" && Number.isFinite(rawPos) && rawPos >= 2_650_000 && rawPos <= 28_800_000) {
      this.yCalled += 1;
    }

    // 2. High-Fst AIM capture (diploid autosomal calls only)
    if (alleles.length < 2) return;
    const cleanId = rawId.trim().toLowerCase();
    const rsMatch = cleanId.match(/(rs\d+)/);
    const spec =
      (rsMatch ? AIM_BY_RSID.get(rsMatch[1]) : undefined) ??
      (normChr && Number.isFinite(rawPos) ? lookupAimByChrPos(normChr, rawPos) : undefined);
    if (spec) {
      this.recordAimAlleles(spec, alleles[0], alleles[1]);
    }
  }

  /** Feed one raw VCF/gVCF line (fast O(1) parsing). */
  feedVcfLine(line: string) {
    const cols = line.split("\t");
    if (cols.length < 10) return;
    const normChr = normalizeContig(cols[0]).canonical;
    if (!normChr) return;
    const pos = Number(cols[1]);
    if (!Number.isFinite(pos)) return;
    const ref = cols[3].toUpperCase();
    const alts = cols[4].split(",").map((a) => a.trim().toUpperCase());
    const fmtKeys = cols[8].split(":");
    const sampleVals = cols[9].split(":");
    const gtIdx = fmtKeys.indexOf("GT");
    const gtRaw = gtIdx >= 0 ? sampleVals[gtIdx] : sampleVals[0];
    if (!gtRaw || gtRaw.includes(".")) return;
    const gtNums = gtRaw.split(/[\/|]/).map((n) => Number(n));
    if (gtNums.some((n) => !Number.isFinite(n))) return;

    // 1. Chromosomal sex counters (non-PAR X / Y)
    if (normChr === "X" && pos >= 2_700_000 && pos <= 154_900_000) {
      this.xCalled += 1;
      if (gtNums.length === 2 && gtNums[0] !== gtNums[1]) {
        this.xHetCount += 1;
      }
    } else if (normChr === "Y" && pos >= 2_650_000 && pos <= 28_800_000 && gtNums.some((g) => g >= 0)) {
      // Only count informative non-missing chrY calls (in WGS females, Y calls are either absent or low-DP noise)
      const dpIdx = fmtKeys.indexOf("DP");
      const dpVal = dpIdx >= 0 ? Number(sampleVals[dpIdx]) : null;
      if (dpVal === null || !Number.isFinite(dpVal) || dpVal >= 8) {
        this.yCalled += 1;
      }
    }

    // 2. Check gVCF INFO/END blocks or direct AIM site hits
    const infoStr = cols[7];
    if (gtNums.every((g) => g === 0)) {
      this.sawRefCall = true;
      const endMatch = infoStr.match(/(?:^|;)END=(\d+)/);
      if (endMatch) {
        const endPos = Number(endMatch[1]);
        if (Number.isFinite(endPos) && endPos >= pos) {
          for (const spec of CORE_ANCESTRY_AIMS) {
            if (spec.chr !== normChr) continue;
            if ((pos <= spec.pos37 && spec.pos37 <= endPos) || (pos <= spec.pos38 && spec.pos38 <= endPos)) {
              const altCopies: 0 | 1 | 2 = ref === spec.altPlus ? 2 : 0;
              this.aimCalls.set(spec.rsid, altCopies);
            }
          }
          return;
        }
      }
    }

    const spec = lookupAimByChrPos(normChr, pos);
    if (!spec || gtNums.length < 2) return;
    const alleleTable = [ref, ...alts];
    const a1 = alleleTable[gtNums[0]];
    const a2 = alleleTable[gtNums[1]];
    if (!a1 || !a2 || a1.length !== 1 || a2.length !== 1) return;
    this.recordAimAlleles(spec, a1, a2);
  }

  finalizeAncestry(): InferredAncestryResult {
    const obs: Array<{ spec: AimSpec; altCopies: 0 | 1 | 2 }> = [];
    for (const [rsid, altCopies] of this.aimCalls.entries()) {
      const spec = AIM_BY_RSID.get(rsid.toLowerCase());
      if (spec) obs.push({ spec, altCopies });
    }
    return estimateAdmixtureEM(obs, { hasReferenceCalls: this.sawRefCall });
  }

  finalizeSex(): InferredSexResult {
    const xHetRate = this.xCalled > 0 ? Math.round((this.xHetCount / this.xCalled) * 1000) / 1000 : 0;

    // Require enough sex-chromosome evidence to avoid guessing on small autosomal-only panels
    if (this.xCalled < 15 && this.yCalled < 10) {
      return {
        inferredSex: "INDETERMINATE",
        chromosomalLabel: "Indeterminado",
        xCalled: this.xCalled,
        xHetCount: this.xHetCount,
        xHetRate,
        yCalled: this.yCalled,
        confidence: "INSUFICIENTE",
        plainSummary:
          "El archivo no incluye suficientes marcadores en cromosomas X/Y para inferir sexo cromosómico automáticamente.",
      };
    }

    // 46,XX Female: clear X heterozygosity (>= 10%) and minimal/absent Y calls
    if (this.xCalled >= 15 && xHetRate >= 0.1 && this.yCalled <= Math.max(5, Math.floor(this.xCalled * 0.05))) {
      const conf = this.xCalled >= 50 ? "ALTA" : "MEDIA";
      return {
        inferredSex: "F",
        chromosomalLabel: "46,XX (Femenino)",
        xCalled: this.xCalled,
        xHetCount: this.xHetCount,
        xHetRate,
        yCalled: this.yCalled,
        confidence: conf,
        plainSummary: `Sexo cromosómico estimado localmente: 46,XX (heterocigosidad en X = ${Math.round(xHetRate * 100)} % sobre ${this.xCalled} sitios; Y = ${this.yCalled}).`,
      };
    }

    // 46,XY Male: low X heterozygosity (<= 4%) with Y markers present OR abundant hemizygous X sites
    if (xHetRate <= 0.04 && (this.yCalled >= 8 || this.xCalled >= 30)) {
      const conf = this.yCalled >= 20 || this.xCalled >= 80 ? "ALTA" : "MEDIA";
      return {
        inferredSex: "M",
        chromosomalLabel: "46,XY (Masculino)",
        xCalled: this.xCalled,
        xHetCount: this.xHetCount,
        xHetRate,
        yCalled: this.yCalled,
        confidence: conf,
        plainSummary: `Sexo cromosómico estimado localmente: 46,XY (heterocigosidad en X = ${Math.round(xHetRate * 100)} %, ${this.yCalled} marcadores en cromosoma Y).`,
      };
    }

    return {
      inferredSex: "INDETERMINATE",
      chromosomalLabel: "Indeterminado",
      xCalled: this.xCalled,
      xHetCount: this.xHetCount,
      xHetRate,
      yCalled: this.yCalled,
      confidence: "INSUFICIENTE",
      plainSummary:
        "Señal cromosómica X/Y intermedia o parcial: confirma el sexo biológico manualmente en el selector.",
    };
  }
}
