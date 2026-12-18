"use client";

import {
  AlertOctagon,
  AlertTriangle,
  BookmarkCheck,
  CheckCircle2,
  HelpCircle,
  Info,
  Printer,
} from "lucide-react";
import { useLocale } from "@/lib/i18n/LocaleContext";
import { GlobalDataConfidencePill } from "./DataConfidenceCard";
import type { AnalyzeResponse, ViewMode } from "@/lib/types";

interface PriorityBannerProps {
  data: AnalyzeResponse;
  viewMode: ViewMode;
  isStale: boolean;
  onPrintConsultation: () => void;
}

const LEVEL_STYLES = {
  priority: {
    box: "border-rose-300 bg-rose-50 text-rose-950",
    iconBox: "bg-rose-700 text-white",
    badge: "bg-rose-700 text-white",
    label: "Vigilancia Prioritaria",
    Icon: AlertOctagon,
  },
  moderate: {
    box: "border-amber-300 bg-amber-50 text-amber-950",
    iconBox: "bg-amber-800 text-white",
    badge: "bg-amber-200 text-amber-950 ring-1 ring-amber-400",
    label: "Atención Moderada / Contexto",
    Icon: AlertTriangle,
  },
  incomplete: {
    box: "border-amber-300 bg-amber-50 text-amber-950",
    iconBox: "bg-slate-800 text-white",
    badge: "bg-amber-200 text-amber-950 ring-1 ring-amber-400",
    label: "Análisis Incompleto",
    Icon: HelpCircle,
  },
  standard: {
    box: "border-emerald-300 bg-emerald-50 text-emerald-950",
    iconBox: "bg-emerald-800 text-white",
    badge: "bg-emerald-800 text-white",
    label: "Vigilancia Estándar",
    Icon: CheckCircle2,
  },
};

const HEALTH_STATUS_LABELS: Record<string, Record<"es" | "en" | "pt", string>> = {
  live: { es: "en vivo", en: "live", pt: "ao vivo" },
  cached: { es: "en caché", en: "cached", pt: "em cache" },
  curated_only: { es: "catálogo curado", en: "curated catalog", pt: "catálogo curado" },
  degraded: { es: "modo respaldo", en: "fallback mode", pt: "modo reserva" },
  offline: { es: "sin conexión", en: "offline", pt: "sem conexão" },
};

const HEALTH_BADGE: Record<string, string> = {
  live: "bg-emerald-100 text-emerald-950 ring-emerald-300",
  cached: "bg-teal-100 text-teal-950 ring-teal-300",
  curated_only: "bg-slate-100 text-slate-800 ring-slate-300",
  degraded: "bg-amber-100 text-amber-950 ring-amber-300",
  offline: "bg-slate-200 text-slate-800 ring-slate-300",
};

export function PriorityBanner({
  data,
  viewMode,
  isStale,
  onPrintConsultation,
}: PriorityBannerProps) {
  const { locale } = useLocale();
  const cfg = LEVEL_STYLES[data.overall_vigilance_level];
  const Icon = cfg.Icon;

  const headline =
    viewMode === "caregiver"
      ? data.overall_headline_caregiver_es || data.overall_headline_patient_es
      : viewMode === "professional"
        ? data.overall_headline_clinical_es
        : data.overall_headline_patient_es;

  return (
    <section className={`rounded-2xl border p-5 shadow-sm print-break-inside-avoid ${cfg.box}`}>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-start gap-3.5">
          <div className={`mt-0.5 rounded-xl p-2.5 ${cfg.iconBox}`} aria-hidden="true">
            <Icon className="h-5 w-5" />
          </div>
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className={`rounded-full px-3 py-0.5 text-xs font-bold ${cfg.badge}`}>
                {cfg.label}
              </span>
              <span className="text-xs font-semibold text-slate-800">
                {data.country_context.country_name_es} · Grupo {data.country_context.primary_biogeographical_group_es} ·{" "}
                {data.profile_echo.age_band} años
              </span>
            </div>
            <p className="text-sm font-medium leading-relaxed">{headline}</p>
            {data.data_confidence && (
              <GlobalDataConfidencePill
                assessment={data.data_confidence}
                viewMode={viewMode}
                compactInline
              />
            )}
          </div>
        </div>

        <button
          type="button"
          disabled={isStale}
          onClick={onPrintConsultation}
          title={isStale ? "Actualiza el análisis antes de imprimir" : "Imprimir hoja de consulta de 1 página"}
          className="no-print inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-900 shadow-2xs transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Printer className="h-4 w-4 text-teal-800" aria-hidden="true" />
          Hoja de consulta (1 pág.)
        </button>
      </div>

      {/* Teach-Back "3 ideas clave" card for Patient & Caregiver */}
      {viewMode !== "professional" && data.teach_back_points_es.length > 0 && (
        <div className="mt-3.5 rounded-xl bg-white/95 p-3.5 text-xs text-slate-900 ring-1 ring-teal-300">
          <div className="mb-1.5 flex items-center gap-1.5 font-bold text-teal-950">
            <BookmarkCheck className="h-4 w-4 text-teal-800" aria-hidden="true" />
            3 ideas clave para recordar hoy:
          </div>
          <ol className="list-decimal space-y-1 pl-4 leading-relaxed">
            {data.teach_back_points_es.map((pt, idx) => (
              <li key={idx} className="font-medium">
                {pt}
              </li>
            ))}
          </ol>
        </div>
      )}

      {data.incomplete_coverage_warning_es && (
        <div
          role="alert"
          className="mt-3 flex items-start gap-2 rounded-xl border border-amber-300 bg-amber-100/80 px-3.5 py-2.5 text-xs font-medium text-amber-950"
        >
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-800" aria-hidden="true" />
          <span>{data.incomplete_coverage_warning_es}</span>
        </div>
      )}

      {data.combo_expansions_es.length > 0 && (
        <div className="mt-3 rounded-xl bg-white/85 px-3.5 py-2.5 text-xs text-slate-800 ring-1 ring-teal-200">
          <strong className="text-teal-950">Medicamentos combinados separados automáticamente:</strong>
          <ul className="mt-1 list-disc space-y-0.5 pl-4">
            {data.combo_expansions_es.map((note, idx) => (
              <li key={idx}>{note}</li>
            ))}
          </ul>
        </div>
      )}

      {viewMode === "professional" && data.source_health.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center gap-1.5">
          <span className="text-xs font-semibold text-slate-700">Estado de fuentes:</span>
          {data.source_health.map((sh) => (
            <span
              key={sh.source}
              title={sh.detail_es}
              className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ${
                HEALTH_BADGE[sh.status] || HEALTH_BADGE.curated_only
              }`}
            >
              {sh.source}: {HEALTH_STATUS_LABELS[sh.status]?.[locale] || sh.status}
            </span>
          ))}
        </div>
      )}

      <div className="mt-3.5 flex items-start gap-2 rounded-xl bg-white/85 px-3.5 py-2.5 text-xs text-slate-800 ring-1 ring-black/10">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-teal-800" aria-hidden="true" />
        <span>{data.disclaimer_es}</span>
      </div>
    </section>
  );
}
