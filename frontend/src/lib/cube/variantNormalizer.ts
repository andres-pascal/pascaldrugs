/**
 * Variant Normalizer:
 * 1. MNV decomposition when a multi-nucleotide VCF record spans a target SNP position.
 * 2. Cyclic tandem-repeat indel equivalence (UGT1A1*28 AT/TA, UGT1A1*37 ATAT/TATA, NUDT15*2/*6 GGAGTC rotations, APOL1 G2).
 * 3. Unexpected ALT guard: NEVER silently converts unknown ALT alleles (e.g. UGT1A1*37) into CONFIRMED_REF!
 * 4. Exact target-allele VAF calculation (safe on multiallelic records & GRCh37 REF inversions).
 */

export type NormalizedAlleleStatus =
  | "CONFIRMED_VARIANT"
  | "CONFIRMED_REF"
  | "UNEXPECTED_ALT_OR_COMPLEX";

export interface NetIndel {
  kind: "INS" | "DEL" | "SNV" | "MNV" | "REF";
  seq: string;
}

/** Trim shared right & left bases (parsimonious representation). */
export function extractNetChange(refRaw: string, altRaw: string): NetIndel {
  const ref = refRaw.toUpperCase();
  const alt = altRaw.toUpperCase();
  if (ref === alt) return { kind: "REF", seq: "" };

  let rStart = 0;
  let aStart = 0;
  let rEnd = ref.length;
  let aEnd = alt.length;

  while (rEnd > rStart && aEnd > aStart && ref[rEnd - 1] === alt[aEnd - 1]) {
    rEnd--;
    aEnd--;
  }
  while (rStart < rEnd && aStart < aEnd && ref[rStart] === alt[aStart]) {
    rStart++;
    aStart++;
  }

  const rCore = ref.slice(rStart, rEnd);
  const aCore = alt.slice(aStart, aEnd);
  if (rCore.length === 0 && aCore.length > 0) return { kind: "INS", seq: aCore };
  if (aCore.length === 0 && rCore.length > 0) return { kind: "DEL", seq: rCore };
  if (rCore.length === 1 && aCore.length === 1) return { kind: "SNV", seq: aCore };
  return { kind: "MNV", seq: `${rCore}>${aCore}` };
}

/** Check whether two repeat sequences are cyclic rotations of each other (e.g. GAGTCG vs GGAGTC, AT vs TA). */
export function isCyclicRotation(a: string, b: string): boolean {
  const ua = a.toUpperCase();
  const ub = b.toUpperCase();
  if (ua.length !== ub.length || ua.length === 0) return false;
  return (ua + ua).includes(ub);
}

/** Match an indel against expected kind & motif allowing cyclic rotations inside tandem repeats. */
export function matchesCyclicIndel(
  ref: string,
  alt: string,
  expectedKind: "INS" | "DEL",
  expectedMotif: string,
): boolean {
  const net = extractNetChange(ref, alt);
  if (net.kind !== expectedKind) return false;
  return isCyclicRotation(net.seq, expectedMotif);
}

/**
 * Decompose an MNV/substitution covering targetPos (pos <= targetPos < pos + ref.length)
 * when ref.length === alt.length. Returns the base at targetPos, or null if not equal-length substitution.
 */
export function decomposeMnvBaseAt(
  recordPos: number,
  ref: string,
  alt: string,
  targetPos: number,
): { refBase: string; altBase: string } | null {
  if (ref.length !== alt.length) return null;
  const offset = targetPos - recordPos;
  if (offset < 0 || offset >= ref.length) return null;
  return {
    refBase: ref[offset].toUpperCase(),
    altBase: alt[offset].toUpperCase(),
  };
}

export interface AlleleEvaluationOutput {
  status: NormalizedAlleleStatus;
  variantCopies: number;
  refCopies: number;
  unexpectedAlleles: string[];
  matchedAlleleIndices: number[];
}

/**
 * Evaluate genotype allele indices against expected SNP or cyclic indel without EVER
 * dropping unexpected ALT alleles (like UGT1A1*37 ATAT or 3rd SNP alleles) into CONFIRMED_REF.
 */
