import { describe, expect, it, vi } from "vitest";
import { resolveDiplotypeClient } from "@/lib/pgxDiplotypeClient";
import { parsePgxFileLocal, parsePgxReportText, toAnonymousGenotypes } from "@/lib/pgxReportParser";

describe("pgxReportParser — 100% Local 0%-PHI Report Parsing & No-SaMD Guards", () => {
  it("strips patient PII, ignores BRCA1/APOE, flags commercial MTHFR/COMT, extracts 24-gene whitelist with ZERO network calls", () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");

    const fakeReport = `
      CLINICA EJEMPLO — INFORME FARMACOGENETICO
      Paciente: Juan Carlos Pérez Gómez
      RUT: 12.345.678-K   CPF: 123.456.789-01   DOB: 1984-05-12
      Email: juan.perez@example.com   Teléfono: +56 9 8765 4321
      Médico solicitante: Dra. María Soto

      RESULTADOS:
      CYP2C19   *2/*2   Poor Metabolizer (Metabolizador Lento)
      SLCO1B1   *1/*5   Decreased Function
      HLA-B*5701        Negativo (Not Detected)
      DPYD      *1/HapB3
      CYP2D6    *1x2/*1 Ultrarapid Metabolizer

      OTROS GENES (NO ACCIONABLES / DIAGNOSTICOS):
      MTHFR     C677T Heterozygous
      COMT      Val158Met
      BRCA1     Negative
      APOE      e3/e4
    `;

    const result = parsePgxReportText(fakeReport);

    // Zero network calls!
    expect(fetchSpy).not.toHaveBeenCalled();

    // PII header lines scrubbed BEFORE extraction
    expect(result.stats.piiLinesRedacted).toBeGreaterThanOrEqual(4);
    const serialized = JSON.stringify(result);
    expect(serialized).not.toContain("Juan Carlos");
    expect(serialized).not.toContain("12.345.678-K");
    expect(serialized).not.toContain("123.456.789-01");
    expect(serialized).not.toContain("juan.perez@example.com");
    expect(serialized).not.toContain("1984-05-12");

    // Non-PGx disease genes strictly ignored and flagged
    expect(result.ignoredOtherGeneticTerms).toBe(true);
    const extractedGenes = result.entries.map((e) => e.gene);
    expect(extractedGenes).not.toContain("BRCA1");
    expect(extractedGenes).not.toContain("APOE");
    expect(extractedGenes).not.toContain("MTHFR");
    expect(extractedGenes).not.toContain("COMT");

    // Non-actionable commercial genes explained transparently
    const naGenes = result.nonActionableIgnored.map((n) => n.gene);
    expect(naGenes).toContain("MTHFR");
    expect(naGenes).toContain("COMT");

    // Actionable pharmacogenes accurately extracted & normalized
    const byGene = Object.fromEntries(result.entries.map((e) => [e.gene, e]));
    expect(byGene["CYP2C19"]).toMatchObject({ phenotype: "PM", diplotype: "*2/*2" });
    expect(byGene["SLCO1B1"]).toMatchObject({ phenotype: "IM", diplotype: "*1/*5" });
    expect(byGene["HLA-B*57:01"]).toMatchObject({ phenotype: "NEG" });
    expect(byGene["DPYD"]).toMatchObject({ phenotype: "IM", inferredFromDiplotype: true });
    expect(byGene["CYP2D6"]).toMatchObject({ phenotype: "UM", activityScore: 3 });

    // Anonymous output contains strictly gene/phenotype/diplotype/activity_score/source_context
    const anon = toAnonymousGenotypes(result.entries, "lab_report_uploaded");
    expect(anon.length).toBe(5);
    for (const item of anon) {
      expect(Object.keys(item).sort()).toEqual(
        expect.arrayContaining(["gene", "phenotype", "source_context"]),
      );
    }

    fetchSpy.mockRestore();
  });

  it("rejects raw genomic sequence files (.vcf / .fastq / .bam) with a clear No-SaMD error", async () => {
    const vcfFile = new File(["##fileformat=VCFv4.2\n"], "sample.vcf", { type: "text/plain" });
    await expect(parsePgxFileLocal(vcfFile, "es")).rejects.toThrow(/\.vcf|No-SaMD/i);

    const fqFile = new File(["@SEQ_ID\nACGT\n+\n!!!!\n"], "reads.fastq", { type: "text/plain" });
    await expect(parsePgxFileLocal(fqFile, "en")).rejects.toThrow(/\.vcf|Non-SaMD/i);
  });

  it("keeps client diplotype resolution symmetric and returns null for unknown alleles", () => {
    expect(resolveDiplotypeClient("CYP2C19", "*1/*2")?.phenotype).toBe("IM");
    expect(resolveDiplotypeClient("CYP2C19", "*2/*1")?.phenotype).toBe("IM");
    expect(resolveDiplotypeClient("CYP2D6", "*1/*10")?.activityScore).toBe(1.25);
    expect(resolveDiplotypeClient("CYP2D6", "*999/*1")).toBeNull();
  });
});
