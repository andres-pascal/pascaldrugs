/**
 * Locus-Level Multi-Source Reconciler (DOM-free · 0% PHI):
 * Reconciles heterogeneous EvidenceSources (e.g. old tellmeGen DTC + clinical CLIA Sanger + Panel/WGS)
 * using strict epistemic hierarchy (CLIA Tier 1 > WGS 30x > DTC Array) AT THE LOCUS LEVEL:
 * - Sanger 1-site negative refuting a DTC rare positive (e.g. BRCA1 c.5266dupC) clears the DTC FP
 *   WITHOUT falsely turning the entire gene into NEGATIVE_COMPLETE (keeps assay_scope = "single_site_sanger").
 * - Complementary alleles across assays (e.g. UGT1A1*6 on DTC + UGT1A1*28 on CLIA panel) merge into compound *6/*28.
 * - Discordant CLIA-vs-CLIA calls flag CLINICAL_CONFLICT_REVIEW_REQUIRED (never silent last-write-wins).
 */

import type {
  AssayInput,
  EvidenceSource,
  GenomicVariantInput,
  LocusObservation,
  ReconciledEvidenceBundle,
  ReconciliationConflict,
} from "./types";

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
    format_ps_phased: obs.formatPsPhased ?? null,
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
    };
  }

  const sortedSources = [...sources].sort((a, b) => sourceRank(b.assay) - sourceRank(a.assay));
  const primaryAssay = sortedSources[0].assay;
  const warnings: string[] = [];
  const conflicts: ReconciliationConflict[] = [];

  for (const s of sortedSources) {
    warnings.push(...s.warnings);
  }

  // Group observations by (gene + normalized site) for exact locus-level reconciliation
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

  // 1. Special compound-allele merge for UGT1A1 (*6 from one assay + *28 from another -> *6/*28 unphased)
  const ugtEntries = byGene.get("UGT1A1") || [];
  const hasStar6 = ugtEntries.find(
    (e) => !e.obs.isNegativeReport && normalizeSiteToken(e.obs.siteLabel).includes("*6"),
  );
  const hasStar28 = ugtEntries.find(
    (e) => !e.obs.isNegativeReport && normalizeSiteToken(e.obs.siteLabel).includes("*28"),
  );
  if (hasStar6 && hasStar28 && hasStar6.source.sourceId !== hasStar28.source.sourceId) {
    handledGenes.add("UGT1A1");
    const bestSrc =
      sourceRank(hasStar28.source.assay) >= sourceRank(hasStar6.source.assay)
        ? hasStar28.source
        : hasStar6.source;
    conflicts.push({
      canonicalKey: "UGT1A1:*6/*28",
      gene: "UGT1A1",
      kind: "COMPOUND_MERGED",
      detail: `Se fusionaron alelos complementarios entre fuentes (${hasStar6.source.label} *6 + ${hasStar28.source.label} *28) -> compuesto *6/*28 (fase cis/trans no resuelta entre ensayos).`,
    });
    resolvedVariants.push({
      gene: "UGT1A1",
      variant: "*6/*28",
      diplotype: "*6/*28",
      genotype: "*6/*28",
      is_negative_report: false,
      format_ps_phased: false,
      clinical_classification: "P_LP",
      assay_override: bestSrc.assay,
      assay_scope: "targeted_panel",
      source_label: `${hasStar6.source.label} + ${hasStar28.source.label}`,
    });
  }

  // 2. Locus-level reconciliation for all remaining loci
  for (const [locusKey, entries] of byLocus.entries()) {
    const geneUp = entries[0].obs.gene.toUpperCase();
    if (handledGenes.has(geneUp)) continue;

    // Sort entries by epistemic rank (CLIA first)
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
          detail: `${top.source.label} (${top.obs.assayScope}) refutó la llamada DTC en ${top.obs.gene} ${top.obs.siteLabel}.` +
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
  };
}
