import { describe, expect, it } from "vitest";
import {
  buildDiscreetIcsEvent,
  classifyDroppedFile,
  computeExactAlleleVaf,
  decodeCube31QrPayload,
  encodeCube31QrPayload,
  evaluateDtcStrandBatch,
  evaluateVcfAlleles,
  evaluateVcfBuildGate,
  isCube31QrPayload,
  matchesCyclicIndel,
  normalizeContig,
  parseClinicalReportText,
  parseDtcRawText,
  parseVcfText,
  reconcileEvidenceSources,
  redactClinicalPii,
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
});
