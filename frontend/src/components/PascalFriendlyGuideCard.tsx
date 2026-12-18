"use client";

import { useState } from "react";
import {
  AlertOctagon,
  AlertTriangle,
  Baby,
  Car,
  Check,
  CheckCircle2,
  ChevronDown,
  Cigarette,
  Clock,
  Copy,
  Droplets,
  HeartHandshake,
  HelpCircle,
  Printer,
  ShieldAlert,
  ShieldCheck,
  Sun,
  Syringe,
  Utensils,
  Wine,
} from "lucide-react";
import {
  PascalCompanion,
  PascalLevelsGuide,
  PascalTrafficStepper,
  getPascalMoodMeta,
} from "./PascalCompanion";
import { GlobalDataConfidencePill } from "./DataConfidenceCard";
import type {
  AllergyAlert,
  DataConfidenceAssessment,
  DrivingSafetySummary,
  DuplicateIngredientAlert,
  PatientFriendlyGuide,
  PediatricLiquidAlert,
  ViewMode,
} from "@/lib/types";

interface PascalFriendlyGuideCardProps {
  guide: PatientFriendlyGuide;
  viewMode: ViewMode;
  allergyAlerts?: AllergyAlert[];
  duplicateAlerts?: DuplicateIngredientAlert[];
  drivingSafety?: DrivingSafetySummary | null;
  pediatricLiquidAlerts?: PediatricLiquidAlert[];
  comboExpansions?: string[];
  unresolvedInputs?: string[];
  dataConfidence?: DataConfidenceAssessment | null;
  isChildUnder12?: boolean;
  isStale?: boolean;
  onPrintConsultation?: () => void;
}

function lifestyleTone(status: "avoid" | "caution" | "flexible") {
  if (status === "avoid") {
    return {
      card: "border-rose-300 bg-rose-50/70",
      badge: "bg-rose-100 text-rose-950 ring-rose-300",
      badgeLabel: "Evitar",
      iconBg: "bg-rose-100 text-rose-800",
    };
  }
  if (status === "caution") {
    return {
      card: "border-amber-300 bg-amber-50/70",
      badge: "bg-amber-100 text-amber-950 ring-amber-300",
      badgeLabel: "Con cuidado",
      iconBg: "bg-amber-100 text-amber-800",
    };
  }
  return {
    card: "border-emerald-200 bg-emerald-50/50",
    badge: "bg-emerald-100 text-emerald-950 ring-emerald-300",
    badgeLabel: "Sin choque mayor",
    iconBg: "bg-emerald-100 text-emerald-800",
  };
}

