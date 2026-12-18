import { describe, expect, it } from "vitest";
import { sanitizePrescriptionOrReceiptTextLocal } from "../rxDocumentLocalParser";

describe("rxDocumentLocalParser — 0% PHI Redaction & Receipt/Prescription Scrubbing", () => {
  it("strips patient identity, RUT/DNI/CPF/CURP, prescriber, clinic, email, phone & dates while keeping multi-drug Rx lines intact", () => {
    const rawRx = [
      "CLÍNICA SANTA MARÍA · SANTIAGO",
      "RECETA MÉDICA ELECTRÓNICA",
      "Paciente: María Fernanda González Pérez",
      "RUT: 15.234.567-K  Fecha de nac: 14/05/1972",
      "Domicilio: Av. Providencia 1234, Tel: +56 9 8765-4321",
      "Correo: maria.gonzalez@ejemplo.cl  Previsión: FONASA",
      "1. Losartán 50 mg - 1 comp cada mañana",
      "2. Metformina 850 mg - c/12h con comidas",
      "3. Eutirox 75 mcg - en ayunas",
      "4. Janumet 50/850 mg - 1 vez al día",
      "Dr. Carlos Andrés Muñoz — Médico Tratante — Reg. Méd. 44819",
      "Firma y timbre electrónico · Folio N° 9928172",
    ].join("\n");

    const res = sanitizePrescriptionOrReceiptTextLocal(rawRx, {
      usedPdfTextLayer: true,
      usedOcr: false,
    });

    expect(res.detectedDocKind).toBe("prescription");
    expect(res.stats.piiLinesDropped).toBeGreaterThanOrEqual(6);
    // Strict 0%-PHI assertions: ZERO personal identifiers survive!
    expect(res.sanitizedText).not.toMatch(/María|González|15\.234\.567|Providencia|8765|ejemplo\.cl|FONASA|Carlos|Muñoz|44819/i);
    // All 4 drugs + strengths + frequencies MUST survive cleanly!
    expect(res.sanitizedText).toContain("Losartán 50 mg");
    expect(res.sanitizedText).toContain("Metformina 850 mg");
    expect(res.sanitizedText).toContain("Eutirox 75 mcg");
    expect(res.sanitizedText).toContain("Janumet 50/850 mg");
    expect(res.stats.likelyHandwritten).toBe(false);
  });

  it("strips thermal pharmacy receipt prices, tax footers, card masks & barcodes across LATAM/BR/ES", () => {
    const rawReceipt = [
      "DROGASIL S.A. · CNPJ 61.585.865/0001-51",
      "CPF na nota: 123.456.789-00",
      "BOLETA ELECTRONICA N 0098123456",
      "7891234567890 1 X ATORVASTATINA 20 MG C/30 R$ 42,90",
      "7899876543210 2 X OMEPRAZOL 20 MG X60 $5.990",
      "SUBTOTAL $11.980",
      "IVA 19% $2.276",
      "TOTAL A PAGAR $11.980",
      "VISA DEBITO **** 4821 18:42:11",
      "GRACIAS POR SU COMPRA",
    ].join("\n");

    const res = sanitizePrescriptionOrReceiptTextLocal(rawReceipt, {
      avgOcrConfidence: 82,
      usedOcr: true,
    });

    expect(res.detectedDocKind).toBe("receipt");
    expect(res.stats.fiscalLinesDropped).toBeGreaterThanOrEqual(4);
    expect(res.sanitizedText).not.toMatch(/123\.456\.789|7891234567890|42,90|5\.990|11\.980|4821|VISA|SUBTOTAL/i);
    expect(res.sanitizedText).toContain("ATORVASTATINA 20 MG");
    expect(res.sanitizedText).toContain("OMEPRAZOL 20 MG");
    expect(res.stats.likelyHandwritten).toBe(false);
  });

  it("flags likelyHandwritten when OCR confidence is low (<55%)", () => {
    const res = sanitizePrescriptionOrReceiptTextLocal("Rp.\nL0s4rt... 50mg\nM3tf...", {
      avgOcrConfidence: 38,
      usedOcr: true,
    });
    expect(res.stats.likelyHandwritten).toBe(true);
    expect(res.stats.avgOcrConfidence).toBe(38);
  });
});
