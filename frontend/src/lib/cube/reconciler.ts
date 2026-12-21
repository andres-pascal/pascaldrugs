/**
 * Locus-Level Multi-Source Reconciler — Core v3.2 (DOM-free · 0% PHI):
 * - Epistemic hierarchy (CLIA Tier 1 > WGS 30x > DTC Array) AT THE LOCUS LEVEL.
 * - B-08 FIX: Propagates ALL QC fields (mq, filter_pass, qc_flags, strand_status, phase_block_id)
 *   to GenomicVariantInput so Stage 1 NEVER misses low-MQ, non-PASS, or strand-blocked calls.
 * - B-11 FIX: Same-source AND cross-source double-heterozygote compound aggregator for multi-site
 *   PGx genes (TPMT *3B+*3C, UGT1A1 *6+*28, CYP2C19 *2+*17, CYP2C9 *2+*3, DPYD, NUDT15, CYP3A5,
 *   CYP2B6, NAT2) and APOL1 (G1+G2, G2+p.N264K), evaluating shared physical phaseBlockId!
 * - Passes through local inferredAncestry & inferredSex from highest-confidence genomic source.
 */

import type {
  AssayInput,
  EvidenceSource,
  GenomicVariantInput,
  InferredAncestryResult,
  InferredSexResult,
  LocusObservation,
  ReconciledEvidenceBundle,
  ReconciliationConflict,
} from "./types";

const MULTI_ALLELE_PGX_GENES = new Set([
  "CYP2C19",
  "CYP2C9",
  "DPYD",
  "TPMT",
  "NUDT15",
  "UGT1A1",
  "CYP3A5",
  "CYP2B6",
  "NAT2",
]);

function sourceRank(assay: AssayInput): number {
  let rank = 0;
  if (assay.lab_grade === "CLIA_CAP_CLINICAL") rank += 100;
  if (assay.platform === "LONG_READ_HIFI") rank += 40;
  else if (assay.platform === "WGS_30X_SHORT") rank += 35;
  else if (assay.platform === "NGS_PANEL") rank += 30;
  else if (assay.platform === "WES") rank += 20;
  else if (assay.platform === "DTC_ARRAY_RAW") rank += 10;
  return rank;
}

function normalizeSiteToken(site: string): string {
  return site
    .trim()
    .toLowerCase()
    .replace(/^nm_\d+\.\d+:/, "")
    .replace(/\s+/g, "");
}

function toVariantInput(obs: LocusObservation, source: EvidenceSource): GenomicVariantInput {
  return {
    gene: obs.gene,
    variant: obs.siteLabel,
    diplotype: obs.diplotype ?? null,
    genotype: obs.genotype ?? null,
    is_negative_report: obs.isNegativeReport,
    dp: obs.dp ?? null,
    gq: obs.gq ?? null,
    vaf: obs.vaf ?? null,
    mq: obs.mq ?? null,
    filter_pass: obs.filterPass ?? null,
    qc_flags: obs.qcFlags ? [...obs.qcFlags] : [],
    strand_status: obs.strandStatus ?? null,
    format_ps_phased: obs.formatPsPhased ?? null,
    phase_block_id: obs.phaseBlockId ?? null,
    imputation_r2: obs.imputationR2 ?? null,
    homoplasmic_alt: obs.homoplasmicAlt ?? null,
    probed_directly: obs.probedDirectly ?? null,
    cis_rescue_variant: obs.cisRescueVariant ?? null,
    rs887829_tt_cue: Boolean(obs.rs887829TtCue),
    clinical_classification: obs.clinicalClassification,
    assay_override: source.assay,
    assay_scope: obs.assayScope,
    rsid: obs.rsid ?? null,
    hgvs_c: obs.hgvs_c ?? null,
    hgvs_p: obs.hgvs_p ?? null,
    chrom_pos: obs.chrom && obs.pos ? `${obs.chrom}:${obs.pos}` : null,
    build: obs.build ?? null,
    source_label: source.label,
  };
}

function isPhysicallyPhasedPair(
  a: { obs: LocusObservation; source: EvidenceSource },
  b: { obs: LocusObservation; source: EvidenceSource },
): boolean {
  if (a.source.sourceId !== b.source.sourceId) return false;
  if (a.source.assay.has_physical_phasing || a.source.assay.platform === "LONG_READ_HIFI") {
    return true;
  }
  return Boolean(
    a.obs.formatPsPhased &&
      b.obs.formatPsPhased &&
      a.obs.phaseBlockId &&
      b.obs.phaseBlockId &&
      a.obs.phaseBlockId === b.obs.phaseBlockId,
  );
}

