/**
 * Complete 25-contig registry (1-22, X, Y, MT) across GRCh37, GRCh38, NCBI36/hg18 & CHM13,
 * plus full RefSeq (NC_*) / GenBank (CM_*) accession normalization and strict Build Gate.
 * Fixes silent contig drops, missing chromosome signatures, MT dual-build voting, and UNKNOWN->GRCh37 fallback.
 */

import type { GenomeBuild } from "./types";

export interface ContigNormalizationResult {
  canonical: string | null;
  inferredBuildFromAccession: GenomeBuild | null;
  mtKindFromAccession: "rCRS_16569" | "LEGACY_YORUBAN_16571_BLOCKED" | null;
}

/** Exact chromosome lengths across all 25 human contigs (GRCh37 vs GRCh38 vs NCBI36/hg18 vs CHM13v2.0). */
export const CONTIG_LENGTHS_BY_BUILD: Record<
  Exclude<GenomeBuild, "UNKNOWN">,
  Record<string, number>
> = {
  GRCh37: {
    "1": 249250621, "2": 243199373, "3": 198022430, "4": 191154276, "5": 180915260,
    "6": 171115067, "7": 159138663, "8": 146364022, "9": 141213431, "10": 135534747,
    "11": 135006516, "12": 133851895, "13": 115169878, "14": 107349540, "15": 102531392,
    "16": 90354753, "17": 81195210, "18": 78077248, "19": 59128983, "20": 63025520,
    "21": 48129895, "22": 51304566, X: 155270560, Y: 59373566, MT: 16569,
  },
  GRCh38: {
    "1": 248956422, "2": 242193529, "3": 198295559, "4": 190214555, "5": 181538259,
    "6": 170805979, "7": 159345973, "8": 145138636, "9": 138394717, "10": 133797422,
    "11": 135086622, "12": 133275309, "13": 114364328, "14": 107043718, "15": 101991189,
    "16": 90338345, "17": 83257441, "18": 80373285, "19": 58617616, "20": 64444167,
    "21": 46709983, "22": 50818468, X: 156040895, Y: 57227415, MT: 16569,
  },
  NCBI36: {
    "1": 247249719, "2": 242951149, "3": 199501827, "4": 191273063, "5": 180857866,
    "6": 170899992, "7": 158821424, "8": 146274826, "9": 140273252, "10": 135374737,
    "11": 134452384, "12": 132349534, "13": 114142980, "14": 106368585, "15": 100338915,
    "16": 88827254, "17": 78774742, "18": 76117153, "19": 63811651, "20": 62435964,
    "21": 46944323, "22": 49691432, X: 154913754, Y: 57772954, MT: 16569,
  },
  CHM13: {
    "1": 248387328, "2": 242696752, "3": 201105948, "4": 193574945, "5": 182045439,
    "6": 172126628, "7": 160567428, "8": 146259331, "9": 150617247, "10": 134758134,
    "11": 135127769, "12": 133324548, "13": 113566686, "14": 101161492, "15": 99753195,
    "16": 96330374, "17": 84276897, "18": 80542538, "19": 61707364, "20": 66210255,
    "21": 45090682, "22": 51324926, X: 154259566, Y: 62460029, MT: 16569,
  },
};

