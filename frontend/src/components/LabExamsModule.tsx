"use client";

import { useMemo, useState } from "react";
import { getLabReferenceCatalog } from "@/lib/api";
import type { LabExamReferenceItem, MonitoringOrder, ViewMode } from "@/lib/types";
import {
  AlertTriangle,
  BookOpen,
  Check,
  CheckCircle2,
  Clock,
  Copy,
  ExternalLink,
  FlaskConical,
  HelpCircle,
  Loader2,
  MessageCircleQuestion,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  XCircle,
} from "lucide-react";

interface LabExamsModuleProps {
  exams: LabExamReferenceItem[];
  monitoringOrders: MonitoringOrder[];
  viewMode: ViewMode;
  highlightedExamId?: string | null;
}

const BRACKET_TONE_STYLES: Record<
  "normal" | "caution" | "warning" | "critical",
  { active: string; idle: string; panel: string; badge: string }
> = {
  normal: {
    active: "bg-emerald-700 text-white shadow-xs",
    idle: "bg-emerald-50 text-emerald-900 ring-1 ring-emerald-200 hover:bg-emerald-100",
    panel: "border-emerald-200 bg-emerald-50/50 text-emerald-950",
    badge: "bg-emerald-100 text-emerald-900",
  },
  caution: {
    active: "bg-sky-700 text-white shadow-xs",
    idle: "bg-sky-50 text-sky-900 ring-1 ring-sky-200 hover:bg-sky-100",
    panel: "border-sky-200 bg-sky-50/50 text-sky-950",
    badge: "bg-sky-100 text-sky-900",
  },
  warning: {
    active: "bg-amber-700 text-white shadow-xs",
    idle: "bg-amber-50 text-amber-950 ring-1 ring-amber-200 hover:bg-amber-100",
    panel: "border-amber-300 bg-amber-50/60 text-amber-950",
    badge: "bg-amber-100 text-amber-950",
  },
  critical: {
    active: "bg-rose-700 text-white shadow-xs",
    idle: "bg-rose-50 text-rose-950 ring-1 ring-rose-200 hover:bg-rose-100",
    panel: "border-rose-300 bg-rose-50/60 text-rose-950",
    badge: "bg-rose-100 text-rose-950",
  },
};

