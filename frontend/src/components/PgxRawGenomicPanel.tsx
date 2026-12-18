"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  Ban,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Cpu,
  Dna,
  FileCode2,
  Lock,
  ShieldAlert,
  Upload,
  XCircle,
} from "lucide-react";
import { useLocale } from "@/lib/i18n/LocaleContext";
import {
  getProviderDisplayLabel,
  parseRawGenomicFileLocal,
  toExploratoryGenotypes,
  type ExploratoryGeneFinding,
  type RawGenomicParseResult,
} from "@/lib/pgxGenomicLocalParser";
import {
  ASSAY_GENE_COVERAGE_MATRIX,
  getAssayModalityLabel,
  type RawGenomicModality,
} from "@/lib/pgxVariantCatalog";
import type { KnownGenotypeInput, ViewMode } from "@/lib/types";

interface Props {
  viewMode: ViewMode;
  relevantGenes: string[];
  existingGenotypes: KnownGenotypeInput[];
  /** Optional file auto-routed from Tab 1 ("Subir PDF / Foto"). */
  incomingFile?: File | null;
  onIncomingFileConsumed?: () => void;
  onApplyExploratoryGenotypes: (merged: KnownGenotypeInput[]) => void;
}

const ALL_24_GENES = Object.keys(ASSAY_GENE_COVERAGE_MATRIX);