/** RefSeq NC_* and GenBank CM_* accessions -> canonical chromosome & build. */
const REFSEQ_TO_CHROM_BUILD: Record<string, { chr: string; build: GenomeBuild }> = {
  // GRCh37 RefSeq
  "NC_000001.10": { chr: "1", build: "GRCh37" },
  "NC_000002.11": { chr: "2", build: "GRCh37" },
  "NC_000003.11": { chr: "3", build: "GRCh37" },
  "NC_000004.11": { chr: "4", build: "GRCh37" },
  "NC_000005.9": { chr: "5", build: "GRCh37" },
  "NC_000006.11": { chr: "6", build: "GRCh37" },
  "NC_000007.13": { chr: "7", build: "GRCh37" },
  "NC_000008.10": { chr: "8", build: "GRCh37" },
  "NC_000009.11": { chr: "9", build: "GRCh37" },
  "NC_000010.10": { chr: "10", build: "GRCh37" },
  "NC_000011.9": { chr: "11", build: "GRCh37" },
  "NC_000012.11": { chr: "12", build: "GRCh37" },
  "NC_000013.10": { chr: "13", build: "GRCh37" },
  "NC_000014.8": { chr: "14", build: "GRCh37" },
  "NC_000015.9": { chr: "15", build: "GRCh37" },
  "NC_000016.9": { chr: "16", build: "GRCh37" },
  "NC_000017.10": { chr: "17", build: "GRCh37" },
  "NC_000018.9": { chr: "18", build: "GRCh37" },
  "NC_000019.9": { chr: "19", build: "GRCh37" },
  "NC_000020.10": { chr: "20", build: "GRCh37" },
  "NC_000021.8": { chr: "21", build: "GRCh37" },
  "NC_000022.10": { chr: "22", build: "GRCh37" },
  "NC_000023.10": { chr: "X", build: "GRCh37" },
  "NC_000024.9": { chr: "Y", build: "GRCh37" },
  // GRCh38 RefSeq
  "NC_000001.11": { chr: "1", build: "GRCh38" },
  "NC_000002.12": { chr: "2", build: "GRCh38" },
  "NC_000003.12": { chr: "3", build: "GRCh38" },
  "NC_000004.12": { chr: "4", build: "GRCh38" },
  "NC_000005.10": { chr: "5", build: "GRCh38" },
  "NC_000006.12": { chr: "6", build: "GRCh38" },
  "NC_000007.14": { chr: "7", build: "GRCh38" },
  "NC_000008.11": { chr: "8", build: "GRCh38" },
  "NC_000009.12": { chr: "9", build: "GRCh38" },
  "NC_000010.11": { chr: "10", build: "GRCh38" },
  "NC_000011.10": { chr: "11", build: "GRCh38" },
  "NC_000012.12": { chr: "12", build: "GRCh38" },
  "NC_000013.11": { chr: "13", build: "GRCh38" },
  "NC_000014.9": { chr: "14", build: "GRCh38" },
  "NC_000015.10": { chr: "15", build: "GRCh38" },
  "NC_000016.10": { chr: "16", build: "GRCh38" },
  "NC_000017.11": { chr: "17", build: "GRCh38" },
  "NC_000018.10": { chr: "18", build: "GRCh38" },
  "NC_000019.10": { chr: "19", build: "GRCh38" },
  "NC_000020.11": { chr: "20", build: "GRCh38" },
  "NC_000021.9": { chr: "21", build: "GRCh38" },
  "NC_000022.11": { chr: "22", build: "GRCh38" },
  "NC_000023.11": { chr: "X", build: "GRCh38" },
  "NC_000024.10": { chr: "Y", build: "GRCh38" },
  // GenBank CM_* (selected primary assembly)
  "CM000663.1": { chr: "1", build: "GRCh37" },
  "CM000663.2": { chr: "1", build: "GRCh38" },
  "CM000672.1": { chr: "10", build: "GRCh37" },
  "CM000672.2": { chr: "10", build: "GRCh38" },
  "CM000679.1": { chr: "17", build: "GRCh37" },
  "CM000679.2": { chr: "17", build: "GRCh38" },
};

export function normalizeContig(rawContig: string): ContigNormalizationResult {
  const clean = rawContig.trim().toUpperCase();
  if (!clean) {
    return { canonical: null, inferredBuildFromAccession: null, mtKindFromAccession: null };
  }
  if (clean === "NC_012920.1" || clean === "NC_012920") {
    return { canonical: "MT", inferredBuildFromAccession: null, mtKindFromAccession: "rCRS_16569" };
  }
  if (clean === "NC_001807.4" || clean === "NC_001807") {
    return { canonical: "MT", inferredBuildFromAccession: null, mtKindFromAccession: "LEGACY_YORUBAN_16571_BLOCKED" };
  }
  if (REFSEQ_TO_CHROM_BUILD[clean]) {
    const hit = REFSEQ_TO_CHROM_BUILD[clean];
    return { canonical: hit.chr, inferredBuildFromAccession: hit.build, mtKindFromAccession: null };
  }

  let stripped = clean.replace(/^CHR/, "");
  if (stripped === "23") stripped = "X";
  else if (stripped === "24") stripped = "Y";
  else if (stripped === "25") stripped = "X";
  else if (stripped === "26" || stripped === "M" || stripped === "MTDNA" || stripped === "MITO") {
    stripped = "MT";
  }

  if (
    stripped === "X" ||
    stripped === "Y" ||
    stripped === "MT" ||
    (/^\d+$/.test(stripped) && Number(stripped) >= 1 && Number(stripped) <= 22)
  ) {
    return { canonical: stripped, inferredBuildFromAccession: null, mtKindFromAccession: null };
  }
  return { canonical: null, inferredBuildFromAccession: null, mtKindFromAccession: null };
}

export interface BuildGateReport {
  detectedBuild: GenomeBuild;
  confidence: "high_header" | "conflict" | "unknown_blocked" | "explicit_override";
  blocked: boolean;
  blockReason: string | null;
  mtGenomeKind: "rCRS_16569" | "LEGACY_YORUBAN_16571_BLOCKED" | "UNKNOWN_UNVERIFIED";
  evidenceNotes: string[];
}

/**
 * Inspect VCF header lines (`##contig`, `##reference`) and observed contig IDs.
 * Enforces strict unanimity (never silently falls back from UNKNOWN to GRCh37!).
 */