export function LabExamsModule({
  exams,
  monitoringOrders,
  viewMode,
  highlightedExamId,
}: LabExamsModuleProps) {
  const isPro = viewMode === "professional";
  const isCaregiver = viewMode === "caregiver";

  const [showFullCatalog, setShowFullCatalog] = useState(false);
  const [fullCatalog, setFullCatalog] = useState<LabExamReferenceItem[] | null>(null);
  const [loadingCatalog, setLoadingCatalog] = useState(false);
  const [catalogError, setCatalogError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState("");

  const [selectedExamId, setSelectedExamId] = useState<string | null>(
    highlightedExamId || exams[0]?.exam_id || null,
  );
  const [selectedBrackets, setSelectedBrackets] = useState<Record<string, string>>({});
  const [showPatientPrepInPro, setShowPatientPrepInPro] = useState<Record<string, boolean>>({});
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const displayedExams = useMemo(() => {
    const sourceList = showFullCatalog && fullCatalog ? fullCatalog : exams;
    if (!searchTerm.trim()) return sourceList;
    const q = searchTerm
      .trim()
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
    return sourceList.filter((ex) => {
      const hay = [
        ex.title_clinical_es,
        ex.title_patient_es,
        ex.short_code,
        ex.category_label_es,
        ex.one_sentence_es,
        ex.linked_drugs_es.join(" "),
        ex.exam_day_prep_steps_es.join(" "),
      ]
        .join(" ")
        .toLowerCase()
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "");
      return hay.includes(q);
    });
  }, [exams, fullCatalog, showFullCatalog, searchTerm]);

  const holdBeforeDrawExams = useMemo(
    () => exams.filter((e) => e.hold_pill_until_after_draw),
    [exams],
  );

  const activeExam = useMemo(() => {
    if (displayedExams.length === 0) return null;
    if (highlightedExamId) {
      const hi = displayedExams.find((e) => e.exam_id === highlightedExamId);
      if (hi) return hi;
    }
    if (selectedExamId) {
      const found = displayedExams.find((e) => e.exam_id === selectedExamId);
      if (found) return found;
    }
    return displayedExams[0];
  }, [displayedExams, highlightedExamId, selectedExamId]);

  const handleToggleFullCatalog = async () => {
    if (showFullCatalog) {
      setShowFullCatalog(false);
      setSearchTerm("");
      return;
    }
    if (fullCatalog) {
      setShowFullCatalog(true);
      return;
    }
    setLoadingCatalog(true);
    setCatalogError(null);
    try {
      const res = await getLabReferenceCatalog();
      setFullCatalog(res.exams);
      setShowFullCatalog(true);
    } catch {
      setCatalogError("No se pudo cargar el catálogo completo de exámenes en este momento.");
    } finally {
      setLoadingCatalog(false);
    }
  };

  const handleCopyQuestions = async (exam: LabExamReferenceItem) => {
    const text = [
      `Preguntas para mi médico sobre ${exam.title_patient_es} (Concomitant Pascal):`,
      ...exam.doctor_questions_es.map((q, i) => `${i + 1}. ${q}`),
    ].join("\n");
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(exam.exam_id);
      setTimeout(() => setCopiedId((prev) => (prev === exam.exam_id ? null : prev)), 2200);
    } catch {
      // Clipboard blocked in restricted browser contexts
    }
  };

  return (
    <section
      aria-label={isPro ? "Matriz de Referencia de Exámenes de Laboratorio" : "Guía de Exámenes y Laboratorio"}
      className="space-y-4"
    >
      {/* Top Header Card */}
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1">
            <div className="inline-flex flex-wrap items-center gap-1.5">
              <span className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2.5 py-0.5 text-[11px] font-bold text-teal-900 ring-1 ring-teal-200">
                <FlaskConical className="h-3.5 w-3.5" aria-hidden="true" />
                {isPro
                  ? "Matriz Laboratorio × Fármaco (No-SaMD)"
                  : isCaregiver
                    ? "Guía de Exámenes para el Cuidador"
                    : "Tus Exámenes sin Tecnicismos"}
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700">
                <ShieldCheck className="h-3 w-3 text-teal-700" aria-hidden="true" />
                0 % datos personales · Sin ingreso de cifras
              </span>
            </div>
            <h2 className="text-lg font-extrabold tracking-tight text-slate-900">
              {isPro
                ? "Umbrales de Referencia en Guías y Fichas Técnicas"
                : "¿Para qué sirven estos exámenes y cómo prepararte el día del laboratorio?"}
            </h2>
            <p className="max-w-3xl text-xs leading-relaxed text-slate-600 sm:text-sm">
              {isPro
                ? "Referencia bibliográfica indexada al esquema activo (FDA CDS / MDCG 2019-11 Rev. 1). Explora tramos publicados de decisión sin introducir resultados numéricos del paciente y comparte la guía pre-analítica en consulta."
                : "Explicamos en lenguaje claro qué mide cada examen vinculado a tus medicamentos, qué NO significa un valor fuera de rango, qué trampas evitar la mañana de la extracción y 3 preguntas útiles para conversar con tu médico."}
            </p>
          </div>

          <button
            type="button"
            onClick={() => void handleToggleFullCatalog()}
            disabled={loadingCatalog}
            className={`inline-flex min-h-[38px] items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-bold transition ${
              showFullCatalog
                ? "bg-slate-800 text-white hover:bg-slate-900"
                : "border border-teal-200 bg-teal-50 text-teal-900 hover:bg-teal-100"
            }`}
          >
            {loadingCatalog ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
            ) : (
              <BookOpen className="h-3.5 w-3.5" aria-hidden="true" />
            )}
            {showFullCatalog
              ? `Volver a los del esquema (${exams.length})`
              : isPro
                ? "Explorar los 17 biomarcadores"
                : "¿Te pidieron otro examen? Ver los 17"}
          </button>
        </div>

        {catalogError && (
          <p className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-900">
            {catalogError}
          </p>
        )}

        {/* Search bar when exploring full 17-exam catalog */}
        {showFullCatalog && (
          <div className="mt-3 flex items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
            <Search className="h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
            <input
              type="search"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Buscar examen o tema (ej. tiroides, biotina, potasio, riñón, H. pylori, litio, INR)…"
              aria-label="Buscar examen de laboratorio en el catálogo"
              className="w-full bg-transparent text-xs text-slate-900 placeholder:text-slate-400 focus:outline-none sm:text-sm"
            />
          </div>
        )}

        {/* Prominent "Protocolo Día de Examen" Hold-Pill Alert when applicable */}
        {holdBeforeDrawExams.length > 0 && !showFullCatalog && (
          <div className="mt-4 rounded-xl border-2 border-amber-300 bg-amber-50/80 p-3.5 text-amber-950">
            <div className="flex items-start gap-2.5">
              <Clock className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" aria-hidden="true" />
              <div className="space-y-1.5">
                <div className="text-xs font-extrabold uppercase tracking-wide text-amber-900">
                  Protocolo «Día de Examen»: lleva la pastilla y tómala DESPUÉS de sacar la sangre
                </div>
                <ul className="space-y-1 text-xs leading-relaxed text-amber-950">
                  {holdBeforeDrawExams.map((ex) => (
                    <li key={`hold-${ex.exam_id}`}>
                      <strong>{ex.short_code}</strong> ({ex.linked_drugs_es.join(", ")}):{" "}
                      {ex.hold_pill_instruction_es}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Empty state if regimen has no specific matched lab yet */}
      {displayedExams.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 text-center shadow-xs">
          <FlaskConical className="mx-auto h-8 w-8 text-teal-700" aria-hidden="true" />
          <h3 className="mt-2 text-sm font-bold text-slate-900">
            {searchTerm.trim()
              ? "No encontramos exámenes con ese término"
              : "Tu esquema actual no requiere controles especiales de laboratorio en este momento"}
          </h3>
          <p className="mx-auto mt-1 max-w-md text-xs text-slate-600">
            {searchTerm.trim()
              ? "Prueba con otro nombre (p. ej. riñón, hígado, tiroides, azúcar, coagulación o defensas)."
              : "Si tu médico igualmente te entregó una orden de laboratorio, puedes explorar los 17 exámenes más frecuentes con el botón de arriba."}
          </p>
        </div>
      ) : isPro ? (
        /* ==================== PROFESSIONAL LENS: NO-SaMD REFERENCE MATRIX ==================== */
        <div className="space-y-4">
          {/* Quick Monitoring Summary Strip from Analyzer */}
          {!showFullCatalog && monitoringOrders.length > 0 && (
            <div className="rounded-2xl border border-indigo-200 bg-indigo-50/50 p-3.5">
              <div className="text-xs font-extrabold text-indigo-950">
                Calendario sugerido de seguimiento para este esquema ({monitoringOrders.length})
              </div>
              <div className="mt-2 grid gap-2 sm:grid-cols-2">
                {monitoringOrders.map((m) => (
                  <div
                    key={`pro-mo-${m.test_name_es}`}
                    className="rounded-xl border border-indigo-100 bg-white/90 px-3 py-2 text-xs"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-bold text-slate-900">{m.test_name_es}</span>
                      <span
                        className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-bold ${
                          m.order_purpose === "safety"
                            ? "bg-amber-100 text-amber-950"
                            : "bg-emerald-100 text-emerald-900"
                        }`}
                      >
                        {m.order_purpose === "safety" ? "Seguridad" : "Eficacia"}
                      </span>
                    </div>
                    <div className="mt-0.5 text-[11px] font-semibold text-indigo-800">{m.timing_es}</div>
                    <p className="mt-0.5 text-[11px] text-slate-600">{m.rationale_es}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Reference Matrix Cards */}
          {displayedExams.map((exam) => {
            const activeBracketId =
              selectedBrackets[exam.exam_id] ||
              exam.reference_brackets.find((b) => b.severity_tone === "warning")?.bracket_id ||
              exam.reference_brackets[0]?.bracket_id;
            const activeBracket =
              exam.reference_brackets.find((b) => b.bracket_id === activeBracketId) ||
              exam.reference_brackets[0];
            const showPrep = !!showPatientPrepInPro[exam.exam_id];

            return (
              <article
                key={exam.exam_id}
                className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5"
              >
                <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-100 pb-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-bold text-indigo-900">
                        {exam.category_label_es}
                      </span>
                      {exam.hold_pill_until_after_draw && (
                        <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-bold text-amber-950">
                          Extracción en valle / antes de toma
                        </span>
                      )}
                      {exam.linked_drugs_es.map((drugName) => (
                        <span
                          key={`${exam.exam_id}-d-${drugName}`}
                          className="rounded-full bg-teal-50 px-2 py-0.5 text-[11px] font-semibold text-teal-900 ring-1 ring-teal-200"
                        >
                          {drugName}
                        </span>
                      ))}
                    </div>
                    <h3 className="mt-1.5 text-base font-extrabold text-slate-900">
                      {exam.title_clinical_es}
                    </h3>
                    <p className="mt-0.5 text-xs text-slate-600">
                      <strong>Periodicidad orientativa:</strong> {exam.typical_timing_es}
                    </p>
                  </div>

                  <a
                    href={exam.reference_source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-[11px] font-bold text-indigo-800 transition hover:border-indigo-300 hover:bg-indigo-50"
                  >
                    <span>
                      {exam.reference_source_label_es} ({exam.evidence_year})
                    </span>
                    <ExternalLink className="h-3 w-3 shrink-0" aria-hidden="true" />
                  </a>
                </div>

                {/* Clickable Published Threshold Strata (Zero numeric patient input!) */}
                <div className="mt-3">
                  <div className="mb-1.5 text-[11px] font-bold uppercase tracking-wide text-slate-500">
                    Consultar tramo de referencia publicado (tabla bibliográfica — sin ingreso de cifra del paciente):
                  </div>
                  <div className="flex flex-wrap gap-1.5" role="tablist" aria-label={`Tramos de ${exam.short_code}`}>
                    {exam.reference_brackets.map((b) => {
                      const selected = activeBracket?.bracket_id === b.bracket_id;
                      const style = BRACKET_TONE_STYLES[b.severity_tone] || BRACKET_TONE_STYLES.normal;
                      return (
                        <button
                          key={b.bracket_id}
                          type="button"
                          role="tab"
                          aria-selected={selected}
                          onClick={() =>
                            setSelectedBrackets((prev) => ({ ...prev, [exam.exam_id]: b.bracket_id }))
                          }
                          className={`rounded-xl px-3 py-1.5 text-xs font-bold transition ${
                            selected ? style.active : style.idle
                          }`}
                        >
                          {b.bracket_label_es}
                        </button>
                      );
                    })}
                  </div>

                  {activeBracket && (
                    <div
                      className={`mt-2.5 rounded-xl border p-3.5 text-xs leading-relaxed ${
                        (BRACKET_TONE_STYLES[activeBracket.severity_tone] || BRACKET_TONE_STYLES.normal).panel
                      }`}
                    >
                      <div className="font-extrabold">{activeBracket.bracket_label_es}</div>
                      <p className="mt-1">
                        <strong>Significado clínico de referencia:</strong> {activeBracket.clinical_meaning_es}
                      </p>
                      <p className="mt-1.5">
                        <strong>Consideraciones farmacológicas en guías/fichas:</strong>{" "}
                        {activeBracket.drug_considerations_es}
                      </p>
                      <div className="mt-2 flex flex-wrap items-center justify-between gap-2 border-t border-black/10 pt-1.5 text-[11px] opacity-90">
                        <span>Fuente: {activeBracket.source_citation_es}</span>
                        <span>Referencia No-SaMD · criterio clínico individualizado</span>
                      </div>
                    </div>
                  )}
                </div>

                {/* Collapsible Patient-Ready Pre-Analytical Guide for Clinicians */}
                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5">
                  <button
                    type="button"
                    onClick={() =>
                      setShowPatientPrepInPro((prev) => ({ ...prev, [exam.exam_id]: !prev[exam.exam_id] }))
                    }
                    className="inline-flex items-center gap-1.5 text-xs font-bold text-teal-800 hover:text-teal-950"
                  >
                    <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                    {showPrep
                      ? "Ocultar guía pre-analítica para paciente"
                      : "Ver instrucciones pre-analíticas («Día de Examen») para explicar al paciente"}
                  </button>
                  <span className="text-[11px] text-slate-500">{exam.fasting_required_es}</span>
                </div>

                {showPrep && (
                  <div className="mt-2.5 rounded-xl border border-teal-200 bg-teal-50/50 p-3 text-xs text-slate-800">
                    <div className="font-bold text-teal-950">
                      Puntos clave para explicar al paciente/cuidador ({exam.title_patient_es}):
                    </div>
                    <p className="mt-1">{exam.one_sentence_es}</p>
                    <ul className="mt-2 list-disc space-y-1 pl-4">
                      {exam.exam_day_prep_steps_es.map((step, idx) => (
                        <li key={`${exam.exam_id}-prep-pro-${idx}`}>{step}</li>
                      ))}
                    </ul>
                    <p className="mt-2 text-[11px] font-semibold text-teal-900">
                      Horizonte de cambio: {exam.expected_timeline_es}
                    </p>
                  </div>
                )}
              </article>
            );
          })}
        </div>
      ) : (
        /* ==================== PATIENT & CAREGIVER LENS: 6-BLOCK ANTI-NOCEBO GUIDE ==================== */
        <div className="space-y-4">
          {/* Interactive Pill Selector (clean, focused, no vertical wall of text!) */}
          <div className="flex flex-wrap gap-2" role="tablist" aria-label="Seleccionar examen a revisar">
            {displayedExams.map((ex) => {
              const selected = activeExam?.exam_id === ex.exam_id;
              return (
                <button
                  key={`pat-tab-${ex.exam_id}`}
                  type="button"
                  role="tab"
                  aria-selected={selected}
                  onClick={() => setSelectedExamId(ex.exam_id)}
                  className={`inline-flex min-h-[40px] items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-bold transition ${
                    selected
                      ? "bg-teal-800 text-white shadow-xs"
                      : "border border-slate-200 bg-white text-slate-800 hover:border-teal-300 hover:bg-teal-50/60"
                  }`}
                >
                  <FlaskConical className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  <span>{ex.short_code}</span>
                  {ex.hold_pill_until_after_draw && (
                    <span
                      className={`rounded-full px-1.5 py-0.5 text-[10px] font-extrabold ${
                        selected ? "bg-amber-400 text-amber-950" : "bg-amber-100 text-amber-950"
                      }`}
                    >
                      Toma después
                    </span>
                  )}
                </button>
              );
            })}
          </div>

          {activeExam && (
            <article className="space-y-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs sm:p-6">
              {/* Exam Title & Linked Meds */}
              <div className="border-b border-slate-100 pb-3">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-[11px] font-bold text-teal-900">
                    {activeExam.category_label_es}
                  </span>
                  {activeExam.linked_drugs_es.map((d) => (
                    <span
                      key={`pat-link-${d}`}
                      className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-800"
                    >
                      Ligado a: {d}
                    </span>
                  ))}
                </div>
                <h3 className="mt-2 text-lg font-extrabold text-slate-900 sm:text-xl">
                  {activeExam.title_patient_es}
                </h3>
                <p className="mt-1 text-xs text-slate-600">{activeExam.linked_reason_es}</p>
              </div>

              {/* Block 1: En 1 frase sencilla */}
              <div className="rounded-xl border border-teal-200 bg-teal-50/70 p-4">
                <div className="text-[11px] font-extrabold uppercase tracking-wide text-teal-900">
                  1. ¿Para qué se pide? (en 1 frase)
                </div>
                <p className="mt-1 text-sm font-semibold leading-relaxed text-teal-950">
                  {activeExam.one_sentence_es}
                </p>
              </div>

              {/* Block 2: Qué SÍ es vs. Qué NO es (Anti-Nocebo Side-by-Side) */}
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="rounded-xl border border-emerald-200 bg-emerald-50/60 p-3.5">
                  <div className="flex items-center gap-1.5 text-xs font-extrabold text-emerald-950">
                    <CheckCircle2 className="h-4 w-4 text-emerald-700" aria-hidden="true" />
                    2. Qué SÍ es este examen
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-emerald-950 sm:text-sm">
                    {activeExam.what_it_is_es}
                  </p>
                </div>

                <div className="rounded-xl border border-sky-200 bg-sky-50/60 p-3.5">
                  <div className="flex items-center gap-1.5 text-xs font-extrabold text-sky-950">
                    <XCircle className="h-4 w-4 text-sky-700" aria-hidden="true" />
                    Qué NO es (para evitar sustos innecesarios)
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-sky-950 sm:text-sm">
                    {activeExam.what_it_is_not_es}
                  </p>
                </div>
              </div>

              {/* Block 3: Protocolo Día de Examen & Trampas Pre-Analíticas */}
              <div className="rounded-xl border border-amber-200 bg-amber-50/60 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 text-xs font-extrabold text-amber-950">
                    <Clock className="h-4 w-4 text-amber-700" aria-hidden="true" />
                    3. Preparación y trampas ocultas («Día de Examen»)
                  </div>
                  <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-bold text-amber-900 ring-1 ring-amber-200">
                    {activeExam.fasting_required_es}
                  </span>
                </div>

                {activeExam.hold_pill_instruction_es && (
                  <div
                    className={`mt-2.5 rounded-lg p-2.5 text-xs font-bold ${
                      activeExam.hold_pill_until_after_draw
                        ? "border border-amber-400 bg-amber-100/80 text-amber-950"
                        : "border border-amber-200/80 bg-white/80 text-slate-800"
                    }`}
                  >
                    ¿Tomo mi pastilla antes o después? {activeExam.hold_pill_instruction_es}
                  </div>
                )}

                <ul className="mt-2.5 space-y-1.5 text-xs leading-relaxed text-amber-950 sm:text-sm">
                  {activeExam.exam_day_prep_steps_es.map((step, idx) => (
                    <li key={`prep-step-${idx}`} className="flex items-start gap-2">
                      <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-amber-200 text-[11px] font-extrabold text-amber-950">
                        {idx + 1}
                      </span>
                      <span>{step}</span>
                    </li>
                  ))}
                </ul>
              </div>

              {/* Block 4 & 5: Timeline + Anti-Suspension Safety Rule */}
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                  <div className="flex items-center gap-1.5 text-xs font-extrabold text-slate-900">
                    <HelpCircle className="h-4 w-4 text-teal-700" aria-hidden="true" />
                    4. ¿Cuánto tarda en cambiar el resultado?
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-700 sm:text-sm">
                    {activeExam.expected_timeline_es}
                  </p>
                  <p className="mt-1.5 text-[11px] font-semibold text-slate-500">
                    Frecuencia habitual: {activeExam.typical_timing_es}
                  </p>
                </div>

                <div className="rounded-xl border border-rose-200 bg-rose-50/50 p-3.5">
                  <div className="flex items-center gap-1.5 text-xs font-extrabold text-rose-950">
                    <ShieldAlert className="h-4 w-4 text-rose-700" aria-hidden="true" />
                    5. Qué NO hacer si ves un número marcado en el informe
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-rose-950 sm:text-sm">
                    {activeExam.do_not_stop_reminder_es}
                  </p>
                </div>
              </div>

              {/* Block 6: 3 Questions Ready for the Doctor */}
              <div className="rounded-xl border border-indigo-200 bg-indigo-50/50 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 text-xs font-extrabold text-indigo-950">
                    <MessageCircleQuestion className="h-4 w-4 text-indigo-700" aria-hidden="true" />
                    6. Tres preguntas útiles para dialogar con tu médico
                  </div>
                  <button
                    type="button"
                    onClick={() => void handleCopyQuestions(activeExam)}
                    className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-white px-2.5 py-1 text-[11px] font-bold text-indigo-900 transition hover:bg-indigo-100"
                  >
                    {copiedId === activeExam.exam_id ? (
                      <>
                        <Check className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                        ¡Copiadas!
                      </>
                    ) : (
                      <>
                        <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                        Copiar preguntas
                      </>
                    )}
                  </button>
                </div>
                <ol className="mt-2 list-decimal space-y-1.5 pl-5 text-xs leading-relaxed text-indigo-950 sm:text-sm">
                  {activeExam.doctor_questions_es.map((q, idx) => (
                    <li key={`q-${idx}`}>{q}</li>
                  ))}
                </ol>
              </div>

              {/* Transparent Source & No-SaMD Footer */}
              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5 text-[11px] text-slate-500">
                <span className="flex items-center gap-1">
                  <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-slate-400" aria-hidden="true" />
                  {activeExam.no_samd_note_es}
                </span>
                <a
                  href={activeExam.reference_source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 font-semibold text-teal-800 underline hover:text-teal-950"
                >
                  {activeExam.reference_source_label_es}
                  <ExternalLink className="h-3 w-3" aria-hidden="true" />
                </a>
              </div>
            </article>
          )}
        </div>
      )}
    </section>
  );
}
