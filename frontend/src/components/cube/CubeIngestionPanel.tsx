"use client";

import { useRef, useState } from "react";
import { unzipSync, strFromU8 } from "fflate";
import {
  AlertCircle,
  ChevronDown,
  ChevronUp,
  Compass,
  FileUp,
  FolderArchive,
  Globe2,
  Info,
  Layers,
  Loader2,
  ShieldCheck,
  Sliders,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import {
  classifyDroppedFile,
  DEMO_SLICE_PRESETS,
  evaluateCubeTriage,
  parseClinicalReportText,
  parseDtcRawText,
  parseVcfText,
  reconcileEvidenceSources,
  type CubeQueryRequest,
  type EvidenceSource,
  type GenomeBuild,
  type ReconciledEvidenceBundle,
  type TriageDecisionResponse,
  type WgsFolderGuidance,
} from "@/lib/cube";
import { extractCubePdfLocally } from "@/lib/cubeBrowserPdf";
import { streamGenomicFileInWorker, type StreamParseHandle } from "@/lib/cubeStreamClient";

interface CubeIngestionPanelProps {
  activeRequest: CubeQueryRequest;
  onLoadPreset: (req: CubeQueryRequest) => void;
  onApplyReconciledSources: (bundle: ReconciledEvidenceBundle) => void;
  onUpdatePatientMeta: (patch: Partial<CubeQueryRequest["patient"]>) => void;
  onUpdateDrugs: (activeDrugs: string[], plannedDrugs: string[]) => void;
}

const ANCESTRY_OPTIONS: Array<{ code: string; label: string }> = [
  { code: "EUR", label: "Europea" },
  { code: "AMR", label: "Latinoamericana / Indígena" },
  { code: "AFR", label: "Africana" },
  { code: "EAS", label: "Asia del Este" },
  { code: "SAS", label: "Asia del Sur" },
  { code: "MENA", label: "Medio Oriente / Norte África" },
];

export function CubeIngestionPanel({
  activeRequest,
  onLoadPreset,
  onApplyReconciledSources,
  onUpdatePatientMeta,
  onUpdateDrugs,
}: CubeIngestionPanelProps) {
  const [sources, setSources] = useState<EvidenceSource[]>([]);
  const [wgsGuidance, setWgsGuidance] = useState<WgsFolderGuidance | null>(null);
  const [pastedText, setPastedText] = useState("");
  const [userAttestedClia, setUserAttestedClia] = useState(false);
  const [explicitBuild, setExplicitBuild] = useState<GenomeBuild>("UNKNOWN");
  const [parseStatus, setParseStatus] = useState<string | null>(null);
  const [streamProgress, setStreamProgress] = useState<{ pct: number; label: string } | null>(null);
  const activeStreamRef = useRef<StreamParseHandle | null>(null);
  const [reconciledPreview, setReconciledPreview] = useState<ReconciledEvidenceBundle | null>(null);

  // Expanded Complementary Clinical Scores & Ancestry Admixture toggles
  const [showComplementaryScores, setShowComplementaryScores] = useState(true);
  const [showAdmixtureHelper, setShowAdmixtureHelper] = useState(false);

  // Capa 0 Triage Assistant state
  const [showTriage, setShowTriage] = useState(false);
  const [triageMode, setTriageMode] = useState<"PREEXISTING_IN_HAND" | "DE_NOVO_ORDER">("PREEXISTING_IN_HAND");
  const [triageUrgent, setTriageUrgent] = useState(false);
  const [triageOnco, setTriageOnco] = useState(false);
  const [triageComprehensive, setTriageComprehensive] = useState(false);
  const [triageResult, setTriageResult] = useState<TriageDecisionResponse | null>(null);
  const [triageLoading, setTriageLoading] = useState(false);

  const [drugsInput, setDrugsInput] = useState(
    [...activeRequest.exposures.active_drugs, ...activeRequest.exposures.planned_drugs].join(", "),
  );

  const handleCancelStream = () => {
    activeStreamRef.current?.cancel();
    activeStreamRef.current = null;
    setStreamProgress(null);
  };

  const handleFileChange = async (file: File | null) => {
    if (!file) return;
    setParseStatus(null);
    const guide = classifyDroppedFile(file.name, file.size);
    if (guide.kind === "WGS_ARCHIVE_UNBLOCKER" || guide.kind === "UNSUPPORTED") {
      setWgsGuidance(guide);
      return;
    }
    setWgsGuidance(null);

    const lower = file.name.toLowerCase();
    try {
      let src: EvidenceSource;
      let extraMeta = "";

      if (lower.endsWith(".pdf")) {
        src = await extractCubePdfLocally(file, userAttestedClia, (pct, msg) =>
          setStreamProgress({ pct, label: msg }),
        );
      } else if (lower.endsWith(".zip")) {
        setStreamProgress({ pct: 30, label: "Descomprimiendo ZIP en tu dispositivo…" });
        const buf = new Uint8Array(await file.arrayBuffer());
        try {
          const unzipped = unzipSync(buf);
          const entryName = Object.keys(unzipped).find(
            (k) => /\.(txt|csv|tsv|vcf|gvcf)$/i.test(k) && !k.startsWith("__MACOSX"),
          );
          if (!entryName) {
            throw new Error("No se encontró un archivo .txt/.csv/.vcf válido dentro del ZIP.");
          }
          const innerText = strFromU8(unzipped[entryName]);
          src =
            entryName.toLowerCase().includes(".vcf") || innerText.startsWith("##fileformat=VCF")
              ? parseVcfText(innerText, `${file.name} -> ${entryName}`, {
                  explicitBuildOverride: explicitBuild !== "UNKNOWN" ? explicitBuild : null,
                  isCliaClinical: userAttestedClia,
                })
              : parseDtcRawText(innerText, `${file.name} -> ${entryName}`);
          src.rawLinesScanned = innerText.split(/\r?\n/).length;
        } finally {
          buf.fill(0);
        }
      } else {
        const handle = streamGenomicFileInWorker({
          file,
          explicitBuildOverride: explicitBuild !== "UNKNOWN" ? explicitBuild : null,
          isCliaClinical: userAttestedClia,
          onProgress: (pct, mbRead, linesScanned) => {
            setStreamProgress({
              pct,
              label: `Leyendo archivo en tu dispositivo: ${pct}% (${mbRead} MB · ${linesScanned.toLocaleString("es-ES")} líneas)…`,
            });
          },
        });
        activeStreamRef.current = handle;
        const result = await handle.promise;
        activeStreamRef.current = null;
        src = result.source;
        src.rawLinesScanned = result.linesScanned;
        extraMeta = ` · ${result.linesScanned.toLocaleString("es-ES")} líneas escaneadas localmente`;
      }

      const nextSources = [...sources, src];
      setSources(nextSources);
      const merged = reconcileEvidenceSources(nextSources);
      setReconciledPreview(merged);
      setParseStatus(
        src.buildBlockedReason
          ? `Referencia bloqueada: ${src.buildBlockedReason}`
          : `Archivo leído 100 % en tu dispositivo: ${src.observations.length} marcadores detectados (${src.assay.platform}${extraMeta}).`,
      );
    } catch (err) {
      setParseStatus(
        `Error leyendo archivo localmente: ${err instanceof Error ? err.message : "formato inválido"}`,
      );
    } finally {
      activeStreamRef.current = null;
      setStreamProgress(null);
    }
  };

  const handleAddPastedReport = () => {
    if (!pastedText.trim()) return;
    const src = parseClinicalReportText(pastedText, "Informe pegado (datos personales borrados)", userAttestedClia);
    src.rawLinesScanned = pastedText.split(/\r?\n/).filter((l) => l.trim().length > 0).length;
    const nextSources = [...sources, src];
    setSources(nextSources);
    const merged = reconcileEvidenceSources(nextSources);
    setReconciledPreview(merged);
    setPastedText("");
    setParseStatus(`Texto procesado localmente (${src.observations.length} hallazgos encontrados).`);
  };

  const handleRemoveSource = (sourceId: string) => {
    const next = sources.filter((s) => s.sourceId !== sourceId);
    setSources(next);
    setReconciledPreview(next.length > 0 ? reconcileEvidenceSources(next) : null);
  };

  const handleRunTriage = async () => {
    setTriageLoading(true);
    try {
      const res = await evaluateCubeTriage({
        acquisition_mode: triageMode,
        has_preexisting_dtc_file: triageMode === "PREEXISTING_IN_HAND",
        age: activeRequest.patient.age,
        ancestry_weights: activeRequest.patient.ancestry_weights,
        urgent_rx_or_surgery_lt14d: triageUrgent,
        active_oncology: triageOnco,
        multimorbid_elderly: activeRequest.patient.age >= 65,
        wants_comprehensive_prevention: triageComprehensive,
      });
      setTriageResult(res);
    } finally {
      setTriageLoading(false);
    }
  };

  const updateLabField = (key: string, rawVal: string) => {
    const nextLabs = { ...(activeRequest.patient.labs || {}) };
    if (rawVal.trim() === "") {
      delete nextLabs[key];
    } else {
      const num = Number(rawVal);
      if (Number.isFinite(num)) nextLabs[key] = num;
    }
    onUpdatePatientMeta({ labs: nextLabs });
  };

  const toggleTag = (field: "established_diagnoses" | "family_history_premature", tag: string) => {
    const curr = new Set(activeRequest.patient[field] || []);
    if (curr.has(tag)) curr.delete(tag);
    else curr.add(tag);
    onUpdatePatientMeta({ [field]: Array.from(curr) });
  };

  const updateAdmixtureWeight = (code: string, pctVal: number) => {
    const next = { ...activeRequest.patient.ancestry_weights, [code]: Math.max(0, pctVal) / 100 };
    const total = Object.values(next).reduce((a, b) => a + b, 0);
    if (total > 0) {
      const norm: Record<string, number> = {};
      for (const [k, v] of Object.entries(next)) {
        if (v > 0) norm[k] = Math.round((v / total) * 1000) / 1000;
      }
      onUpdatePatientMeta({ ancestry_weights: norm });
    }
  };

  const dominantAnc =
    Object.entries(activeRequest.patient.ancestry_weights).sort((a, b) => b[1] - a[1])[0]?.[0] ||
    "EUR";

  return (
    <div className="space-y-4">
      {/* Demo Slices Quick Switcher */}
      <div className="rounded-3xl border border-slate-200 bg-white p-4 shadow-2xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="flex items-center gap-1.5 text-sm font-extrabold text-slate-900">
              <Sparkles className="h-4 w-4 text-teal-600" />
              Ejemplos interactivos para explorar el Cubo en 1 clic
            </h2>
            <p className="text-xs text-slate-600">
              Prueba distintos escenarios reales (alerta rara en chip casero, geriatría con warfarina, genoma completo con colesterol Lipoproteína(a) y mezcla de varias pruebas).
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowTriage((p) => !p)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-bold text-indigo-950 hover:bg-indigo-100"
          >
            <Compass className="h-3.5 w-3.5" />
            {showTriage ? "Ocultar guía de elección de examen" : "¿Ya tengo test o cuál me conviene pedir?"}
          </button>
        </div>

        <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
          {DEMO_SLICE_PRESETS.map((preset) => {
            const active = activeRequest.case_id === preset.request.case_id;
            return (
              <button
                key={preset.id}
                type="button"
                onClick={() => {
                  setDrugsInput(
                    [...preset.request.exposures.active_drugs, ...preset.request.exposures.planned_drugs].join(", "),
                  );
                  onLoadPreset(preset.request);
                }}
                className={`rounded-2xl border p-3 text-left transition ${
                  active
                    ? "border-teal-600 bg-teal-50 ring-1 ring-teal-600"
                    : "border-slate-200 bg-slate-50/70 hover:border-teal-300 hover:bg-white"
                }`}
              >
                <span className="inline-block rounded-full bg-teal-700 px-2.5 py-0.5 text-[10px] font-bold text-white">
                  {preset.badge}
                </span>
                <p className="mt-1.5 text-xs font-extrabold text-slate-900">{preset.title}</p>
                <p className="mt-0.5 text-[11px] text-slate-600">{preset.subtitle}</p>
              </button>
            );
          })}
        </div>

        {/* Capa 0 Triage Frontier Panel */}
        {showTriage && (
          <div className="mt-4 rounded-2xl border border-indigo-200 bg-indigo-50/60 p-4 text-xs space-y-3">
            <p className="font-extrabold text-indigo-950">
              Guía de Decisión Inicial · ¿Aprovechar tu archivo actual o solicitar un examen médico nuevo?
            </p>
            <div className="flex flex-wrap gap-3">
              <label className="inline-flex items-center gap-1.5 font-semibold">
                <input
                  type="radio"
                  checked={triageMode === "PREEXISTING_IN_HAND"}
                  onChange={() => setTriageMode("PREEXISTING_IN_HAND")}
                />
                Ya tengo un archivo de prueba casera (tellmeGen / 23andMe)
              </label>
              <label className="inline-flex items-center gap-1.5 font-semibold">
                <input
                  type="radio"
                  checked={triageMode === "DE_NOVO_ORDER"}
                  onChange={() => setTriageMode("DE_NOVO_ORDER")}
                />
                Voy a hacerme una prueba nueva hoy
              </label>
            </div>
            <div className="flex flex-wrap gap-4">
              <label className="inline-flex items-center gap-1.5">
                <input type="checkbox" checked={triageUrgent} onChange={(e) => setTriageUrgent(e.target.checked)} />
                Necesito iniciar medicamento o cirugía en &lt;14 días
              </label>
              <label className="inline-flex items-center gap-1.5">
                <input type="checkbox" checked={triageOnco} onChange={(e) => setTriageOnco(e.target.checked)} />
                Tratamiento oncológico activo
              </label>
              <label className="inline-flex items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={triageComprehensive}
                  onChange={(e) => setTriageComprehensive(e.target.checked)}
                />
                Busco prevención completa en un solo estudio
              </label>
            </div>
            <button
              type="button"
              onClick={handleRunTriage}
              disabled={triageLoading}
              className="rounded-xl bg-indigo-600 px-4 py-2 font-extrabold text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              {triageLoading ? "Evaluando estrategia…" : "Ver recomendación de examen"}
            </button>

            {triageResult && (
              <div className="rounded-xl bg-white p-3.5 ring-1 ring-indigo-200 space-y-1.5">
                <p className="font-extrabold text-slate-900">
                  Recomendación: {triageResult.empirical_bridge_advice}
                </p>
                <p className="text-slate-700">{triageResult.rationale}</p>
                <p className="font-semibold text-rose-800">
                  Qué NO conviene pedir: {triageResult.what_not_to_order.join(" · ")}
                </p>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Multi-Source Local Zero-Upload Ingestion + Complementary Clinical Scores & Ancestry */}
      <div className="grid gap-4 lg:grid-cols-12">
        {/* Left: Local File & Report Upload */}
        <div className="lg:col-span-6 rounded-3xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="flex items-center gap-1.5 text-sm font-extrabold text-slate-900">
              <FileUp className="h-4 w-4 text-teal-600" />
              Cargar tus archivos o informes (100 % privado en tu equipo)
            </h3>
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-bold text-emerald-900 ring-1 ring-emerald-200">
              <ShieldCheck className="h-3.5 w-3.5" /> No sube tu ADN a internet
            </span>
          </div>

          <div className="rounded-2xl border border-dashed border-teal-300 bg-teal-50/40 p-3.5 text-xs space-y-2.5">
            <div className="flex flex-wrap items-center gap-3">
              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl bg-teal-600 px-3.5 py-2 font-extrabold text-white shadow-2xs hover:bg-teal-700">
                <FileUp className="h-3.5 w-3.5" />
                Elegir archivo (.txt · .zip · .vcf.gz · .pdf)
                <input
                  type="file"
                  className="hidden"
                  onChange={(e) => {
                    handleFileChange(e.target.files?.[0] ?? null);
                    e.currentTarget.value = "";
                  }}
                />
              </label>

              <label className="inline-flex items-center gap-1.5 font-semibold text-slate-700">
                Referencia del genoma (solo VCF):
                <select
                  value={explicitBuild}
                  onChange={(e) => setExplicitBuild(e.target.value as GenomeBuild)}
                  className="rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                >
                  <option value="UNKNOWN">Detectar automático</option>
                  <option value="GRCh38">GRCh38 / hg38</option>
                  <option value="GRCh37">GRCh37 / hg19</option>
                </select>
              </label>
            </div>

            <label className="flex items-center gap-2 text-[11px] font-semibold text-slate-700">
              <input
                type="checkbox"
                checked={userAttestedClia}
                onChange={(e) => setUserAttestedClia(e.target.checked)}
              />
              Es un informe de laboratorio médico acreditado (si detectamos un PDF comercial como tellmeGen/23andMe se mantiene en modo orientativo automáticamente)
            </label>
          </div>

          {wgsGuidance && (
            <div className="rounded-2xl border border-amber-300 bg-amber-50 p-3.5 text-xs text-amber-950 space-y-1">
              <p className="flex items-center gap-1.5 font-extrabold">
                <FolderArchive className="h-4 w-4 text-amber-700" />
                {wgsGuidance.headline}
              </p>
              <p>{wgsGuidance.explanation}</p>
              <p className="font-bold text-teal-900">{wgsGuidance.nextStep}</p>
            </div>
          )}

          <div className="space-y-2 text-xs">
            <label className="block font-bold text-slate-800">
              O pega el texto de un informe de laboratorio (tus datos personales como nombre o documento se borran automáticamente antes de leer):
            </label>
            <textarea
              rows={3}
              value={pastedText}
              onChange={(e) => setPastedText(e.target.value)}
              placeholder="Ej.: Laboratorio acreditado Sanger — BRCA1 c.5266dupC Negativo · PALB2 c.1234G>A VUS · CYP2C19 *2/*2"
              className="w-full rounded-xl border border-slate-300 bg-white p-2.5 text-xs text-slate-900"
            />
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={handleAddPastedReport}
                className="rounded-xl border border-teal-600 bg-teal-50 px-3 py-1.5 font-bold text-teal-900 hover:bg-teal-100"
              >
                + Sumar este informe
              </button>
              {reconciledPreview && reconciledPreview.variants.length > 0 && (
                <button
                  type="button"
                  onClick={() => onApplyReconciledSources(reconciledPreview)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-teal-600 px-3.5 py-1.5 font-extrabold text-white shadow-2xs hover:bg-teal-700"
                >
                  <Layers className="h-3.5 w-3.5" />
                  Unir ({sources.length} pruebas) y Consultar Cubo
                </button>
              )}
            </div>
          </div>

          {streamProgress && (
            <div className="rounded-xl border border-teal-200 bg-teal-50/80 p-3 text-xs space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 font-bold text-teal-950">
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-teal-700" />
                  {streamProgress.label}
                </span>
                {activeStreamRef.current && (
                  <button
                    type="button"
                    onClick={handleCancelStream}
                    className="inline-flex items-center gap-1 rounded-lg bg-white px-2 py-0.5 text-[11px] font-bold text-rose-800 ring-1 ring-rose-300 hover:bg-rose-50"
                  >
                    <X className="h-3 w-3" /> Cancelar
                  </button>
                )}
              </div>
              <div className="h-1.5 w-full overflow-hidden rounded-full bg-teal-200">
                <div
                  className="h-full bg-teal-600 transition-all"
                  style={{ width: `${Math.max(5, Math.min(100, streamProgress.pct))}%` }}
                />
              </div>
            </div>
          )}

          {parseStatus && (
            <p className="flex items-center gap-1.5 rounded-xl bg-slate-100 px-3 py-2 text-[11px] font-semibold text-slate-800">
              <AlertCircle className="h-3.5 w-3.5 shrink-0 text-teal-700" />
              {parseStatus}
            </p>
          )}

          {sources.length > 0 && (
            <div className="space-y-1.5 text-xs">
              <p className="font-bold text-slate-700">Pruebas cargadas en esta sesión ({sources.length}):</p>
              {sources.map((s) => (
                <div
                  key={s.sourceId}
                  className="flex items-center justify-between rounded-xl bg-slate-50 px-3 py-2 ring-1 ring-slate-200"
                >
                  <span>
                    <strong>{s.label}</strong> · {s.observations.length} marcadores ·{" "}
                    <span className={s.assay.lab_grade === "CLIA_CAP_CLINICAL" ? "font-bold text-emerald-700" : "font-bold text-amber-800"}>
                      {s.assay.lab_grade === "CLIA_CAP_CLINICAL" ? "Laboratorio médico" : "Orientativo / comercial"}
                    </span>
                  </span>
                  <button
                    type="button"
                    onClick={() => handleRemoveSource(s.sourceId)}
                    className="text-slate-500 hover:text-rose-700"
                    aria-label={`Eliminar ${s.label}`}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
              {reconciledPreview &&
                (reconciledPreview.inferredAncestry || reconciledPreview.inferredSex) && (
                  <div className="rounded-xl border border-emerald-300 bg-emerald-50/80 p-3 text-[11px] text-emerald-950 space-y-1.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="inline-flex items-center gap-1.5 font-extrabold">
                        <Globe2 className="h-3.5 w-3.5 text-emerald-700" />
                        Detectado automáticamente desde tu archivo (100 % local · 0 % PHI):
                      </span>
                      <button
                        type="button"
                        onClick={() => {
                          const patch: Partial<CubeQueryRequest["patient"]> = {};
                          if (
                            reconciledPreview.inferredAncestry &&
                            reconciledPreview.inferredAncestry.confidence !== "INSUFICIENTE"
                          ) {
                            patch.ancestry_weights = reconciledPreview.inferredAncestry.weights;
                          }
                          if (
                            reconciledPreview.inferredSex &&
                            reconciledPreview.inferredSex.inferredSex !== "INDETERMINATE"
                          ) {
                            patch.sex = reconciledPreview.inferredSex.inferredSex;
                          }
                          if (Object.keys(patch).length > 0) {
                            onUpdatePatientMeta(patch);
                          }
                        }}
                        className="rounded-lg bg-emerald-700 px-2.5 py-1 text-[10px] font-extrabold text-white hover:bg-emerald-800"
                      >
                        Aplicar ahora a tus datos clínicos
                      </button>
                    </div>
                    {reconciledPreview.inferredAncestry && (
                      <p className="leading-snug">
                        <strong>Ancestría estimada:</strong>{" "}
                        {reconciledPreview.inferredAncestry.plainSummary}
                      </p>
                    )}
                    {reconciledPreview.inferredSex && (
                      <p className="leading-snug">
                        <strong>Sexo cromosómico:</strong>{" "}
                        {reconciledPreview.inferredSex.plainSummary}
                      </p>
                    )}
                    <p className="text-[10px] text-emerald-800">
                      Al pulsar <em>«Unir y Consultar Cubo»</em> se aplicarán automáticamente (puedes editarlos a la derecha cuando quieras).
                    </p>
                  </div>
                )}

              {reconciledPreview && reconciledPreview.conflicts.length > 0 && (
                <div className="rounded-xl border border-indigo-200 bg-indigo-50/70 p-2.5 text-[11px] text-indigo-950">
                  <strong>Fusión inteligente entre pruebas aplicada:</strong>
                  <ul className="mt-1 list-disc pl-4">
                    {reconciledPreview.conflicts.map((c, i) => (
                      <li key={i}>{c.detail}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Right: Complementary Clinical Scores & Ancestry Admixture Helper */}
        <div className="lg:col-span-6 rounded-3xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="flex items-center gap-1.5 text-sm font-extrabold text-slate-900">
              <Sliders className="h-4 w-4 text-indigo-600" />
              Tus Datos Clínicos y Ancestría (para calibrar riesgos reales)
            </h3>
            <button
              type="button"
              onClick={() => setShowComplementaryScores((p) => !p)}
              className="inline-flex items-center gap-1 rounded-lg bg-indigo-50 px-2.5 py-1 text-[11px] font-bold text-indigo-900 hover:bg-indigo-100"
            >
              {showComplementaryScores ? "Ocultar análisis" : "Agregar análisis"}
              {showComplementaryScores ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
            </button>
          </div>

          <div className="grid grid-cols-3 gap-2">
            <label className="space-y-1 font-bold text-slate-700">
              Edad (años)
              <input
                type="number"
                min={1}
                max={110}
                value={activeRequest.patient.age}
                onChange={(e) => onUpdatePatientMeta({ age: Number(e.target.value) || 40 })}
                className="w-full rounded-xl border border-slate-300 px-2.5 py-1.5 font-bold text-slate-900"
              />
            </label>
            <label className="space-y-1 font-bold text-slate-700">
              Sexo biológico
              <select
                value={activeRequest.patient.sex}
                onChange={(e) => onUpdatePatientMeta({ sex: e.target.value as "F" | "M" })}
                className="w-full rounded-xl border border-slate-300 px-2.5 py-1.5 font-bold text-slate-900"
              >
                <option value="F">Femenino (XX)</option>
                <option value="M">Masculino (XY)</option>
              </select>
            </label>
            <label className="space-y-1 font-bold text-slate-700">
              Ancestría principal
              <select
                value={dominantAnc}
                onChange={(e) =>
                  onUpdatePatientMeta({ ancestry_weights: { [e.target.value]: 1.0 } })
                }
                className="w-full rounded-xl border border-slate-300 px-2.5 py-1.5 font-bold text-slate-900"
              >
                {ANCESTRY_OPTIONS.map((a) => (
                  <option key={a.code} value={a.code}>
                    {a.label}
                  </option>
                ))}
              </select>
            </label>
          </div>

          {/* Ancestry Explanation + Admixture Sliders */}
          <div className="rounded-2xl border border-sky-200 bg-sky-50/60 p-3 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 font-extrabold text-sky-950">
                <Globe2 className="h-4 w-4 text-sky-600" />
                ¿El test genético puede calcular mi ancestría?
              </span>
              <button
                type="button"
                onClick={() => setShowAdmixtureHelper((p) => !p)}
                className="rounded-lg bg-white px-2 py-0.5 text-[11px] font-bold text-sky-900 ring-1 ring-sky-300 hover:bg-sky-100"
              >
                {showAdmixtureHelper ? "Cerrar mezcla %" : "Ingresar mezcla % de tu test"}
              </button>
            </div>
            <p className="text-[11px] leading-relaxed text-slate-700">
              <strong>Sí, automáticamente y en privado:</strong> al subir un chip completo (tellmeGen, 23andMe, Ancestry) o un genoma/gVCF, el Cubo calcula <strong>100 % en tu dispositivo</strong> tu mezcla genética con 42 marcadores informativos de ancestría (EM local) y tu sexo cromosómico (<code>46,XX</code> / <code>46,XY</code>), desplegando los datos clínicos más relevantes para ti. Si usas un panel médico pequeño, ajústala aquí libremente.
            </p>

            {showAdmixtureHelper && (
              <div className="grid grid-cols-2 gap-2 pt-1 sm:grid-cols-3">
                {ANCESTRY_OPTIONS.map((opt) => {
                  const pct = Math.round((activeRequest.patient.ancestry_weights[opt.code] || 0) * 100);
                  return (
                    <label key={opt.code} className="space-y-0.5 text-[11px] font-semibold text-slate-800">
                      {opt.label} (%)
                      <input
                        type="number"
                        min={0}
                        max={100}
                        value={pct}
                        onChange={(e) => updateAdmixtureWeight(opt.code, Number(e.target.value) || 0)}
                        className="w-full rounded-lg border border-sky-300 bg-white px-2 py-1 text-xs font-bold"
                      />
                    </label>
                  );
                })}
              </div>
            )}
          </div>

          {/* Complementary Clinical Scores Panel — Progressively tailored to Sex & Ancestry */}
          {showComplementaryScores && (
            <div className="rounded-2xl border border-indigo-200 bg-indigo-50/40 p-3 space-y-2.5">
              <p className="flex items-center gap-1.5 text-[11px] font-extrabold text-indigo-950">
                <Info className="h-3.5 w-3.5 text-indigo-600" />
                Datos clínicos priorizados para tu perfil ({activeRequest.patient.sex === "F" ? "Femenino" : "Masculino"} · ancestría {dominantAnc}):
              </p>
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
                <label className="space-y-0.5 text-[11px] font-semibold text-slate-700">
                  Peso (kg) <span className="text-[9px] text-slate-400">(dosis/prasugrel)</span>
                  <input
                    type="number"
                    min={20}
                    max={250}
                    placeholder="ej. 68"
                    value={activeRequest.patient.weight_kg ?? ""}
                    onChange={(e) =>
                      onUpdatePatientMeta({ weight_kg: e.target.value ? Number(e.target.value) : null })
                    }
                    className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                  />
                </label>
                <label className="space-y-0.5 text-[11px] font-semibold text-slate-700">
                  Índice Masa Corp. <span className="text-[9px] text-slate-400">(IMC)</span>
                  <input
                    type="number"
                    step="0.1"
                    placeholder="ej. 25.4"
                    value={activeRequest.patient.bmi ?? ""}
                    onChange={(e) =>
                      onUpdatePatientMeta({ bmi: e.target.value ? Number(e.target.value) : null })
                    }
                    className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                  />
                </label>
                <label className="space-y-0.5 text-[11px] font-semibold text-slate-700">
                  Lipoproteína(a) <span className="text-[9px] text-slate-400">(mg/dL)</span>
                  <input
                    type="number"
                    placeholder="ej. 35"
                    value={activeRequest.patient.labs?.lpa_mg_dl ?? ""}
                    onChange={(e) => updateLabField("lpa_mg_dl", e.target.value)}
                    className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                  />
                </label>
                <label className="space-y-0.5 text-[11px] font-semibold text-slate-700">
                  Riesgo corazón 10a <span className="text-[9px] text-slate-400">(PREVENT %)</span>
                  <input
                    type="number"
                    step="0.1"
                    placeholder="ej. 5.4"
                    value={activeRequest.patient.labs?.prevent_10y_pct ?? ""}
                    onChange={(e) => updateLabField("prevent_10y_pct", e.target.value)}
                    className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                  />
                </label>
                <label className="space-y-0.5 text-[11px] font-semibold text-slate-700">
                  Ferritina <span className="text-[9px] text-slate-400">(hierro ng/mL)</span>
                  <input
                    type="number"
                    placeholder="ej. 85"
                    value={activeRequest.patient.labs?.ferritin_ng_ml ?? ""}
                    onChange={(e) => updateLabField("ferritin_ng_ml", e.target.value)}
                    className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                  />
                </label>
                <label className="space-y-0.5 text-[11px] font-semibold text-slate-700">
                  Función renal <span className="text-[9px] text-slate-400">(eGFR)</span>
                  <input
                    type="number"
                    placeholder="ej. 85"
                    value={activeRequest.patient.egfr ?? ""}
                    onChange={(e) =>
                      onUpdatePatientMeta({ egfr: e.target.value ? Number(e.target.value) : null })
                    }
                    className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                  />
                </label>
                {activeRequest.patient.sex === "F" && (
                  <label className="space-y-0.5 text-[11px] font-semibold text-indigo-900">
                    Densidad mamaria <span className="text-[9px] text-indigo-500">(BI-RADS)</span>
                    <select
                      value={activeRequest.patient.breast_density_birads ?? ""}
                      onChange={(e) =>
                        onUpdatePatientMeta({
                          breast_density_birads: e.target.value
                            ? (e.target.value as "A" | "B" | "C" | "D")
                            : null,
                        })
                      }
                      className="w-full rounded-lg border border-indigo-300 bg-white px-2 py-1 text-xs font-bold text-slate-900"
                    >
                      <option value="">Sin dato</option>
                      <option value="A">A · Grasa</option>
                      <option value="B">B · Dispersa</option>
                      <option value="C">C · Heterogénea densa</option>
                      <option value="D">D · Extremadamente densa</option>
                    </select>
                  </label>
                )}
                {(dominantAnc === "EUR" || activeRequest.variants.some((v) => v.gene.toUpperCase() === "HFE")) && (
                  <label className="space-y-0.5 text-[11px] font-semibold text-indigo-900">
                    Saturación transferrina <span className="text-[9px] text-indigo-500">(TSAT %)</span>
                    <input
                      type="number"
                      placeholder="ej. 38"
                      value={activeRequest.patient.labs?.tsat_pct ?? ""}
                      onChange={(e) => updateLabField("tsat_pct", e.target.value)}
                      className="w-full rounded-lg border border-indigo-300 bg-white px-2 py-1 text-xs"
                    />
                  </label>
                )}
              </div>

              {/* Family history & Established conditions quick toggles */}
              <div className="flex flex-wrap gap-2 pt-1 text-[11px] font-semibold text-slate-700">
                <label className="inline-flex items-center gap-1 rounded-lg bg-white px-2 py-1 ring-1 ring-slate-200">
                  <input
                    type="checkbox"
                    checked={activeRequest.patient.family_history_premature.includes("CAD_PREMATURE")}
                    onChange={() => toggleTag("family_history_premature", "CAD_PREMATURE")}
                  />
                  Familiar infarto joven
                </label>
                <label className="inline-flex items-center gap-1 rounded-lg bg-white px-2 py-1 ring-1 ring-slate-200">
                  <input
                    type="checkbox"
                    checked={activeRequest.patient.family_history_premature.includes("HBOC")}
                    onChange={() => toggleTag("family_history_premature", "HBOC")}
                  />
                  Familiar cáncer mama/ovario
                </label>
                <label className="inline-flex items-center gap-1 rounded-lg bg-white px-2 py-1 ring-1 ring-slate-200">
                  <input
                    type="checkbox"
                    checked={activeRequest.patient.established_diagnoses.includes("CAD")}
                    onChange={() => toggleTag("established_diagnoses", "CAD")}
                  />
                  Ya tuve infarto / stent
                </label>
                <label className="inline-flex items-center gap-1 rounded-lg bg-white px-2 py-1 ring-1 ring-slate-200">
                  <input
                    type="checkbox"
                    checked={activeRequest.patient.established_diagnoses.includes("T2D")}
                    onChange={() => toggleTag("established_diagnoses", "T2D")}
                  />
                  Ya tengo diabetes
                </label>
              </div>
            </div>
          )}

          {/* Active Medications */}
          <div className="space-y-1">
            <label className="font-bold text-slate-800">
              Medicamentos que tomas o vas a iniciar (separados por coma):
            </label>
            <div className="flex gap-2">
              <input
                type="text"
                value={drugsInput}
                onChange={(e) => setDrugsInput(e.target.value)}
                placeholder="Ej.: clopidogrel, warfarina, simvastatina, bupropión, ibuprofeno"
                className="flex-1 rounded-xl border border-slate-300 px-3 py-1.5 text-xs text-slate-900"
              />
              <button
                type="button"
                onClick={() => {
                  const list = drugsInput
                    .split(",")
                    .map((s) => s.trim())
                    .filter(Boolean);
                  onUpdateDrugs(list, []);
                }}
                className="rounded-xl bg-teal-700 px-3.5 py-1.5 font-extrabold text-white hover:bg-teal-800"
              >
                Actualizar
              </button>
            </div>
          </div>

          <div className="flex flex-wrap gap-3 pt-0.5 font-semibold text-slate-700">
            <label className="inline-flex items-center gap-1.5">
              <input
                type="checkbox"
                checked={activeRequest.patient.planned_surgery}
                onChange={(e) => onUpdatePatientMeta({ planned_surgery: e.target.checked })}
              />
              Cirugía próxima
            </label>
            <label className="inline-flex items-center gap-1.5">
              <input
                type="checkbox"
                checked={activeRequest.patient.active_oncology}
                onChange={(e) => onUpdatePatientMeta({ active_oncology: e.target.checked })}
              />
              Oncología activa
            </label>
            <label className="inline-flex items-center gap-1.5">
              <input
                type="checkbox"
                checked={Boolean(activeRequest.patient.postmenopausal)}
                onChange={(e) => onUpdatePatientMeta({ postmenopausal: e.target.checked })}
              />
              Posmenopausia
            </label>
          </div>
        </div>
      </div>
    </div>
  );
}