export function evaluateVcfAlleles(params: {
  recordPos: number;
  targetPos: number;
  ref: string;
  alts: string[];
  gtIndices: number[];
  isIndel: boolean;
  expectedNormalBase?: string;
  expectedVariantBase?: string;
  expectedIndelKind?: "INS" | "DEL";
  expectedIndelMotif?: string;
}): AlleleEvaluationOutput {
  const {
    recordPos,
    targetPos,
    ref,
    alts,
    gtIndices,
    isIndel,
    expectedNormalBase,
    expectedVariantBase,
    expectedIndelKind,
    expectedIndelMotif,
  } = params;

  const alleleTable = [ref.toUpperCase(), ...alts.map((a) => a.toUpperCase())];
  let variantCopies = 0;
  let refCopies = 0;
  const unexpectedAlleles: string[] = [];
  const matchedAlleleIndices: number[] = [];

  for (const idx of gtIndices) {
    if (idx < 0 || idx >= alleleTable.length) continue;
    const rawAllele = alleleTable[idx];
    if (rawAllele === "<NON_REF>") {
      continue;
    }
    // B-07: Never silently drop VCF spanning deletions ("*")
    if (rawAllele === "*") {
      unexpectedAlleles.push("SPANNING_DELETION");
      continue;
    }

    if (isIndel && expectedIndelKind && expectedIndelMotif) {
      if (idx === 0 || rawAllele === ref.toUpperCase()) {
        refCopies++;
      } else if (matchesCyclicIndel(ref, rawAllele, expectedIndelKind, expectedIndelMotif)) {
        variantCopies++;
        matchedAlleleIndices.push(idx);
      } else {
        unexpectedAlleles.push(rawAllele);
      }
    } else {
      // SNP or MNV spanning targetPos
      const decomp = decomposeMnvBaseAt(recordPos, ref, rawAllele, targetPos);
      if (decomp) {
        const obsBase = decomp.altBase;
        if (expectedVariantBase && obsBase === expectedVariantBase.toUpperCase()) {
          variantCopies++;
          matchedAlleleIndices.push(idx);
        } else if (expectedNormalBase && obsBase === expectedNormalBase.toUpperCase()) {
          refCopies++;
        } else {
          unexpectedAlleles.push(rawAllele);
        }
      } else if (idx === 0) {
        refCopies++;
      } else {
        unexpectedAlleles.push(rawAllele);
      }
    }
  }

  // B-07: Preserve unexpectedAlleles even in compound heterozygotes (e.g. 1/2 UGT1A1 *28/*37)!
  if (unexpectedAlleles.length > 0) {
    return {
      status: "UNEXPECTED_ALT_OR_COMPLEX",
      variantCopies,
      refCopies,
      unexpectedAlleles,
      matchedAlleleIndices,
    };
  }
  if (variantCopies > 0) {
    return {
      status: "CONFIRMED_VARIANT",
      variantCopies,
      refCopies,
      unexpectedAlleles,
      matchedAlleleIndices,
    };
  }
  return {
    status: "CONFIRMED_REF",
    variantCopies: 0,
    refCopies,
    unexpectedAlleles,
    matchedAlleleIndices,
  };
}

/**
 * Exact VAF calculation using ONLY the matched target variant allele indices in FORMAT/AD.
 * Fixes multiallelic AD summation bug & GRCh37 REF-inversion false low-VAF alerts.
 */
export function computeExactAlleleVaf(
  adValues: number[] | null,
  matchedVariantIndices: number[],
): number | null {
  if (!adValues || adValues.length === 0) return null;
  const totalDepth = adValues.reduce((acc, n) => acc + (Number.isFinite(n) && n > 0 ? n : 0), 0);
  if (totalDepth <= 0) return null;
  const uniqueIdx = Array.from(new Set(matchedVariantIndices)).filter(
    (i) => i >= 0 && i < adValues.length,
  );
  if (uniqueIdx.length === 0) return 0;
  const varDepth = uniqueIdx.reduce((acc, i) => acc + Math.max(0, adValues[i]), 0);
  return Math.round((varDepth / totalDepth) * 10000) / 10000;
}
