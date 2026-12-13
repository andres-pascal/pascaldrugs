"use client";

import { useEffect, useMemo, useState } from "react";
import {
  AlertOctagon,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  Copy,
  ExternalLink,
  HelpCircle,
  Loader2,
  Lock,
  MessageCircleQuestion,
  PhoneCall,
  ShieldAlert,
} from "lucide-react";
import { checkPassiveAdr } from "@/lib/api";
import { useLocale } from "@/lib/i18n/LocaleContext";
import { copyTextSafe } from "@/lib/mobileUtils";
import { filterSymptomSuggestions } from "@/lib/symptomSuggestions";
import { extractPrimaryEmergencyTel } from "./EmergencyWalletModal";
import type {
  PassiveAdrAssessment,
  PatientProfileInput,
  ViewMode,
} from "@/lib/types";

interface PassiveAdrCheckerProps {
  medications: string[];
  profile: PatientProfileInput;
  initialAssessment?: PassiveAdrAssessment | null;
  emergencyNumber: string;
  adrPortalName?: string;
  adrPortalUrl?: string;
  viewMode: ViewMode;
}

const TIMING_OPTIONS: { value: "new_after_med" | "ongoing" | "unclear"; label: string }[] = [
  { value: "new_after_med", label: "Empezó hace poco" },
  { value: "ongoing", label: "Ya lo tenía antes" },
  { value: "unclear", label: "No estoy seguro/a" },
];

