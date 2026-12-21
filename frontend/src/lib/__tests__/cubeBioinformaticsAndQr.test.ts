import { describe, expect, it } from "vitest";
import {
  buildDiscreetIcsEvent,
  classifyDroppedFile,
  COMPLETE_EVIDENCE_VARIABLES,
  computeExactAlleleVaf,
  CORE_ANCESTRY_AIMS,
  decodeCube31QrPayload,
  encodeCube31QrPayload,
  evaluateDtcStrandBatch,
  evaluateVcfAlleles,
  evaluateVcfBuildGate,
  EVIDENCE_LEVEL_SUMMARIES,
  isCube31QrPayload,
  LocalAncestrySexAccumulator,
  matchesCyclicIndel,
  normalizeContig,
  parseClinicalReportText,
  parseDtcRawText,
  parseVcfText,
  reconcileEvidenceSources,
  redactClinicalPii,
  resolveFeatureEvidenceEntry,
} from "../cube";

describe("Cube v3.1 Portable Core — 9 Adversarial Bioinformatics & Safety Tests", () => {
  it("1. RefSeq contigs (NC_000010.11 / NC_012920.1 / NC_001807.4) & strict UNKNOWN build block", () => {
    const c10 = normalizeContig("NC_000010.11");
    expect(c10.canonical).toBe("10");
    expect(c10.inferredBuildFromAccession).toBe("GRCh38");

    const mtLegacy = normalizeContig("NC_001807.4");
    expect(mtLegacy.canonical).toBe("MT");
    expect(mtLegacy.mtKindFromAccession).toBe("LEGACY_YORUBAN_16571_BLOCKED");

    // VCF without ##contig / ##reference MUST BLOCK (never silently default to GRCh37!)
    const noHeader = evaluateVcfBuildGate(["##fileformat=VCFv4.2"], ["10", "MT"]);
    expect(noHeader.blocked).toBe(true);
    expect(noHeader.detectedBuild).toBe("UNKNOWN");

    // RefSeq contig infers GRCh38 automatically
    const refseqVcf = [
      "##fileformat=VCFv4.2",
      "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1",
      "NC_000010.11\t94781859\trs4244285\tG\tA\t99\tPASS\tDP=40\tGT:DP:GQ:AD\t0/1:40:99:20,20",
    ].join("\n");
    const parsed = parseVcfText(refseqVcf, "RefSeq VCF", { isCliaClinical: true });
    expect(parsed.detectedBuild).toBe("GRCh38");
    expect(parsed.observations.length).toBe(1);
    expect(parsed.observations[0].gene).toBe("CYP2C19");
    expect(parsed.observations[0].diplotype).toBe("*1/*2");
  });

  it("2. GRCh37 variant-only VCF emits REF-inversion warning for absent F5 rs6025 & CYP3A5 rs776746", () => {
    const grch37Vcf = [
      "##fileformat=VCFv4.2",
      "##contig=<ID=10,length=135534747>",
      "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1",
      "10\t96541616\trs4244285\tG\tA\t99\tPASS\t.\tGT:DP:GQ:AD\t1/1:35:99:0,35",
    ].join("\n");
    const res = parseVcfText(grch37Vcf, "GRCh37 Variant-Only");
    expect(res.detectedBuild).toBe("GRCh37");
    expect(res.warnings.some((w) => w.includes("GRCH37_REF_IS_VARIANT_UNVERIFIABLE") && w.includes("F5"))).toBe(true);
    expect(res.warnings.some((w) => w.includes("CYP3A5"))).toBe(true);
  });

  it("3. MNV spanning targetPos & unexpected ALT allele (UGT1A1*37 ATAT) NEVER fall into CONFIRMED_REF", () => {
    // UGT1A1*37 (insertion of ATAT instead of AT) -> UNEXPECTED_ALT_OR_COMPLEX, NEVER CONFIRMED_REF!
    const ugt37 = evaluateVcfAlleles({
      recordPos: 233760233,
      targetPos: 233760233,
      ref: "C",
      alts: ["CATAT"],
      gtIndices: [0, 1],
      isIndel: true,
      expectedIndelKind: "INS",
      expectedIndelMotif: "TA",
    });
    expect(ugt37.status).toBe("UNEXPECTED_ALT_OR_COMPLEX");
    expect(ugt37.unexpectedAlleles).toContain("CATAT");

    // MNV starting at targetPos - 1 covering CYP2C19*2 (G->A at offset 1)
    const mnv = evaluateVcfAlleles({
      recordPos: 94781858,
      targetPos: 94781859,
      ref: "CG",
      alts: ["CA"],
      gtIndices: [0, 1],
      isIndel: false,
      expectedNormalBase: "G",
      expectedVariantBase: "A",
    });
    expect(mnv.status).toBe("CONFIRMED_VARIANT");
    expect(mnv.variantCopies).toBe(1);
  });

  it("4. Cyclic tandem-repeat indels match across rotations (NUDT15*2/*6 GAGTCG vs GGAGTC, UGT1A1*28 AT vs TA)", () => {
    expect(matchesCyclicIndel("A", "AGAGTCG", "INS", "GGAGTC")).toBe(true);
    expect(matchesCyclicIndel("T", "TAT", "INS", "AT")).toBe(true);
    expect(matchesCyclicIndel("ATTATAA", "A", "DEL", "TATAAT")).toBe(true);

    // Exact VAF on multiallelic AD uses ONLY matched allele index
    expect(computeExactAlleleVaf([20, 5, 15], [2])).toBe(0.375);
  });

  it("5. Decomposed multiallelic VCF rows & duplicate GSA probes accumulate instead of overwriting", () => {
    const decomposedVcf = [
      "##fileformat=VCFv4.2",
      "##contig=<ID=10,length=133797422>",
      "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1",
      "10\t94781859\trs4244285\tG\tA\t99\tPASS\t.\tGT:DP:GQ:AD\t0/1:38:99:19,19",
      "10\t94781859\trs4244285\tG\tT\t99\tPASS\t.\tGT:DP:GQ:AD\t0/0:38:99:38,0",
    ].join("\n");
    const vcfRes = parseVcfText(decomposedVcf);
    expect(vcfRes.observations.length).toBe(1);
    expect(vcfRes.observations[0].isNegativeReport).toBe(false);
    expect(vcfRes.observations[0].diplotype).toBe("*1/*2");

    // Duplicate discordant GSA probes (GA vs GG) flag REPLICATE_PROBE_DISCORDANT
    const dtcDup = [
      "# tellmeGen GSA v3",
      "rsid\tchromosome\tposition\tgenotype",
      "rs4244285\t10\t96541616\tGA",
      "GSA-rs4244285\t10\t96541616\tGG",
      "rs429358\t19\t45411941\tCC",
    ].join("\n");
    const dtcRes = parseDtcRawText(dtcDup, "tellmeGen GSA v3");
    const c2c19 = dtcRes.observations.find((o) => o.gene === "CYP2C19");
    expect(c2c19?.qcFlags).toContain("REPLICATE_PROBE_DISCORDANT");
    expect(dtcRes.assay.manifest_custom_probes).toContain("APOE_rs429358");
  });

  it("6. Palindromic rare homozygote (DPYD rs67376798 AA) & mixed-strand detection block strand flips", () => {
    // Rare palindromic homozygote (AF 0.005) -> STRAND_FLIP_SUSPECTED_RARE_HOM
    const rareHom = evaluateDtcStrandBatch([
      { markerId: "dpyd_2846", normalPlus: "T", variantPlus: "A", observedAlleles: ["A", "A"], afPopMatched: 0.005 },
    ]);
    expect(rareHom.results["dpyd_2846"].strandStatus).toBe("STRAND_FLIP_SUSPECTED_RARE_HOM");

    // 1 inverted non-palindromic SNP triggers mixedStrandDetected and blocks palindromic SNP
    const mixed = evaluateDtcStrandBatch([
      { markerId: "cyp2c19_2", normalPlus: "G", variantPlus: "A", observedAlleles: ["C", "T"], afPopMatched: 0.15 },
      { markerId: "dpyd_hapb3", normalPlus: "G", variantPlus: "C", observedAlleles: ["G", "C"], afPopMatched: 0.02 },
    ]);
    expect(mixed.mixedStrandDetected).toBe(true);
    expect(mixed.results["dpyd_hapb3"].strandStatus).toBe("STRAND_AMBIGUOUS_BLOCKED");
  });

  it("7. GATK RGQ/PID/PGT, DRAGEN GQX, null DP/GQ QC guard & mtDNA DP<100 NUMT guard", () => {
    const clinicalVcf = [
      "##fileformat=VCFv4.2",
      "##contig=<ID=6,length=170805979>",
      "##contig=<ID=MT,length=16569>",
      "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1",
      "6\t18138997\trs1800460\tC\tT\t99\tPASS\tMQ=60\tGT:DP:GQX:PID:PGT\t0/1:35:95:18130687_T_C:0|1",
      "6\t18130687\trs1142345\tT\tC\t99\tPASS\tMQ=60\tGT:DP:RGQ\t0/1:.:.",
      "MT\t1555\trs267606617\tA\tG\t99\tPASS\t.\tGT:DP:GQ:AF\t1/1:45:99:0.99",
    ].join("\n");
    const res = parseVcfText(clinicalVcf, "GATK/DRAGEN VCF", { isCliaClinical: true });
    const tpmt3b = res.observations.find((o) => o.siteLabel === "*3B");
    const tpmt3c = res.observations.find((o) => o.siteLabel === "*3C");
    const mt = res.observations.find((o) => o.gene === "MT-RNR1");

    expect(tpmt3b?.phaseMethod).toBe("GATK_PID_PGT");
    expect(tpmt3b?.formatPsPhased).toBe(true);
    expect(tpmt3b?.gq).toBe(95);
    expect(tpmt3c?.qcFlags).toContain("QC_MISSING_DP_OR_GQ");
    expect(mt?.qcFlags).toContain("LOW_MTDNA_DEPTH_NUMT_RISK");
    expect(mt?.homoplasmicAlt).toBe(true);
  });

  it("8. Clinical Report Guard: tellmeGen PDF NEVER becomes CLIA, *2/*2 NEVER becomes NM, PII redacted, HLA & VUS extracted", () => {
    const dtcPdf = `
      Patient Name: Juan Perez
      RUT:
      12.345.678-9
      tellmeGen Health Report — Not for clinical/diagnostic use
      CYP2C19 *2/*2 (different from normal reference population)
      MTHFR C677T TT
    `;
    const redacted = redactClinicalPii(dtcPdf);
    expect(redacted).not.toContain("Juan Perez");
    expect(redacted).not.toContain("12.345.678-9");

    const parsedDtc = parseClinicalReportText(dtcPdf, "tellmeGen PDF", true);
    // Even if user checked CLIA checkbox, DTC signature forces DTC_OR_RESEARCH!
    expect(parsedDtc.assay.lab_grade).toBe("DTC_OR_RESEARCH");
    const c2c19 = parsedDtc.observations.find((o) => o.gene === "CYP2C19");
    expect(c2c19?.diplotype).toBe("*2/*2");
    expect(c2c19?.isNegativeReport).toBe(false);

    const cliaPdf = `
      Invitae CLIA Laboratory Report — Targeted Sanger single-site confirmation
      BRCA1 NM_007294.4:c.5266dupC Negative (not detected)
      PALB2 NM_024675.4:c.1234G>A Variant of Uncertain Significance (VUS)
      HLA-B*57:01/*44:02
    `;
    const parsedClia = parseClinicalReportText(cliaPdf, "Invitae CLIA");
    expect(parsedClia.assay.lab_grade).toBe("CLIA_CAP_CLINICAL");
    const brca = parsedClia.observations.find((o) => o.gene === "BRCA1");
    expect(brca?.assayScope).toBe("single_site_sanger");
    expect(brca?.isNegativeReport).toBe(true);
    const palb2 = parsedClia.observations.find((o) => o.gene === "PALB2");
    expect(palb2?.clinicalClassification).toBe("VUS");
    const hla = parsedClia.observations.find((o) => o.gene === "HLA-B*57:01");
    expect(hla?.isNegativeReport).toBe(false);
  });

  it("9. Locus-level multi-source reconciliation (Sanger 1-site FP refutation + UGT1A1 *6/*28 merge), WGS Unblocker, .ics & CUBE31 QR", () => {
    const dtc = parseDtcRawText(
      "rsid\tchromosome\tposition\tgenotype\nrs80357906\t17\t41209080\tI/I\nrs4148323\t2\t234669144\tGA",
      "tellmeGen Raw",
    );
    const sanger = parseClinicalReportText(
      "CLIA Targeted Sanger Confirmation\nBRCA1 NM_007294.4:c.5266dupC Negative\nUGT1A1 *1/*28",
      "Sanger + PGx CLIA",
    );
    const merged = reconcileEvidenceSources([dtc, sanger]);
    expect(merged.conflicts.some((c) => c.kind === "REFUTED_DTC_FP" && c.gene === "BRCA1")).toBe(true);
    expect(merged.conflicts.some((c) => c.kind === "COMPOUND_MERGED" && c.gene === "UGT1A1")).toBe(true);
    const brcaVar = merged.variants.find((v) => v.gene === "BRCA1");
    expect(brcaVar?.assay_scope).toBe("single_site_sanger");
    const ugtVar = merged.variants.find((v) => v.gene === "UGT1A1");
    expect(ugtVar?.diplotype).toBe("*6/*28");

    // WGS 50 GB Folder Unblocker
    const fastqHelp = classifyDroppedFile("Dante_WGS_R1.fastq.gz", 38_500_000_000);
    expect(fastqHelp.kind).toBe("WGS_ARCHIVE_UNBLOCKER");
    expect(fastqHelp.nextStep).toContain(".vcf.gz");

    // Offline CUBE31: QR codec round-trip (RFC 1950 zlib + base64url)
    const encoded = encodeCube31QrPayload({
      v: "3.1.0",
      kb: "d7915a9e9928",
      id: "SYNTH-01",
      anc: "SAS",
      emg: ["EMERGENCY:RYR1_TIVA_ONLY"],
      pgx: [{ g: "CYP2C19", st: "ACTIONABLE_C", t: 1, pv: "", b: "PGX:CYP2C19_PM", act: "Evitar clopidogrel" }],
      bld: ["CYP2D6"],
      vlt: ["APOE"],
      ovr: ["OVERRIDE_HBA1C_USE_OGTT_FRUCTOSAMINE"],
    });
    expect(isCube31QrPayload(encoded)).toBe(true);
    expect(encoded.length).toBeLessThanOrEqual(1800);
    const decoded = decodeCube31QrPayload(encoded);
    expect(decoded.v).toBe("3.1.0");
    expect(decoded.emg[0]).toBe("EMERGENCY:RYR1_TIVA_ONLY");
    expect(decoded.vlt).toContain("APOE");

    // Discreet 0% PHI .ics event
    const ics = buildDiscreetIcsEvent({
      description: "Revisión de reclasificación anual de variante",
      daysFromNow: 365,
    });
    expect(ics).toContain("BEGIN:VCALENDAR");
    expect(ics).toContain("SUMMARY:Control preventivo de salud");
  });

  it("10. Cube 5-Grade Evidence Hierarchy (Grado A->E), exact 84 ACMG SF v3.3 count & Feature-X dossier resolver", () => {
    // 5-Grade hierarchy completeness
    expect(EVIDENCE_LEVEL_SUMMARIES.map((s) => s.grade)).toEqual(["A", "B", "C", "D", "E"]);
    for (const item of COMPLETE_EVIDENCE_VARIABLES) {
      expect(item.characteristicDefinition.trim().length).toBeGreaterThan(20);
      expect(item.whyActionableDetail.trim().length).toBeGreaterThan(20);
      expect(item.whenNotActionable.trim().length).toBeGreaterThan(15);
      expect(item.inheritanceOrMechanism.trim().length).toBeGreaterThan(5);
      expect(["A", "B", "C", "D", "E"]).toContain(item.hierarchyGrade);
      expect(["APTO", "ORIENTATIVO", "CIEGO", "NO_REPETIR"]).toContain(item.techMatrix.dtc);
      expect(["APTO", "ORIENTATIVO", "CIEGO", "NO_REPETIR"]).toContain(item.techMatrix.wes);
      expect(["APTO", "ORIENTATIVO", "CIEGO", "NO_REPETIR"]).toContain(item.techMatrix.panel);
      expect(["APTO", "ORIENTATIVO", "CIEGO", "NO_REPETIR"]).toContain(item.techMatrix.wgs);
    }

    // Exact official 84 ACMG SF v3.3 genes in Grade A (PMID 40568962) & CDH1 separated into Grade C
    const acmgGradeACount = COMPLETE_EVIDENCE_VARIABLES.filter(
      (e) => e.category === "HEREDITARIO_ACMG" && e.hierarchyGrade === "A",
    ).reduce((acc, e) => acc + e.variableCount, 0);
    expect(acmgGradeACount).toBe(84);

    const abcd1 = resolveFeatureEvidenceEntry("ABCD1");
    expect(abcd1?.hierarchyGrade).toBe("A");
    const cyp27a1 = resolveFeatureEvidenceEntry("CYP27A1");
    expect(cyp27a1?.hierarchyGrade).toBe("A");
    const cdh1 = resolveFeatureEvidenceEntry("CDH1");
    expect(cdh1?.hierarchyGrade).toBe("C");

    // Resolver covers all 5 hierarchy grades + HLA prefix routing
    expect(resolveFeatureEvidenceEntry("CYP2C19")?.hierarchyGrade).toBe("A");
    expect(resolveFeatureEvidenceEntry("HLA-B*57:01")?.id).toBe("pgx_hla_b5701");
    expect(resolveFeatureEvidenceEntry("HLA-B*15:02")?.id).toBe("pgx_hla_skin");
    expect(resolveFeatureEvidenceEntry("HLA-DQ2")?.id).toBe("mod_hla_dq_celiac");
    expect(resolveFeatureEvidenceEntry("CAD")?.hierarchyGrade).toBe("B");
    expect(resolveFeatureEvidenceEntry("PROSTATE_BARCODE1")?.hierarchyGrade).toBe("B");
    expect(resolveFeatureEvidenceEntry("ATM")?.hierarchyGrade).toBe("C");
    expect(resolveFeatureEvidenceEntry("ABO")?.hierarchyGrade).toBe("D");
    expect(resolveFeatureEvidenceEntry("MTHFR")?.hierarchyGrade).toBe("E");
    expect(resolveFeatureEvidenceEntry("SLC6A4")?.hierarchyGrade).toBe("E");
  });

  it("11. Core v3.2 Forensic Bioinformatics Fixes (B-01..B-07, B-09, B-10, B-12)", () => {
    // B-01: DPYD c.557A>G at true GRCh38 97699474 (NOT benign rs2297595 at +61 bp 97699535!)
    // B-02: BRCA1 c.5266dupC on genomic + strand (43057062 T>TG) + alias rs397507246
    // B-03: APOL1 G2 at 36265995 AATAATT>A (NOT G1 at 36265988)
    // B-04: APOL1 p.N264K at 36265628 C>A
    // B-07: Multiallelic 1/2 UGT1A1 *28/*37 preserved + spanning deletion "*"
    // B-10: WES header + Cyrius caller detection
    // B-12: Haploid chrX GT=1 formatting
    const vcf38 = [
      "##fileformat=VCFv4.2",
      "##source=Illumina_DRAGEN_Exome_WES_Cyrius",
      "##contig=<ID=chr1,length=248956422>",
      "##contig=<ID=chr2,length=242193529>",
      "##contig=<ID=chr17,length=83257441>",
      "##contig=<ID=chr22,length=50818468>",
      "##contig=<ID=chrX,length=156040895>",
      "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tSAMPLE",
      // Benign rs2297595 at old buggy +61bp coord MUST NOT match DPYD c.557A>G!
      "chr1\t97699535\trs2297595\tT\tC\t99\tPASS\tMQ=60\tGT:DP:GQ\t0/1:40:99",
      // True DPYD c.557A>G
      "chr1\t97699474\trs115232898\tT\tC\t99\tPASS\tMQ=60\tGT:DP:GQ\t0/1:38:99",
      // True BRCA1 c.5266dupC (+ strand T>TG with alias rs397507246)
      "chr17\t43057062\trs397507246\tT\tTG\t99\tPASS\tMQ=60\tGT:DP:GQ\t0/1:42:99",
      // True APOL1 G2 (6bp deletion AATAATT>A) and p.N264K (36265628 C>A)
      "chr22\t36265995\trs143830837\tAATAATT\tA\t99\tPASS\tMQ=60\tGT:DP:GQ\t0/1:44:99",
      "chr22\t36265628\trs73885316\tC\tA\t99\tPASS\tMQ=60\tGT:DP:GQ\t0/1:45:99",
      // B-07: UGT1A1 1/2 compound het (*28 = CAT, *37 = CATAT unexpected allele!)
      "chr2\t233760233\trs3064744\tC\tCAT,CATAT\t99\tPASS\tMQ=60\tGT:DP:GQ\t1/2:40:99",
      // B-12: Haploid chrX G6PD A- hemizygous call GT=1 -> "T" (not "C/T")
      "chrX\t154536002\trs1050828\tC\tT\t99\tPASS\tMQ=60\tGT:DP:GQ\t1:32:99",
    ].join("\n");

    const parsed = parseVcfText(vcf38, "exome_test.vcf", { isCliaClinical: true });
    expect(parsed.assay.platform).toBe("WES");
    expect(parsed.assay.specialized_callers).toContain("CYP2D6_CALLER");

    const dpydObs = parsed.observations.filter((o) => o.gene === "DPYD");
    expect(dpydObs).toHaveLength(1);
    expect(dpydObs[0].siteLabel).toBe("c.557A>G");
    expect(dpydObs[0].isNegativeReport).toBe(false);

    const brca1 = parsed.observations.find((o) => o.gene === "BRCA1");
    expect(brca1?.isNegativeReport).toBe(false);
    expect(brca1?.siteLabel).toBe("c.5266dupC");

    const apol1G2 = parsed.observations.find((o) => o.gene === "APOL1" && o.siteLabel === "G2");
    const apol1N264K = parsed.observations.find((o) => o.gene === "APOL1" && o.siteLabel === "p.N264K");
    expect(apol1G2?.isNegativeReport).toBe(false);
    expect(apol1N264K?.isNegativeReport).toBe(false);

    const ugt = parsed.observations.find((o) => o.gene === "UGT1A1");
    expect(ugt?.qcFlags.some((f) => f.includes("UNEXPECTED_ALT"))).toBe(true);

    const g6pd = parsed.observations.find((o) => o.gene === "G6PD");
    expect(g6pd?.genotype).toBe("T");

    // B-07 spanning deletion "*"
    const spanEval = evaluateVcfAlleles({
      recordPos: 100,
      targetPos: 100,
      ref: "C",
      alts: ["T", "*"],
      gtIndices: [0, 2],
      isIndel: false,
      expectedNormalBase: "C",
      expectedVariantBase: "T",
    });
    expect(spanEval.unexpectedAlleles).toContain("SPANNING_DELETION");
    expect(spanEval.status).toBe("UNEXPECTED_ALT_OR_COMPLEX");

    // B-06: gVCF INFO/END 0/0 block covering GRCh37 F5 Leiden (REF=T is variant!)
    const gvcf37 = [
      "##fileformat=VCFv4.2",
      "##contig=<ID=1,length=249250621>",
      "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tSAMPLE",
      "1\t169519000\t.\tA\t<NON_REF>\t.\tPASS\tEND=169519100\tGT:MIN_DP:RGQ\t0/0:32:99",
    ].join("\n");
    const parsedGvcf = parseVcfText(gvcf37, "sample.g.vcf", { isCliaClinical: true });
    const f5 = parsedGvcf.observations.find((o) => o.gene === "F5");
    expect(f5?.isNegativeReport).toBe(false);
    expect(f5?.genotype).toBe("T/T");
    expect(f5?.qcFlags).toContain("GVCF_END_REF_BLOCK_EVALUATED");

    // B-03 DTC DEL polarity (I/I = normal omitted, D/D = variant emitted) + B-05 DPYD HapB3 rare palindromic block (<0.05) + B-12 MyHeritage quoted CSV + LCT autosomal dominant
    const myHeritageNormalCsv = [
      'RSID,CHROMOSOME,POSITION,RESULT',
      '"rs71785313","22","36662041","II"', // APOL1 G2 normal (insertion present = 0 del copies -> NOT emitted as variant!)
      '"rs75017182","1","98039419","CC"', // DPYD HapB3 rare palindromic homozygote -> MUST BLOCK
      '"rs4988235","2","136608646","AG"', // LCT -13910 het -> autosomal dominant lactase persistent -> NOT emitted as non-persistent!
    ].join("\n");
    const dtcNormal = parseDtcRawText(myHeritageNormalCsv, "myheritage_normal.csv");
    expect(dtcNormal.observations.find((o) => o.gene === "APOL1" && o.siteLabel === "G2")).toBeUndefined();
    const dtcHapB3 = dtcNormal.observations.find((o) => o.gene === "DPYD" && o.siteLabel === "HapB3");
    expect(dtcHapB3?.strandStatus).toBe("STRAND_FLIP_SUSPECTED_RARE_HOM");
    expect(dtcNormal.observations.find((o) => o.gene === "LCT")).toBeUndefined();

    // Now confirm positive DEL polarity (DD) on APOL1 G2 and homozygous non-persistent (GG) on LCT ARE emitted!
    const myHeritageVarCsv = [
      'RSID,CHROMOSOME,POSITION,RESULT',
      '"rs71785313","22","36662041","DD"',
      '"rs4988235","2","136608646","GG"',
    ].join("\n");
    const dtcVar = parseDtcRawText(myHeritageVarCsv, "myheritage_var.csv");
    const dtcG2Pos = dtcVar.observations.find((o) => o.gene === "APOL1" && o.siteLabel === "G2");
    expect(dtcG2Pos?.isNegativeReport).toBe(false);
    const dtcLctPos = dtcVar.observations.find((o) => o.gene === "LCT");
    expect(dtcLctPos?.isNegativeReport).toBe(false);

    // B-05 Illumina A/B allele coding rejection
    const abVerdict = evaluateDtcStrandBatch([
      { markerId: "ab_test", normalPlus: "G", variantPlus: "A", observedAlleles: ["A", "B"], afPopMatched: 0.15 },
    ]);
    expect(abVerdict.results["ab_test"].qcFlag).toBe("ILLUMINA_AB_CODING_BLOCKED");
    expect(abVerdict.results["ab_test"].strandStatus).toBe("STRAND_AMBIGUOUS_BLOCKED");
  });

  it("12. Core v3.2 B-08 QC Propagation & B-11 Same-Source Unphased vs Shared-PS Phased Double-Het Aggregation", () => {
    const vcfUnphased = [
      "##fileformat=VCFv4.2",
      "##contig=<ID=chr6,length=170805979>",
      "##contig=<ID=chr12,length=133275309>",
      "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tSAMPLE",
      // TPMT *3B + *3C in the SAME VCF without shared PS -> MUST aggregate with format_ps_phased=false!
      "chr6\t18138997\trs1800460\tC\tT\t99\tPASS\tMQ=60\tGT:DP:GQ\t0/1:38:99",
      "chr6\t18130687\trs1142345\tT\tC\t99\tPASS\tMQ=60\tGT:DP:GQ\t0/1:41:99",
      // Low MQ + FAIL filter on SLCO1B1 -> MUST propagate mq & filter_pass=false!
      "chr12\t21178615\trs4149056\tT\tC\t30\tLowQual\tMQ=24\tGT:DP:GQ\t0/1:18:45",
    ].join("\n");
    const srcUnphased = parseVcfText(vcfUnphased, "unphased.vcf", { isCliaClinical: true });
    const recUnphased = reconcileEvidenceSources([srcUnphased]);
    const tpmtUn = recUnphased.variants.find((v) => v.gene === "TPMT");
    expect(tpmtUn?.diplotype).toContain("*3B");
    expect(tpmtUn?.diplotype).toContain("*3C");
    expect(tpmtUn?.format_ps_phased).toBe(false);

    const slco = recUnphased.variants.find((v) => v.gene === "SLCO1B1");
    expect(slco?.filter_pass).toBe(false);
    expect(slco?.mq).toBe(24);
    expect(slco?.qc_flags).toContain("VCF_FILTER_NON_PASS");

    // Now SAME two TPMT variants with shared physical phase block PS=18130000 -> format_ps_phased=true!
    const vcfPhased = [
      "##fileformat=VCFv4.2",
      "##contig=<ID=chr6,length=170805979>",
      "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tSAMPLE",
      "chr6\t18138997\trs1800460\tC\tT\t99\tPASS\tMQ=60\tGT:DP:GQ:PS\t0|1:38:99:18130000",
      "chr6\t18130687\trs1142345\tT\tC\t99\tPASS\tMQ=60\tGT:DP:GQ:PS\t0|1:41:99:18130000",
    ].join("\n");
    const recPhased = reconcileEvidenceSources([parseVcfText(vcfPhased, "phased.vcf", { isCliaClinical: true })]);
    const tpmtPh = recPhased.variants.find((v) => v.gene === "TPMT");
    expect(tpmtPh?.format_ps_phased).toBe(true);
  });

  it("13. Local 0%-PHI EM Ancestry (42 AIMs) & Chromosomal Sex (46,XX / 46,XY) + Variant-Only VCF Safeguard", () => {
    const buildSyntheticDtc = (pop: "EUR" | "AFR" | "EAS", sex: "F" | "M") => {
      const lines = ["# rsid\tchromosome\tposition\tgenotype"];
      for (const aim of CORE_ANCESTRY_AIMS) {
        const p = aim.af[pop];
        // Deterministic expected genotype from population allele frequency
        const gt = p >= 0.72 ? `${aim.altPlus}${aim.altPlus}` : p <= 0.28 ? `${aim.refPlus}${aim.refPlus}` : `${aim.refPlus}${aim.altPlus}`;
        lines.push(`${aim.rsid}\t${aim.chr}\t${aim.pos37}\t${gt}`);
      }
      // Synthetic non-PAR chrX SNPs (pos 10_000_000..12_000_000) & chrY SNPs
      for (let i = 0; i < 60; i++) {
        const pos = 10_000_000 + i * 1000;
        const gt = sex === "F" ? (i % 3 === 0 ? "AG" : "AA") : "AA";
        lines.push(`rsX${i}\tX\t${pos}\t${gt}`);
      }
      if (sex === "M") {
        for (let i = 0; i < 25; i++) {
          lines.push(`rsY${i}\tY\t${5_000_000 + i * 1000}\tG`);
        }
      }
      return lines.join("\n");
    };

    const eurFemale = parseDtcRawText(buildSyntheticDtc("EUR", "F"), "eur_xx.txt");
    expect(eurFemale.inferredAncestry?.confidence).not.toBe("INSUFICIENTE");
    expect(eurFemale.inferredAncestry?.dominant).toBe("EUR");
    expect(eurFemale.inferredAncestry?.weights.EUR).toBeGreaterThan(0.75);
    expect(eurFemale.inferredSex?.inferredSex).toBe("F");
    expect(eurFemale.inferredSex?.chromosomalLabel).toContain("46,XX");

    const afrMale = parseDtcRawText(buildSyntheticDtc("AFR", "M"), "afr_xy.txt");
    expect(afrMale.inferredAncestry?.confidence).not.toBe("INSUFICIENTE");
    expect(afrMale.inferredAncestry?.dominant).toBe("AFR");
    expect(afrMale.inferredAncestry?.weights.AFR).toBeGreaterThan(0.75);
    expect(afrMale.inferredSex?.inferredSex).toBe("M");
    expect(afrMale.inferredSex?.chromosomalLabel).toContain("46,XY");

    const easFemale = parseDtcRawText(buildSyntheticDtc("EAS", "F"), "eas_xx.txt");
    expect(easFemale.inferredAncestry?.dominant).toBe("EAS");

    // Variant-only VCF safeguard: feeding only 1/1 ALT lines (0/0 absent) MUST refuse ancestry inference (anti-AFR/EAS bias!)
    const varOnlyAcc = new LocalAncestrySexAccumulator();
    for (const aim of CORE_ANCESTRY_AIMS.slice(0, 20)) {
      varOnlyAcc.feedVcfLine(
        `chr${aim.chr}\t${aim.pos38}\t${aim.rsid}\t${aim.refPlus}\t${aim.altPlus}\t99\tPASS\t.\tGT:DP\t1/1:30`,
      );
    }
    const biasedRes = varOnlyAcc.finalizeAncestry();
    expect(biasedRes.confidence).toBe("INSUFICIENTE");
    expect(biasedRes.plainSummary.toLowerCase()).toContain("0/0");
  });
});
