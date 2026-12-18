"use client";

import { useState } from "react";
import {
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Compass,
  Dna,
  FlaskConical,
  HelpCircle,
  Info,
  ShieldCheck,
} from "lucide-react";
import { useLocale } from "@/lib/i18n/LocaleContext";
import type {
  DataConfidenceAssessment,
  GlobalConfidenceBand,
  PgxCertaintyBand,
  PgxConfidenceProfile,
  ViewMode,
} from "@/lib/types";

const GLOBAL_BAND_STYLES: Record<
  GlobalConfidenceBand,
  { pill: string; panel: string; dot: string }
> = {
  high_complete: {
    pill: "bg-emerald-50 text-emerald-950 ring-emerald-300 hover:bg-emerald-100",
    panel: "border-emerald-200 bg-emerald-50/40",
    dot: "bg-emerald-600",
  },
  moderate_context_gaps: {
    pill: "bg-sky-50 text-sky-950 ring-sky-300 hover:bg-sky-100",
    panel: "border-sky-200 bg-sky-50/40",
    dot: "bg-sky-600",
  },
  limited_unconfirmed_inputs: {
    pill: "bg-amber-50 text-amber-950 ring-amber-300 hover:bg-amber-100",
    panel: "border-amber-300 bg-amber-50/50",
    dot: "bg-amber-600",
  },
  incomplete_blocking: {
    pill: "bg-amber-100 text-amber-950 ring-amber-400 hover:bg-amber-200",
    panel: "border-amber-400 bg-amber-50/70",
    dot: "bg-amber-700",
  },
};