function pickBestAncestry(sources: EvidenceSource[]): InferredAncestryResult | null {
  const rankConf: Record<string, number> = { ALTA: 3, MEDIA: 2, BAJA: 1, INSUFICIENTE: 0 };
  const cands = sources
    .map((s) => s.inferredAncestry)
    .filter((x): x is InferredAncestryResult => Boolean(x && x.confidence !== "INSUFICIENTE"));
  if (cands.length === 0) return null;
  cands.sort(
    (a, b) =>
      (rankConf[b.confidence] ?? 0) - (rankConf[a.confidence] ?? 0) || b.markersUsed - a.markersUsed,
  );
  return cands[0];
}

function pickBestSex(sources: EvidenceSource[]): InferredSexResult | null {
  const rankConf: Record<string, number> = { ALTA: 2, MEDIA: 1, INSUFICIENTE: 0 };
  const cands = sources
    .map((s) => s.inferredSex)
    .filter((x): x is InferredSexResult => Boolean(x && x.inferredSex !== "INDETERMINATE"));
  if (cands.length === 0) return null;
  cands.sort(
    (a, b) =>
      (rankConf[b.confidence] ?? 0) - (rankConf[a.confidence] ?? 0) ||
      (b.xCalled + b.yCalled) - (a.xCalled + a.yCalled),
  );
  return cands[0];
}

