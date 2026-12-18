"use client";

import { useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardPaste,
  Dna,
  FileText,
  Info,
  Lock,
  Plus,
  ShieldCheck,
  SlidersHorizontal,
  Trash2,
  Upload,
  X,
} from "lucide-react";
import { useLocale } from "@/lib/i18n/LocaleContext";
import {
  SUPPORTED_PGX_GENES_BY_CODE,
  SUPPORTED_PGX_GENES_META,
  getRelevantGenesForMedicationNames,
  resolveDiplotypeClient,
} from "@/lib/pgxDiplotypeClient";
import {
  isLikelyRawGenomicFile,
  parsePgxFileLocal,
  parsePgxReportText,
  toAnonymousGenotypes,
  type ParsedPgxEntry,
  type PgxReportParseResult,
} from "@/lib/pgxReportParser";
import { PgxRawGenomicPanel } from "./PgxRawGenomicPanel";
import type {
  KnownGenotypeInput,
  PgxSourceContext,
  PhenotypeCode,
  SupportedGeneOption,
  ViewMode,
} from "@/lib/types";

interface Props {
  open: boolean;
  onClose: () => void;
  viewMode: ViewMode;
  medications: string[];
  supportedGenes: SupportedGeneOption[];
  existingGenotypes: KnownGenotypeInput[];
  initialGene?: string | null;
  initialTab?: "upload" | "raw_dna" | "paste" | "guided";
  onApplyGenotypes: (merged: KnownGenotypeInput[]) => void;
}

const PLAIN_PHENOTYPE_LABELS: Record<
  "es" | "en" | "pt",
  Record<PhenotypeCode, string>
> = {
  es: {
    PM: "Lento / Función pobre (PM)",
    IM: "Intermedio / Disminuido (IM)",
    NM: "Normal / Estándar (NM)",
    RM: "Rápido / Aumentado (RM)",
    UM: "Ultrarrápido (UM)",
    POS: "Positivo / Portador (POS)",
    NEG: "Negativo / No portador (NEG)",
    HIGH: "Alta sensibilidad (HIGH)",
  },
  en: {
    PM: "Poor / Slow (PM)",
    IM: "Intermediate / Decreased (IM)",
    NM: "Normal / Standard (NM)",
    RM: "Rapid / Increased (RM)",
    UM: "Ultrarapid (UM)",
    POS: "Positive / Carrier (POS)",
    NEG: "Negative / Non-carrier (NEG)",
    HIGH: "High sensitivity (HIGH)",
  },
  pt: {
    PM: "Lento / Função pobre (PM)",
    IM: "Intermediário / Diminuído (IM)",
    NM: "Normal / Padrão (NM)",
    RM: "Rápido / Aumentado (RM)",
    UM: "Ultrarrápido (UM)",
    POS: "Positivo / Portador (POS)",
    NEG: "Negativo / Não portador (NEG)",
    HIGH: "Alta sensibilidade (HIGH)",
  },
};