export function PascalFriendlyGuideCard({
  guide,
  viewMode,
  allergyAlerts = [],
  duplicateAlerts = [],
  drivingSafety = null,
  pediatricLiquidAlerts = [],
  comboExpansions = [],
  unresolvedInputs = [],
  dataConfidence = null,
  isChildUnder12 = false,
  isStale = false,
  onPrintConsultation,
}: PascalFriendlyGuideCardProps) {
  const [copiedQs, setCopiedQs] = useState(false);
  const [showMoodLegend, setShowMoodLegend] = useState(false);

  // In Professional lens, stay super clean & compact: only surface a concise alert if non-Rx meds were declared
  if (viewMode === "professional") {
    if (!guide.non_prescription_guidance?.has_non_rx_items) {
      return null;
    }
    return (
      <section className="rounded-2xl border border-amber-300 bg-amber-50/80 p-4 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="flex items-start gap-2.5 text-xs text-amber-950">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-800" aria-hidden="true" />
            <div className="space-y-1">
              <div className="font-bold">
                Conciliación: paciente reporta medicación sin prescripción médica (
                {guide.non_prescription_guidance.items.length})
              </div>
              <ul className="list-disc space-y-0.5 pl-4 text-slate-800">
                {guide.non_prescription_guidance.items.map((item) => (
                  <li key={item.drug_inn_en}>
                    <strong>{item.drug_inn_es}</strong> ({item.source_label_es}):{" "}
                    {item.why_needs_medical_review_es}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </section>
    );
  }

  const moodMeta = getPascalMoodMeta(guide.companion_mood);

  const comboStyle =
    guide.combination_status === "incomplete_review"
      ? {
          shell: "border-amber-400 bg-gradient-to-br from-[#FFFDF7] via-white to-amber-50/70",
          pill: "bg-amber-900 text-white ring-amber-900",
          pillText: "Revisión incompleta · Falta identificar un medicamento",
        }
      : guide.combination_status === "priority_pause_and_ask"
        ? {
            shell: "border-rose-300 bg-gradient-to-br from-[#FFFDFC] via-white to-rose-50/60",
            pill: "bg-rose-100 text-rose-950 ring-rose-300",
            pillText: "Confirmar antes de la próxima dosis",
          }
        : guide.combination_status === "needs_doctor_review"
          ? {
              shell: "border-amber-300 bg-gradient-to-br from-[#FFFDF9] via-white to-amber-50/60",
              pill: "bg-amber-100 text-amber-950 ring-amber-300",
              pillText: "Conviene pedir más información a tu médico",
            }
          : {
              shell: "border-teal-300 bg-gradient-to-br from-[#F7FAF9] via-white to-teal-50/50",
              pill: "bg-teal-100 text-teal-950 ring-teal-300",
              pillText: "Combinación esperada y habitual",
            };

  const handleCopyQuestions = async () => {
    const text = [
      "Preguntas preparadas con Pascal para llevar a mi consulta o farmacia:",
      ...guide.ask_doctor_questions_es.map((q, idx) => `${idx + 1}. ${q}`),
    ].join("\n");
    try {
      await navigator.clipboard.writeText(text);
      setCopiedQs(true);
      setTimeout(() => setCopiedQs(false), 2400);
    } catch {
      // Ignore clipboard failures
    }
  };

  const foodStyle = lifestyleTone(guide.lifestyle_guidance.food.status);
  const alcStyle = lifestyleTone(guide.lifestyle_guidance.alcohol.status);
  const smokeStyle = lifestyleTone(guide.lifestyle_guidance.smoking.status);

  const hasDurationFlags = guide.duration_assessments.some((d) => d.status !== "expected");
  const showInlineSafetyInMaster = viewMode === "patient";

  const compactAlcohol =
    !isChildUnder12 &&
    guide.lifestyle_guidance.alcohol.status === "flexible" &&
    !guide.lifestyle_guidance.alcohol.user_reported_exposure &&
    guide.lifestyle_guidance.alcohol.items.length === 0;
  const compactSmoking =
    !isChildUnder12 &&
    guide.lifestyle_guidance.smoking.status === "flexible" &&
    !guide.lifestyle_guidance.smoking.user_reported_exposure &&
    guide.lifestyle_guidance.smoking.items.length === 0;

  return (
    <section
      aria-label="Guía amable de Pascal"
      className={`rounded-3xl border-2 p-5 shadow-sm sm:p-6 ${comboStyle.shell}`}
    >
      {/* 1. Pascal Fila Brasileiro Companion Header + Unified Master Verdict */}
      <div className="flex flex-col gap-5 sm:flex-row sm:items-start">
        <div className="flex items-center gap-4 sm:flex-col sm:items-center sm:gap-2.5">
          <PascalCompanion mood={guide.companion_mood} size="lg" animated />
          <div className="flex flex-col items-start gap-1.5 sm:items-center">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-0.5 text-[11px] font-bold ring-1 ${moodMeta.badgeClass}`}
            >
              <span
                className={`h-2 w-2 rounded-full ${moodMeta.dotClass} pascal-badge-live`}
                aria-hidden="true"
              />
              {moodMeta.badgeText}
            </span>
            <button
              type="button"
              onClick={() => setShowMoodLegend((prev) => !prev)}
              aria-expanded={showMoodLegend}
              className="no-print inline-flex cursor-pointer items-center gap-1 rounded-full bg-white/80 px-2.5 py-0.5 text-[11px] font-semibold text-slate-600 ring-1 ring-slate-200/90 transition hover:border-teal-300 hover:bg-white hover:text-teal-900"
            >
              <HelpCircle className="h-3 w-3 text-teal-700" aria-hidden="true" />
              <span>{showMoodLegend ? "Ocultar niveles" : "¿Qué significa?"}</span>
              <ChevronDown
                className={`h-3 w-3 transition-transform ${showMoodLegend ? "rotate-180" : ""}`}
                aria-hidden="true"
              />
            </button>
          </div>
        </div>

        <div className="min-w-0 flex-1 space-y-2.5">
          <div className="rounded-2xl border border-slate-200/80 bg-white/90 px-4 py-2.5 text-xs leading-relaxed text-slate-800 shadow-2xs">
            <span className="font-semibold text-teal-900">Pascal te acompaña: </span>
            &ldquo;{guide.companion_greeting_es}&rdquo;
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 pt-0.5">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold ring-1 ${comboStyle.pill}`}
            >
              {guide.combination_status === "priority_pause_and_ask" ||
              guide.combination_status === "incomplete_review" ? (
                <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
              ) : (
                <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
              )}
              {comboStyle.pillText}
            </span>

            {onPrintConsultation && (
              <button
                type="button"
                disabled={isStale}
                onClick={onPrintConsultation}
                className="no-print inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 shadow-2xs hover:bg-slate-50 disabled:opacity-40"
              >
                <Printer className="h-3.5 w-3.5 text-teal-800" aria-hidden="true" />
                Imprimir guía (1 pág.)
              </button>
            )}
          </div>

          <h2 className="text-lg font-bold tracking-tight text-slate-900 sm:text-xl">
            {guide.combination_headline_es}
          </h2>
          <p className="text-sm leading-relaxed text-slate-700">
            {guide.combination_explanation_es}
          </p>
          {comboExpansions.length > 0 && (
            <div className="flex flex-wrap gap-1.5 pt-1">
              {comboExpansions.map((note, idx) => (
                <span
                  key={idx}
                  className="inline-flex items-center rounded-lg bg-teal-50/90 px-2.5 py-1 text-[11px] font-medium text-teal-950 ring-1 ring-teal-200"
                >
                  Caja combinada: {note}
                </span>
              ))}
            </div>
          )}
          {dataConfidence && (
            <GlobalDataConfidencePill
              assessment={dataConfidence}
              viewMode={viewMode}
              compactInline
            />
          )}
        </div>
      </div>

      {/* 1A. Expandable Animated Legend of Pascal's 3 Levels */}
      {showMoodLegend && (
        <div className="no-print pascal-mood-enter mt-5 rounded-2xl border border-slate-200/90 bg-slate-50/80 p-4 shadow-2xs sm:p-5">
          <div className="mb-3.5 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-xs font-bold tracking-wide text-slate-900 uppercase">
                Los 3 niveles de Pascal
              </h3>
              <p className="text-[11px] text-slate-600">
                Su pañuelo, postura y color te orientan de un vistazo — siempre con calma y sin alarmismo.
              </p>
            </div>
            <PascalTrafficStepper activeMood={guide.companion_mood} />
          </div>
          <PascalLevelsGuide activeMood={guide.companion_mood} />
        </div>
      )}

      {/* 1B. Hard Anti-False-Reassurance Banner when ANY medication was unresolved */}
      {unresolvedInputs.length > 0 && (
        <div className="mt-4 rounded-2xl border-2 border-amber-400 bg-amber-50 p-4 text-xs text-amber-950">
          <div className="flex items-start gap-2.5">
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-800" aria-hidden="true" />
            <div className="space-y-1">
              <div className="font-bold">
                No pude identificar: {unresolvedInputs.join(", ")}
              </div>
              <p className="leading-relaxed text-slate-800">
                Mientras falte reconocer un medicamento de tu lista, <strong>no se puede descartar un choque peligroso</strong>. Mira en la caja la <strong>letra pequeña debajo de la marca</strong> (el principio activo genérico) y vuelve a ingresarlo arriba, o confirma directamente en tu farmacia/consulta.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* 1C. Pregnancy or Pediatric Dedicated Context Ribbon */}
      {guide.pregnancy_banner_es && (
        <div className="mt-4 flex items-start gap-2.5 rounded-2xl border border-rose-200 bg-rose-50/80 px-4 py-3 text-xs text-rose-950">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
          <p className="leading-relaxed font-medium">{guide.pregnancy_banner_es}</p>
        </div>
      )}
      {guide.pediatric_note_es && (
        <div className="mt-4 flex items-start gap-2.5 rounded-2xl border border-sky-200 bg-sky-50/90 px-4 py-3 text-xs text-sky-950">
          <Baby className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" aria-hidden="true" />
          <p className="leading-relaxed font-medium">{guide.pediatric_note_es}</p>
        </div>
      )}

      {/* 1D. Unified Inline Allergy & Duplicate Alerts (eliminates 3-banner stacking in Patient mode!) */}
      {showInlineSafetyInMaster && allergyAlerts.length > 0 && (
        <div className="mt-4 space-y-2 rounded-2xl border-2 border-rose-500 bg-rose-50 p-4 text-xs">
          <div className="flex items-center gap-2 font-bold text-rose-950">
            <AlertOctagon className="h-4 w-4 text-rose-800" aria-hidden="true" />
            ALERTA DE ALERGIA / INTOLERANCIA ({allergyAlerts.length}) — Confirmar antes de tomar
          </div>
          {allergyAlerts.map((al, idx) => (
            <div
              key={`${al.tag}-${al.drug_inn_en}-${idx}`}
              className="rounded-xl bg-white p-3 ring-1 ring-rose-300"
            >
              <div className="flex flex-wrap items-center gap-2 font-bold text-slate-900">
                <span>{al.label_es}</span>
                <span className="rounded bg-rose-100 px-2 py-0.5 text-[11px] text-rose-950">
                  {al.drug_inn_es}
                </span>
              </div>
              <p className="mt-1 leading-relaxed text-slate-800">{al.patient_summary_es}</p>
            </div>
          ))}
        </div>
      )}

      {showInlineSafetyInMaster && duplicateAlerts.length > 0 && (
        <div className="mt-4 space-y-2 rounded-2xl border-2 border-rose-400 bg-rose-50 p-4 text-xs">
          <div className="flex items-center gap-2 font-bold text-rose-950">
            <Copy className="h-4 w-4 text-rose-800" aria-hidden="true" />
            ¡DUPLICIDAD OCULTA DETECTADA! Mismo principio activo en marcas distintas
          </div>
          {duplicateAlerts.map((dup) => (
            <div key={dup.inn_en} className="rounded-xl bg-white p-3 ring-1 ring-rose-200">
              <div className="font-bold text-rose-950">{dup.title_es}</div>
              <p className="mt-1 leading-relaxed text-slate-800">{dup.patient_summary_es}</p>
            </div>
          ))}
        </div>
      )}

      {/* 2. Non-Prescription / Pharmacy / Informal Guidance (Empathetic + Keep Chronic vs Pause Non-Rx + Safer Options) */}
      {guide.non_prescription_guidance?.has_non_rx_items && (
        <div className="mt-5 rounded-2xl border-2 border-amber-300 bg-amber-50/90 p-4 sm:p-5">
          <div className="flex items-start gap-2.5">
            <HeartHandshake
              className="mt-0.5 h-5 w-5 shrink-0 text-amber-800"
              aria-hidden="true"
            />
            <div>
              <h3 className="text-sm font-bold text-amber-950">
                Sobre los medicamentos sugeridos en farmacia o por otra persona (sin receta médica)
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-amber-950/90">
                {guide.non_prescription_guidance.empathy_intro_es}
              </p>
            </div>
          </div>

          {/* Explicit Action Split: KEEP chronic Rx vs DO NOT START / PAUSE high-risk non-Rx */}
          {((guide.non_prescription_guidance.keep_chronic_drugs_es?.length ?? 0) > 0 ||
            (guide.non_prescription_guidance.pause_non_rx_drugs_es?.length ?? 0) > 0) && (
            <div className="mt-3 grid gap-2.5 sm:grid-cols-2">
              {(guide.non_prescription_guidance.keep_chronic_drugs_es?.length ?? 0) > 0 && (
                <div className="rounded-xl border border-emerald-300 bg-emerald-50/90 p-3 text-xs">
                  <div className="flex items-center gap-1.5 font-bold text-emerald-950">
                    <ShieldCheck className="h-4 w-4 text-emerald-700" aria-hidden="true" />
                    Mantén hoy tus crónicos (recetados)
                  </div>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {guide.non_prescription_guidance.keep_chronic_drugs_es!.map((name) => (
                      <span
                        key={name}
                        className="rounded-lg bg-white px-2 py-0.5 font-semibold text-emerald-950 ring-1 ring-emerald-300"
                      >
                        {name}
                      </span>
                    ))}
                  </div>
                </div>
              )}
              {(guide.non_prescription_guidance.pause_non_rx_drugs_es?.length ?? 0) > 0 && (
                <div className="rounded-xl border border-rose-300 bg-rose-50/90 p-3 text-xs">
                  <div className="flex items-center gap-1.5 font-bold text-rose-950">
                    <AlertOctagon className="h-4 w-4 text-rose-700" aria-hidden="true" />
                    NO inicies / detén hoy hasta confirmar (sin receta)
                  </div>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {guide.non_prescription_guidance.pause_non_rx_drugs_es!.map((name) => (
                      <span
                        key={name}
                        className="rounded-lg bg-white px-2 py-0.5 font-semibold text-rose-950 ring-1 ring-rose-300"
                      >
                        {name}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Per-drug evidence-based orientation + Safer Options */}
          <div className="mt-3 space-y-2.5">
            {guide.non_prescription_guidance.items.map((item) => {
              const riskBadge =
                item.risk_tier === "high_risk_needs_md"
                  ? "bg-rose-100 text-rose-950 ring-rose-300"
                  : item.risk_tier === "moderate_caution"
                    ? "bg-amber-100 text-amber-950 ring-amber-300"
                    : "bg-teal-100 text-teal-950 ring-teal-300";
              const riskLabel =
                item.risk_tier === "high_risk_needs_md"
                  ? "Riesgo alto sin valoración médica"
                  : item.risk_tier === "moderate_caution"
                    ? "Usar solo con precaución y confirmación"
                    : "Venta libre · Verificar dosis y duración";
              return (
                <div
                  key={item.drug_inn_en}
                  className="rounded-xl border border-amber-200 bg-white p-3.5 text-xs shadow-2xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="text-sm font-bold text-slate-900">{item.drug_inn_es}</span>
                      <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
                        {item.source_label_es}
                      </span>
                    </div>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ring-1 ${riskBadge}`}
                    >
                      {riskLabel}
                    </span>
                  </div>
                  <p className="mt-2 leading-relaxed text-slate-800">
                    <strong className="text-rose-900">Por qué importa revisarlo: </strong>
                    {item.why_needs_medical_review_es}
                  </p>
                  <p className="mt-1.5 leading-relaxed text-teal-950">
                    <strong>Orientación científica para tu esquema: </strong>
                    {item.scientific_guidance_es}
                  </p>
                  {item.safer_options_es && item.safer_options_es.length > 0 && (
                    <div className="mt-2 rounded-lg border border-teal-200 bg-teal-50/70 p-2.5 text-teal-950">
                      <span className="font-bold">Alternativas más seguras para preguntar: </span>
                      <span>{item.safer_options_es.join(" · ")}</span>
                    </div>
                  )}
                  {item.safe_next_steps_es.length > 0 && (
                    <ul className="mt-2 list-disc space-y-0.5 pl-4 text-slate-700">
                      {item.safe_next_steps_es.map((st, idx) => (
                        <li key={idx}>{st}</li>
                      ))}
                    </ul>
                  )}
                </div>
              );
            })}
          </div>

          {/* Collapsible general risks so the per-drug action stays front-and-center on mobile */}
          <details className="mt-3 rounded-xl border border-amber-200 bg-white/80 p-3 text-xs text-slate-800">
            <summary className="cursor-pointer font-bold text-amber-950">
              Por qué conviene confirmar con un médico los remedios sin receta
            </summary>
            <ul className="mt-1.5 list-disc space-y-1 pl-4 text-slate-700">
              {guide.non_prescription_guidance.general_risks_of_unsupervised_use_es.map((r, i) => (
                <li key={i}>{r}</li>
              ))}
            </ul>
            <p className="mt-2 text-[11px] text-amber-950/85">
              {guide.non_prescription_guidance.evidence_summary_es}
            </p>
          </details>
        </div>
      )}

      {/* 3. Deduplicated Questions to Ask Doctor or Pharmacist */}
      <div className="mt-5 rounded-2xl border border-slate-200 bg-white p-4">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="flex items-start gap-2">
            <HelpCircle className="mt-0.5 h-4 w-4 shrink-0 text-teal-800" aria-hidden="true" />
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                ¿Qué conviene preguntarle hoy a tu médico o farmacéutico?
              </h3>
              <p className="mt-0.5 text-xs text-slate-700">{guide.ask_doctor_summary_es}</p>
            </div>
          </div>
          {guide.ask_doctor_questions_es.length > 0 && (
            <button
              type="button"
              onClick={() => void handleCopyQuestions()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-teal-300 bg-teal-50 px-2.5 py-1 text-xs font-semibold text-teal-950 hover:bg-teal-100"
            >
              {copiedQs ? (
                <>
                  <Check className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                  Copiadas
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                  Copiar preguntas
                </>
              )}
            </button>
          )}
        </div>
        {guide.ask_doctor_questions_es.length > 0 && (
          <ul className="mt-2.5 space-y-1.5 text-xs text-slate-800">
            {guide.ask_doctor_questions_es.map((q, idx) => (
              <li
                key={idx}
                className="flex items-start gap-2 rounded-lg bg-slate-50 px-3 py-2 ring-1 ring-slate-200/70"
              >
                <span className="flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-teal-800 text-[10px] font-bold text-white">
                  {idx + 1}
                </span>
                <span>{q}</span>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* 4. Expected Treatment Duration (auto-collapsed on mobile when ALL drugs are in expected window!) */}
      {guide.duration_assessments.length > 0 && (
        <details
          open={hasDurationFlags}
          className="mt-5 rounded-2xl border border-slate-200 bg-white/80 p-4"
        >
          <summary className="flex cursor-pointer flex-wrap items-center justify-between gap-2 text-sm font-bold text-slate-900">
            <span className="flex items-center gap-2">
              <Clock className="h-4 w-4 text-teal-800" aria-hidden="true" />
              ¿El tiempo de uso es el esperado?
            </span>
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600">
              {hasDurationFlags ? (
                <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-bold text-amber-950 ring-1 ring-amber-300">
                  Conviene revisar duración
                </span>
              ) : (
                <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-950 ring-1 ring-emerald-300">
                  Todos en rango habitual ({guide.duration_assessments.length})
                </span>
              )}
              <ChevronDown className="h-4 w-4 text-slate-500" aria-hidden="true" />
            </span>
          </summary>
          <div className="mt-3 grid gap-2.5 sm:grid-cols-2">
            {guide.duration_assessments.map((item) => {
              const badge =
                item.status === "review_duration"
                  ? "bg-amber-100 text-amber-950 ring-amber-300"
                  : item.status === "clarify_duration"
                    ? "bg-sky-100 text-sky-950 ring-sky-300"
                    : "bg-emerald-100 text-emerald-950 ring-emerald-300";
              const label =
                item.status === "review_duration"
                  ? "Conviene revisar duración"
                  : item.status === "clarify_duration"
                    ? "Confirmar pauta"
                    : "Tiempo esperado";
              return (
                <div
                  key={item.drug_inn_en}
                  className="rounded-xl border border-slate-200 bg-white p-3 text-xs shadow-2xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-1.5">
                    <span className="font-bold text-slate-900">{item.drug_inn_es}</span>
                    <span className={`rounded-full px-2 py-0.5 text-[11px] font-bold ring-1 ${badge}`}>
                      {label}
                    </span>
                  </div>
                  <div className="mt-1 flex flex-wrap gap-x-3 gap-y-0.5 text-[11px] text-slate-600">
                    <span>
                      <strong>Etapa:</strong> {item.current_stage_label_es}
                    </span>
                    <span>
                      <strong>Habitual:</strong> {item.expected_window_es}
                    </span>
                  </div>
                  <p className="mt-1.5 leading-relaxed text-slate-700">{item.friendly_note_es}</p>
                </div>
              );
            })}
          </div>
        </details>
      )}

      {/* 5A. Escudo Anti-Trampa de Jarabes y Concentraciones (mg/mL) — solo 0-17 cuando hay líquidos pediátricos */}
      {pediatricLiquidAlerts.length > 0 && (
        <div className="mt-5 space-y-2.5 rounded-2xl border-2 border-sky-300 bg-sky-50/80 p-4 text-xs shadow-2xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 font-extrabold text-sky-950">
              <Syringe className="h-4 w-4 shrink-0 text-sky-800" aria-hidden="true" />
              Escudo de Jarabes y Concentraciones (mg/mL) — Verificación de frasco y jeringa
            </div>
            <span className="rounded-full bg-sky-800 px-2.5 py-0.5 text-[10px] font-extrabold text-white">
              Seguridad pediátrica (ISMP/AAP · No calcula dosis)
            </span>
          </div>
          <p className="text-[11px] leading-relaxed text-sky-950/90">
            El error más frecuente en medicamentos infantiles en casa o colegio es confundir la concentración del frasco (p. ej. 100 vs. 200 mg/5 mL) o medir con cucharita. Confirma siempre estos sellos contra tu envase original:
          </p>
          <div className="grid gap-2.5 sm:grid-cols-2">
            {pediatricLiquidAlerts.map((liq) => (
              <div
                key={`ped-liq-${liq.drug_inn_en}`}
                className={`rounded-xl border bg-white p-3 shadow-2xs ${
                  liq.has_concentration_entered ? "border-emerald-300" : "border-amber-300"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-1.5">
                  <span className="font-extrabold text-slate-950">{liq.drug_inn_es}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-extrabold ring-1 ${
                      liq.has_concentration_entered
                        ? "bg-emerald-100 text-emerald-950 ring-emerald-300"
                        : "bg-amber-100 text-amber-950 ring-amber-300"
                    }`}
                  >
                    {liq.verification_stamp_es}
                  </span>
                </div>
                <p className="mt-1.5 leading-relaxed text-slate-800">{liq.warning_es}</p>
                <p className="mt-1.5 rounded-lg bg-slate-50 px-2 py-1 text-[11px] font-medium text-slate-700 ring-1 ring-slate-200/80">
                  <strong>Conservación / preparación:</strong> {liq.storage_reconstitution_es}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 5B. Semáforo Acumulado de Conducción y Seguridad Laboral — 0 px cuando no hay riesgo */}
      {drivingSafety && drivingSafety.level !== "low" && (
        <div
          className={`mt-5 rounded-2xl border-2 p-4 text-xs shadow-2xs ${
            drivingSafety.level === "high"
              ? "border-rose-300 bg-rose-50/85 text-rose-950"
              : "border-amber-300 bg-amber-50/85 text-amber-950"
          }`}
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-sm font-extrabold">
              <Car
                className={`h-4 w-4 shrink-0 ${
                  drivingSafety.level === "high" ? "text-rose-800" : "text-amber-800"
                }`}
                aria-hidden="true"
              />
              Semáforo de Conducción y Seguridad Laboral
            </div>
            <span
              className={`rounded-full px-2.5 py-0.5 text-[11px] font-extrabold text-white ${
                drivingSafety.level === "high" ? "bg-rose-800" : "bg-amber-700"
              }`}
            >
              {drivingSafety.level === "high" ? "Precaución ALTA" : "Precaución MODERADA"}
            </span>
          </div>
          <p className="mt-2 leading-relaxed text-slate-900">
            {viewMode === "caregiver" ? drivingSafety.caregiver_summary_es : drivingSafety.patient_summary_es}
          </p>
          {drivingSafety.contributing_factors_es.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1.5">
              {drivingSafety.contributing_factors_es.map((fac, idx) => (
                <span
                  key={`drv-fac-${idx}`}
                  className="rounded-lg bg-white/90 px-2 py-0.5 text-[11px] font-semibold text-slate-800 ring-1 ring-slate-300"
                >
                  • {fac}
                </span>
              ))}
            </div>
          )}
          {drivingSafety.safer_discussion_es && (
            <p className="mt-2 rounded-lg bg-white/90 px-2.5 py-1.5 text-[11px] font-semibold text-slate-800 ring-1 ring-slate-200">
              {drivingSafety.safer_discussion_es}
            </p>
          )}
          <p className="mt-1.5 text-[10px] font-medium text-slate-600">{drivingSafety.no_samd_note_es}</p>
        </div>
      )}

      {/* 5. Everyday Lifestyle Guide: Food · Alcohol · Smoking (or Pediatric Hydration & Safety when <12!) */}
      <div className="mt-5 space-y-2.5">
        <h3 className="text-sm font-bold text-slate-900">
          {isChildUnder12
            ? "En el día a día infantil: comidas, hidratación y seguridad por peso"
            : "En tu día a día: comidas, alcohol y tabaco (fumar)"}
        </h3>
        <div className="grid gap-3 md:grid-cols-3">
          {/* Food */}
          <div className={`rounded-2xl border p-3.5 text-xs ${foodStyle.card}`}>
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 font-bold text-slate-900">
                <span className={`rounded-lg p-1.5 ${foodStyle.iconBg}`}>
                  <Utensils className="h-3.5 w-3.5" aria-hidden="true" />
                </span>
                Alimentos
              </div>
              <span className={`rounded-full px-2 py-0.5 text-[11px] font-bold ring-1 ${foodStyle.badge}`}>
                {guide.lifestyle_guidance.food.status === "flexible" ? "Flexible" : "Importa el orden"}
              </span>
            </div>
            <p className="mt-2 font-semibold text-slate-900">
              {guide.lifestyle_guidance.food.headline_es}
            </p>
            <p className="mt-1 text-slate-700">{guide.lifestyle_guidance.food.general_tip_es}</p>
            {guide.lifestyle_guidance.food.items.length > 0 && (
              <ul className="mt-2 space-y-1.5 border-t border-slate-200/70 pt-2 text-slate-800">
                {guide.lifestyle_guidance.food.items.map((it) => (
                  <li key={it.drug_inn_en}>
                    <strong>{it.drug_inn_es}:</strong> {it.advice_es}
                  </li>
                ))}
              </ul>
            )}
          </div>

          {/* Alcohol (or Pediatric Hydration & Syringe) */}
          <div
            className={`rounded-2xl border p-3.5 text-xs ${
              isChildUnder12 ? "border-sky-200 bg-sky-50/60" : alcStyle.card
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 font-bold text-slate-900">
                <span
                  className={`rounded-lg p-1.5 ${
                    isChildUnder12 ? "bg-sky-100 text-sky-800" : alcStyle.iconBg
                  }`}
                >
                  {isChildUnder12 ? (
                    <Droplets className="h-3.5 w-3.5" aria-hidden="true" />
                  ) : (
                    <Wine className="h-3.5 w-3.5" aria-hidden="true" />
                  )}
                </span>
                {isChildUnder12 ? "Hidratación y jeringa" : "Alcohol"}
              </div>
              <span
                className={`rounded-full px-2 py-0.5 text-[11px] font-bold ring-1 ${
                  isChildUnder12 ? "bg-sky-100 text-sky-950 ring-sky-300" : alcStyle.badge
                }`}
              >
                {isChildUnder12 ? "Infantil" : alcStyle.badgeLabel}
              </span>
            </div>
            <p className="mt-2 font-semibold text-slate-900">
              {guide.lifestyle_guidance.alcohol.headline_es}
            </p>
            {!compactAlcohol && (
              <p className="mt-1 text-slate-700">{guide.lifestyle_guidance.alcohol.general_tip_es}</p>
            )}
            {guide.lifestyle_guidance.alcohol.items.length > 0 && (
              <ul className="mt-2 space-y-1.5 border-t border-slate-200/70 pt-2 text-slate-800">
                {guide.lifestyle_guidance.alcohol.items.map((it) => (
                  <li key={it.drug_inn_en}>
                    <strong>{it.drug_inn_es}:</strong> {it.advice_es}
                  </li>
                ))}
              </ul>
            )}
          </div>

          {/* Smoking (or Pediatric Weight Safety) */}
          <div
            className={`rounded-2xl border p-3.5 text-xs ${
              isChildUnder12 ? "border-teal-200 bg-teal-50/60" : smokeStyle.card
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 font-bold text-slate-900">
                <span
                  className={`rounded-lg p-1.5 ${
                    isChildUnder12 ? "bg-teal-100 text-teal-800" : smokeStyle.iconBg
                  }`}
                >
                  {isChildUnder12 ? (
                    <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  ) : (
                    <Cigarette className="h-3.5 w-3.5" aria-hidden="true" />
                  )}
                </span>
                {isChildUnder12 ? "Dosis por peso (mg/kg)" : "Tabaco / Fumar"}
              </div>
              <span
                className={`rounded-full px-2 py-0.5 text-[11px] font-bold ring-1 ${
                  isChildUnder12 ? "bg-teal-100 text-teal-950 ring-teal-300" : smokeStyle.badge
                }`}
              >
                {isChildUnder12
                  ? "Seguridad"
                  : guide.lifestyle_guidance.smoking.status === "avoid"
                    ? "Interfiere"
                    : guide.lifestyle_guidance.smoking.status === "caution"
                      ? "Conviene evitar"
                      : "Sin choque directo"}
              </span>
            </div>
            <p className="mt-2 font-semibold text-slate-900">
              {guide.lifestyle_guidance.smoking.headline_es}
            </p>
            {!compactSmoking && (
              <p className="mt-1 text-slate-700">{guide.lifestyle_guidance.smoking.general_tip_es}</p>
            )}
            {guide.lifestyle_guidance.smoking.items.length > 0 && (
              <ul className="mt-2 space-y-1.5 border-t border-slate-200/70 pt-2 text-slate-800">
                {guide.lifestyle_guidance.smoking.items.map((it) => (
                  <li key={it.drug_inn_en}>
                    <strong>{it.drug_inn_es}:</strong> {it.advice_es}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        {guide.lifestyle_guidance.other_daily_notes_es.length > 0 && (
          <div className="flex flex-wrap gap-2 pt-1">
            {guide.lifestyle_guidance.other_daily_notes_es.map((note, idx) => (
              <div
                key={idx}
                className="flex items-start gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs text-slate-700"
              >
                <Sun className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" aria-hidden="true" />
                <span>{note}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
