"use client";

import { useRef, useState } from "react";
import { unzipSync, strFromU8 } from "fflate";
import {
  AlertCircle,
  Compass,
  FileUp,
  FolderArchive,
  Layers,
  Loader2,
  ShieldCheck,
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
        // 100% local PDF extraction via self-hosted pdfjs-dist (up to 60 pages, PII redacted, DTC lock enforced)
        src = await extractCubePdfLocally(file, userAttestedClia, (pct, msg) =>
          setStreamProgress({ pct, label: msg }),
        );
      } else if (lower.endsWith(".zip")) {
        // Unpack DTC/VCF .zip in local RAM (e.g. tellmeGen / 23andMe zip export)
        setStreamProgress({ pct: 30, label: "Descomprimiendo ZIP en RAM local…" });
        const buf = new Uint8Array(await file.arrayBuffer());
        try {
          const unzipped = unzipSync(buf);
          const entryName = Object.keys(unzipped).find((k) =>
            /\.(txt|csv|tsv|vcf|gvcf)$/i.test(k) && !k.startsWith("__MACOSX"),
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
        } finally {
          buf.fill(0);
        }
      } else {
        // O(1) RAM Streaming WebWorker for .vcf / .vcf.gz / .gvcf.gz / .txt / .csv / .tsv (safe for multi-GB WGS!)
        const handle = streamGenomicFileInWorker({
          file,
          explicitBuildOverride: explicitBuild !== "UNKNOWN" ? explicitBuild : null,
          isCliaClinical: userAttestedClia,
          onProgress: (pct, mbRead, linesScanned) => {
            setStreamProgress({
              pct,
              label: `Streaming local O(1) RAM: ${pct}% (${mbRead} MB · ${linesScanned.toLocaleString("es-ES")} líneas)…`,
            });
          },
        });
        activeStreamRef.current = handle;
        const result = await handle.promise;
        activeStreamRef.current = null;
        src = result.source;
        extraMeta = ` · ${result.linesScanned.toLocaleString("es-ES")} líneas escaneadas en O(1) RAM`;
      }

      const nextSources = [...sources, src];
      setSources(nextSources);
      const merged = reconcileEvidenceSources(nextSources);
      setReconciledPreview(merged);
      setParseStatus(
        src.buildBlockedReason
          ? `Build bloqueado: ${src.buildBlockedReason}`
          : `Ingesta local 0 % upload completada: ${src.observations.length} loci detectados (${src.assay.platform} · ${src.assay.lab_grade}${extraMeta}).`,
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
    const src = parseClinicalReportText(pastedText, "Informe pegado (PII redactada)", userAttestedClia);
    const nextSources = [...sources, src];
    setSources(nextSources);
    const merged = reconcileEvidenceSources(nextSources);
    setReconciledPreview(merged);
    setPastedText("");
    setParseStatus(
      `Texto procesado localmente (${src.observations.length} hallazgos · ${src.assay.lab_grade}).`,
    );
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

  const dominantAnc = Object.entries(activeRequest.patient.ancestry_weights).sort(
    (a, b) => b[1] - a[1],
  )[0]?.[0] || "EUR";

  return (
    <div className="space-y-4">
      {/* Demo Slices Quick Switcher */}
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="flex items-center gap-1.5 text-sm font-extrabold text-slate-900">
              <Sparkles className="h-4 w-4 text-teal-700" />
              Casos Clínicos Demostrativos (1 clic — 0 % PHI)
            </h2>
            <p className="text-xs text-slate-600">
              Explora al instante los 4 escenarios representativos del Cubo v3.1 (DTC raro, Geriatría EAS, WGS CLIA SAS y Fusión Multi-Prueba + VUS).
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowTriage((p) => !p)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-bold text-indigo-950 hover:bg-indigo-100"
          >
            <Compass className="h-3.5 w-3.5" />
            {showTriage ? "Ocultar Asistente Capa 0" : "Capa 0: ¿Me compro un test o uso el mío?"}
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
                className={`rounded-xl border p-3 text-left transition ${
                  active
                    ? "border-teal-700 bg-teal-50/90 ring-1 ring-teal-700"
                    : "border-slate-200 bg-slate-50/60 hover:border-teal-300 hover:bg-white"
                }`}
              >
                <span className="inline-block rounded-full bg-teal-800 px-2 py-0.5 text-[10px] font-bold text-white">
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
          <div className="mt-4 rounded-xl border border-indigo-200 bg-indigo-50/50 p-3.5 text-xs space-y-3">
            <p className="font-extrabold text-indigo-950">
              Asistente Capa 0 · Frontera Operativa (Preexistente en mano vs. Ordenar prueba nueva hoy)
            </p>
            <div className="flex flex-wrap gap-3">
              <label className="inline-flex items-center gap-1.5 font-semibold">
                <input
                  type="radio"
                  checked={triageMode === "PREEXISTING_IN_HAND"}
                  onChange={() => setTriageMode("PREEXISTING_IN_HAND")}
                />
                Ya tengo archivo DTC (tellmeGen / 23andMe)
              </label>
              <label className="inline-flex items-center gap-1.5 font-semibold">
                <input
                  type="radio"
                  checked={triageMode === "DE_NOVO_ORDER"}
                  onChange={() => setTriageMode("DE_NOVO_ORDER")}
                />
                Voy a ordenar una prueba nueva hoy
              </label>
            </div>
            <div className="flex flex-wrap gap-4">
              <label className="inline-flex items-center gap-1.5">
                <input type="checkbox" checked={triageUrgent} onChange={(e) => setTriageUrgent(e.target.checked)} />
                Receta / cirugía en &lt;14 días
              </label>
              <label className="inline-flex items-center gap-1.5">
                <input type="checkbox" checked={triageOnco} onChange={(e) => setTriageOnco(e.target.checked)} />
                Oncología activa
              </label>
              <label className="inline-flex items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={triageComprehensive}
                  onChange={(e) => setTriageComprehensive(e.target.checked)}
                />
                Busco prevención integral (Monogénico + PGx + PRS)
              </label>
            </div>
            <button
              type="button"
              onClick={handleRunTriage}
              disabled={triageLoading}
              className="rounded-xl bg-indigo-700 px-3.5 py-1.5 font-bold text-white hover:bg-indigo-800 disabled:opacity-50"
            >
              {triageLoading ? "Evaluando Capa 0…" : "Evaluar estrategia óptima"}
            </button>

            {triageResult && (
              <div className="rounded-xl bg-white p-3 ring-1 ring-indigo-200 space-y-1.5">
                <p className="font-extrabold text-slate-900">
                  Estrategia recomendada: <code>{triageResult.recommended_strategy}</code>
                </p>
                <p className="text-slate-700">{triageResult.rationale}</p>
                <p className="font-semibold text-teal-900">
                  Modalidad sugerida: {triageResult.recommended_modalities.join(", ")} · {triageResult.empirical_bridge_advice}
                </p>
                <p className="font-semibold text-rose-800">
                  Qué NO pedir: {triageResult.what_not_to_order.join(" · ")}
                </p>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Multi-Source Local Zero-Upload Ingestion + Patient Context */}
      <div className="grid gap-4 lg:grid-cols-12">
        <div className="lg:col-span-7 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="flex items-center gap-1.5 text-sm font-extrabold text-slate-900">
              <FileUp className="h-4 w-4 text-teal-700" />
              Ingesta Local Multi-Fuente (0 bytes de ADN crudo enviados al servidor)
            </h3>
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[11px] font-bold text-emerald-900 ring-1 ring-emerald-200">
              <ShieldCheck className="h-3.5 w-3.5" /> RAM-only · Redacción PII local
            </span>
          </div>

          {/* File Drop + Explicit Build / CLIA Controls */}
          <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50/70 p-3 text-xs space-y-2.5">
            <div className="flex flex-wrap items-center gap-3">
              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl bg-teal-800 px-3 py-1.5 font-bold text-white hover:bg-teal-900">
                <FileUp className="h-3.5 w-3.5" />
                Cargar archivo (.txt / .zip / .vcf.gz / .pdf)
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
                Build VCF (si falta cabecera):
                <select
                  value={explicitBuild}
                  onChange={(e) => setExplicitBuild(e.target.value as GenomeBuild)}
                  className="rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                >
                  <option value="UNKNOWN">Detectar automático (seguro)</option>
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
              Confirmo informe acreditado CLIA/CAP/ISO 15189 (si detectamos firma tellmeGen/23andMe se bloquea automáticamente a DTC)
            </label>
          </div>

          {/* WGS 50GB Folder Unblocker Card */}
          {wgsGuidance && (
            <div className="rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-xs text-amber-950 space-y-1">
              <p className="flex items-center gap-1.5 font-extrabold">
                <FolderArchive className="h-4 w-4 text-amber-700" />
                {wgsGuidance.headline}
              </p>
              <p>{wgsGuidance.explanation}</p>
              <p className="font-bold text-teal-900">{wgsGuidance.nextStep}</p>
            </div>
          )}

          {/* Paste Clinical Report Text (Sanger / Panel / PGx / VUS) */}
          <div className="space-y-2 text-xs">
            <label className="block font-bold text-slate-800">
              O pega texto de informe clínico (Sanger, Panel NGS, PGx, VUS — nombres/RUT/DNI se redactan antes de leer):
            </label>
            <textarea
              rows={3}
              value={pastedText}
              onChange={(e) => setPastedText(e.target.value)}
              placeholder="Ej.: Invitae CLIA Targeted Sanger single-site confirmation — BRCA1 NM_007294.4:c.5266dupC Negative · PALB2 NM_024675.4:c.1234G>A VUS · CYP2C19 *2/*2"
              className="w-full rounded-xl border border-slate-300 bg-white p-2.5 text-xs text-slate-900"
            />
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={handleAddPastedReport}
                className="rounded-xl border border-teal-700 bg-teal-50 px-3 py-1.5 font-bold text-teal-900 hover:bg-teal-100"
              >
                + Añadir fuente al reconciliador multi-prueba
              </button>
              {reconciledPreview && reconciledPreview.variants.length > 0 && (
                <button
                  type="button"
                  onClick={() => onApplyReconciledSources(reconciledPreview)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-teal-800 px-3.5 py-1.5 font-bold text-white hover:bg-teal-900"
                >
                  <Layers className="h-3.5 w-3.5" />
                  Reconciliar ({sources.length} fuentes) y Consultar Cubo v3.1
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
                  className="h-full bg-teal-700 transition-all"
                  style={{ width: `${Math.max(5, Math.min(100, streamProgress.pct))}%` }}
                />
              </div>
            </div>
          )}

          {parseStatus && (
            <p className="flex items-center gap-1.5 rounded-lg bg-slate-100 px-2.5 py-1.5 text-[11px] font-semibold text-slate-800">
              <AlertCircle className="h-3.5 w-3.5 text-teal-700" />
              {parseStatus}
            </p>
          )}

          {/* Added Multi-Source Stack & Locus-Level Reconciliation Conflicts */}
          {sources.length > 0 && (
            <div className="space-y-1.5 text-xs">
              <p className="font-bold text-slate-700">Fuentes activas en memoria RAM ({sources.length}):</p>
              {sources.map((s) => (
                <div
                  key={s.sourceId}
                  className="flex items-center justify-between rounded-lg bg-slate-50 px-2.5 py-1.5 ring-1 ring-slate-200"
                >
                  <span>
                    <strong>{s.label}</strong> · {s.assay.platform} ·{" "}
                    <span className={s.assay.lab_grade === "CLIA_CAP_CLINICAL" ? "font-bold text-emerald-800" : "font-bold text-amber-800"}>
                      {s.assay.lab_grade}
                    </span>{" "}
                    ({s.observations.length} loci)
                  </span>
                  <button
                    type="button"
                    onClick={() => handleRemoveSource(s.sourceId)}
                    className="text-slate-500 hover:text-rose-700"
                    aria-label={`Eliminar fuente ${s.label}`}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
              {reconciledPreview && reconciledPreview.conflicts.length > 0 && (
                <div className="rounded-lg border border-indigo-200 bg-indigo-50/70 p-2 text-[11px] text-indigo-950">
                  <strong>Reconciliación por locus aplicada:</strong>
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

        {/* Contexto Clínico Rápido (D2 + D4) */}
        <div className="lg:col-span-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3 text-xs">
          <h3 className="text-sm font-extrabold text-slate-900">
            Contexto del Paciente y Medicación (Dimensiones D2 y D4)
          </h3>
          <div className="grid grid-cols-3 gap-2">
            <label className="space-y-1 font-semibold text-slate-700">
              Edad
              <input
                type="number"
                min={1}
                max={110}
                value={activeRequest.patient.age}
                onChange={(e) => onUpdatePatientMeta({ age: Number(e.target.value) || 40 })}
                className="w-full rounded-lg border border-slate-300 px-2 py-1.5 font-bold text-slate-900"
              />
            </label>
            <label className="space-y-1 font-semibold text-slate-700">
              Sexo
              <select
                value={activeRequest.patient.sex}
                onChange={(e) => onUpdatePatientMeta({ sex: e.target.value as "F" | "M" })}
                className="w-full rounded-lg border border-slate-300 px-2 py-1.5 font-bold text-slate-900"
              >
                <option value="F">Femenino (XX)</option>
                <option value="M">Masculino (XY)</option>
              </select>
            </label>
            <label className="space-y-1 font-semibold text-slate-700">
              Ancestría (6)
              <select
                value={dominantAnc}
                onChange={(e) =>
                  onUpdatePatientMeta({ ancestry_weights: { [e.target.value]: 1.0 } })
                }
                className="w-full rounded-lg border border-slate-300 px-2 py-1.5 font-bold text-slate-900"
              >
                <option value="EUR">EUR (Europea)</option>
                <option value="AMR">AMR (LATAM/Ind.)</option>
                <option value="AFR">AFR (Africana)</option>
                <option value="EAS">EAS (Asia Este)</option>
                <option value="SAS">SAS (Asia Sur)</option>
                <option value="MENA">MENA</option>
              </select>
            </label>
          </div>

          <div className="space-y-1">
            <label className="font-semibold text-slate-700">
              Medicamentos activos o planificados (separados por coma):
            </label>
            <div className="flex gap-2">
              <input
                type="text"
                value={drugsInput}
                onChange={(e) => setDrugsInput(e.target.value)}
                placeholder="Ej.: warfarina, bupropión, escitalopram, clopidogrel, aco_estrogenos"
                className="flex-1 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs text-slate-900"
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
                className="rounded-lg bg-slate-900 px-3 py-1.5 font-bold text-white hover:bg-slate-800"
              >
                Aplicar
              </button>
            </div>
          </div>

          <div className="flex flex-wrap gap-3 pt-1 font-semibold text-slate-700">
            <label className="inline-flex items-center gap-1.5">
              <input
                type="checkbox"
                checked={activeRequest.patient.planned_surgery}
                onChange={(e) => onUpdatePatientMeta({ planned_surgery: e.target.checked })}
              />
              Cirugía planificada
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