export function PgxReportImportModal({
  open,
  onClose,
  viewMode,
  medications,
  supportedGenes,
  existingGenotypes,
  initialGene,
  initialTab,
  onApplyGenotypes,
}: Props) {
  const { locale } = useLocale();
  const isPro = viewMode === "professional";
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const relevantGenes = useMemo(
    () => getRelevantGenesForMedicationNames(medications),
    [medications],
  );

  const defaultTab = initialTab ?? (initialGene ? "guided" : "upload");
  const [activeTab, setActiveTab] = useState<"upload" | "raw_dna" | "paste" | "guided">(defaultTab);
  const [routedRawFile, setRoutedRawFile] = useState<File | null>(null);

  // Upload & Paste parsing state
  const [busy, setBusy] = useState(false);
  const [progressPct, setProgressPct] = useState(0);
  const [progressStage, setProgressStage] = useState("");
  const [parseError, setParseError] = useState<string | null>(null);
  const [pasteText, setPasteText] = useState("");
  const [parseResult, setParseResult] = useState<PgxReportParseResult | null>(null);
  const [entries, setEntries] = useState<ParsedPgxEntry[]>([]);
  const [parseSource, setParseSource] = useState<"lab_report_uploaded" | "lab_report_manual">(
    "lab_report_uploaded",
  );
  const [humanVerified, setHumanVerified] = useState(false);

  // Guided manual entry state
  const defaultGuidedGene =
    initialGene || relevantGenes[0] || supportedGenes[0]?.gene || "CYP2C19";
  const [guidedGene, setGuidedGene] = useState<string>(defaultGuidedGene);
  const [guidedDiplotype, setGuidedDiplotype] = useState<string>("");
  const [guidedPheno, setGuidedPheno] = useState<PhenotypeCode>(() => {
    const meta = SUPPORTED_PGX_GENES_BY_CODE[defaultGuidedGene];
    return meta?.validPhenotypes[0] || "PM";
  });
  const [guidedSource, setGuidedSource] = useState<PgxSourceContext>(
    isPro ? "lab_report_manual" : "patient_verbal",
  );
  const [guidedDraft, setGuidedDraft] = useState<KnownGenotypeInput[]>(existingGenotypes);

  if (!open) return null;

  const t = (es: string, en: string, pt: string) =>
    locale === "en" ? en : locale === "pt" ? pt : es;

  const geneOptionsFor = (gene: string): Array<{ code: PhenotypeCode; label: string }> => {
    const backendGene = supportedGenes.find((g) => g.gene === gene);
    if (backendGene && backendGene.valid_phenotypes.length > 0) {
      return backendGene.valid_phenotypes.map((p) => ({
        code: p.code,
        label: isPro ? p.label_es : PLAIN_PHENOTYPE_LABELS[locale][p.code] || p.label_es,
      }));
    }
    const meta = SUPPORTED_PGX_GENES_BY_CODE[gene];
    const codes: PhenotypeCode[] = meta?.validPhenotypes || ["PM", "IM", "NM", "RM", "UM"];
    return codes.map((code) => ({
      code,
      label: PLAIN_PHENOTYPE_LABELS[locale][code] || code,
    }));
  };

  const guidedResolution = guidedDiplotype.trim()
    ? resolveDiplotypeClient(guidedGene, guidedDiplotype)
    : null;

  const handleSelectGuidedGene = (nextGene: string) => {
    setGuidedGene(nextGene);
    setGuidedDiplotype("");
    const opts = geneOptionsFor(nextGene);
    if (opts.length > 0) setGuidedPheno(opts[0].code);
  };

  const handleDiplotypeChange = (val: string) => {
    setGuidedDiplotype(val);
    const res = resolveDiplotypeClient(guidedGene, val);
    if (res) {
      setGuidedPheno(res.phenotype);
    }
  };

  const addGuidedItem = () => {
    const res = guidedDiplotype.trim() ? resolveDiplotypeClient(guidedGene, guidedDiplotype) : null;
    const nextItem: KnownGenotypeInput = {
      gene: guidedGene,
      phenotype: guidedPheno,
      diplotype: guidedDiplotype.trim() ? (res?.normalizedDiplotype || guidedDiplotype.trim()) : undefined,
      activity_score: res?.activityScore ?? undefined,
      source_context: guidedSource,
    };
    setGuidedDraft((prev) => [
      ...prev.filter((g) => g.gene !== guidedGene),
      nextItem,
    ]);
    setGuidedDiplotype("");
  };

  const handleFileChange = async (file: File | null) => {
    if (!file) return;
    // Smart Auto-Routing: if user drops tellmeGen/23andMe .zip/.csv or WES/WGS .vcf/.vcf.gz on Tab 1,
    // route seamlessly into Tab 2 ("raw_dna") instead of showing an error!
    const low = (file.name || "").toLowerCase();
    if (
      isLikelyRawGenomicFile(low) &&
      (low.endsWith(".vcf") ||
        low.endsWith(".vcf.gz") ||
        low.endsWith(".gvcf") ||
        low.endsWith(".gvcf.gz") ||
        low.endsWith(".zip") ||
        low.includes("tellmegen") ||
        low.includes("23andme") ||
        low.includes("ancestry") ||
        low.includes("myheritage"))
    ) {
      setParseError(null);
      setRoutedRawFile(file);
      setActiveTab("raw_dna");
      if (fileInputRef.current) fileInputRef.current.value = "";
      return;
    }

    setParseError(null);
    setParseResult(null);
    setEntries([]);
    setHumanVerified(false);
    setBusy(true);
    setProgressPct(5);
    setProgressStage("init");
    try {
      const res = await parsePgxFileLocal(file, locale, (pct, stage) => {
        setProgressPct(pct);
        setProgressStage(stage);
      });
      setParseResult(res);
      setEntries(res.entries);
      setParseSource("lab_report_uploaded");
    } catch (err) {
      if (err instanceof Error && err.message.startsWith("USE_RAW_GENOMIC_TAB")) {
        setRoutedRawFile(file);
        setActiveTab("raw_dna");
        return;
      }
      setParseError(
        err instanceof Error
          ? err.message
          : t(
              "No pudimos leer este archivo localmente. Prueba pegando el texto o usando el ingreso guiado.",
              "Could not read this file locally. Try pasting the text or using guided entry.",
              "Não foi possível ler este arquivo localmente. Tente colar o texto ou usar a entrada guiada.",
            ),
      );
    } finally {
      setBusy(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleParsePaste = () => {
    setParseError(null);
    setHumanVerified(false);
    if (!pasteText.trim()) {
      setParseError(
        t(
          "Pega primero el texto o tabla de resultados de tu informe farmacogenético.",
          "Paste the text or results table from your pharmacogenetic report first.",
          "Cole primeiro o texto ou tabela de resultados do seu laudo farmacogenético.",
        ),
      );
      return;
    }
    const res = parsePgxReportText(pasteText);
    setParseResult(res);
    setEntries(res.entries);
    setParseSource("lab_report_manual");
  };

  const applyParsedEntries = () => {
    const chosen = toAnonymousGenotypes(entries, parseSource);
    const byGene = new Map<string, KnownGenotypeInput>();
    for (const ex of existingGenotypes) byGene.set(ex.gene, ex);
    for (const item of chosen) byGene.set(item.gene, item);
    onApplyGenotypes(Array.from(byGene.values()));
    onClose();
  };

  const applyGuidedEntries = () => {
    onApplyGenotypes(guidedDraft);
    onClose();
  };

  const selectedParsedCount = entries.filter((e) => e.selected).length;
  const guidedMeta = SUPPORTED_PGX_GENES_BY_CODE[guidedGene];

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-3 sm:p-5 backdrop-blur-xs overflow-y-auto"
      role="dialog"
      aria-modal="true"
      aria-label={t(
        "Cargar o declarar información farmacogenética",
        "Upload or declare pharmacogenetic information",
        "Carregar ou informar dados farmacogenéticos",
      )}
    >
      <div className={`w-full ${activeTab === "raw_dna" ? "max-w-3xl" : "max-w-2xl"} rounded-2xl border border-slate-200 bg-white shadow-2xl overflow-hidden my-auto transition-all`}>
        {/* Header */}
        <div className="flex items-start justify-between gap-3 bg-gradient-to-r from-indigo-900 via-indigo-800 to-teal-800 px-5 py-4 text-white">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <Dna className="h-5 w-5 text-teal-300" />
              <h2 className="text-base sm:text-lg font-bold leading-tight">
                {t(
                  "Farmacogenética (PGx): Subir reporte o declarar dato conocido",
                  "Pharmacogenetics (PGx): Upload Report or Enter Known Result",
                  "Farmacogenética (PGx): Enviar laudo ou informar resultado",
                )}
              </h2>
            </div>
            <p className="text-xs text-indigo-100 flex items-center gap-1.5">
              <Lock className="h-3.5 w-3.5 text-emerald-300 shrink-0" />
              {t(
                "Procesamiento 100 % local en tu navegador (0 % PHI): tu PDF o foto jamás sale de tu dispositivo.",
                "100% local in-browser processing (0% PHI): your PDF or photo never leaves your device.",
                "Processamento 100% local no navegador (0% PHI): seu PDF ou foto nunca sai do dispositivo.",
              )}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label={t("Cerrar", "Close", "Fechar")}
            className="rounded-lg p-1.5 text-indigo-100 hover:bg-white/15"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Relevant prescription genes banner */}
        {relevantGenes.length > 0 && (
          <div className="border-b border-indigo-100 bg-indigo-50/70 px-5 py-2.5 flex flex-wrap items-center gap-1.5 text-xs text-indigo-950">
            <span className="font-semibold">
              {t(
                "Genes relevantes para tus medicamentos actuales:",
                "Genes relevant to your current medications:",
                "Genes relevantes para seus medicamentos atuais:",
              )}
            </span>
            {relevantGenes.map((g) => (
              <button
                key={g}
                type="button"
                onClick={() => {
                  setActiveTab("guided");
                  handleSelectGuidedGene(g);
                }}
                className="rounded-full border border-indigo-300 bg-white px-2.5 py-0.5 font-mono text-[11px] font-bold text-indigo-800 hover:bg-indigo-100"
              >
                {g}
              </button>
            ))}
          </div>
        )}

        {/* Mode Tabs (4 tabs: Clinical Report · Raw DNA/VCF · Paste · Guided) */}
        <div className="grid grid-cols-2 sm:grid-cols-4 border-b border-slate-200 bg-slate-50 text-xs font-semibold">
          <button
            type="button"
            onClick={() => setActiveTab("upload")}
            className={`flex items-center justify-center gap-1.5 py-3 px-2 border-b-2 transition ${
              activeTab === "upload"
                ? "border-indigo-700 bg-white text-indigo-900"
                : "border-transparent text-slate-600 hover:text-slate-900"
            }`}
          >
            <Upload className="h-3.5 w-3.5 shrink-0" />
            <span className="truncate">{t("Informe PGx (PDF)", "PGx Report (PDF)", "Laudo PGx (PDF)")}</span>
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("raw_dna")}
            className={`flex items-center justify-center gap-1.5 py-3 px-2 border-b-2 transition ${
              activeTab === "raw_dna"
                ? "border-amber-600 bg-white text-amber-900"
                : "border-transparent text-slate-600 hover:text-slate-900"
            }`}
          >
            <Dna className="h-3.5 w-3.5 shrink-0" />
            <span className="truncate">
              {isPro
                ? t("ADN crudo / VCF", "Raw DNA / VCF", "DNA bruto / VCF")
                : t("Archivo ADN (DTC)", "Raw DNA (DTC)", "Arquivo DNA (DTC)")}
            </span>
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("paste")}
            className={`flex items-center justify-center gap-1.5 py-3 px-2 border-b-2 transition ${
              activeTab === "paste"
                ? "border-indigo-700 bg-white text-indigo-900"
                : "border-transparent text-slate-600 hover:text-slate-900"
            }`}
          >
            <ClipboardPaste className="h-3.5 w-3.5 shrink-0" />
            <span className="truncate">{t("Pegar texto", "Paste text", "Colar texto")}</span>
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("guided")}
            className={`flex items-center justify-center gap-1.5 py-3 px-2 border-b-2 transition ${
              activeTab === "guided"
                ? "border-indigo-700 bg-white text-indigo-900"
                : "border-transparent text-slate-600 hover:text-slate-900"
            }`}
          >
            <SlidersHorizontal className="h-3.5 w-3.5 shrink-0" />
            <span className="truncate">{t("Ingreso guiado", "Guided entry", "Entrada guiada")}</span>
          </button>
        </div>

        {/* Body */}
        <div className="max-h-[68vh] overflow-y-auto p-5 space-y-4">
          {/* TAB 1: UPLOAD FILE */}
          {activeTab === "upload" && (
            <div className="space-y-3">
              <div className="rounded-xl border-2 border-dashed border-indigo-200 bg-indigo-50/40 p-5 text-center space-y-2.5">
                <FileText className="mx-auto h-8 w-8 text-indigo-600" />
                <div className="text-sm font-semibold text-slate-800">
                  {t(
                    "Selecciona el informe de laboratorio (PDF, foto JPG/PNG o texto TXT/CSV)",
                    "Select your lab report (PDF, JPG/PNG photo, or TXT/CSV text)",
                    "Selecione o laudo laboratorial (PDF, foto JPG/PNG ou texto TXT/CSV)",
                  )}
                </div>
                <p className="text-xs text-slate-600 max-w-md mx-auto">
                  {t(
                    "Pascal elimina nombres, RUT/DNI/CPF y fechas antes de leer solo los 24 farmacogenes accionables (CPIC/FDA/AEMPS). ¿Tienes tellmeGen, 23andMe o un VCF de WES/WGS? Usa la pestaña «ADN crudo / VCF».",
                    "Pascal strips names, IDs, and dates before reading only the 24 actionable pharmacogenes (CPIC/FDA/AEMPS). Have a tellmeGen, 23andMe, or WES/WGS VCF file? Use the 'Raw DNA / VCF' tab.",
                    "O Pascal remove nomes, CPF/RG e datas antes de ler apenas os 24 farmacogenes acionáveis. Tem arquivo tellmeGen, 23andMe ou VCF WES/WGS? Use a aba «DNA bruto / VCF».",
                  )}
                </p>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,.webp,.txt,.csv,.tsv,.zip,.vcf,.vcf.gz,.gvcf,.gvcf.gz,application/pdf,image/*"
                  onChange={(e) => void handleFileChange(e.target.files?.[0] || null)}
                  className="hidden"
                />
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => fileInputRef.current?.click()}
                  className="inline-flex items-center gap-2 rounded-xl bg-indigo-700 px-4 py-2 text-xs font-semibold text-white shadow-sm hover:bg-indigo-800 disabled:opacity-50"
                >
                  <Upload className="h-4 w-4" />
                  {busy
                    ? t("Leyendo localmente...", "Reading locally...", "Lendo localmente...")
                    : t("Elegir archivo en este dispositivo", "Choose file on this device", "Escolher arquivo neste dispositivo")}
                </button>
              </div>

              {busy && (
                <div className="rounded-xl border border-indigo-200 bg-indigo-50 p-3 space-y-1.5">
                  <div className="flex items-center justify-between text-xs font-semibold text-indigo-900">
                    <span>
                      {progressStage === "ocr" || progressStage === "pdf_ocr"
                        ? t("Ejecutando OCR local sin internet (Tesseract WASM)...", "Running local offline OCR (Tesseract WASM)...", "Executando OCR local offline (Tesseract WASM)...")
                        : t("Extrayendo texto localmente en memoria...", "Extracting text locally in memory...", "Extraindo texto localmente na memória...")}
                    </span>
                    <span>{progressPct}%</span>
                  </div>
                  <div className="h-2 w-full rounded-full bg-indigo-200 overflow-hidden">
                    <div
                      className="h-full bg-indigo-700 transition-all"
                      style={{ width: `${Math.max(8, progressPct)}%` }}
                    />
                  </div>
                </div>
              )}
            </div>
          )}

          {/* TAB 2: RAW GENOMIC DNA / DTC / WES / WGS VCF (Lane 2 Exploratory · RAM-only) */}
          {activeTab === "raw_dna" && (
            <PgxRawGenomicPanel
              viewMode={viewMode}
              relevantGenes={relevantGenes}
              existingGenotypes={existingGenotypes}
              incomingFile={routedRawFile}
              onIncomingFileConsumed={() => setRoutedRawFile(null)}
              onApplyExploratoryGenotypes={(merged) => {
                onApplyGenotypes(merged);
                onClose();
              }}
            />
          )}

          {/* TAB 3: PASTE TEXT */}
          {activeTab === "paste" && (
            <div className="space-y-3">
              <label className="block text-xs font-semibold text-slate-700">
                {t(
                  "Pega la tabla o líneas de resultados (ej. CYP2C19 *2/*2 Metabolizador Lento · SLCO1B1 *1/*5 · HLA-B*57:01 Negativo):",
                  "Paste the results table or lines (e.g. CYP2C19 *2/*2 Poor Metabolizer · SLCO1B1 *1/*5 · HLA-B*57:01 Negative):",
                  "Cole a tabela ou linhas de resultados (ex. CYP2C19 *2/*2 Metabolizador Lento · SLCO1B1 *1/*5 · HLA-B*57:01 Negativo):",
                )}
              </label>
              <textarea
                rows={5}
                value={pasteText}
                onChange={(e) => setPasteText(e.target.value)}
                placeholder={"CYP2C19: *2/*2 (Poor Metabolizer)\nSLCO1B1: *1/*5 (Decreased Function)\nHLA-B*58:01: Negativo"}
                className="w-full rounded-xl border border-slate-300 bg-white p-3 text-xs font-mono text-slate-800 focus:border-indigo-500 focus:outline-none"
              />
              <div className="flex justify-end">
                <button
                  type="button"
                  onClick={handleParsePaste}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-700 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-800"
                >
                  <Dna className="h-3.5 w-3.5" />
                  {t("Extraer genes localmente", "Extract genes locally", "Extrair genes localmente")}
                </button>
              </div>
            </div>
          )}

          {/* PARSE ERROR */}
          {parseError && activeTab !== "guided" && activeTab !== "raw_dna" && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-900 flex items-start gap-2">
              <AlertTriangle className="h-4 w-4 text-rose-600 shrink-0 mt-0.5" />
              <span>{parseError}</span>
            </div>
          )}

          {/* VERIFICATION PANEL (Tabs 1 & 3) */}
          {parseResult && activeTab !== "guided" && activeTab !== "raw_dna" && (
            <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50/80 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800">
                  <ShieldCheck className="h-4 w-4 text-emerald-600" />
                  <span>
                    {entries.length > 0
                      ? t(
                          `${entries.length} farmacogén(es) detectado(s) — verifica antes de aplicar`,
                          `${entries.length} pharmacogene(s) detected — verify before applying`,
                          `${entries.length} farmacogene(s) detectado(s) — valide antes de aplicar`,
                        )
                      : t(
                          "No se detectaron farmacogenes accionables en el texto extraído",
                          "No actionable pharmacogenes detected in extracted text",
                          "Nenhum farmacogene acionável detectado no texto extraído",
                        )}
                  </span>
                </div>
                {parseResult.stats.piiLinesRedacted > 0 && (
                  <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-semibold text-emerald-800">
                    {t(
                      `${parseResult.stats.piiLinesRedacted} línea(s) de datos personales descartadas`,
                      `${parseResult.stats.piiLinesRedacted} personal-data line(s) scrubbed`,
                      `${parseResult.stats.piiLinesRedacted} linha(s) de dados pessoais removidas`,
                    )}
                  </span>
                )}
              </div>

              {entries.length === 0 && (
                <p className="text-xs text-slate-600">
                  {t(
                    "Si el informe es una imagen poco nítida o usa un formato especial, puedes ingresar el resultado en 10 segundos en la pestaña «Ingreso guiado».",
                    "If the report is blurry or uses a custom layout, you can enter your result in 10 seconds under the 'Guided entry' tab.",
                    "Se o laudo for uma imagem pouco nítida ou formato especial, informe o resultado em 10 segundos na aba «Entrada guiada».",
                  )}
                </p>
              )}

              {entries.length > 0 && (
                <div className="space-y-2">
                  {entries.map((entry) => {
                    const opts = geneOptionsFor(entry.gene);
                    return (
                      <div
                        key={entry.id}
                        className="rounded-lg border border-slate-200 bg-white p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2.5"
                      >
                        <label className="flex items-start gap-2.5 cursor-pointer flex-1 min-w-0">
                          <input
                            type="checkbox"
                            checked={entry.selected}
                            onChange={(e) =>
                              setEntries((prev) =>
                                prev.map((it) =>
                                  it.id === entry.id ? { ...it, selected: e.target.checked } : it,
                                ),
                              )
                            }
                            className="mt-1 h-4 w-4 accent-indigo-700"
                          />
                          <div className="min-w-0">
                            <div className="flex flex-wrap items-center gap-1.5">
                              <span className="font-mono text-xs font-bold text-indigo-900">
                                {entry.gene}
                              </span>
                              {entry.diplotype && (
                                <span className="rounded bg-indigo-50 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-indigo-700">
                                  {entry.diplotype}
                                </span>
                              )}
                              {entry.activityScore !== null && (
                                <span className="text-[10px] font-medium text-slate-500">
                                  AS {entry.activityScore}
                                </span>
                              )}
                              <span
                                className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                                  entry.confidence === "high"
                                    ? "bg-emerald-50 text-emerald-700"
                                    : "bg-amber-50 text-amber-800"
                                }`}
                              >
                                {entry.inferredFromDiplotype
                                  ? t("Traducido vía tabla CPIC CC0", "Mapped via CPIC CC0 table", "Mapeado via tabela CPIC CC0")
                                  : entry.confidence === "high"
                                    ? t("Lectura directa", "Direct match", "Leitura direta")
                                    : t("Revisar", "Verify", "Revisar")}
                              </span>
                            </div>
                            <p className="text-[11px] text-slate-500 truncate mt-0.5">
                              {entry.redactedPreview}
                            </p>
                          </div>
                        </label>

                        <select
                          value={entry.phenotype}
                          onChange={(e) =>
                            setEntries((prev) =>
                              prev.map((it) =>
                                it.id === entry.id
                                  ? { ...it, phenotype: e.target.value as PhenotypeCode }
                                  : it,
                              ),
                            )
                          }
                          className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-800"
                        >
                          {opts.map((o) => (
                            <option key={o.code} value={o.code}>
                              {o.label}
                            </option>
                          ))}
                        </select>
                      </div>
                    );
                  })}
                </div>
              )}

              {/* Non-actionable commercial genes notice */}
              {parseResult.nonActionableIgnored.length > 0 && (
                <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-950 space-y-1">
                  <div className="font-bold flex items-center gap-1.5">
                    <Info className="h-3.5 w-3.5 text-amber-700 shrink-0" />
                    {t(
                      "Genes de paneles comerciales omitidos (sin evidencia CPIC accionable):",
                      "Commercial panel genes omitted (no actionable CPIC guideline):",
                      "Genes de painéis comerciais omitidos (sem diretriz CPIC acionável):",
                    )}
                  </div>
                  <ul className="list-disc pl-5 space-y-0.5 text-[11px]">
                    {parseResult.nonActionableIgnored.map((n) => (
                      <li key={n.gene}>
                        <strong>{n.gene}:</strong>{" "}
                        {locale === "en" ? n.reasonEn : locale === "pt" ? n.reasonPt : n.reasonEs}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {parseResult.ignoredOtherGeneticTerms && (
                <div className="rounded-lg border border-slate-200 bg-white p-2.5 text-[11px] text-slate-600 flex items-start gap-1.5">
                  <ShieldCheck className="h-3.5 w-3.5 text-teal-700 shrink-0 mt-0.5" />
                  <span>
                    {t(
                      "Se detectaron genes ajenos a farmacogenética de medicamentos (ej. riesgo hereditario/diagnóstico) y fueron ignorados automáticamente por privacidad y alcance No-SaMD.",
                      "Non-pharmacogenomic disease-risk genes were detected and automatically ignored for privacy and Non-SaMD scope.",
                      "Genes fora do escopo farmacogenético (ex. risco hereditário) foram detectados e ignorados automaticamente por privacidade e escopo Não-SaMD.",
                    )}
                  </span>
                </div>
              )}

              {parseResult.warnings.length > 0 && (
                <div className="rounded-lg border border-amber-200 bg-amber-50/70 p-2.5 text-[11px] text-amber-900 space-y-1">
                  {parseResult.warnings.map((w, idx) => (
                    <div key={idx}>• {w}</div>
                  ))}
                </div>
              )}

              {/* Mandatory human verification checkbox */}
              {entries.length > 0 && (
                <label className="flex items-start gap-2 rounded-lg border border-indigo-200 bg-indigo-50/70 p-3 text-xs text-indigo-950 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={humanVerified}
                    onChange={(e) => setHumanVerified(e.target.checked)}
                    className="mt-0.5 h-4 w-4 accent-indigo-700"
                  />
                  <span>
                    {t(
                      "Confirmo que verifiqué cada gen y fenotipo arriba frente al informe original del laboratorio (solo se enviarán códigos anónimos de gen y fenotipo para actualizar el análisis).",
                      "I confirm that I verified each gene and phenotype above against the original lab report (only anonymous gene & phenotype codes will be used to update the analysis).",
                      "Confirmo que verifiquei cada gene e fenótipo acima frente ao laudo original do laboratório (apenas códigos anônimos serão usados na análise).",
                    )}
                  </span>
                </label>
              )}

              {entries.length > 0 && (
                <div className="flex justify-end gap-2 pt-1">
                  <button
                    type="button"
                    onClick={onClose}
                    className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    {t("Cancelar", "Cancel", "Cancelar")}
                  </button>
                  <button
                    type="button"
                    disabled={!humanVerified || selectedParsedCount === 0}
                    onClick={applyParsedEntries}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-teal-700 px-4 py-2 text-xs font-semibold text-white shadow-sm hover:bg-teal-800 disabled:opacity-45"
                  >
                    <CheckCircle2 className="h-4 w-4" />
                    {t(
                      `Aplicar ${selectedParsedCount} resultado(s) al análisis`,
                      `Apply ${selectedParsedCount} result(s) to analysis`,
                      `Aplicar ${selectedParsedCount} resultado(s) à análise`,
                    )}
                  </button>
                </div>
              )}
            </div>
          )}

          {/* TAB 3: GUIDED MANUAL ENTRY (works with partial info or without a file!) */}
          {activeTab === "guided" && (
            <div className="space-y-4">
              <p className="text-xs text-slate-600">
                {isPro
                  ? t(
                      "Ingresa el gen, el diplotipo (*1/*2, opcional — con traducción CPIC CC0 instantánea) o el fenotipo informado, más el origen del dato para dejar constancia clínica.",
                      "Enter the gene, optional diplotype (*1/*2 — with instant CPIC CC0 lookup) or reported phenotype, plus the source context for clinical documentation.",
                      "Informe o gene, diplotipo opcional (*1/*2 — tradução CPIC CC0 instantânea) ou fenótipo informado, mais a origem do dado para constância clínica.",
                    )
                  : t(
                      "¿Te contaron un resultado genético o solo recuerdas un gen (por ejemplo, «metabolizador lento de CYP2C19» o «HLA-B*57:01 negativo»)? Agrégalo aquí fácilmente.",
                      "Were you told a genetic result or only remember one gene (for example, 'CYP2C19 poor metabolizer' or 'HLA-B*57:01 negative')? Add it easily here.",
                      "Você recebeu um resultado genético ou lembra apenas de um gene (por exemplo, «metabolizador lento de CYP2C19» ou «HLA-B*57:01 negativo»)? Adicione facilmente aqui.",
                    )}
              </p>

              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] font-semibold text-slate-700 mb-1">
                      {t("1. Gen / Biomarcador", "1. Gene / Biomarker", "1. Gene / Biomarcador")}
                    </label>
                    <select
                      value={guidedGene}
                      onChange={(e) => handleSelectGuidedGene(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-900"
                    >
                      {relevantGenes.length > 0 && (
                        <optgroup
                          label={t("Relevantes en tu lista actual", "Relevant to your current list", "Relevantes na sua lista atual")}
                        >
                          {relevantGenes.map((g) => (
                            <option key={`rel-${g}`} value={g}>
                              ★ {g}
                            </option>
                          ))}
                        </optgroup>
                      )}
                      <optgroup label={t("Todos los farmacogenes (24)", "All supported pharmacogenes (24)", "Todos os farmacogenes (24)")}>
                        {SUPPORTED_PGX_GENES_META.map((m) => (
                          <option key={m.gene} value={m.gene}>
                            {m.gene}
                          </option>
                        ))}
                      </optgroup>
                    </select>
                    {guidedMeta && (
                      <p className="mt-1 text-[11px] text-slate-500">
                        {locale === "en"
                          ? guidedMeta.shortRoleEn
                          : locale === "pt"
                            ? guidedMeta.shortRolePt
                            : guidedMeta.shortRoleEs}
                      </p>
                    )}
                  </div>

                  <div>
                    <label className="block text-[11px] font-semibold text-slate-700 mb-1">
                      {t("2. Fenotipo / Resultado", "2. Phenotype / Result", "2. Fenótipo / Resultado")}
                    </label>
                    <select
                      value={guidedPheno}
                      onChange={(e) => setGuidedPheno(e.target.value as PhenotypeCode)}
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-900"
                    >
                      {geneOptionsFor(guidedGene).map((o) => (
                        <option key={o.code} value={o.code}>
                          {o.label}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] font-semibold text-slate-700 mb-1">
                      {t(
                        "3. Diplotipo / Alelos (opcional)",
                        "3. Diplotype / Alleles (optional)",
                        "3. Diplotipo / Alelos (opcional)",
                      )}
                    </label>
                    <input
                      type="text"
                      value={guidedDiplotype}
                      onChange={(e) => handleDiplotypeChange(e.target.value)}
                      placeholder={guidedMeta?.exampleDiplotypes.slice(0, 3).join(", ") || "*1/*2"}
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-mono text-slate-900"
                    />
                    {guidedMeta && guidedMeta.exampleDiplotypes.length > 0 && !guidedMeta.isBinaryCarrier && (
                      <div className="mt-1.5 flex flex-wrap gap-1">
                        {guidedMeta.exampleDiplotypes.slice(0, 4).map((ex) => (
                          <button
                            key={ex}
                            type="button"
                            onClick={() => handleDiplotypeChange(ex)}
                            className="rounded border border-slate-200 bg-white px-1.5 py-0.5 font-mono text-[10px] text-slate-600 hover:border-indigo-300 hover:text-indigo-800"
                          >
                            {ex}
                          </button>
                        ))}
                      </div>
                    )}
                    {guidedResolution && (
                      <div className="mt-1.5 text-[11px] font-medium text-emerald-700 flex items-center gap-1">
                        <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
                        <span>
                          {guidedResolution.citationEs} → <strong>{guidedResolution.phenotype}</strong>
                        </span>
                      </div>
                    )}
                  </div>

                  <div>
                    <label className="block text-[11px] font-semibold text-slate-700 mb-1">
                      {t("4. Origen del dato", "4. Information source", "4. Origem do dado")}
                    </label>
                    <select
                      value={guidedSource}
                      onChange={(e) => setGuidedSource(e.target.value as PgxSourceContext)}
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
                    >
                      <option value="lab_report_manual">
                        {t("Informe de laboratorio validado", "Validated lab report", "Laudo laboratorial validado")}
                      </option>
                      <option value="clinician_record">
                        {t("Registro clínico / ficha médica", "Clinical record / EHR", "Prontuário clínico")}
                      </option>
                      <option value="patient_verbal">
                        {t("Referido por paciente / cuidador", "Reported by patient / caregiver", "Informado por paciente / cuidador")}
                      </option>
                    </select>
                  </div>
                </div>

                <div className="flex justify-end">
                  <button
                    type="button"
                    onClick={addGuidedItem}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-800"
                  >
                    <Plus className="h-3.5 w-3.5" />
                    {t("Añadir a la lista PGx", "Add to PGx list", "Adicionar à lista PGx")}
                  </button>
                </div>
              </div>

              {/* Active draft list */}
              <div className="space-y-2">
                <div className="text-xs font-bold text-slate-700">
                  {t(
                    `Genotipos declarados para este análisis (${guidedDraft.length}):`,
                    `Declared genotypes for this analysis (${guidedDraft.length}):`,
                    `Genótipos informados para esta análise (${guidedDraft.length}):`,
                  )}
                </div>
                {guidedDraft.length === 0 ? (
                  <p className="text-xs text-slate-500 italic">
                    {t(
                      "Todavía no hay resultados agregados. Añade al menos un gen arriba o cierra para mantener la referencia poblacional.",
                      "No results added yet. Add at least one gene above or close to keep population reference.",
                      "Nenhum resultado adicionado ainda. Adicione ao menos um gene acima ou feche para manter a referência populacional.",
                    )}
                  </p>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    {guidedDraft.map((g) => (
                      <div
                        key={g.gene}
                        className="inline-flex items-center gap-2 rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs text-indigo-950"
                      >
                        <span className="font-mono font-bold">{g.gene}</span>
                        {g.diplotype && (
                          <span className="font-mono text-[11px] text-indigo-700">{g.diplotype}</span>
                        )}
                        <span className="rounded bg-white px-1.5 py-0.5 text-[11px] font-bold text-indigo-800">
                          {g.phenotype}
                        </span>
                        <button
                          type="button"
                          onClick={() =>
                            setGuidedDraft((prev) => prev.filter((it) => it.gene !== g.gene))
                          }
                          aria-label={t("Quitar", "Remove", "Remover")}
                          className="text-indigo-500 hover:text-rose-600"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="flex justify-end gap-2 pt-2 border-t border-slate-100">
                <button
                  type="button"
                  onClick={onClose}
                  className="rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  {t("Cancelar", "Cancel", "Cancelar")}
                </button>
                <button
                  type="button"
                  onClick={applyGuidedEntries}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-teal-700 px-4 py-2 text-xs font-semibold text-white shadow-sm hover:bg-teal-800"
                >
                  <CheckCircle2 className="h-4 w-4" />
                  {t("Guardar y actualizar análisis", "Save & update analysis", "Salvar e atualizar análise")}
                </button>
              </div>
            </div>
          )}

          {/* Anti-Nocebo & No-SaMD footer */}
          <div className="rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-[11px] text-slate-600 leading-relaxed">
            <strong>{t("Referencia bibliográfica (No-SaMD):", "Bibliographic reference (Non-SaMD):", "Referência bibliográfica (Não-SaMD):")}</strong>{" "}
            {t(
              "Basado en tablas CPIC (CC0), FDA PGx y AEMPS MUH 16/2024. Siempre prevalece el informe validado del laboratorio y el criterio del médico o farmacéutico. Nunca suspendas ni cambies la dosis de un medicamento por tu cuenta.",
              "Based on CPIC (CC0), FDA PGx, and AEMPS MUH 16/2024 tables. The validated lab report and clinician judgment always take precedence. Never stop or alter medication doses on your own.",
              "Baseado nas tabelas CPIC (CC0), FDA PGx e AEMPS MUH 16/2024. Prevalece sempre o laudo laboratorial validado e o critério clínico. Nunca suspenda ou altere doses por conta própria.",
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