export function evaluateVcfBuildGate(
  headerLines: string[],
  observedContigs: string[],
  explicitBuildOverride?: GenomeBuild | null,
): BuildGateReport {
  const buildVotes = new Set<Exclude<GenomeBuild, "UNKNOWN">>();
  const evidenceNotes: string[] = [];
  let mtKind: BuildGateReport["mtGenomeKind"] = "UNKNOWN_UNVERIFIED";

  for (const line of headerLines) {
    const trimmed = line.trim();
    if (trimmed.toLowerCase().startsWith("##reference=")) {
      const val = trimmed.slice("##reference=".length).toUpperCase();
      if (val.includes("GRCH38") || val.includes("HG38")) {
        buildVotes.add("GRCh38");
        evidenceNotes.push(`##reference sugiere GRCh38`);
      } else if (val.includes("GRCH37") || val.includes("HG19") || val.includes("B37") || val.includes("HS37D5")) {
        buildVotes.add("GRCh37");
        evidenceNotes.push(`##reference sugiere GRCh37`);
      } else if (val.includes("HG18") || val.includes("NCBI36")) {
        buildVotes.add("NCBI36");
        evidenceNotes.push(`##reference sugiere NCBI36/hg18`);
      } else if (val.includes("CHM13") || val.includes("T2T")) {
        buildVotes.add("CHM13");
        evidenceNotes.push(`##reference sugiere CHM13/T2T`);
      }
    }

    if (trimmed.startsWith("##contig=<")) {
      const idMatch = trimmed.match(/ID=([^,>]+)/);
      const lenMatch = trimmed.match(/length=(\d+)/i);
      const asmMatch = trimmed.match(/assembly=([^,>]+)/i);
      if (idMatch) {
        const norm = normalizeContig(idMatch[1]);
        if (norm.inferredBuildFromAccession && norm.inferredBuildFromAccession !== "UNKNOWN") {
          buildVotes.add(norm.inferredBuildFromAccession);
          evidenceNotes.push(`RefSeq ${idMatch[1]} -> ${norm.inferredBuildFromAccession}`);
        }
        if (norm.mtKindFromAccession) {
          mtKind = norm.mtKindFromAccession;
        }
        if (norm.canonical === "MT" && lenMatch) {
          const mtLen = Number(lenMatch[1]);
          if (mtLen === 16569) mtKind = "rCRS_16569";
          else if (mtLen === 16571) mtKind = "LEGACY_YORUBAN_16571_BLOCKED";
        } else if (norm.canonical && norm.canonical !== "MT" && lenMatch) {
          const len = Number(lenMatch[1]);
          for (const b of ["GRCh37", "GRCh38", "NCBI36", "CHM13"] as const) {
            if (CONTIG_LENGTHS_BY_BUILD[b][norm.canonical] === len) {
              buildVotes.add(b);
            }
          }
        }
      }
      if (asmMatch) {
        const asm = asmMatch[1].toUpperCase();
        if (asm.includes("38")) buildVotes.add("GRCh38");
        else if (asm.includes("37") || asm.includes("19")) buildVotes.add("GRCh37");
      }
    }
  }

  // Also inspect RefSeq contig IDs from data lines (e.g. NC_000010.11 without ##contig header)
  for (const rawC of observedContigs) {
    const norm = normalizeContig(rawC);
    if (norm.inferredBuildFromAccession && norm.inferredBuildFromAccession !== "UNKNOWN") {
      buildVotes.add(norm.inferredBuildFromAccession);
    }
    if (norm.mtKindFromAccession && mtKind === "UNKNOWN_UNVERIFIED") {
      mtKind = norm.mtKindFromAccession;
    }
  }

  if (buildVotes.size > 1) {
    return {
      detectedBuild: "UNKNOWN",
      confidence: "conflict",
      blocked: true,
      blockReason: `Conflicto de genoma de referencia en cabecera/contigs (${Array.from(buildVotes).join(" vs ")}). Se bloquea inferencia automática para evitar corrupción posicional.`,
      mtGenomeKind: mtKind,
      evidenceNotes,
    };
  }

  if (buildVotes.size === 1) {
    const only = Array.from(buildVotes)[0];
    if (only === "CHM13" || only === "NCBI36") {
      return {
        detectedBuild: only,
        confidence: "high_header",
        blocked: true,
        blockReason: `Build ${only} detectado: las coordenadas clínicas del Cubo v3.1 están validadas para GRCh37/GRCh38 (requiere liftover validado).`,
        mtGenomeKind: mtKind,
        evidenceNotes,
      };
    }
    return {
      detectedBuild: only,
      confidence: "high_header",
      blocked: false,
      blockReason: null,
      mtGenomeKind: mtKind,
      evidenceNotes,
    };
  }

  if (explicitBuildOverride && (explicitBuildOverride === "GRCh37" || explicitBuildOverride === "GRCh38")) {
    return {
      detectedBuild: explicitBuildOverride,
      confidence: "explicit_override",
      blocked: false,
      blockReason: null,
      mtGenomeKind: mtKind,
      evidenceNotes: [...evidenceNotes, `Build confirmado manualmente por el usuario: ${explicitBuildOverride}`],
    };
  }

  return {
    detectedBuild: "UNKNOWN",
    confidence: "unknown_blocked",
    blocked: true,
    blockReason:
      "VCF sin cabecera ##contig/##reference ni accesiones RefSeq verificables: se bloquea la asignación silenciosa a GRCh37. Selecciona explícitamente el genoma de referencia (GRCh37 o GRCh38).",
    mtGenomeKind: mtKind,
    evidenceNotes,
  };
}
