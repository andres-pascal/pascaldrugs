/**
 * Strand Orientation & Palindromic SNP Safety Guard for DTC microarrays (Core v3.2).
 * Fixes three silent failure modes:
 * 1. Mixed-strand custom probes: if >=1 non-palindromic SNP is strand-inverted, degrade ALL palindromic SNPs.
 * 2. Statistical rare palindromic homozygote trap (B-05): palindromic variant with AF_pop < 0.05 appearing
 *    homozygous variant on DTC (e.g. DPYD rs67376798 AA or DPYD HapB3 rs75017182 CC) -> BLOCK.
 * 3. Illumina A/B generic allele coding (B-05): explicitly reject "B" coding instead of treating "A" as Adenine.
 */

export const COMPLEMENT_BASE: Record<string, string> = {
  A: "T",
  T: "A",
  C: "G",
  G: "C",
};

export function isPalindromicPair(a: string, b: string): boolean {
  const ua = a.toUpperCase();
  const ub = b.toUpperCase();
  return (
    (ua === "A" && ub === "T") ||
    (ua === "T" && ub === "A") ||
    (ua === "C" && ub === "G") ||
    (ua === "G" && ub === "C")
  );
}

export function complementGenotype(gt: string): string {
  return gt
    .toUpperCase()
    .split("")
    .map((ch) => COMPLEMENT_BASE[ch] ?? ch)
    .join("");
}

export interface DtcStrandSiteInput {
  markerId: string;
  normalPlus: string;
  variantPlus: string;
  observedAlleles: string[];
  afPopMatched: number;
}

export interface DtcStrandSiteResult {
  markerId: string;
  normalizedAlleles: string[];
  variantCopies: number;
  strandStatus: "OK" | "COMPLEMENTED" | "STRAND_AMBIGUOUS_BLOCKED" | "STRAND_FLIP_SUSPECTED_RARE_HOM";
  qcFlag: string | null;
}

export function evaluateDtcStrandBatch(sites: DtcStrandSiteInput[]): {
  mixedStrandDetected: boolean;
  results: Record<string, DtcStrandSiteResult>;
} {
  let invertedNonPalindromicCount = 0;

  // Pass 1: Detect any strand inversion on non-palindromic sites
  for (const s of sites) {
    if (s.normalPlus.length !== 1 || s.variantPlus.length !== 1) continue;
    if (isPalindromicPair(s.normalPlus, s.variantPlus)) continue;
    const expectedSet = new Set([s.normalPlus.toUpperCase(), s.variantPlus.toUpperCase()]);
    const compSet = new Set([
      COMPLEMENT_BASE[s.normalPlus.toUpperCase()],
      COMPLEMENT_BASE[s.variantPlus.toUpperCase()],
    ]);
    const obs = s.observedAlleles.map((a) => a.toUpperCase());
    const matchesPlus = obs.every((a) => expectedSet.has(a));
    const matchesMinus = obs.every((a) => compSet.has(a));
    if (!matchesPlus && matchesMinus) {
      invertedNonPalindromicCount++;
    }
  }

  const mixedStrandDetected = invertedNonPalindromicCount >= 1;
  const results: Record<string, DtcStrandSiteResult> = {};

  // Pass 2: Evaluate each site with strict Illumina A/B, palindromic & rare-homozygote guards
  for (const s of sites) {
    const nPlus = s.normalPlus.toUpperCase();
    const vPlus = s.variantPlus.toUpperCase();
    const obs = s.observedAlleles.map((a) => a.toUpperCase());

    // B-05: Reject Illumina TOP/AB generic allele coding ("A"/"B") explicitly
    if (obs.some((a) => a === "B")) {
      results[s.markerId] = {
        markerId: s.markerId,
        normalizedAlleles: obs,
        variantCopies: 0,
        strandStatus: "STRAND_AMBIGUOUS_BLOCKED",
        qcFlag: "ILLUMINA_AB_CODING_BLOCKED",
      };
      continue;
    }

    const pal = nPlus.length === 1 && vPlus.length === 1 && isPalindromicPair(nPlus, vPlus);

    if (pal) {
      const varCopies = obs.filter((a) => a === vPlus).length;
      if (mixedStrandDetected) {
        results[s.markerId] = {
          markerId: s.markerId,
          normalizedAlleles: obs,
          variantCopies: 0,
          strandStatus: "STRAND_AMBIGUOUS_BLOCKED",
          qcFlag: "MIXED_STRAND_PALINDROMIC_BLOCKED",
        };
        continue;
      }
      // B-05: Raise rare palindromic homozygote block from <0.02 to <0.05 (catches DPYD HapB3 rs75017182 AF=0.02!)
      if (varCopies === 2 && s.afPopMatched < 0.05) {
        results[s.markerId] = {
          markerId: s.markerId,
          normalizedAlleles: obs,
          variantCopies: 0,
          strandStatus: "STRAND_FLIP_SUSPECTED_RARE_HOM",
          qcFlag: "STRAND_FLIP_SUSPECTED_RARE_HOM",
        };
        continue;
      }
      results[s.markerId] = {
        markerId: s.markerId,
        normalizedAlleles: obs,
        variantCopies: varCopies,
        strandStatus: "OK",
        qcFlag: null,
      };
      continue;
    }

    // Non-palindromic SNP
    const expectedSet = new Set([nPlus, vPlus]);
    const compSet = new Set([COMPLEMENT_BASE[nPlus] ?? nPlus, COMPLEMENT_BASE[vPlus] ?? vPlus]);
    if (obs.every((a) => expectedSet.has(a))) {
      results[s.markerId] = {
        markerId: s.markerId,
        normalizedAlleles: obs,
        variantCopies: obs.filter((a) => a === vPlus).length,
        strandStatus: "OK",
        qcFlag: null,
      };
    } else if (obs.every((a) => compSet.has(a))) {
      const flipped = obs.map((a) => COMPLEMENT_BASE[a] ?? a);
      results[s.markerId] = {
        markerId: s.markerId,
        normalizedAlleles: flipped,
        variantCopies: flipped.filter((a) => a === vPlus).length,
        strandStatus: "COMPLEMENTED",
        qcFlag: "NON_PALINDROMIC_STRAND_COMPLEMENTED",
      };
    } else {
      results[s.markerId] = {
        markerId: s.markerId,
        normalizedAlleles: obs,
        variantCopies: 0,
        strandStatus: "STRAND_AMBIGUOUS_BLOCKED",
        qcFlag: "UNEXPECTED_ALLELE_STRAND_MISMATCH",
      };
    }
  }

  return { mixedStrandDetected, results };
}
