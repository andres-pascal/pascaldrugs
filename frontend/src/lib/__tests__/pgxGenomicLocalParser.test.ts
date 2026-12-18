import { describe, expect, it } from "vitest";
import { gzipSync, strToU8, zipSync } from "fflate";
import { parseRawGenomicBlob, toExploratoryGenotypes } from "../pgxGenomicCore";
import { sniffIsRawGenomicFile } from "../pgxReportParser";
import {
  stripExploratoryGenotypesFromProfile,
} from "../durableStore";
import {
  decodeCaseHash,
  encodeCaseHashSync,
  type CaseSnapshotState,
} from "../caseCodec";
import type { PatientProfileInput } from "../types";

function makeBlob(text: string): Blob {
  return new Blob([strToU8(text)], { type: "text/plain" });
}

describe("pgxGenomicCore — DTC Arrays (tellmeGen, 23andMe, AncestryDNA, MyHeritage)", () => {
  it("parses tellmeGen CSV inside a real ZIP archive via O(1) Central Directory streaming", async () => {
    const csv = [
      "# tellmeGen raw genomic export (GRCh37)",
      "rsid,chromosome,position,genotype",
      "rs4244285,10,96541616,AA", // CYP2C19 *2/*2 -> PM
      "rs12248560,10,96521657,CC", // CYP2C19 *17 ref
      "rs9923231,16,31107689,TT", // VKORC1 -1639 A/A (minus strand -> T on +) -> HIGH
      "rs4149056,12,21331549,TC", // SLCO1B1 c.521T/C -> IM
      "rs3892097,22,42524947,CC", // CYP2D6 *4 ref -> MUST STILL BE NOT EVALUABLE (CNV invisible!)
      "rs2395029,6,31431780,TT", // HLA-B*57:01 tag negative -> MUST NEVER EMIT NEG!
    ].join("\n");

    const zipBytes = zipSync({
      "tellmegen_raw_data.csv": strToU8(csv),
      "README.txt": strToU8("ignore me"),
    });
    const zipBlob = new Blob([zipBytes as unknown as BlobPart], { type: "application/zip" });

    const res = await parseRawGenomicBlob(zipBlob, "tellmeGen_export.zip");
    expect(res.containerKind).toBe("zip");
    expect(res.detectedProvider).toBe("tellmegen");
    expect(res.assayModality).toBe("dtc_genotyping_array");
    expect(res.detectedBuild).toBe("GRCh37");

    const cyp2c19 = res.findings.find((f) => f.gene === "CYP2C19");
    expect(cyp2c19?.phenotype).toBe("PM");
    expect(cyp2c19?.diplotype).toBe("*2/*2");
    expect(cyp2c19?.selectable).toBe(true);

    const vkorc1 = res.findings.find((f) => f.gene === "VKORC1");
    expect(vkorc1?.phenotype).toBe("HIGH");
    expect(vkorc1?.diplotype).toBe("A/A");

    const slco = res.findings.find((f) => f.gene === "SLCO1B1");
    expect(slco?.phenotype).toBe("IM");

    // Guardrail 3: CYP2D6 MUST NEVER confirm NM/UM from raw array
    const cyp2d6 = res.findings.find((f) => f.gene === "CYP2D6");
    expect(cyp2d6?.phenotype).toBeNull();
    expect(cyp2d6?.selectable).toBe(false);
    expect(cyp2d6?.confidenceBadge).toBe("not_evaluable");

    // Guardrail 2: HLA-B*57:01 tag negative MUST NEVER emit NEG!
    const hla57 = res.findings.find((f) => f.gene === "HLA-B*57:01");
    expect(hla57?.phenotype).toBeNull();
    expect(hla57?.selectable).toBe(false);

    // Output strictly Lane 2 exploratory
    const exported = toExploratoryGenotypes(res.findings, res.assayModality);
    expect(exported.length).toBeGreaterThanOrEqual(3);
    for (const g of exported) {
      expect(g.evidence_status).toBe("exploratory_raw_unconfirmed");
      expect(g.assay_modality).toBe("dtc_genotyping_array");
      expect(g.source_context).toBe("dtc_raw_array");
    }
  });

  it("parses AncestryDNA 5-column format (chr 23->X, 26->MT) and MyHeritage quoted CSV", async () => {
    const ancestry = [
      "#AncestryDNA raw data download",
      "rsid\tchromosome\tposition\tallele1\tallele2",
      "rs1050828\t23\t153764217\tT\tT", // G6PD A- (X chr = 23)
      "rs267606617\t26\t1555\tG\tG", // MT-RNR1 m.1555A>G (MT = 26)
      "rs2395029\t6\t31431780\tT\tG", // HLA-B*57:01 positive tag alert
    ].join("\n");

    const resA = await parseRawGenomicBlob(makeBlob(ancestry), "AncestryDNA.txt");
    expect(resA.detectedProvider).toBe("ancestrydna");
    expect(resA.findings.find((f) => f.gene === "G6PD")?.phenotype).toBe("PM");
    expect(resA.findings.find((f) => f.gene === "MT-RNR1")?.phenotype).toBe("POS");
    const hlaPos = resA.findings.find((f) => f.gene === "HLA-B*57:01");
    expect(hlaPos?.phenotype).toBe("POS");
    expect(hlaPos?.confidenceBadge).toBe("tag_only");

    const myHeritage = [
      "##fileformat=MyHeritage",
      "RSID,CHROMOSOME,POSITION,RESULT",
      '"rs2231142","4","89052323","TT"', // ABCG2 c.421A/A -> PM
    ].join("\n");
    const resM = await parseRawGenomicBlob(makeBlob(myHeritage), "MyHeritage_raw_dna_data.csv");
    expect(resM.detectedProvider).toBe("myheritage");
    expect(resM.findings.find((f) => f.gene === "ABCG2")?.phenotype).toBe("PM");
  });

  it("auto-sniffs generic-named tellmeGen semicolon/tab raw DNA files regardless of filename and parses semicolon CSV", async () => {
    const semiCsv = [
      "rsid;chromosome;position;genotype",
      "rs4244285;10;96541616;GA",
      "rs4149056;12;21331549;CC",
    ].join("\n");
    const genericFile = new File([semiCsv], "mi_resultado_adn.txt", { type: "text/plain" });
    expect(await sniffIsRawGenomicFile(genericFile)).toBe(true);

    const res = await parseRawGenomicBlob(genericFile, "mi_resultado_adn.txt");
    expect(res.detectedProvider).toBe("tellmegen");
    expect(res.findings.find((f) => f.gene === "CYP2C19")?.phenotype).toBe("IM");
    expect(res.findings.find((f) => f.gene === "SLCO1B1")?.phenotype).toBe("PM");
  });

  it("blocks palindromic SNPs when global strand inversion is detected on DTC array", async () => {
    const invertedDtc = [
      "rsid,chromosome,position,genotype",
      "rs4244285,10,96541616,CC", // Expected G/A -> inverted C!
      "rs1799853,10,96702047,GG", // Expected C/T -> inverted G!
      "rs4149056,12,21331549,AA", // Expected T/C -> inverted A!
      "rs67376798,1,97547947,AA", // DPYD palindromic T/A -> MUST BE STRAND_BLOCKED!
    ].join("\n");

    const res = await parseRawGenomicBlob(makeBlob(invertedDtc), "custom_chip.csv");
    expect(res.strandInversionDetected).toBe(true);
    const dpydSite = res.allSiteDetails.find((s) => s.rsid === "rs67376798");
    expect(dpydSite?.status).toBe("STRAND_BLOCKED");
    expect(res.findings.find((f) => f.gene === "DPYD" && f.isPositiveSignal)).toBeUndefined();
  });
});

