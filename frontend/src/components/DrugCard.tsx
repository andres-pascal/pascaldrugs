"use client";

import {
  Activity,
  AlertCircle,
  AlertTriangle,
  BookOpen,
  CalendarClock,
  Car,
  Clock,
  Database,
  ExternalLink,
  Eye,
  HeartPulse,
  Leaf,
  Lock,
  PauseCircle,
  Pill,
  ShieldAlert,
  Siren,
  Target,
} from "lucide-react";
import type { ActionabilityTier, DiscontinuationClass, DrugVigilanceSummary, ViewMode } from "@/lib/types";
import { PopulationChart } from "./PopulationChart";

interface DrugCardProps {
  item: DrugVigilanceSummary;
  viewMode: ViewMode;
  countryLocale: string;
  onOpenMonograph?: (innEn: string) => void;
  onEnterPgxGene?: (gene: string) => void;
}

const BADGE_MAP = {
  priority: {
    pill: "bg-rose-700 text-white",
    border: "border-rose-300",
    label: "Vigilar prioritariamente",
  },
  moderate: {
    pill: "bg-amber-200 text-amber-950 ring-1 ring-amber-400",
    border: "border-amber-300",
    label: "Atención moderada",
  },
  incomplete: {
    pill: "bg-amber-200 text-amber-950 ring-1 ring-amber-400",
    border: "border-amber-300",
    label: "Cobertura parcial",
  },
  standard: {
    pill: "bg-emerald-800 text-white",
    border: "border-slate-200",
    label: "Vigilancia estándar",
  },
};

const TIER_PILL: Record<ActionabilityTier, { labelPro: string; labelLay: string; style: string }> = {
  avoid_modify: {
    labelPro: "Tier 1 · Evitar/Modificar",
    labelLay: "Prioridad alta · Confirmar hoy",
    style: "bg-rose-100 text-rose-950 ring-rose-300",
  },
  adjust_monitor: {
    labelPro: "Tier 2 · Ajustar/Vigilar",
    labelLay: "Vigilar o ajustar horario",
    style: "bg-amber-100 text-amber-950 ring-amber-300",
  },
  pgx_population_context: {
    labelPro: "Tier 3 · Contexto PGx",
    labelLay: "Contexto poblacional",
    style: "bg-teal-50 text-teal-950 ring-teal-300",
  },
  reference_only: {
    labelPro: "Tier 4 · Referencia",
    labelLay: "Dato útil",
    style: "bg-slate-100 text-slate-800 ring-slate-300",
  },
};

const DISCONT_STYLE: Record<DiscontinuationClass, { box: string; badge: string }> = {
  never_stop_abruptly: {
    box: "border-rose-300 bg-rose-50/70 text-rose-950",
    badge: "bg-rose-800 text-white",
  },
  complete_full_course: {
    box: "border-amber-300 bg-amber-50/70 text-amber-950",
    badge: "bg-amber-800 text-white",
  },
  md_guided_pause_possible: {
    box: "border-teal-200 bg-teal-50/60 text-teal-950",
    badge: "bg-teal-800 text-white",
  },
  symptom_driven_prn: {
    box: "border-slate-200 bg-slate-50 text-slate-800",
    badge: "bg-slate-700 text-white",
  },
};