export function PgxRawGenomicPanel({
  viewMode,
  relevantGenes,
  existingGenotypes,
  incomingFile,
  onIncomingFileConsumed,
  onApplyExploratoryGenotypes,
}: Props) {
  const { locale } = useLocale();
  const isPro = viewMode === "professional";
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const [heldFile, setHeldFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [progressPct, setProgressPct] = useState(0);
  const [linesScanned, setLinesScanned] = useState(0);
  const [progressStage, setProgressStage] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [rawResult, setRawResult] = useState<RawGenomicParseResult | null>(null);
  const [findings, setFindings] = useState<ExploratoryGeneFinding[]>([]);
  const [overrideBuild, setOverrideBuild] = useState<"GRCh37" | "GRCh38" | "">("");
  const [overrideModality, setOverrideModality] = useState<RawGenomicModality | "">("");
  const [selectedSampleIdx, setSelectedSampleIdx] = useState<number | null>(null);
  const [limitsAcknowledged, setLimitsAcknowledged] = useState(false);
  const [showAll24Matrix, setShowAll24Matrix] = useState(false);
  const [showOtherFindings, setShowOtherFindings] = useState(false);
  const [showLocusTable, setShowLocusTable] = useState(isPro);

  const t = (es: string, en: string, pt: string) =>
    locale === "en" ? en : locale === "pt" ? pt : es;

  const runParse = async (
    file: File,
    opts?: {
      build?: "GRCh37" | "GRCh38" | null;
      modality?: RawGenomicModality | null;
      sampleIdx?: number | null;
    },
  ) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setHeldFile(file);
    setBusy(true);
    setErrorMsg(null);
    setLimitsAcknowledged(false);
    setProgressPct(3);
    setLinesScanned(0);
    setProgressStage("container");

    try {
      const res = await parseRawGenomicFileLocal(file, {
        overrideBuild: opts?.build ?? null,
        overrideModality: opts?.modality ?? null,
        selectedSampleIndex: opts?.sampleIdx ?? null,
        signal: controller.signal,
        onProgress: (pct, lines, stage) => {
          setProgressPct(pct);
          setLinesScanned(lines);
          setProgressStage(stage);
        },
      });
      setRawResult(res);
      setFindings(res.findings);
      if (res.detectedBuild === "GRCh37" || res.detectedBuild === "GRCh38") {
        setOverrideBuild(res.detectedBuild);
      } else {
        setOverrideBuild("");
      }
      setOverrideModality(res.assayModality);
    } catch (err) {
      if (err instanceof Error && err.message === "CANCELLED_BY_USER") {
        setErrorMsg(
          t(
            "Lectura cancelada por el usuario. Memoria liberada.",
            "Scan cancelled by user. Memory cleared.",
            "Leitura cancelada pelo usuário. Memória liberada.",
          ),
        );
      } else {
        setErrorMsg(
          err instanceof Error
            ? err.message
            : t(
                "No se pudo leer este archivo genómico localmente.",
                "Could not parse this genomic file locally.",
                "Não foi possível ler este arquivo genômico localmente.",
              ),
        );
      }
      setRawResult(null);
      setFindings([]);
    } finally {
      setBusy(false);
      abortRef.current = null;
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  useEffect(() => {
    if (incomingFile) {
      onIncomingFileConsumed?.();
      void runParse(incomingFile);
    }
    return () => {
      abortRef.current?.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [incomingFile]);

  const handleCancel = () => {
    abortRef.current?.abort();
  };

  const handleApply = () => {
    if (!rawResult) return;
    const chosen = toExploratoryGenotypes(findings, rawResult.assayModality);
    const byGene = new Map<string, KnownGenotypeInput>();
    for (const ex of existingGenotypes) byGene.set(ex.gene, ex);
    for (const item of chosen) {
      const prev = byGene.get(item.gene);
      // Never downgrade an already confirmed clinical lab report with an exploratory raw file!
      if (prev && prev.evidence_status !== "exploratory_raw_unconfirmed" && prev.assay_modality === "validated_pgx_report") {
        continue;
      }
      byGene.set(item.gene, item);
    }
    onApplyExploratoryGenotypes(Array.from(byGene.values()));
  };

  const relevantSet = useMemo(() => new Set(relevantGenes), [relevantGenes]);
  const selectableCount = findings.filter((f) => f.selected && f.selectable).length;
  const positiveFindings = findings.filter((f) => f.isPositiveSignal);
  const relevantFindings = findings.filter((f) => relevantSet.has(f.gene));
  const otherFindings = findings.filter((f) => !relevantSet.has(f.gene));

  const matrixGenes = useMemo(() => {
    if (showAll24Matrix) return ALL_24_GENES;
    if (relevantGenes.length > 0) {
      const ordered = [...relevantGenes.filter((g) => g in ASSAY_GENE_COVERAGE_MATRIX)];
      for (const critical of ["CYP2D6", "CYP2C19", "DPYD", "TPMT", "HLA-B*57:01"]) {
        if (!ordered.includes(critical) && ordered.length < 8) ordered.push(critical);
      }
      return ordered;
    }
    return ["CYP2C19", "CYP2C9", "CYP2D6", "SLCO1B1", "VKORC1", "DPYD", "TPMT", "HLA-B*57:01"];
  }, [relevantGenes, showAll24Matrix]);

  const activeModality: RawGenomicModality = rawResult?.assayModality || "dtc_genotyping_array";

  const warningsList =
    locale === "en"
      ? rawResult?.warningsEn || []
      : locale === "pt"
        ? rawResult?.warningsPt || []
        : rawResult?.warningsEs || [];

  const renderCoverageBadge = (level: "covered" | "partial" | "not_evaluable") => {
    if (level === "covered") {
      return (
        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-900">
          <CheckCircle2 className="h-3 w-3" />
          {t("Cubierto*", "Covered*", "Coberto*")}
        </span>
      );
    }
    if (level === "partial") {
      return (
        <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-900">
          <AlertTriangle className="h-3 w-3" />
          {t("Parcial", "Partial", "Parcial")}
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2 py-0.5 text-[10px] font-bold text-rose-900">
        <Ban className="h-3 w-3" />
        {t("No evaluable", "Not evaluable", "Não avaliável")}
      </span>
    );
  };

  const renderFindingCard = (f: ExploratoryGeneFinding) => {
    const summaryText =
      locale === "en" ? f.summaryEn : locale === "pt" ? f.summaryPt : f.summaryEs;
    const limitText =
      locale === "en" ? f.limitationEn : locale === "pt" ? f.limitationPt : f.limitationEs;
    const isRelevant = relevantSet.has(f.gene);

    return (
      <div
        key={f.id}
        className={`rounded-xl border p-3 space-y-1.5 ${
          f.confidenceBadge === "not_evaluable"
            ? "border-slate-200 bg-slate-50/80 opacity-85"
            : f.isPositiveSignal
              ? "border-amber-300 bg-amber-50/60"
              : "border-slate-200 bg-white"
        }`}
      >
        <div className="flex items-start justify-between gap-2">
          <label
            className={`flex items-start gap-2.5 flex-1 min-w-0 ${
              f.selectable ? "cursor-pointer" : "cursor-not-allowed"
            }`}
          >
            <input
              type="checkbox"
              disabled={!f.selectable}
              checked={f.selected && f.selectable}
              onChange={(e) =>
                setFindings((prev) =>
                  prev.map((it) => (it.id === f.id ? { ...it, selected: e.target.checked } : it)),
                )
              }
              className="mt-1 h-4 w-4 accent-amber-600 disabled:opacity-40"
            />
            <div className="min-w-0 space-y-1">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="font-mono text-xs font-bold text-slate-900">{f.gene}</span>
                {f.diplotype && (
                  <span className="rounded bg-white px-1.5 py-0.5 font-mono text-[11px] font-semibold text-amber-900 ring-1 ring-amber-300">
                    {f.diplotype}
                  </span>
                )}
                {f.phenotype && f.isPositiveSignal && (
                  <span className="rounded-full bg-amber-600 px-2 py-0.5 font-mono text-[10px] font-extrabold text-white">
                    {f.phenotype} · {t("SIN CONFIRMAR", "UNCONFIRMED", "NÃO CONFIRMADO")}
                  </span>
                )}
                {f.isNonExculpatoryNegative && (
                  <span className="rounded-full bg-slate-200 px-2 py-0.5 text-[10px] font-bold text-slate-700">
                    {t("No excluyente", "Non-exculpatory", "Não excludente")}
                  </span>
                )}
                {f.confidenceBadge === "not_evaluable" && (
                  <span className="rounded-full bg-rose-100 px-2 py-0.5 text-[10px] font-bold text-rose-900">
                    {t("No evaluable aquí", "Not evaluable here", "Não avaliável aqui")}
                  </span>
                )}
                {f.phasingAmbiguous && (
                  <span className="rounded-full bg-rose-700 px-2 py-0.5 text-[10px] font-bold text-white">
                    {t("Fase cis/trans ambigua", "Ambiguous cis/trans phasing", "Fase cis/trans ambígua")}
                  </span>
                )}
                {isRelevant && (
                  <span className="rounded-full bg-indigo-100 px-2 py-0.5 text-[10px] font-bold text-indigo-900">
                    {t("Afecta tu receta actual", "Matches active Rx", "Relevante na receita")}
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-800 leading-relaxed">{summaryText}</p>
              <p className="text-[11px] text-amber-950/90 leading-snug">
                <strong>{t("Límite técnico:", "Technique limit:", "Limite técnico:")}</strong> {limitText}
              </p>
              {isPro && f.observedMarkersSummary && (
                <p className="font-mono text-[10px] text-slate-500">
                  {t("Marcadores leídos:", "Observed markers:", "Marcadores lidos:")} {f.observedMarkersSummary}
                </p>
              )}
            </div>
          </label>
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-4">
      {/* Zero-PHI & Streaming Explainer Dropzone */}
      <div className="rounded-xl border-2 border-dashed border-amber-300 bg-amber-50/40 p-4 sm:p-5 text-center space-y-2.5">
        <div className="mx-auto inline-flex h-10 w-10 items-center justify-center rounded-full bg-amber-100 text-amber-800">
          {isPro ? <FileCode2 className="h-5 w-5" /> : <Dna className="h-5 w-5" />}
        </div>
        <div className="text-sm font-bold text-slate-900">
          {isPro
            ? t(
                "Importar archivo genómico crudo: Array DTC (tellmeGen / 23andMe / Ancestry) o VCF/gVCF (WES / WGS)",
                "Import raw genomic file: DTC Array (tellmeGen / 23andMe / Ancestry) or WES/WGS VCF/gVCF",
                "Importar arquivo genômico bruto: Array DTC (tellmeGen / 23andMe) ou VCF/gVCF (WES / WGS)",
              )
            : t(
                "Sube tu archivo de ADN (tellmeGen, 23andMe, AncestryDNA, MyHeritage o VCF)",
                "Upload your raw DNA file (tellmeGen, 23andMe, AncestryDNA, MyHeritage, or VCF)",
                "Envie seu arquivo de DNA (tellmeGen, 23andMe, AncestryDNA, MyHeritage ou VCF)",
              )}
        </div>
        <p className="text-xs text-slate-700 max-w-lg mx-auto leading-relaxed">
          {t(
            "Streaming 100 % local en Web Worker aislado (0 % PHI · solo RAM): lee únicamente 46 marcadores farmacogenómicos CPIC/dbSNP y descarta al vuelo >99,98 % del genoma. Soporta .zip, .csv, .txt, .tsv, .vcf, .vcf.gz (BGZF) y .gvcf.gz multi-GB.",
            "100% local streaming inside an isolated Web Worker (0% PHI · RAM-only): inspects only 46 CPIC/dbSNP pharmacogenomic loci and discards >99.98% of the genome on the fly. Supports .zip, .csv, .txt, .tsv, .vcf, .vcf.gz (BGZF) & multi-GB .gvcf.gz.",
            "Streaming 100% local em Web Worker isolado (0% PHI · apenas RAM): lê somente 46 marcadores farmacogenômicos CPIC/dbSNP e descarta >99,98% do genoma na hora. Aceita .zip, .csv, .txt, .tsv, .vcf, .vcf.gz (BGZF) e .gvcf.gz.",
          )}
        </p>
        <div className="flex flex-wrap items-center justify-center gap-1.5 text-[10px] font-semibold text-slate-600">
          <span className="inline-flex items-center gap-1 rounded-full bg-white px-2 py-0.5 ring-1 ring-slate-200">
            <Lock className="h-3 w-3 text-emerald-700" />
            {t("Sin subida a servidor · Sin guardar en disco", "Zero server upload · Zero disk storage", "Sem envio ao servidor · Sem gravar no disco")}
          </span>
          <span className="inline-flex items-center gap-1 rounded-full bg-white px-2 py-0.5 ring-1 ring-slate-200">
            <Cpu className="h-3 w-3 text-indigo-700" />
            {t("No lee BRCA, APOE ni ancestría", "Never reads BRCA, APOE or ancestry", "Nunca lê BRCA, APOE ou ancestralidade")}
          </span>
        </div>

        <input
          ref={fileInputRef}
          type="file"
          accept=".zip,.csv,.csv.gz,.txt,.tsv,.vcf,.vcf.gz,.gvcf,.gvcf.gz,.gz"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) {
              setSelectedSampleIdx(null);
              void runParse(f);
            }
          }}
          className="hidden"
        />
        <div className="pt-1 flex flex-wrap items-center justify-center gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={() => fileInputRef.current?.click()}
            className="inline-flex items-center gap-2 rounded-xl bg-amber-700 px-4 py-2 text-xs font-bold text-white shadow-sm hover:bg-amber-800 disabled:opacity-50"
          >
            <Upload className="h-4 w-4" />
            {busy
              ? t("Escaneando en Web Worker local...", "Scanning in local Web Worker...", "Escaneando em Web Worker local...")
              : t("Elegir archivo ADN / VCF local", "Choose local DNA / VCF file", "Escolher arquivo DNA / VCF local")}
          </button>
          {busy && (
            <button
              type="button"
              onClick={handleCancel}
              className="inline-flex items-center gap-1 rounded-xl border border-rose-300 bg-white px-3 py-2 text-xs font-bold text-rose-700 hover:bg-rose-50"
            >
              <XCircle className="h-4 w-4" />
              {t("Cancelar", "Cancel", "Cancelar")}
            </button>
          )}
        </div>
        <p className="text-[10px] text-slate-500">
          {t(
            "Archivos de lecturas crudas (.fastq, .bam, .cram, .sam) están bloqueados por diseño (requieren pipeline de alineamiento/CNV).",
            "Raw read/alignment files (.fastq, .bam, .cram, .sam) are blocked by design (require external alignment/CNV pipeline).",
            "Arquivos brutos de leitura (.fastq, .bam, .cram, .sam) são bloqueados por segurança.",
          )}
        </p>
      </div>

      {/* Streaming Progress Bar */}
      {busy && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 space-y-1.5">
          <div className="flex items-center justify-between text-xs font-semibold text-amber-950">
            <span>
              {progressStage === "streaming_vcf"
                ? t(
                    `Transmitiendo VCF/gVCF en memoria O(1)... (${linesScanned.toLocaleString()} líneas)`,
                    `Streaming VCF/gVCF in O(1) memory... (${linesScanned.toLocaleString()} lines)`,
                    `Transmitindo VCF/gVCF em memória O(1)... (${linesScanned.toLocaleString()} linhas)`,
                  )
                : t(
                    `Leyendo marcadores PGx localmente... (${linesScanned.toLocaleString()} líneas)`,
                    `Scanning PGx markers locally... (${linesScanned.toLocaleString()} lines)`,
                    `Lendo marcadores PGx localmente... (${linesScanned.toLocaleString()} linhas)`,
                  )}
            </span>
            <span>{progressPct}%</span>
          </div>
          <div className="h-2 w-full rounded-full bg-amber-200 overflow-hidden">
            <div
              className="h-full bg-amber-700 transition-all"
              style={{ width: `${Math.max(6, progressPct)}%` }}
            />
          </div>
        </div>
      )}

      {/* Error Message */}
      {errorMsg && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-900 flex items-start gap-2">
          <AlertTriangle className="h-4 w-4 text-rose-600 shrink-0 mt-0.5" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Multi-Sample VCF Anonymized Selector (0% PHI) */}
      {rawResult?.needsSampleSelection && heldFile && (
        <div className="rounded-xl border border-sky-300 bg-sky-50 p-4 space-y-2.5">
          <div className="flex items-center gap-2 text-xs font-bold text-sky-950">
            <ShieldAlert className="h-4 w-4 text-sky-700" />
            <span>
              {t(
                `VCF multi-muestra detectado (${rawResult.sampleCount} columnas) — selecciona el índice anonimizado:`,
                `Multi-sample VCF detected (${rawResult.sampleCount} columns) — select anonymized column index:`,
                `VCF multi-amostra detectado (${rawResult.sampleCount} colunas) — selecione o índice anonimizado:`,
              )}
            </span>
          </div>
          <p className="text-[11px] text-sky-900">
            {t(
              "Por privacidad (0 % PHI), Pascal oculta los encabezados de muestra hospitalarios que suelen incluir nombres o NHC.",
              "For 0% PHI privacy, Pascal hides hospital sample headers that often contain names or MRNs.",
              "Por privacidade (0% PHI), o Pascal oculta identificadores de amostra hospitalares.",
            )}
          </p>
          <div className="flex flex-wrap gap-2">
            {(rawResult.anonymizedSampleLabels || []).map((lbl, idx) => (
              <button
                key={lbl}
                type="button"
                onClick={() => {
                  setSelectedSampleIdx(idx);
                  void runParse(heldFile, {
                    build: overrideBuild || null,
                    modality: overrideModality || null,
                    sampleIdx: idx,
                  });
                }}
                className="rounded-lg bg-white px-3 py-1.5 text-xs font-bold text-sky-950 ring-1 ring-sky-300 hover:bg-sky-100"
              >
                {lbl}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Parsed Results Area */}
      {rawResult && !rawResult.needsSampleSelection && (
        <div className="space-y-4">
          {/* Auto-Detected Technique & Reference Build Bar (with manual override) */}
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-2.5">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="rounded-full bg-amber-100 px-2.5 py-0.5 font-bold text-amber-950">
                  {getProviderDisplayLabel(rawResult.detectedProvider, locale)}
                </span>
                <span className="rounded-full bg-white px-2.5 py-0.5 font-mono text-[11px] font-bold text-slate-800 ring-1 ring-slate-200">
                  {rawResult.detectedBuild}
                </span>
                <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-semibold text-slate-600 ring-1 ring-slate-200 uppercase">
                  {rawResult.containerKind}
                </span>
                <span className="text-[11px] text-slate-600">
                  {rawResult.markersObservedCount}/{rawResult.markersTotalCount}{" "}
                  {t("marcadores PGx cubiertos", "PGx loci covered", "marcadores PGx cobertos")} ·{" "}
                  {rawResult.linesScanned.toLocaleString()} {t("líneas", "lines", "linhas")}
                </span>
              </div>
            </div>

            {isPro && heldFile && (
              <div className="flex flex-wrap items-center gap-2 pt-1 border-t border-slate-200/80 text-[11px]">
                <label className="flex items-center gap-1.5 text-slate-700 font-semibold">
                  <span>{t("Técnica:", "Modality:", "Técnica:")}</span>
                  <select
                    value={overrideModality || rawResult.assayModality}
                    onChange={(e) => {
                      const nextMod = e.target.value as RawGenomicModality;
                      setOverrideModality(nextMod);
                      void runParse(heldFile, {
                        build: overrideBuild || null,
                        modality: nextMod,
                        sampleIdx: selectedSampleIdx,
                      });
                    }}
                    className="rounded-lg border border-slate-300 bg-white px-2 py-1 text-[11px] font-semibold text-slate-900"
                  >
                    <option value="dtc_genotyping_array">Microarray DTC</option>
                    <option value="clinical_wes_vcf">Exoma Clínico (WES VCF)</option>
                    <option value="clinical_wgs_vcf">Genoma Completo (WGS VCF)</option>
                    <option value="clinical_gvcf">gVCF Clínico (con bloques ref.)</option>
                  </select>
                </label>
                <label className="flex items-center gap-1.5 text-slate-700 font-semibold">
                  <span>{t("Genoma ref.:", "Ref build:", "Genoma ref.:")}</span>
                  <select
                    value={overrideBuild || (rawResult.detectedBuild === "GRCh38" ? "GRCh38" : "GRCh37")}
                    onChange={(e) => {
                      const nextBuild = e.target.value as "GRCh37" | "GRCh38";
                      setOverrideBuild(nextBuild);
                      void runParse(heldFile, {
                        build: nextBuild,
                        modality: overrideModality || rawResult.assayModality,
                        sampleIdx: selectedSampleIdx,
                      });
                    }}
                    className="rounded-lg border border-slate-300 bg-white px-2 py-1 text-[11px] font-semibold text-slate-900"
                  >
                    <option value="GRCh37">GRCh37 / hg19</option>
                    <option value="GRCh38">GRCh38 / hg38</option>
                  </select>
                </label>
              </div>
            )}
          </div>

          {/* Technical Warnings (Build Conflict, CHM13, MT 16571, Strand Inversion, Unfiltered VCF) */}
          {warningsList.length > 0 && (
            <div className="rounded-xl border border-rose-300 bg-rose-50 p-3 space-y-1.5 text-xs text-rose-950">
              {warningsList.map((w, idx) => (
                <div key={idx} className="flex items-start gap-2">
                  <AlertTriangle className="h-4 w-4 text-rose-600 shrink-0 mt-0.5" />
                  <span>{w}</span>
                </div>
              ))}
            </div>
          )}

          {/* PATIENT / CAREGIVER LENS: Dual Anti-Nocebo Card ("Qué SÍ revisó / Qué NO puede ver") */}
          {!isPro && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs">
              <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-3 space-y-1">
                <div className="font-bold text-emerald-950 flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-700 shrink-0" />
                  <span>{t("Qué SÍ revisó Pascal", "What Pascal checked", "O que o Pascal revisou")}</span>
                </div>
                <p className="text-emerald-900 leading-relaxed">
                  {t(
                    `Buscó localmente señales frecuentes en los principales genes de medicamentos (${getAssayModalityLabel(activeModality, "es")}) para ayudarte a preparar mejores preguntas para tu médico.`,
                    `Scanned locally for common medication-response markers (${getAssayModalityLabel(activeModality, "en")}) to help you prepare questions for your doctor.`,
                    `Buscou localmente sinais comuns nos principais genes de medicamentos (${getAssayModalityLabel(activeModality, "pt")}) para ajudar na conversa com seu médico.`,
                  )}
                </p>
              </div>
              <div className="rounded-xl border border-amber-300 bg-amber-50 p-3 space-y-1">
                <div className="font-bold text-amber-950 flex items-center gap-1.5">
                  <AlertTriangle className="h-4 w-4 text-amber-700 shrink-0" />
                  <span>{t("Qué NO puede ver este archivo", "What this file CANNOT see", "O que este arquivo NÃO consegue ver")}</span>
                </div>
                <ul className="list-disc pl-4 space-y-0.5 text-amber-950">
                  <li>
                    {t(
                      "No detecta variantes raras ni sustituye un examen farmacogenético clínico certificado.",
                      "Misses rare variants and never replaces a certified clinical pharmacogenetic test.",
                      "Não detecta variantes raras nem substitui um exame farmacogenético clínico.",
                    )}
                  </li>
                  <li>
                    {t(
                      "No puede evaluar copias de CYP2D6 (codeína/tramadol) ni tipificación HLA completa (abacavir/alopurinol/carbamazepina).",
                      "Cannot evaluate CYP2D6 copy numbers (codeine/tramadol) or full HLA typing (abacavir/allopurinol/carbamazepine).",
                      "Não avalia cópias de CYP2D6 (codeína/tramadol) nem tipagem HLA completa.",
                    )}
                  </li>
                  <li>
                    <strong>
                      {t(
                        "Regla de oro: nunca suspendas ni cambies un remedio por este archivo sin confirmarlo con tu médico.",
                        "Golden rule: never stop or change any medicine based on this file without confirming with your doctor.",
                        "Regra de ouro: nunca suspenda ou mude um remédio por este arquivo sem confirmar com seu médico.",
                      )}
                    </strong>
                  </li>
                </ul>
              </div>
            </div>
          )}

          {/* PROFESSIONAL LENS: Dynamic Assay Coverage Traffic-Light Matrix */}
          {isPro && (
            <div className="rounded-xl border border-slate-200 bg-white p-3.5 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="text-xs font-bold text-slate-900">
                  {t(
                    `Matriz de Cobertura y Límites — ${getAssayModalityLabel(activeModality, "es")}`,
                    `Assay Coverage & Limitations Matrix — ${getAssayModalityLabel(activeModality, "en")}`,
                    `Matriz de Cobertura e Limites — ${getAssayModalityLabel(activeModality, "pt")}`,
                  )}
                </div>
                <button
                  type="button"
                  onClick={() => setShowAll24Matrix((v) => !v)}
                  className="inline-flex items-center gap-1 text-[11px] font-semibold text-indigo-700 hover:underline"
                >
                  {showAll24Matrix
                    ? t("Mostrar solo relevantes", "Show relevant genes only", "Mostrar apenas relevantes")
                    : t("Ver los 24 farmacogenes", "View all 24 pharmacogenes", "Ver todos os 24 farmacogenes")}
                  {showAll24Matrix ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                </button>
              </div>
              <div className="divide-y divide-slate-100 rounded-lg border border-slate-100 text-[11px]">
                {matrixGenes.map((gene) => {
                  const cell = ASSAY_GENE_COVERAGE_MATRIX[gene]?.[activeModality];
                  if (!cell) return null;
                  const desc = locale === "en" ? cell.shortEn : locale === "pt" ? cell.shortPt : cell.shortEs;
                  return (
                    <div key={gene} className="flex flex-wrap sm:flex-nowrap items-center justify-between gap-2 px-2.5 py-1.5">
                      <div className="flex items-center gap-2 shrink-0 min-w-[110px]">
                        <span className="font-mono font-bold text-slate-900">{gene}</span>
                        {relevantSet.has(gene) && (
                          <span className="rounded bg-indigo-50 px-1.5 py-0.5 text-[9px] font-bold text-indigo-800">
                            Rx
                          </span>
                        )}
                      </div>
                      <span className="text-slate-600 flex-1 leading-snug">{desc}</span>
                      <div className="shrink-0">{renderCoverageBadge(cell.level)}</div>
                    </div>
                  );
                })}
              </div>
              <p className="text-[10px] text-slate-500">
                {t(
                  "* Incluso en genes con alta cobertura en gVCF, Pascal mantiene todos los archivos crudos en Carril 2 exploratorio hasta contar con informe clínico PGx validado. Al aplicar, Pascal evaluará la certeza por origen y te indicará si basta el dato actual, una prueba dirigida específica o un panel PGx (en >95 % de los casos no hace falta un WGS).",
                  "* Even for high-coverage gVCF genes, Pascal keeps all raw files strictly in exploratory Lane 2 until a validated clinical PGx lab report is available. Once applied, Pascal grades origin certainty and recommends the exact targeted clinical test vs. WGS.",
                  "* Mesmo em genes com alta cobertura em gVCF, o Pascal mantém arquivos brutos no Carril 2 exploratório até confirmação clínica. Ao aplicar, o Pascal mostra a certeza por origem e indica se basta o dado atual ou um exame clínico dirigido (sem precisar de WGS na maioria dos casos).",
                )}
              </p>
            </div>
          )}

          {/* Findings List (Relevant to active prescription first!) */}
          <div className="space-y-2.5">
            <div className="flex items-center justify-between text-xs font-bold text-slate-900">
              <span>
                {positiveFindings.length > 0
                  ? t(
                      `${positiveFindings.length} señal(es) exploratoria(s) detectada(s) (Carril 2 · SIN CONFIRMAR)`,
                      `${positiveFindings.length} exploratory signal(s) detected (Lane 2 · UNCONFIRMED)`,
                      `${positiveFindings.length} sinal(is) exploratório(s) detectado(s) (Carril 2 · NÃO CONFIRMADO)`,
                    )
                  : t(
                      "Sin señales variantes positivas en los marcadores cubiertos (no excluyente)",
                      "No positive variant signals in covered markers (non-exculpatory)",
                      "Sem sinais variantes positivos nos marcadores cobertos (não excludente)",
                    )}
              </span>
            </div>

            {relevantFindings.length > 0 && (
              <div className="space-y-2">
                {relevantFindings.map(renderFindingCard)}
              </div>
            )}

            {otherFindings.length > 0 && (
              <div className="space-y-2">
                {relevantFindings.length > 0 && !isPro ? (
                  <button
                    type="button"
                    onClick={() => setShowOtherFindings((v) => !v)}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600 hover:text-slate-900"
                  >
                    {showOtherFindings ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                    {t(
                      `Otros ${otherFindings.length} gen(es) leídos (fuera de tu lista actual de remedios)`,
                      `${otherFindings.length} other scanned gene(s) (outside current medication list)`,
                      `Outros ${otherFindings.length} gene(s) lidos (fora da lista atual)`,
                    )}
                  </button>
                ) : null}
                {(relevantFindings.length === 0 || isPro || showOtherFindings) && (
                  <div className="space-y-2">{otherFindings.map(renderFindingCard)}</div>
                )}
              </div>
            )}
          </div>

          {/* Professional Per-Locus Verification Table */}
          {isPro && rawResult.allSiteDetails.some((s) => s.status !== "MISSING_OR_NO_CALL") && (
            <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
              <button
                type="button"
                onClick={() => setShowLocusTable((v) => !v)}
                className="w-full flex items-center justify-between px-3.5 py-2.5 bg-slate-50 text-xs font-bold text-slate-800 hover:bg-slate-100"
              >
                <span>
                  {t(
                    "Tabla técnica de verificación por locus (rsID · GT · DP · GQ · FILTER)",
                    "Per-locus technical verification table (rsID · GT · DP · GQ · FILTER)",
                    "Tabela técnica de verificação por locus (rsID · GT · DP · GQ · FILTER)",
                  )}
                </span>
                {showLocusTable ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
              </button>
              {showLocusTable && (
                <div className="max-h-56 overflow-auto">
                  <table className="w-full text-left text-[11px]">
                    <thead className="bg-slate-100 text-slate-700 sticky top-0">
                      <tr>
                        <th className="px-2.5 py-1.5">Gen</th>
                        <th className="px-2.5 py-1.5">rsID / Alelo</th>
                        <th className="px-2.5 py-1.5">GT (+)</th>
                        <th className="px-2.5 py-1.5">DP / GQ</th>
                        <th className="px-2.5 py-1.5">FILTER</th>
                        <th className="px-2.5 py-1.5">Estado</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 font-mono">
                      {rawResult.allSiteDetails
                        .filter((s) => s.status !== "MISSING_OR_NO_CALL")
                        .map((s) => (
                          <tr
                            key={s.markerId}
                            className={
                              s.status === "CONFIRMED_VARIANT"
                                ? "bg-amber-50/70 font-semibold text-amber-950"
                                : s.status === "LOW_QUAL_FILTERED" || s.status === "STRAND_BLOCKED"
                                  ? "bg-rose-50/60 text-rose-900"
                                  : "text-slate-700"
                            }
                          >
                            <td className="px-2.5 py-1">{s.gene}</td>
                            <td className="px-2.5 py-1">
                              {s.rsid} <span className="text-slate-500">({s.starAllele})</span>
                            </td>
                            <td className="px-2.5 py-1">{s.genotypePlus || "—"}</td>
                            <td className="px-2.5 py-1">
                              {s.dp ?? "—"} / {s.gq ?? "—"}
                            </td>
                            <td className="px-2.5 py-1">{s.filter || "—"}</td>
                            <td className="px-2.5 py-1 font-sans">
                              {s.status === "CONFIRMED_VARIANT"
                                ? t("Variante", "Variant", "Variante")
                                : s.status === "CONFIRMED_REF"
                                  ? t("Ref", "Ref", "Ref")
                                  : s.notes[0] || s.status}
                            </td>
                          </tr>
                        ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {/* Mandatory Human Acknowledgement + Apply Button */}
          {selectableCount > 0 && (
            <div className="space-y-3 rounded-xl border border-amber-300 bg-amber-50/80 p-3.5">
              <label className="flex items-start gap-2.5 cursor-pointer text-xs text-amber-950">
                <input
                  type="checkbox"
                  checked={limitsAcknowledged}
                  onChange={(e) => setLimitsAcknowledged(e.target.checked)}
                  className="mt-0.5 h-4 w-4 accent-amber-700"
                />
                <span>
                  {isPro
                    ? t(
                        "Comprendo los límites técnicos de este archivo crudo (variantes raras, regiones no capturadas, faseado y CNV/HLA). Estas señales se cargan en Carril 2 exploratorio (RAM-only) para documentar brechas y valorar confirmación en laboratorio clínico.",
                        "I understand the technical limits of this raw genomic file (rare variants, uncaptured regions, phasing & CNV/HLA). Signals load in exploratory Lane 2 (RAM-only) to document gaps and guide clinical lab confirmation.",
                        "Compreendo os limites técnicos deste arquivo bruto (variantes raras, regiões não capturadas, faseamento e CNV/HLA). Os sinais carregam no Carril 2 exploratório (apenas RAM) para orientar confirmação clínica.",
                      )
                    : t(
                        "Entiendo que este archivo de ADN es solo orientativo, tiene límites técnicos y que NO debo suspender ni cambiar mis medicamentos sin confirmarlo con mi médico.",
                        "I understand this raw DNA file is exploratory only, has technical limits, and I must NOT stop or change any medication without confirming with my doctor.",
                        "Entendo que este arquivo de DNA é apenas orientativo, possui limites técnicos e que NÃO devo suspender ou mudar medicamentos sem confirmar com meu médico.",
                      )}
                </span>
              </label>

              <button
                type="button"
                disabled={!limitsAcknowledged}
                onClick={handleApply}
                className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-amber-700 px-4 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-amber-800 disabled:opacity-45 disabled:cursor-not-allowed"
              >
                <Dna className="h-4 w-4" />
                {isPro
                  ? t(
                      `Aplicar ${selectableCount} señal(es) exploratoria(s) al análisis (Carril 2 · RAM)`,
                      `Apply ${selectableCount} exploratory signal(s) to analysis (Lane 2 · RAM)`,
                      `Aplicar ${selectableCount} sinal(is) exploratório(s) à análise (Carril 2 · RAM)`,
                    )
                  : t(
                      `Usar ${selectableCount} señal(es) como dato orientativo para mi consulta`,
                      `Use ${selectableCount} signal(s) as exploratory info for my visit`,
                      `Usar ${selectableCount} sinal(is) como dado orientativo para minha consulta`,
                    )}
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