export function GlobalDataConfidencePill({
  assessment,
  viewMode,
  compactInline = false,
}: {
  assessment: DataConfidenceAssessment;
  viewMode: ViewMode;
  compactInline?: boolean;
}) {
  const { locale } = useLocale();
  const isPro = viewMode === "professional";
  const defaultOpen =
    !isPro &&
    (assessment.overall_band === "incomplete_blocking" ||
      assessment.overall_band === "limited_unconfirmed_inputs");
  const [open, setOpen] = useState<boolean>(defaultOpen);

  const t = (es: string, en: string, pt: string) =>
    locale === "en" ? en : locale === "pt" ? pt : es;

  const st = GLOBAL_BAND_STYLES[assessment.overall_band];
  const headline = isPro ? assessment.headline_pro_es : assessment.headline_lay_es;
  const totalCount =
    assessment.cube_curated_count +
    assessment.cube_partial_live_count +
    assessment.cube_unresolved_count;

  return (
    <div className={compactInline ? "mt-2" : "mt-3"}>
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className={`no-print inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-bold ring-1 transition ${st.pill}`}
      >
        <span className={`h-2 w-2 shrink-0 rounded-full ${st.dot}`} aria-hidden="true" />
        <ShieldCheck className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span>{headline}</span>
        {assessment.missing_context_cues.length > 0 && (
          <span className="rounded-full bg-white/80 px-1.5 py-0.2 text-[10px] font-extrabold">
            {assessment.missing_context_cues.length}
          </span>
        )}
        {open ? (
          <ChevronUp className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        ) : (
          <ChevronDown className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        )}
      </button>

      {open && (
        <div
          className={`mt-2 rounded-xl border p-3 text-xs text-slate-800 space-y-2.5 ${st.panel}`}
        >
          {isPro ? (
            <div className="grid gap-2.5 sm:grid-cols-3">
              <div className="rounded-lg bg-white/90 p-2.5 ring-1 ring-slate-200/80 space-y-1">
                <div className="text-[10px] font-extrabold uppercase tracking-wide text-slate-600">
                  {t("Cobertura Cubo y Posología", "Cube & Posology Coverage", "Cobertura Cubo e Posologia")}
                </div>
                <div className="font-bold text-slate-900">
                  {assessment.cube_curated_count}/{totalCount}{" "}
                  {t("curados en Cubo", "curated in Cube", "curados no Cubo")}
                  {assessment.cube_partial_live_count > 0
                    ? ` · ${assessment.cube_partial_live_count} ${t("en vivo", "live-only", "ao vivo")}`
                    : ""}
                </div>
                <p className="text-[11px] text-slate-600">
                  {t("Posología Tier 1:", "Tier-1 Posology:", "Posologia Nível 1:")}{" "}
                  <strong>{assessment.posology_tier1_count}</strong>
                  {assessment.posology_class_ref_count > 0
                    ? ` · ${t("Ref. clase:", "Class ref:", "Ref. classe:")} ${assessment.posology_class_ref_count}`
                    : ""}
                </p>
                <p className="text-[10px] text-slate-500">{assessment.official_sources_summary_es}</p>
              </div>

              <div className="rounded-lg bg-white/90 p-2.5 ring-1 ring-slate-200/80 space-y-1">
                <div className="text-[10px] font-extrabold uppercase tracking-wide text-slate-600">
                  {t("Trazabilidad PGx", "PGx Origin Traceability", "Rastreabilidade PGx")}
                </div>
                <p className="text-[11px] font-semibold text-slate-900 leading-snug">
                  {assessment.pgx_status_summary_pro_es}
                </p>
                {assessment.global_testing_strategy_es && (
                  <p className="text-[11px] text-indigo-900 leading-snug">
                    {assessment.global_testing_strategy_es}
                  </p>
                )}
              </div>

              <div className="rounded-lg bg-white/90 p-2.5 ring-1 ring-slate-200/80 space-y-1">
                <div className="text-[10px] font-extrabold uppercase tracking-wide text-slate-600">
                  {t("Brechas de contexto", "Context Gaps", "Lacunas de contexto")}
                </div>
                {assessment.missing_context_cues.length === 0 ? (
                  <p className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-800">
                    <CheckCircle2 className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                    {t(
                      "Sin brechas críticas de perfil clínico.",
                      "No critical profile context gaps.",
                      "Sem lacunas críticas no perfil clínico.",
                    )}
                  </p>
                ) : (
                  <ul className="space-y-1 text-[11px]">
                    {assessment.missing_context_cues.map((cue) => (
                      <li key={cue.cue_id} className="leading-snug">
                        <span
                          className={`mr-1 inline-block h-1.5 w-1.5 rounded-full align-middle ${
                            cue.impact_level === "priority"
                              ? "bg-amber-600"
                              : cue.impact_level === "moderate"
                                ? "bg-sky-600"
                                : "bg-slate-400"
                          }`}
                        />
                        <strong>{cue.label_pro_es}</strong> —{" "}
                        <span className="text-slate-600">{cue.why_it_matters_es}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          ) : (
            <div className="space-y-2 rounded-lg bg-white/90 p-3 ring-1 ring-slate-200/80">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-bold text-slate-900">
                  {t(
                    "¿Qué tan completa es la información de esta revisión?",
                    "How complete is the data behind this review?",
                    "Quão completas são as informações desta revisão?",
                  )}
                </span>
                <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-700">
                  {assessment.cube_curated_count}/{totalCount}{" "}
                  {t("medicamentos verificados", "medicines verified", "medicamentos verificados")}
                </span>
              </div>
              <p className="text-xs leading-relaxed text-slate-700">
                {assessment.pgx_status_summary_lay_es}
              </p>
              {assessment.missing_context_cues.length > 0 && (
                <ul className="space-y-1 border-t border-slate-200/70 pt-2 text-[11px] text-slate-700">
                  {assessment.missing_context_cues.map((cue) => (
                    <li key={cue.cue_id} className="flex items-start gap-1.5">
                      <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-700" aria-hidden="true" />
                      <span>
                        <strong>{cue.label_lay_es}:</strong> {cue.why_it_matters_es}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}

          <p className="text-[10px] leading-snug text-slate-600">
            {assessment.no_samd_certainty_note_es}
          </p>
        </div>
      )}
    </div>
  );
}

const PGX_BAND_STYLES: Record<PgxCertaintyBand, { badge: string; border: string }> = {
  high_clinical_validated: {
    badge: "bg-emerald-100 text-emerald-950 ring-emerald-300",
    border: "border-emerald-200 bg-emerald-50/35",
  },
  moderate_technical_unconfirmed: {
    badge: "bg-sky-100 text-sky-950 ring-sky-300",
    border: "border-sky-200 bg-sky-50/40",
  },
  low_exploratory_marker: {
    badge: "bg-amber-100 text-amber-950 ring-amber-300",
    border: "border-amber-300 bg-amber-50/45",
  },
  not_evaluable_for_gene: {
    badge: "bg-slate-200 text-slate-900 ring-slate-300",
    border: "border-slate-300 bg-slate-50/70",
  },
  population_baseline_only: {
    badge: "bg-slate-100 text-slate-800 ring-slate-300",
    border: "border-slate-200 bg-slate-50/50",
  },
};

export function PgxCertaintyPathwayBlock({
  cp,
  gene,
  viewMode,
  defaultExpanded = false,
}: {
  cp: PgxConfidenceProfile;
  gene: string;
  viewMode: ViewMode;
  defaultExpanded?: boolean;
}) {
  const { locale } = useLocale();
  const isPro = viewMode === "professional";
  const shouldOpenInitial =
    defaultExpanded ||
    cp.certainty_band === "moderate_technical_unconfirmed" ||
    cp.certainty_band === "low_exploratory_marker" ||
    cp.certainty_band === "not_evaluable_for_gene" ||
    cp.certainty_band === "high_clinical_validated";
  const [expanded, setExpanded] = useState<boolean>(shouldOpenInitial);

  const t = (es: string, en: string, pt: string) =>
    locale === "en" ? en : locale === "pt" ? pt : es;

  const bandStyle = PGX_BAND_STYLES[cp.certainty_band];
  const q = cp.patient_three_questions;
  const layToneBox =
    q.traffic_tone === "green"
      ? "border-emerald-200 bg-emerald-50/50"
      : q.traffic_tone === "amber"
        ? "border-amber-300 bg-amber-50/50"
        : "border-slate-200 bg-slate-50/70";
  const layToneBadge =
    q.traffic_tone === "green"
      ? "bg-emerald-700 text-white"
      : q.traffic_tone === "amber"
        ? "bg-amber-600 text-white"
        : "bg-slate-700 text-white";

  if (!isPro) {
    return (
      <div className={`mt-2.5 rounded-xl border p-3 text-xs space-y-2 ${layToneBox}`}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-bold ${layToneBadge}`}>
              <ShieldCheck className="h-3 w-3" aria-hidden="true" />
              {cp.certainty_label_lay_es}
            </span>
          </div>
          <button
            type="button"
            aria-expanded={expanded}
            onClick={() => setExpanded((v) => !v)}
            className="no-print inline-flex items-center gap-1 text-[11px] font-bold text-slate-700 hover:text-slate-950"
          >
            <HelpCircle className="h-3.5 w-3.5" aria-hidden="true" />
            {expanded
              ? t("Ocultar detalle de confianza", "Hide certainty details", "Ocultar detalhes de confiança")
              : t("¿Es seguro este dato? ¿Hace falta un WGS?", "How certain is this? Do I need WGS?", "Este dado é seguro? Precisa de WGS?")}
            {expanded ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
          </button>
        </div>

        {expanded && (
          <div className="grid gap-2 sm:grid-cols-3">
            <div className="rounded-lg bg-white/95 p-2.5 ring-1 ring-slate-200/80">
              <div className="text-[10px] font-extrabold uppercase tracking-wide text-slate-600">
                {t("1. ¿Qué tan seguro es hoy?", "1. How certain is this today?", "1. Quão seguro é este dado hoje?")}
              </div>
              <p className="mt-1 text-[11px] leading-relaxed text-slate-800">{q.q1_certainty_today_es}</p>
            </div>
            <div className="rounded-lg bg-white/95 p-2.5 ring-1 ring-slate-200/80">
              <div className="text-[10px] font-extrabold uppercase tracking-wide text-slate-600">
                {t("2. ¿Alcanza o conviene confirmar?", "2. Enough today or confirm?", "2. Basta hoje ou vale confirmar?")}
              </div>
              <p className="mt-1 text-[11px] leading-relaxed text-slate-800">{q.q2_enough_or_confirm_es}</p>
            </div>
            <div className="rounded-lg bg-white/95 p-2.5 ring-1 ring-slate-200/80">
              <div className="text-[10px] font-extrabold uppercase tracking-wide text-slate-600">
                {t("3. ¿Genoma completo (WGS) o específico?", "3. Whole genome (WGS) or targeted?", "3. Genoma completo (WGS) ou específico?")}
              </div>
              <p className="mt-1 text-[11px] leading-relaxed text-slate-800">{q.q3_targeted_vs_wgs_es}</p>
            </div>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className={`mt-2.5 rounded-xl border p-3 text-xs space-y-2 ${bandStyle.border}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <span
            className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-bold ring-1 ${bandStyle.badge}`}
          >
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            {cp.certainty_label_pro_es}
          </span>
          <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-semibold text-slate-700 ring-1 ring-slate-200">
            {cp.is_current_data_adequate
              ? t("Dato actual adecuado", "Current data adequate", "Dado atual adequado")
              : cp.testing_guidance_code === "multigene_pgx_panel_option"
                ? t("Opción: Panel PGx multigen / dirigido", "Option: Multigene PGx / targeted", "Opção: Painel PGx multigênico / dirigido")
                : cp.testing_guidance_code === "wgs_only_if_broader_indication"
                  ? t("Dirigido NGS (WGS solo si otra sospecha)", "Targeted NGS (WGS only if broader dx)", "NGS dirigido (WGS só se outra suspeita)")
                  : t(`Prueba dirigida recomendada · TAT ${cp.typical_tat_es}`, `Targeted clinical test · TAT ${cp.typical_tat_es}`, `Teste dirigido recomendado · TAT ${cp.typical_tat_es}`)}
          </span>
        </div>

        <button
          type="button"
          aria-expanded={expanded}
          onClick={() => setExpanded((v) => !v)}
          className="no-print inline-flex items-center gap-1 text-[11px] font-bold text-teal-900 hover:text-teal-950"
        >
          <Compass className="h-3.5 w-3.5" aria-hidden="true" />
          {expanded
            ? t("Ocultar ruta confirmatoria", "Hide confirmatory pathway", "Ocultar rota confirmatória")
            : t("¿Dato actual, prueba dirigida o WGS?", "Current data, targeted test, or WGS?", "Dado atual, teste dirigido ou WGS?")}
          {expanded ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
        </button>
      </div>

      {expanded && (
        <div className="space-y-2">
          <div className="grid gap-2 sm:grid-cols-3">
            {/* Card 1: Adequacy of current data */}
            <div className="rounded-lg bg-white p-2.5 ring-1 ring-slate-200/90 space-y-1">
              <div className="flex items-center gap-1 text-[10px] font-extrabold uppercase tracking-wide text-slate-600">
                <ShieldCheck className="h-3 w-3 text-teal-700" aria-hidden="true" />
                {t("1. Suficiencia del dato actual", "1. Current Data Adequacy", "1. Suficiência do dado atual")}
              </div>
              <p className="text-[11px] leading-snug text-slate-900">{cp.adequacy_summary_pro_es}</p>
              {cp.certainty_modifiers_es.length > 0 && (
                <ul className="space-y-0.5 pt-1 text-[10px] text-slate-600">
                  {cp.certainty_modifiers_es.map((mod, idx) => (
                    <li key={idx}>• {mod}</li>
                  ))}
                </ul>
              )}
            </div>

            {/* Card 2: Gold-standard targeted clinical test */}
            <div className="rounded-lg bg-white p-2.5 ring-1 ring-indigo-200/90 space-y-1">
              <div className="flex flex-wrap items-center justify-between gap-1">
                <span className="flex items-center gap-1 text-[10px] font-extrabold uppercase tracking-wide text-indigo-900">
                  <FlaskConical className="h-3 w-3 text-indigo-700" aria-hidden="true" />
                  {t(`2. Prueba dirigida (${gene})`, `2. Targeted Test (${gene})`, `2. Teste dirigido (${gene})`)}
                </span>
                <span className="rounded bg-indigo-50 px-1.5 py-0.5 text-[10px] font-bold text-indigo-900 ring-1 ring-indigo-200">
                  TAT: {cp.typical_tat_es}
                </span>
              </div>
              <p className="text-[11px] font-bold leading-snug text-slate-900">
                {cp.targeted_test_name_es}
              </p>
              <p className="text-[10.5px] leading-snug text-slate-700">
                {cp.targeted_test_rationale_es}
              </p>
            </div>

            {/* Card 3: Targeted vs WGS verdict */}
            <div className="rounded-lg bg-white p-2.5 ring-1 ring-slate-200/90 space-y-1">
              <div className="flex items-center gap-1 text-[10px] font-extrabold uppercase tracking-wide text-slate-700">
                <Dna className="h-3 w-3 text-slate-700" aria-hidden="true" />
                {t("3. ¿Conviene un WGS?", "3. Is WGS Worthwhile?", "3. Vale a pena um WGS?")}
              </div>
              <p className="text-[11px] leading-snug text-slate-800">{cp.wgs_comparison_verdict_es}</p>
            </div>
          </div>

          {cp.multigene_panel_note_es && (
            <div className="rounded-lg border border-indigo-200 bg-indigo-50/70 px-2.5 py-1.5 text-[11px] font-medium text-indigo-950">
              <strong>{t("Eficiencia multi-gen:", "Multi-gene efficiency:", "Eficiência multigênica:")}</strong>{" "}
              {cp.multigene_panel_note_es}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