export function PassiveAdrChecker({
  medications,
  profile,
  initialAssessment = null,
  emergencyNumber,
  adrPortalName,
  adrPortalUrl,
  viewMode,
}: PassiveAdrCheckerProps) {
  const { locale } = useLocale();
  // Open by default inside the dedicated Síntomas tab so passive anti-nocebo triage sits ABOVE side-effect lists
  const [open, setOpen] = useState(true);
  const [text, setText] = useState("");
  const [timing, setTiming] = useState<"new_after_med" | "ongoing" | "unclear">("new_after_med");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [assessment, setAssessment] = useState<PassiveAdrAssessment | null>(initialAssessment);
  const [copiedSummary, setCopiedSummary] = useState(false);

  // Non-nocebo type-ahead suggestions: strictly empty until user types >=2 chars on the current clause
  const lastClause = useMemo(() => {
    const parts = text.split(/[;,\n]+/);
    return (parts[parts.length - 1] || "").trim();
  }, [text]);
  const liveSuggestions = useMemo(
    () => filterSymptomSuggestions(lastClause, 5),
    [lastClause],
  );

  const handleApplySuggestion = (label: string) => {
    const parts = text.split(/([;,\n]+)/);
    if (parts.length > 1) {
      parts[parts.length - 1] = ` ${label}`;
      setText(parts.join("").trim().slice(0, 320));
    } else {
      setText(label.slice(0, 320));
    }
  };

  const medsSignature = medications.join("|");
  useEffect(() => {
    setAssessment(initialAssessment);
    if (!initialAssessment) {
      setText("");
      setError(null);
    }
  }, [medsSignature, initialAssessment]);

  if (medications.length === 0) return null;

  const handleCheck = async () => {
    const clean = text.trim();
    if (clean.length < 2 || loading) return;
    setLoading(true);
    setError(null);
    try {
      const res = await checkPassiveAdr({
        medications,
        symptom_text: clean,
        timing,
        profile,
        lang: locale,
      });
      setAssessment(res);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "No se pudo revisar en este momento. Intenta nuevamente.",
      );
    } finally {
      setLoading(false);
    }
  };

  const handleCopySummary = async () => {
    if (!assessment?.anonymous_report_summary_es) return;
    const ok = await copyTextSafe(assessment.anonymous_report_summary_es);
    if (ok) {
      setCopiedSummary(true);
      setTimeout(() => setCopiedSummary(false), 2600);
    }
  };

  const triageTone = (lvl: PassiveAdrAssessment["triage_level"]) => {
    switch (lvl) {
      case "urgent_er":
        return {
          box: "border-rose-400 bg-rose-50/90",
          badge: "bg-rose-800 text-white",
          badgeText: `Señal descrita en prospecto · valorar urgencias (${emergencyNumber})`,
          Icon: AlertOctagon,
          iconClass: "text-rose-800",
        };
      case "consult_24_48h":
        return {
          box: "border-amber-300 bg-amber-50/85",
          badge: "bg-amber-800 text-white",
          badgeText: "Efecto descrito en ficha técnica · comentar en consulta",
          Icon: Clock,
          iconClass: "text-amber-800",
        };
      case "expected_monitor":
        return {
          box: "border-emerald-300 bg-emerald-50/80",
          badge: "bg-emerald-800 text-white",
          badgeText: "Efecto frecuente documentado en prospecto",
          Icon: CheckCircle2,
          iconClass: "text-emerald-800",
        };
      default:
        return {
          box: "border-slate-300 bg-slate-50/90",
          badge: "bg-slate-700 text-white",
          badgeText: "Sin mención directa habitual en prospecto",
          Icon: HelpCircle,
          iconClass: "text-slate-700",
        };
    }
  };

  const triggerText =
    viewMode === "caregiver"
      ? "¿La persona siente alguna molestia nueva y quieres saber si podría relacionarse con sus medicamentos? (Opcional)"
      : viewMode === "professional"
        ? "Evaluador pasivo de síntoma reportado por el paciente frente al Cubo Curado (opcional)"
        : "¿Sientes alguna molestia nueva hoy y quieres entender si podría relacionarse con algún medicamento? (Opcional)";

  return (
    <section
      aria-label="Consulta pasiva de molestias"
      className="no-print rounded-2xl border border-slate-200 bg-white shadow-2xs transition"
    >
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((prev) => !prev)}
        className="flex w-full items-center justify-between gap-3 px-4 py-3.5 text-left hover:bg-slate-50/80 rounded-2xl"
      >
        <div className="flex items-center gap-2.5">
          <MessageCircleQuestion className="h-4 w-4 shrink-0 text-teal-800" aria-hidden="true" />
          <span className="text-xs font-semibold text-slate-800 sm:text-sm">{triggerText}</span>
        </div>
        {open ? (
          <ChevronUp className="h-4 w-4 shrink-0 text-slate-500" aria-hidden="true" />
        ) : (
          <ChevronDown className="h-4 w-4 shrink-0 text-slate-500" aria-hidden="true" />
        )}
      </button>

      {open && (
        <div className="space-y-3 border-t border-slate-100 px-4 pb-4 pt-3">
          <p className="text-xs leading-relaxed text-slate-600">
            Si no notas ninguna molestia, puedes dejar esto en blanco. Si sientes algo que te llama la atención, escríbelo con tus propias palabras y Pascal revisará de forma orientativa si figura en el Cubo Curado para tu esquema actual.
          </p>

          <div className="space-y-2">
            <label htmlFor="passive-adr-textarea" className="sr-only">
              Describe con tus palabras la molestia que sientes
            </label>
            <textarea
              id="passive-adr-textarea"
              rows={2}
              maxLength={320}
              value={text}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  void handleCheck();
                }
              }}
              placeholder="Escribe aquí con tus propias palabras si notas alguna molestia (al escribir verás sugerencias)..."
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-base text-slate-900 placeholder:text-slate-400 focus:border-teal-700 focus:outline-none focus:ring-2 focus:ring-teal-600/20 sm:text-sm"
            />

            {liveSuggestions.length > 0 && (
              <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-teal-100 bg-teal-50/60 px-2.5 py-2">
                <span className="text-[11px] font-semibold text-teal-900">
                  Sugerencias al escribir:
                </span>
                {liveSuggestions.map((s) => (
                  <button
                    key={s.label}
                    type="button"
                    onClick={() => handleApplySuggestion(s.label)}
                    className="rounded-lg bg-white px-2 py-1 text-[11px] font-medium text-teal-950 ring-1 ring-teal-200 transition hover:bg-teal-100"
                  >
                    + {s.label}
                  </button>
                ))}
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Cuándo comenzó la molestia">
                <span className="text-[11px] font-medium text-slate-500">¿Desde cuándo?</span>
                {TIMING_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    type="button"
                    aria-pressed={timing === opt.value}
                    onClick={() => setTiming(opt.value)}
                    className={`rounded-lg px-2.5 py-1 text-[11px] font-semibold transition ${
                      timing === opt.value
                        ? "bg-teal-800 text-white"
                        : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>

              <div className="flex items-center gap-2">
                <span className="inline-flex items-center gap-1 text-[11px] text-slate-500">
                  <Lock className="h-3 w-3 text-teal-700" aria-hidden="true" />
                  Solo en memoria (no se guarda)
                </span>
                <button
                  type="button"
                  disabled={loading || text.trim().length < 2}
                  onClick={() => void handleCheck()}
                  className="inline-flex min-h-[42px] items-center gap-1.5 rounded-xl bg-teal-800 px-4 py-2 text-xs font-bold text-white hover:bg-teal-900 disabled:cursor-not-allowed disabled:opacity-40"
                >
                  {loading ? (
                    <>
                      <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                      Revisando…
                    </>
                  ) : (
                    "Consultar molestia"
                  )}
                </button>
              </div>
            </div>
          </div>

          {error && (
            <p className="rounded-xl bg-rose-50 px-3 py-2 text-xs font-medium text-rose-900" role="alert">
              {error}
            </p>
          )}

          {assessment && (() => {
            const tone = triageTone(assessment.triage_level);
            const Icon = tone.Icon;
            return (
              <div className={`space-y-3 rounded-2xl border p-4 text-xs ${tone.box}`}>
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="flex items-start gap-2">
                    <Icon className={`mt-0.5 h-5 w-5 shrink-0 ${tone.iconClass}`} aria-hidden="true" />
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className={`inline-block rounded-full px-2.5 py-0.5 text-[11px] font-bold ${tone.badge}`}>
                          {tone.badgeText}
                        </span>
                        {assessment.triage_level === "urgent_er" && (
                          <a
                            href={`tel:${extractPrimaryEmergencyTel(emergencyNumber)}`}
                            className="inline-flex min-h-[34px] items-center gap-1 rounded-full bg-rose-700 px-3 py-1 text-[11px] font-extrabold text-white shadow-xs hover:bg-rose-800"
                          >
                            <PhoneCall className="h-3.5 w-3.5" aria-hidden="true" />
                            Llamar {extractPrimaryEmergencyTel(emergencyNumber)}
                          </a>
                        )}
                      </div>
                      <h3 className="mt-1.5 text-sm font-bold text-slate-900">
                        {assessment.headline_es}
                      </h3>
                      <p className="mt-1 leading-relaxed text-slate-800">{assessment.explanation_es}</p>
                    </div>
                  </div>
                </div>

                {assessment.plausible_causes.length > 0 && (
                  <div className="space-y-2">
                    <div className="text-[11px] font-bold uppercase tracking-wide text-slate-700">
                      Posibles relaciones en tu esquema actual
                    </div>
                    {assessment.plausible_causes.map((cause, idx) => (
                      <div
                        key={`${cause.source_label_es}-${idx}`}
                        className="rounded-xl bg-white p-3 ring-1 ring-slate-200"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-1.5">
                          <span className="font-bold text-slate-900">{cause.source_label_es}</span>
                          <div className="flex flex-wrap items-center gap-1">
                            {cause.is_expected_harmless && (
                              <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-950">
                                Habitual / inofensivo
                              </span>
                            )}
                            {cause.never_stop_abruptly && (
                              <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2 py-0.5 text-[10px] font-bold text-rose-950">
                                <ShieldAlert className="h-3 w-3" aria-hidden="true" />
                                No suspender de golpe
                              </span>
                            )}
                          </div>
                        </div>
                        <p className="mt-1 leading-relaxed text-slate-700">{cause.explanation_es}</p>
                      </div>
                    ))}
                  </div>
                )}

                {assessment.next_steps_es.length > 0 && (
                  <ul className="list-disc space-y-1 pl-4 text-slate-800">
                    {assessment.next_steps_es.map((step, i) => (
                      <li key={i}>{step}</li>
                    ))}
                  </ul>
                )}

                {/* Discreet, non-pushy summary copy & national pharmacovigilance bridge */}
                <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/80 pt-2.5">
                  <button
                    type="button"
                    onClick={() => void handleCopySummary()}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-800 hover:bg-slate-50"
                  >
                    {copiedSummary ? (
                      <>
                        <Check className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                        Resumen anónimo copiado
                      </>
                    ) : (
                      <>
                        <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                        Copiar resumen anónimo para mi médico
                      </>
                    )}
                  </button>

                  {adrPortalUrl && adrPortalName && assessment.plausible_causes.length > 0 && (
                    <a
                      href={adrPortalUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 text-[11px] font-medium text-teal-900 underline hover:text-teal-950"
                    >
                      Portal oficial de notificación ({adrPortalName.split("(")[0].trim()})
                      <ExternalLink className="h-3 w-3" aria-hidden="true" />
                    </a>
                  )}
                </div>
              </div>
            );
          })()}
        </div>
      )}
    </section>
  );
}