export function reconcileEvidenceSources(sources: EvidenceSource[]): ReconciledEvidenceBundle {
  if (sources.length === 0) {
    return {
      primaryAssay: {
        platform: "NO_TEST",
        lab_grade: "DTC_OR_RESEARCH",
        acquisition_mode: "DE_NOVO_ORDER",
        manifest_custom_probes: [],
      },
      variants: [],
      conflicts: [],
      warnings: [],
      totalRawLinesScanned: 0,
      sourceCount: 0,
      sourceLabels: [],
      inferredAncestry: null,
      inferredSex: null,
    };
  }

  const sortedSources = [...sources].sort((a, b) => sourceRank(b.assay) - sourceRank(a.assay));
  const primaryAssay = sortedSources[0].assay;
  const warnings: string[] = [];
  const conflicts: ReconciliationConflict[] = [];

  for (const s of sortedSources) {
    warnings.push(...s.warnings);
  }

  type Entry = { obs: LocusObservation; source: EvidenceSource };
  const byLocus = new Map<string, Entry[]>();
  const byGene = new Map<string, Entry[]>();

  for (const src of sortedSources) {
    for (const obs of src.observations) {
      const locusKey = `${obs.gene.toUpperCase()}::${normalizeSiteToken(obs.siteLabel)}`;
      const arr = byLocus.get(locusKey) || [];
      arr.push({ obs, source: src });
      byLocus.set(locusKey, arr);

      const gArr = byGene.get(obs.gene.toUpperCase()) || [];
      gArr.push({ obs, source: src });
      byGene.set(obs.gene.toUpperCase(), gArr);
    }
  }

  const resolvedVariants: GenomicVariantInput[] = [];
  const handledGenes = new Set<string>();

  // 1. B-11: APOL1 multi-site aggregator (G1 + G2 + p.N264K rescue with shared phaseBlockId check)
  const apol1Entries = (byGene.get("APOL1") || []).filter((e) => !e.obs.isNegativeReport);
  if (apol1Entries.length >= 2) {
    const g1 = apol1Entries.find((e) => normalizeSiteToken(e.obs.siteLabel) === "g1");
    const g2 = apol1Entries.find((e) => normalizeSiteToken(e.obs.siteLabel) === "g2");
    const n264k = apol1Entries.find((e) => normalizeSiteToken(e.obs.siteLabel).includes("n264k"));
    if ((g1 && g2) || (g2 && n264k)) {
      handledGenes.add("APOL1");
      const primary = g2 || g1 || apol1Entries[0];
      const partner = g1 && g2 ? g1 : n264k!;
      const phased = g2 && n264k ? isPhysicallyPhasedPair(g2, n264k) : isPhysicallyPhasedPair(primary, partner);
      const mergedQc = Array.from(new Set(apol1Entries.flatMap((e) => e.obs.qcFlags || [])));
      const gtLabel = g1 && g2 ? "G1/G2" : primary.obs.genotype || primary.obs.siteLabel;
      const variantLabel = n264k ? `${gtLabel}+p.N264K` : gtLabel;

      conflicts.push({
        canonicalKey: `APOL1:${variantLabel}`,
        gene: "APOL1",
        kind: "COMPOUND_MERGED",
        detail:
          `Se agregaron múltiples sitios de APOL1 (${variantLabel})` +
          (n264k
            ? phased
              ? " con fase física cis confirmada para p.N264K."
              : " — fase física cis/trans entre G2 y p.N264K NO resuelta (requiere verificación)."
            : "."),
      });

      resolvedVariants.push({
        ...toVariantInput(primary.obs, primary.source),
        variant: variantLabel,
        genotype: gtLabel,
        cis_rescue_variant: n264k ? "p.N264K" : null,
        format_ps_phased: phased,
        qc_flags: mergedQc,
        source_label: Array.from(new Set(apol1Entries.map((e) => e.source.label))).join(" + "),
      });
    }
  }

  // 2. B-11: Same-source AND cross-source multi-allele compound aggregator for PGx genes
  //    (catches TPMT *3B+*3C, UGT1A1 *6+*28, CYP2C19 *2+*17, CYP2C9 *2+*3, DPYD, etc.)
  for (const gene of MULTI_ALLELE_PGX_GENES) {
    const entries = byGene.get(gene) || [];
    // Deduplicate positive distinct sites (taking highest-rank source per site)
    const bestBySite = new Map<string, Entry>();
    for (const e of entries) {
      if (e.obs.isNegativeReport) continue;
      const siteTok = normalizeSiteToken(e.obs.siteLabel);
      if (siteTok.includes("tag")) continue;
      const prev = bestBySite.get(siteTok);
      if (!prev || sourceRank(e.source.assay) > sourceRank(prev.source.assay)) {
        bestBySite.set(siteTok, e);
      }
    }

    const posSites = Array.from(bestBySite.values());
    if (posSites.length >= 2) {
      handledGenes.add(gene);
      const extractVariantAllele = (label: string): string => {
        const trimmed = label.trim();
        if (trimmed.includes("/")) {
          const parts = trimmed.split("/").map((p) => p.trim()).filter(Boolean);
          const nonWt = parts.find((p) => p !== "*1");
          return nonWt || parts[0] || trimmed;
        }
        return trimmed;
      };
      const starOrderKey = (s: string): [number, string] => {
        const m = s.match(/^\*(\d+)/);
        return m ? [Number(m[1]), s] : [9999, s];
      };
      const withAlleles = posSites
        .map((entry) => ({ entry, allele: extractVariantAllele(entry.obs.siteLabel) }))
        .sort((x, y) => {
          const [nx, sx] = starOrderKey(x.allele);
          const [ny, sy] = starOrderKey(y.allele);
          return nx !== ny ? nx - ny : sx.localeCompare(sy);
        });
      const a = withAlleles[0].entry;
      const b = withAlleles[1].entry;
      const alleleA = withAlleles[0].allele;
      const alleleB = withAlleles[1].allele;
      const bestSrc =
        sourceRank(b.source.assay) > sourceRank(a.source.assay) ? b.source : a.source;
      const phased = isPhysicallyPhasedPair(a, b);
      const compoundDip = `${alleleA}/${alleleB}`;
      const mergedQc = Array.from(
        new Set([...(a.obs.qcFlags || []), ...(b.obs.qcFlags || [])]),
      );
      if (!phased && a.source.sourceId === b.source.sourceId) {
        mergedQc.push("UNPHASED_SAME_SOURCE_COMPOUND_HET");
      }

      conflicts.push({
        canonicalKey: `${gene}:${compoundDip}`,
        gene,
        kind: "COMPOUND_MERGED",
        detail:
          a.source.sourceId !== b.source.sourceId
            ? `Se fusionaron alelos complementarios entre fuentes (${a.source.label} ${a.obs.siteLabel} + ${b.source.label} ${b.obs.siteLabel}) -> compuesto ${compoundDip} (fase cis/trans no resuelta entre ensayos).`
            : `Se agregaron dos alelos en ${gene} dentro de ${a.source.label} (${compoundDip}; ${phased ? "fase física confirmada por bloque PS/PID" : "fase cis/trans NO resuelta en lecturas cortas"}).`,
      });

      const minDp =
        a.obs.dp != null && b.obs.dp != null
          ? Math.min(a.obs.dp, b.obs.dp)
          : (a.obs.dp ?? b.obs.dp ?? null);
      const minGq =
        a.obs.gq != null && b.obs.gq != null
          ? Math.min(a.obs.gq, b.obs.gq)
          : (a.obs.gq ?? b.obs.gq ?? null);
      const minMq =
        a.obs.mq != null && b.obs.mq != null
          ? Math.min(a.obs.mq, b.obs.mq)
          : (a.obs.mq ?? b.obs.mq ?? null);
      const filterPass =
        a.obs.filterPass === false || b.obs.filterPass === false ? false : (a.obs.filterPass ?? b.obs.filterPass ?? null);

      resolvedVariants.push({
        gene,
        variant: compoundDip,
        diplotype: compoundDip,
        genotype: compoundDip,
        is_negative_report: false,
        dp: minDp,
        gq: minGq,
        mq: minMq,
        filter_pass: filterPass,
        qc_flags: mergedQc,
        format_ps_phased: phased,
        phase_block_id: phased ? (a.obs.phaseBlockId ?? null) : null,
        clinical_classification: "P_LP",
        assay_override: bestSrc.assay,
        assay_scope: a.source.sourceId === b.source.sourceId ? a.obs.assayScope : "targeted_panel",
        source_label:
          a.source.sourceId === b.source.sourceId
            ? a.source.label
            : `${a.source.label} + ${b.source.label}`,
      });
    }
  }

  // 3. Locus-level reconciliation for all remaining loci
  for (const [locusKey, entries] of byLocus.entries()) {
    const geneUp = entries[0].obs.gene.toUpperCase();
    if (handledGenes.has(geneUp)) continue;

    const ranked = [...entries].sort(
      (a, b) => sourceRank(b.source.assay) - sourceRank(a.source.assay),
    );
    const top = ranked[0];

    if (ranked.length > 1) {
      const cliaEntries = ranked.filter((e) => e.source.assay.lab_grade === "CLIA_CAP_CLINICAL");
      const dtcEntries = ranked.filter((e) => e.source.assay.lab_grade !== "CLIA_CAP_CLINICAL");

      // Case A: CLIA 1-site Sanger NEGATIVE refutes a DTC rare positive probe
      if (
        top.source.assay.lab_grade === "CLIA_CAP_CLINICAL" &&
        top.obs.isNegativeReport &&
        dtcEntries.some((d) => !d.obs.isNegativeReport)
      ) {
        conflicts.push({
          canonicalKey: locusKey,
          gene: top.obs.gene,
          kind: "REFUTED_DTC_FP",
          detail:
            `${top.source.label} (${top.obs.assayScope}) refutó la llamada DTC en ${top.obs.gene} ${top.obs.siteLabel}.` +
            (top.obs.assayScope === "single_site_sanger"
              ? " Se preserva alcance parcial de 1 sitio (NO se marca todo el gen como NEGATIVE_COMPLETE)."
              : ""),
        });
      }

      // Case B: Two CLIA sources disagree on positive vs negative at the same locus!
      if (cliaEntries.length >= 2) {
        const states = new Set(cliaEntries.map((c) => c.obs.isNegativeReport));
        if (states.size > 1) {
          conflicts.push({
            canonicalKey: locusKey,
            gene: top.obs.gene,
            kind: "CLINICAL_CONFLICT_REVIEW_REQUIRED",
            detail: `Discordancia entre dos informes CLIA en ${top.obs.gene} ${top.obs.siteLabel}: requiere revisión por genetista antes de acción definitiva.`,
          });
          warnings.push(`CONFLICTO CLIA-vs-CLIA en ${top.obs.gene} ${top.obs.siteLabel}.`);
        }
      }
    }

    resolvedVariants.push(toVariantInput(top.obs, top.source));
  }

  const totalRawLinesScanned = sortedSources.reduce(
    (sum, s) => sum + (s.rawLinesScanned || 0),
    0,
  );

  return {
    primaryAssay,
    variants: resolvedVariants,
    conflicts,
    warnings,
    totalRawLinesScanned,
    sourceCount: sortedSources.length,
    sourceLabels: sortedSources.map((s) => s.label),
    inferredAncestry: pickBestAncestry(sortedSources),
    inferredSex: pickBestSex(sortedSources),
  };
}