describe("pgxGenomicCore — WES/WGS VCF & Multi-Block BGZF gVCF + Guardrails", () => {
  it("handles real multi-member BGZF .vcf.gz, GRCh37 REF inversions (CYP3A5*3 & F5 Leiden), and gVCF MIN_DP QC", async () => {
    const vcfPart1 = [
      "##fileformat=VCFv4.2",
      "##ALT=<ID=NON_REF,Description=\"Ref block\">",
      "##INFO=<ID=END,Number=1,Type=Integer,Description=\"End\">",
      "##contig=<ID=1,length=249250621>",
      "##contig=<ID=7,length=159138663>",
      "##contig=<ID=10,length=135534747>",
      "##contig=<ID=MT,length=16569>",
      "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tSAMPLE1",
      // GRCh37 F5 rs6025 (REF=T is Leiden!): 0/0 gVCF block with MIN_DP=25 -> homozygous Leiden!
      "1\t169519000\t.\tA\t<NON_REF>\t.\tPASS\tEND=169519100\tGT:GQ:MIN_DP\t0/0:40:25",
      // GRCh37 CYP3A5 rs776746 (REF=C is *3, ALT=T is *1!): 1/1 -> functional *1/*1 expresser!
      "7\t99270539\trs776746\tC\tT\t99\tPASS\t.\tGT:DP:GQ\t1/1:30:45",
    ].join("\n") + "\n";

    const vcfPart2 = [
      // gVCF low-quality block (MIN_DP=0, GQ=0) over CYP2C19*2 -> MUST NOT mark CONFIRMED_REF!
      "10\t96541600\t.\tG\t<NON_REF>\t.\tPASS\tEND=96541700\tGT:GQ:MIN_DP\t0/0:0:0",
      // MT-RNR1 heteroplasmy (VAF 12%, 6 alt reads out of 50)
      "MT\t1555\t.\tA\tG\t60\tPASS\t.\tGT:DP:GQ:AD\t0/0:50:40:44,6",
    ].join("\n") + "\n";

    // Concatenate two independent gzip members (simulating clinical BGZF multi-block!)
    const gz1 = gzipSync(strToU8(vcfPart1));
    const gz2 = gzipSync(strToU8(vcfPart2));
    const combined = new Uint8Array(gz1.length + gz2.length);
    combined.set(gz1, 0);
    combined.set(gz2, gz1.length);

    const res = await parseRawGenomicBlob(
      new Blob([combined], { type: "application/gzip" }),
      "clinical_wgs.g.vcf.gz",
    );
    expect(res.detectedBuild).toBe("GRCh37");
    expect(res.buildConfidence).toBe("contig_exact");
    expect(res.isGvcf).toBe(true);
    expect(res.mtGenomeKind).toBe("rcrs_16569");

    // F5 homozygous Leiden detected on GRCh37 0/0 gVCF block!
    const f5 = res.findings.find((f) => f.gene === "F5");
    expect(f5?.phenotype).toBe("POS");
    expect(f5?.diplotype).toBe("Leiden/Leiden");

    // CYP3A5 functional expresser (*1/*1) detected on GRCh37 1/1 (C->T)!
    const cyp3a5 = res.findings.find((f) => f.gene === "CYP3A5");
    expect(cyp3a5?.phenotype).toBe("NM");

    // Low-depth gVCF block MUST be LOW_QUAL_FILTERED, NEVER CONFIRMED_REF
    const cyp2c19Site = res.allSiteDetails.find((s) => s.rsid === "rs4244285");
    expect(cyp2c19Site?.status).toBe("LOW_QUAL_FILTERED");

    // MT-RNR1 heteroplasmy detected!
    expect(res.findings.find((f) => f.gene === "MT-RNR1")?.phenotype).toBe("POS");
  });

  it("distinguishes unphased TPMT double-het (conservative PM + phasingAmbiguous) from phased cis *1/*3A (IM)", async () => {
    const unphasedVcf = [
      "##fileformat=VCFv4.2",
      "##contig=<ID=chr6,length=170805979>",
      "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1",
      "chr6\t18138997\trs1800460\tC\tT\t99\tPASS\t.\tGT:DP:GQ\t0/1:30:40",
      "chr6\t18130687\trs1142345\tT\tC\t99\tPASS\t.\tGT:DP:GQ\t0/1:32:45",
    ].join("\n");
    const rUnphased = await parseRawGenomicBlob(makeBlob(unphasedVcf), "wes_sample.vcf");
    const tpmtU = rUnphased.findings.find((f) => f.gene === "TPMT");
    expect(tpmtU?.phasingAmbiguous).toBe(true);
    expect(tpmtU?.phenotype).toBe("PM"); // Conservative warning until cis/trans resolved!

    const phasedCisVcf = [
      "##fileformat=VCFv4.2",
      "##contig=<ID=chr6,length=170805979>",
      "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1",
      "chr6\t18138997\trs1800460\tC\tT\t99\tPASS\t.\tGT:DP:GQ:PS\t1|0:30:40:18130000",
      "chr6\t18130687\trs1142345\tT\tC\t99\tPASS\t.\tGT:DP:GQ:PS\t1|0:32:45:18130000",
    ].join("\n");
    const rPhased = await parseRawGenomicBlob(makeBlob(phasedCisVcf), "wgs_phased.vcf");
    const tpmtP = rPhased.findings.find((f) => f.gene === "TPMT");
    expect(tpmtP?.phasingAmbiguous).toBe(false);
    expect(tpmtP?.phenotype).toBe("IM");
    expect(tpmtP?.diplotype).toBe("*1/*3A");
  });

  it("pauses on multi-sample VCF with anonymized labels (ZERO SAMPLE_ID PII) and blocks legacy chrM 16571 bp & .fastq/.bam", async () => {
    const multiVcf = [
      "##fileformat=VCFv4.2",
      "##contig=<ID=chrM,length=16571>",
      "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tJUAN_PEREZ_RUT_12345678\tMARIA_SILVA_NHC_999",
      "chrM\t1555\t.\tA\tG\t99\tPASS\t.\tGT:DP:GQ\t1:40:40\t0:40:40",
    ].join("\n");

    const pauseRes = await parseRawGenomicBlob(makeBlob(multiVcf), "hospital_trio.vcf");
    expect(pauseRes.needsSampleSelection).toBe(true);
    expect(pauseRes.sampleCount).toBe(2);
    expect(JSON.stringify(pauseRes.anonymizedSampleLabels)).not.toContain("JUAN_PEREZ");
    expect(JSON.stringify(pauseRes.anonymizedSampleLabels)).not.toContain("MARIA_SILVA");

    // Re-running with selectedSampleIndex=0 MUST block MT-RNR1 because chrM is legacy 16571 bp!
    const selectedRes = await parseRawGenomicBlob(makeBlob(multiVcf), "hospital_trio.vcf", {
      selectedSampleIndex: 0,
    });
    expect(selectedRes.mtGenomeKind).toBe("legacy_16571_blocked");
    expect(selectedRes.findings.find((f) => f.gene === "MT-RNR1")).toBeUndefined();

    // Forbidden alignment formats strictly rejected
    await expect(parseRawGenomicBlob(makeBlob("@SEQ_ID\nACGT"), "patient.fastq")).rejects.toThrow();
    await expect(parseRawGenomicBlob(makeBlob("BAM"), "patient.bam")).rejects.toThrow();
  });
});