export function DrugCard({ item, viewMode, countryLocale, onOpenMonograph, onEnterPgxGene }: DrugCardProps) {
  const style = BADGE_MAP[item.vigilance_level];
  const pv = item.pharmacovigilance;
  const isPro = viewMode === "professional";
  const isSupplement = item.drug.product_category === "supplement";
  const tierInfo = TIER_PILL[item.actionability_tier] || TIER_PILL.reference_only;
  const discInfo = DISCONT_STYLE[item.drug.discontinuation_class] || DISCONT_STYLE.md_guided_pause_possible;

  // Patient & Caregiver Views filter out frightening disease-confounder / fatal MedDRA outcome terms!
  const visibleFaersReactions = pv
    ? !isPro
      ? pv.top_reactions.filter((r) => r.patient_safe_display).slice(0, 5)
      : pv.top_reactions.slice(0, 7)
    : [];

  const reasonsList =
    viewMode === "caregiver"
      ? item.reasons_caregiver_es.length > 0
        ? item.reasons_caregiver_es
        : item.reasons_patient_es
      : isPro
        ? item.reasons_clinical_es
        : item.reasons_patient_es;

  const hasRegulatoryDrawer =
    isPro &&
    pv &&
    (pv.boxed_warning_excerpt ||
      pv.label_interactions_excerpt ||
      pv.adverse_reactions_excerpt ||
      pv.regulatory_english_notes.length > 0);

  return (
    <article className={`rounded-2xl border bg-white p-5 shadow-xs ${style.border}`}>
      {/* Card Header */}
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-3.5">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            {isSupplement ? (
              <Leaf className="h-4 w-4 text-emerald-700" aria-hidden="true" />
            ) : (
              <Pill className="h-4 w-4 text-teal-800" aria-hidden="true" />
            )}
            <h3 className="text-base font-bold text-slate-900">
              {item.drug.inn_es}
              {item.drug.raw_dose_text && (
                <span className="ml-1.5 font-mono-code text-xs font-semibold text-slate-600">
                  ({item.drug.raw_dose_text})
                </span>
              )}
            </h3>
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-extrabold ${
                isSupplement
                  ? "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300"
                  : "bg-slate-100 text-slate-700 ring-1 ring-slate-200"
              }`}
            >
              {isSupplement ? "Suplemento / Vitamina" : "Medicamento"}
            </span>
            <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${style.pill}`}>
              {style.label}
            </span>
            {onOpenMonograph && (
              <button
                type="button"
                onClick={() => onOpenMonograph(item.drug.input_query || item.drug.inn_en)}
                className="inline-flex min-h-[28px] items-center gap-1 rounded-full border border-teal-300 bg-teal-50 px-2.5 py-0.5 text-[11px] font-bold text-teal-950 transition hover:bg-teal-100"
              >
                <BookOpen className="h-3 w-3 text-teal-700" aria-hidden="true" />
                Ficha: Renal · Hepático · Emb/Lact
              </button>
            )}
            {item.drug.confirmed_formulation_label_es && (
              <span
                className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-extrabold text-emerald-950 ring-1 ring-emerald-300"
                title={item.drug.confirmed_formulation_label_es}
              >
                🧪 Formulación confirmada: Myfortic® (EC-MPS)
              </span>
            )}
            {item.drug.is_paused_by_md ? (
              <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2.5 py-0.5 text-xs font-bold text-rose-950 ring-1 ring-rose-300">
                <PauseCircle className="h-3 w-3" aria-hidden="true" />
                Pausado por médico
              </span>
            ) : item.drug.treatment_stage === "starting_weeks" ? (
              <span className="rounded-full bg-sky-100 px-2 py-0.5 text-xs font-semibold text-sky-950">
                Primeras semanas
              </span>
            ) : item.drug.treatment_stage === "prn_otc" ? (
              <span className="rounded-full bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-950">
                Puntual / Sin receta
              </span>
            ) : item.drug.is_chronic ? (
              <span className="rounded-full bg-slate-200 px-2 py-0.5 text-xs font-semibold text-slate-900">
                Habitual
              </span>
            ) : (
              <span className="rounded-full bg-teal-100 px-2 py-0.5 text-xs font-semibold text-teal-950">
                Por empezar
              </span>
            )}
            {item.data_coverage === "partial_live_only" && (
              <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-bold text-amber-950 ring-1 ring-amber-300">
                Cobertura parcial (sin perfil CYP local)
              </span>
            )}
            {pv?.cima_supply_shortage && (
              <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-bold text-amber-950 ring-1 ring-amber-400">
                <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                Desabastecimiento AEMPS
              </span>
            )}
            {pv?.cima_driving_warning && (
              <span
                title="Pictograma oficial AEMPS/FDA: puede afectar la capacidad para conducir o manejar maquinaria."
                className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-bold text-amber-950 ring-1 ring-amber-300"
              >
                <Car className="h-3 w-3 shrink-0 text-amber-800" aria-hidden="true" />
                Precaución conducción
              </span>
            )}
            {pv?.additional_monitoring_triangle && (
              <span
                title="Triángulo negro oficial EMA/AEMPS (▲): medicamento sujeto a seguimiento adicional de farmacovigilancia."
                className="inline-flex items-center gap-1 rounded-full bg-slate-900 px-2.5 py-0.5 text-xs font-bold text-white ring-1 ring-slate-700"
              >
                <span aria-hidden="true">▲</span>
                Seguimiento adicional EMA
              </span>
            )}
          </div>

          <p className="mt-1 text-xs text-slate-700">
            <strong className="text-slate-900">
              {isPro ? item.drug.therapeutic_class_es : item.drug.patient_role_es || item.drug.therapeutic_class_es}
            </strong>
            {(isPro ? item.drug.purpose_clinical_es : item.drug.purpose_plain_es) && (
              <span className="ml-1.5 text-teal-900">
                · Para: {isPro ? item.drug.purpose_clinical_es : item.drug.purpose_plain_es}
              </span>
            )}
            {item.drug.source_combo_brand && (
              <span className="ml-1.5 font-medium text-indigo-800">
                · parte de {item.drug.source_combo_brand}
              </span>
            )}
            {!item.drug.source_combo_brand && item.drug.matched_brand_or_synonym && (
              <span className="ml-1.5 text-slate-600">
                (ingresado como &ldquo;{item.drug.matched_brand_or_synonym}&rdquo;)
              </span>
            )}
          </p>
          {item.drug.dual_regulatory_status && item.drug.regulatory_status_note_es && (
            <div className="mt-2 rounded-xl border border-indigo-200/90 bg-indigo-50/70 px-3 py-2 text-[11px] leading-relaxed text-indigo-950">
              <strong className="font-extrabold">
                {item.drug.product_category === "medication"
                  ? "Medicamento registrado (doble estatus): "
                  : "Doble estatus (suplemento / medicamento): "}
              </strong>
              {item.drug.regulatory_status_note_es}
            </div>
          )}
        </div>

        {isPro && (
          <div className="flex flex-wrap gap-1.5 font-mono-code text-xs">
            {item.drug.rxcui && (
              <span className="rounded bg-slate-100 px-2 py-0.5 text-slate-800">
                RxCUI: {item.drug.rxcui}
              </span>
            )}
            {item.drug.atc_code && (
              <span className="rounded bg-slate-100 px-2 py-0.5 text-slate-800">
                ATC: {item.drug.atc_code}
              </span>
            )}
            <span className={`rounded px-2 py-0.5 font-sans font-bold ring-1 ${tierInfo.style}`}>
              {isPro ? tierInfo.labelPro : tierInfo.labelLay}
            </span>
          </div>
        )}
      </div>

      {/* Discontinuation Safety Seal (Sello de Suspensión) */}
      <div className={`mt-3 flex flex-wrap items-start gap-2 rounded-xl border px-3 py-2 text-xs ${discInfo.box}`}>
        <span className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-bold ${discInfo.badge}`}>
          <Lock className="h-3 w-3" aria-hidden="true" />
          {item.drug.discontinuation_label_es}
        </span>
        {item.drug.discontinuation_note_es && (
          <span className="leading-snug">{item.drug.discontinuation_note_es}</span>
        )}
      </div>

      {/* Therapeutic Horizon Strip: Goal · Time to Effect · How to Know It Works */}
      {!item.drug.is_paused_by_md &&
        (item.drug.therapeutic_goal_label_es || item.drug.onset_short_es || item.drug.how_to_know_works_es) && (
          <div className="mt-3 grid gap-2 rounded-xl border border-teal-200/70 bg-teal-50/40 p-3 text-xs sm:grid-cols-3">
            {item.drug.therapeutic_goal_label_es && (
              <div>
                <div className="flex items-center gap-1 text-[11px] font-bold text-teal-950">
                  <Target className="h-3 w-3 text-teal-700" aria-hidden="true" />
                  Objetivo
                </div>
                <div className="mt-0.5 text-slate-800">{item.drug.therapeutic_goal_label_es}</div>
              </div>
            )}
            {item.drug.onset_short_es && (
              <div>
                <div className="flex items-center gap-1 text-[11px] font-bold text-teal-950">
                  <CalendarClock className="h-3 w-3 text-teal-700" aria-hidden="true" />
                  Cuándo se nota
                </div>
                <div className="mt-0.5 text-slate-800">{item.drug.onset_short_es}</div>
              </div>
            )}
            {item.drug.how_to_know_works_es && (
              <div>
                <div className="text-[11px] font-bold text-teal-950">Cómo saber si funciona</div>
                <div className="mt-0.5 text-slate-800">{item.drug.how_to_know_works_es}</div>
              </div>
            )}
          </div>
        )}

      {/* Narrow-TI / Washout / Periodic Reassessment Notes */}
      {(item.drug.narrow_therapeutic_index_note_es ||
        item.drug.washout_note_es ||
        item.drug.reassessment_note_es) && (
        <div className="mt-2.5 space-y-1.5 text-xs">
          {item.drug.narrow_therapeutic_index_note_es && (
            <div className="rounded-lg border border-amber-200 bg-amber-50/70 px-3 py-1.5 text-amber-950">
              <strong>Margen estrecho / misma marca:</strong> {item.drug.narrow_therapeutic_index_note_es}
            </div>
          )}
          {item.drug.washout_note_es && (
            <div className="rounded-lg border border-sky-200 bg-sky-50/70 px-3 py-1.5 text-sky-950">
              <strong>Efecto residual al pausar/terminar:</strong> {item.drug.washout_note_es}
            </div>
          )}
          {item.drug.reassessment_note_es && (
            <div className="rounded-lg border border-indigo-200 bg-indigo-50/60 px-3 py-1.5 text-indigo-950">
              <strong>Revisión periódica sugerida:</strong> {item.drug.reassessment_note_es}
            </div>
          )}
        </div>
      )}

      {/* Main reasons */}
      <div className="mt-3.5 space-y-2">
        <ul className="space-y-1.5 text-xs leading-relaxed text-slate-800">
          {reasonsList.map((reason, idx) => (
            <li key={idx} className="flex items-start gap-2">
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-teal-700" aria-hidden="true" />
              <span>{reason}</span>
            </li>
          ))}
        </ul>
      </div>

      {/* Localized Spanish Enzyme roles in Professional View */}
      {isPro && item.enzyme_roles.length > 0 && (
        <div className="mt-3.5 flex flex-wrap gap-1.5">
          {item.enzyme_roles.map((er, i) => (
            <span
              key={`${er.enzyme}-${er.role}-${i}`}
              title={er.note_es || undefined}
              className={`rounded-md px-2 py-0.5 font-mono-code text-xs font-semibold ${
                er.role === "inhibitor"
                  ? "bg-rose-100 text-rose-950"
                  : er.role === "inducer"
                    ? "bg-amber-100 text-amber-950"
                    : "bg-slate-100 text-slate-900"
              }`}
            >
              {er.enzyme}: {er.role_es} ({er.strength_es})
              {er.is_prodrug_activation ? " · profármaco" : ""}
            </span>
          ))}
        </div>
      )}

      {/* Pregnancy / Lactation / Renal / Hepatic targeted alerts */}
      {pv &&
        (pv.pregnancy_alert_es || pv.lactation_alert_es || pv.organ_function_alerts_es.length > 0) && (
          <div className="mt-3.5 space-y-2">
            {pv.pregnancy_alert_es && (
              <div
                role="alert"
                className="flex items-start gap-2 rounded-xl border border-rose-300 bg-rose-50 p-3 text-xs font-medium text-rose-950"
              >
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
                <span>
                  <strong>Embarazo:</strong> {pv.pregnancy_alert_es}
                </span>
              </div>
            )}
            {pv.lactation_alert_es && (
              <div
                role="alert"
                className="flex items-start gap-2 rounded-xl border border-rose-300 bg-rose-50 p-3 text-xs font-medium text-rose-950"
              >
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
                <span>
                  <strong>Lactancia materna:</strong> {pv.lactation_alert_es}
                </span>
              </div>
            )}
            {pv.organ_function_alerts_es.map((oa, idx) => (
              <div
                key={idx}
                className="flex items-start gap-2 rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs font-medium text-amber-950"
              >
                <HeartPulse className="mt-0.5 h-4 w-4 shrink-0 text-amber-800" aria-hidden="true" />
                <span>{oa}</span>
              </div>
            ))}
          </div>
        )}

      {/* Pharmacogenomics findings (with 10-person icon array + anti-fatalism) */}
      {item.pgx_findings.length > 0 && (
        <div className="mt-4 space-y-3">
          {item.pgx_findings.map((pgx) => (
            <PopulationChart
              key={`${pgx.drug_inn_en}-${pgx.gene}`}
              pgx={pgx}
              viewMode={viewMode}
              onEnterPgxGene={onEnterPgxGene}
            />
          ))}
        </div>
      )}

      {/* Urgent Red Flags vs Common Effects + Practical Tips */}
      <div className="mt-4 grid gap-3 lg:grid-cols-2">
        <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
          {item.red_flag_symptoms_es.length > 0 && (
            <div className="rounded-lg border border-rose-200 bg-rose-50/70 p-2.5">
              <div className="mb-1 flex items-center gap-1.5 text-xs font-bold text-rose-950">
                <Siren className="h-3.5 w-3.5 text-rose-700" aria-hidden="true" />
                Señales de alarma (consultar pronto / urgencias)
              </div>
              <ul className="list-disc space-y-0.5 pl-4 text-xs text-rose-950">
                {item.red_flag_symptoms_es.map((sym) => (
                  <li key={sym}>{sym}</li>
                ))}
              </ul>
            </div>
          )}

          {item.common_effects_es.length > 0 && (
            <div>
              <div className="mb-1 flex items-center gap-1.5 text-xs font-bold text-slate-800">
                <Eye className="h-3.5 w-3.5 text-teal-800" aria-hidden="true" />
                Efectos frecuentes a observar
              </div>
              <ul className="list-disc space-y-0.5 pl-4 text-xs text-slate-700">
                {item.common_effects_es.map((sym) => (
                  <li key={sym}>{sym}</li>
                ))}
              </ul>
            </div>
          )}

          {item.practical_tips_es.length > 0 && (
            <div className="rounded-lg bg-teal-50/80 p-2.5 ring-1 ring-teal-200">
              <div className="mb-1 flex items-center gap-1.5 text-xs font-bold text-teal-950">
                <Clock className="h-3.5 w-3.5 text-teal-800" aria-hidden="true" />
                Consejos prácticos de toma
              </div>
              <ul className="list-disc space-y-0.5 pl-4 text-xs text-teal-950">
                {item.practical_tips_es.map((tip) => (
                  <li key={tip}>{tip}</li>
                ))}
              </ul>
            </div>
          )}
        </div>

        {/* OpenFDA FAERS Signals */}
        <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-1">
            <span className="flex items-center gap-1.5 text-xs font-bold text-slate-900">
              <Activity className="h-3.5 w-3.5 text-teal-800" aria-hidden="true" />
              Farmacovigilancia real (OpenFDA FAERS)
            </span>
            {pv && pv.total_reports_in_scope > 0 && (
              <span className="font-mono-code text-xs font-semibold text-slate-700">
                n={pv.total_reports_in_scope.toLocaleString(countryLocale)}
              </span>
            )}
          </div>

          {pv && visibleFaersReactions.length > 0 ? (
            !isPro ? (
              <details className="space-y-2">
                <summary className="cursor-pointer rounded-lg bg-white px-3 py-2 text-xs font-semibold text-teal-900 ring-1 ring-slate-200 hover:bg-teal-50/50">
                  Ver reportes voluntarios en este rango de edad ({visibleFaersReactions.length} señales frecuentes)
                </summary>
                <div className="mt-2 space-y-2">
                  <p className="rounded-lg bg-amber-50 px-2.5 py-1.5 text-xs text-amber-950 ring-1 ring-amber-200">
                    <strong>Cómo leer esto:</strong> son eventos enviados voluntariamente a la FDA. Los porcentajes
                    indican proporción entre reportes, <strong>NO tu probabilidad personal</strong> de sufrirlos.
                  </p>
                  <p className="text-xs text-slate-600">
                    Alcance: <strong>{pv.scope_label_es}</strong>
                  </p>
                  <div className="space-y-1">
                    {visibleFaersReactions.map((rxn) => (
                      <div
                        key={rxn.term_meddra}
                        className="flex items-center justify-between gap-2 rounded-md bg-white px-2.5 py-1.5 text-xs ring-1 ring-slate-200"
                      >
                        <span className="font-medium text-slate-800">{rxn.term_es}</span>
                        {rxn.elevated_in_age_band && (
                          <span className="shrink-0 rounded bg-amber-100 px-2 py-0.5 text-xs font-bold text-amber-950">
                            Más frecuente en esta edad
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              </details>
            ) : (
              <div className="space-y-2">
                <p className="text-xs text-slate-700">
                  Alcance: <strong>{pv.scope_label_es}</strong>
                  {pv.serious_reports_pct !== null && (
                    <span> · Reportes graves: {pv.serious_reports_pct}%</span>
                  )}
                </p>
                {pv.foreign_reporting_bias_note_es && (
                  <p className="rounded-lg bg-amber-50 px-2.5 py-1.5 text-xs text-amber-950 ring-1 ring-amber-200">
                    {pv.foreign_reporting_bias_note_es}
                  </p>
                )}
                <div className="space-y-1">
                  {visibleFaersReactions.map((rxn) => (
                    <div
                      key={rxn.term_meddra}
                      className="flex items-center justify-between gap-2 rounded-md bg-white px-2.5 py-1.5 text-xs ring-1 ring-slate-200"
                    >
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="font-medium text-slate-900">{rxn.term_es}</span>
                        {rxn.elevated_in_age_band && (
                          <span className="rounded bg-amber-100 px-1.5 py-0.5 text-xs font-bold text-amber-950">
                            ↑ ROR etario
                          </span>
                        )}
                      </div>
                      <span className="shrink-0 font-mono-code text-xs text-slate-700">
                        {rxn.share_pct}%
                        {rxn.ror_age !== null && rxn.ror_ci95_low !== null && rxn.ror_ci95_high !== null
                          ? ` · ROR ${rxn.ror_age} (${rxn.ror_ci95_low}–${rxn.ror_ci95_high})`
                          : ""}
                      </span>
                    </div>
                  ))}
                </div>
                <p className="text-xs text-slate-600">
                  {pv.methodology_note_es ||
                    "Comparador 2×2 disjunto (estrato etario vs resto de edades dentro del mismo ámbito geográfico). Reportes espontáneos ≠ incidencia."}
                </p>
              </div>
            )
          ) : (
            <div className="flex items-start gap-2 text-xs text-slate-600">
              <Database className="mt-0.5 h-4 w-4 shrink-0 text-slate-500" aria-hidden="true" />
              <span>{pv?.scope_label_es || "Sin datos FAERS en vivo; se muestran alertas clínicas curadas."}</span>
            </div>
          )}

          {/* Official Country Leaflet / National Registry Links (always prioritize local country portal in LATAM!) */}
          {pv && (pv.cima_prospecto_url || pv.official_portal_url) && (() => {
            const isLocalPortalCima = Boolean(pv.official_portal_url && pv.official_portal_url.includes("cima.aemps.es"));
            const hasNonSpanishPortal = Boolean(pv.official_portal_url && !isLocalPortalCima);
            return (
              <div className="mt-2.5 flex flex-wrap gap-2 border-t border-slate-200 pt-2.5 text-[11px]">
                {hasNonSpanishPortal && pv.official_portal_url && (
                  <a
                    href={pv.official_portal_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 font-semibold text-teal-900 ring-1 ring-teal-300 hover:bg-teal-50"
                  >
                    {pv.official_portal_label_es || "Portal sanitario oficial de tu país"}
                    <ExternalLink className="h-3 w-3" aria-hidden="true" />
                  </a>
                )}
                {pv.cima_prospecto_url && (
                  <a
                    href={pv.cima_prospecto_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className={
                      hasNonSpanishPortal
                        ? "inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 font-medium text-slate-700 ring-1 ring-slate-300 hover:bg-slate-100"
                        : "inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 font-semibold text-teal-900 ring-1 ring-teal-300 hover:bg-teal-50"
                    }
                  >
                    {hasNonSpanishPortal
                      ? "Prospecto de referencia en español (CIMA España)"
                      : "Prospecto oficial CIMA AEMPS"}
                    <ExternalLink className="h-3 w-3" aria-hidden="true" />
                  </a>
                )}
                {!pv.cima_prospecto_url && isLocalPortalCima && pv.official_portal_url && (
                  <a
                    href={pv.official_portal_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 font-semibold text-teal-900 ring-1 ring-teal-300 hover:bg-teal-50"
                  >
                    {pv.official_portal_label_es || "Buscar en CIMA AEMPS"}
                    <ExternalLink className="h-3 w-3" aria-hidden="true" />
                  </a>
                )}
                {isPro && pv.cima_ficha_tecnica_url && (
                  <a
                    href={pv.cima_ficha_tecnica_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 font-semibold text-slate-800 ring-1 ring-slate-300 hover:bg-slate-100"
                  >
                    Ficha Técnica AEMPS
                    <ExternalLink className="h-3 w-3" aria-hidden="true" />
                  </a>
                )}
              </div>
            );
          })()}
        </div>
      </div>

      {/* Collapsed opt-in Professional-only OpenFDA Rx Label English reference drawer (never auto-expanded on print!) */}
      {hasRegulatoryDrawer && pv && (
        <details className="no-print mt-3.5 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs text-slate-800">
          <summary className="flex cursor-pointer items-center gap-1.5 font-semibold text-slate-900">
            <AlertCircle className="h-4 w-4 text-slate-700" aria-hidden="true" />
            {pv.regulatory_signal_source === "curated_offline_smpc"
              ? "Referencia regulatoria FDA / EMA SmPC (Cubo offline curado)"
              : "Referencia regulatoria FDA SPL / EMA SmPC"}
            {pv.boxed_warning_excerpt && (
              <span className="rounded bg-rose-100 px-1.5 py-0.5 text-[11px] font-bold text-rose-900">
                Incluye Boxed Warning
              </span>
            )}
          </summary>
          <div className="mt-2.5 space-y-2.5">
            {pv.boxed_warning_excerpt && (
              <div className="rounded-lg border border-rose-200 bg-rose-50/70 p-2.5 text-rose-950">
                <div className="mb-1 font-bold">
                  {pv.regulatory_signal_source === "curated_offline_smpc"
                    ? "FDA Boxed Warning / Alerta Regulatoria Mayor"
                    : "FDA Boxed Warning (SPL)"}
                </div>
                <p className="leading-relaxed">{pv.boxed_warning_excerpt}</p>
              </div>
            )}
            {pv.adverse_reactions_excerpt && (
              <div className="rounded-lg bg-white p-2.5 ring-1 ring-slate-200">
                <div className="mb-1 font-bold text-slate-900">Section 6 · Adverse Reactions (FDA SPL)</div>
                <p className="leading-relaxed text-slate-700">{pv.adverse_reactions_excerpt}</p>
              </div>
            )}
            {pv.label_interactions_excerpt && (
              <div className="rounded-lg bg-white p-2.5 ring-1 ring-slate-200">
                <div className="mb-1 font-bold text-slate-900">Section 7 · Drug Interactions (EN)</div>
                <p className="leading-relaxed text-slate-700">{pv.label_interactions_excerpt}</p>
              </div>
            )}
            {pv.regulatory_english_notes.length > 0 && (
              <ul className="list-disc space-y-1 pl-4 text-slate-700">
                {pv.regulatory_english_notes.map((n, idx) => (
                  <li key={idx}>{n}</li>
                ))}
              </ul>
            )}
          </div>
        </details>
      )}
    </article>
  );
}