describe("RAM-Only Privacy Lock (durableStore + caseCodec)", () => {
  it("strips Lane 2 exploratory raw genotypes from disk persistence and QR #case= payload.gn while preserving pl.pg modality", async () => {
    const profile: PatientProfileInput = {
      age_band: "40-64",
      country_iso2: "CL",
      sex: "unspecified",
      pregnant: false,
      lactating: false,
      renal_status: "normal",
      hepatic_status: "normal",
      treatment_duration: "chronic",
      exposures: [],
      allergies: [],
      excipient_intolerances: [],
      is_frail_older_adult: false,
      known_genotypes: [
        {
          gene: "CYP2C19",
          phenotype: "PM",
          diplotype: "*2/*2",
          source_context: "dtc_raw_array",
          assay_modality: "dtc_genotyping_array",
          evidence_status: "exploratory_raw_unconfirmed",
        },
        {
          gene: "SLCO1B1",
          phenotype: "IM",
          diplotype: "*1/*5",
          source_context: "lab_report_uploaded",
          assay_modality: "validated_pgx_report",
          evidence_status: "clinical_confirmed",
        },
      ],
    };

    // 1. durableStore MUST strip Lane 2 raw entry before any localStorage / IndexedDB write
    const stripped = stripExploratoryGenotypesFromProfile(profile);
    expect(stripped.known_genotypes.map((g) => g.gene)).toEqual(["SLCO1B1"]);

    // 2. caseCodec MUST NEVER include Lane 2 raw entry in payload.gn (even without an agreedPlan!)
    const stateNoPlan: CaseSnapshotState = {
      medications: ["Clopidogrel"],
      chronicMedications: ["Clopidogrel"],
      purposes: {},
      doses: {},
      profile,
      careContext: { observed_symptoms: [], adherence_barriers: [], dinner_style: "latam" },
      agreedPlan: null,
    };
    const hashNoPlan = encodeCaseHashSync(stateNoPlan);
    const decNoPlan = await decodeCaseHash(`#case=${hashNoPlan}`);
    expect(decNoPlan?.state.profile.known_genotypes.map((g) => g.gene)).toEqual(["SLCO1B1"]);

    // 3. AgreedPlan pl.pg round-trip MUST preserve confirm_exploratory_lab & modality tag cleanly!
    const stateWithPlan: CaseSnapshotState = {
      ...stateNoPlan,
      agreedPlan: {
        decisions: [],
        follow_up_labs: ["Test farmacogenético clínico confirmatorio CYP2C19"],
        clinician_note_es: "",
        created_date_iso: "2026-12-18",
        pgx_adjustments: [
          {
            id: "pgx_const_clopidogrel_CYP2C19",
            gene: "CYP2C19",
            phenotype: "PM",
            diplotype: "*2/*2",
            source_context: "dtc_raw_array",
            evidence_status: "exploratory_raw_unconfirmed",
            assay_modality: "dtc_genotyping_array",
            target_drug_en: "clopidogrel",
            target_drug_es: "Clopidogrel",
            action: "confirm_exploratory_lab",
            evidence_basis_es: "Datos crudos SIN CONFIRMAR · CPIC Nivel A",
            summary_es: "Solicitar test PGx clínico confirmatorio CYP2C19",
          },
        ],
      },
    };
    const hashPlan = encodeCaseHashSync(stateWithPlan);
    expect(hashPlan.length).toBeLessThan(900);
    const decPlan = await decodeCaseHash(`#case=${hashPlan}`);
    const pgAdj = decPlan?.state.agreedPlan?.pgx_adjustments?.[0];
    expect(pgAdj?.action).toBe("confirm_exploratory_lab");
    expect(pgAdj?.evidence_status).toBe("exploratory_raw_unconfirmed");
    expect(pgAdj?.assay_modality).toBe("dtc_genotyping_array");
  });

  it("emits CYP4F2*3 as RM (matching backend schema) and propagates safe boolean QC flags without numeric DP/GQ/VAF", async () => {
    const dtc = [
      "# tellmeGen raw data",
      "rsid,chromosome,position,genotype",
      "rs2108622,19,15990431,TT", // CYP4F2*3 homozygote -> MUST emit RM!
      "rs9263726,6,31120497,AG", // HLA-B*58:01 tag SNP -> used_proxy_tag=true
      "rs3918290,1,97915614,CT", // DPYD*2A on DTC -> rare_or_indel_dtc=true
    ].join("\n");
    const res = await parseRawGenomicBlob(makeBlob(dtc), "tellmegen_qc.csv");
    const cyp4f2 = res.findings.find((f) => f.gene === "CYP4F2");
    expect(cyp4f2?.phenotype).toBe("RM");

    const genos = toExploratoryGenotypes(res.findings, res.assayModality);
    const g4f2 = genos.find((g) => g.gene === "CYP4F2");
    expect(g4f2?.phenotype).toBe("RM");
    const gHla = genos.find((g) => g.gene === "HLA-B*58:01");
    expect(gHla?.used_proxy_tag).toBe(true);
    const gDpyd = genos.find((g) => g.gene === "DPYD");
    expect(gDpyd?.rare_or_indel_dtc).toBe(true);
    // Strict Non-IVDR lock: never serialize raw numeric sequencing metrics on KnownGenotypeInput
    for (const g of genos) {
      expect("read_depth_dp" in g).toBe(false);
      expect("genotype_quality_gq" in g).toBe(false);
      expect("vaf" in g).toBe(false);
    }
  });

  it("round-trips renal/hepatic unspecified, pl.pg certainty_band and strips patient_verbal from payload.gn in QR", async () => {
    const state: CaseSnapshotState = {
      medications: ["Alopurinol", "Metformina"],
      chronicMedications: ["Metformina"],
      purposes: {},
      doses: {},
      profile: {
        age_band: "65-79",
        country_iso2: "CL",
        sex: "unspecified",
        pregnant: false,
        lactating: false,
        pregnant_or_lactating: false,
        renal_status: "unspecified",
        hepatic_status: "unspecified",
        treatment_duration: "chronic",
        exposures: [],
        allergies: [],
        known_genotypes: [
          {
            gene: "HLA-B*58:01",
            phenotype: "NEG",
            source_context: "patient_verbal",
            assay_modality: "verbal_or_unknown",
            evidence_status: "exploratory_raw_unconfirmed",
          },
        ],
      },
      careContext: { observed_symptoms: [], adherence_barriers: [], dinner_style: "latam" },
      agreedPlan: {
        decisions: [],
        follow_up_labs: ["Confirmatorio HLA-B*58:01: Tipificación HLA-B*58:01 de alta resolución (4 dígitos)"],
        clinician_note_es: "",
        follow_up_days: 7,
        created_date_iso: "2026-12-18",
        include_genotypes_in_qr: true,
        pgx_adjustments: [
          {
            id: "pgx_const_allopurinol_HLA-B*58:01",
            gene: "HLA-B*58:01",
            phenotype: "POS",
            diplotype: "Tag SNP (+)",
            source_context: "dtc_raw_array",
            evidence_status: "exploratory_raw_unconfirmed",
            assay_modality: "dtc_genotyping_array",
            certainty_band: "low_exploratory_marker",
            target_drug_en: "allopurinol",
            target_drug_es: "Alopurinol",
            action: "confirm_exploratory_lab",
            evidence_basis_es: "Datos crudos SIN CONFIRMAR · CPIC Nivel A",
            summary_es: "Solicitar Tipificación HLA-B*58:01 de alta resolución (4 dígitos)",
          },
        ],
      },
    };
    const hash = encodeCaseHashSync(state);
    expect(hash.length).toBeLessThan(900);
    const decoded = await decodeCaseHash(`#case=${hash}`);
    expect(decoded?.state.profile.renal_status).toBe("unspecified");
    expect(decoded?.state.profile.hepatic_status).toBe("unspecified");
    // patient_verbal MUST NEVER enter payload.gn even when include_genotypes_in_qr is true!
    expect(decoded?.state.profile.known_genotypes).toHaveLength(0);
    const adj = decoded?.state.agreedPlan?.pgx_adjustments?.[0];
    expect(adj?.certainty_band).toBe("low_exploratory_marker");
    expect(adj?.assay_modality).toBe("dtc_genotyping_array");
    expect(adj?.evidence_status).toBe("exploratory_raw_unconfirmed");
  });
});
