"use client";

import { useEffect, useState } from "react";
import {
  AlertTriangle,
  Award,
  Baby,
  BookOpen,
  ExternalLink,
  HeartHandshake,
  Layers,
  Leaf,
  Loader2,
  Pill,
  ShieldCheck,
  X,
} from "lucide-react";
import { getDrugQuickMonograph } from "@/lib/api";
import { useLocale } from "@/lib/i18n/LocaleContext";
import { getMissedDoseAdvice } from "@/lib/missedDoseGuide";
import type { OrganBracketRow, QuickMonographResponse, ViewMode } from "@/lib/types";

interface QuickMonographModalProps {
  query: string | null;
  countryIso2?: string;
  viewMode?: ViewMode;
  onClose: () => void;
}

const BRACKET_TONE: Record<OrganBracketRow["status"], string> = {
  standard: "bg-emerald-50 text-emerald-950 border-emerald-200",
  adjust_caution: "bg-amber-50 text-amber-950 border-amber-300",
  avoid_contraindicated: "bg-rose-50 text-rose-950 border-rose-300",
  specialist_dialysis: "bg-indigo-50 text-indigo-950 border-indigo-200",
};

const LACT_TONE = {
  compatible: "border-emerald-300 bg-emerald-50 text-emerald-950",
  caution: "border-amber-300 bg-amber-50 text-amber-950",
  avoid: "border-rose-300 bg-rose-50 text-rose-950",
  limited_data: "border-slate-200 bg-slate-50 text-slate-800",
} as const;

const PREG_TONE = {
  compatible_preferred: "border-emerald-300 bg-emerald-50 text-emerald-950",
  caution_benefit_risk: "border-amber-300 bg-amber-50 text-amber-950",
  avoid_contraindicated: "border-rose-300 bg-rose-50 text-rose-950",
  limited_data: "border-slate-200 bg-slate-50 text-slate-800",
} as const;

export function QuickMonographModal({
  query,
  countryIso2 = "CL",
  viewMode = "patient",
  onClose,
}: QuickMonographModalProps) {
  const { locale } = useLocale();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<QuickMonographResponse | null>(null);

  useEffect(() => {
    if (!query) {
      setData(null);
      setError(null);
      return;
    }
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    getDrugQuickMonograph(query, locale, countryIso2, controller.signal)
      .then((res) => setData(res))
      .catch((err) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(
          err instanceof Error
            ? err.message
            : locale === "en"
              ? "Quick monograph not available for this entry."
              : locale === "pt"
                ? "Ficha rápida indisponível para este item."
                : "No encontramos una ficha rápida curada para este principio activo o suplemento.",
        );
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => {
      controller.abort();
      window.removeEventListener("keydown", onKey);
    };
  }, [query, locale, countryIso2, onClose]);

  if (!query) return null;

  const isSupp = data?.product_category === "supplement";

  return (
    <div
      className="no-print fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-3 backdrop-blur-xs sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="quick-monograph-title"
    >
      <div className="flex max-h-[92dvh] w-full max-w-3xl flex-col overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-2xl">
        {/* Header clearly distinguishing MEDICATION vs SUPPLEMENT */}
        <div
          className={`shrink-0 px-5 py-4 text-white ${
            isSupp
              ? "bg-gradient-to-r from-emerald-800 to-teal-800"
              : "bg-gradient-to-r from-slate-900 to-teal-900"
          }`}
        >
          <div className="flex items-start justify-between gap-3">
            <div className="space-y-1">
              <div className="inline-flex flex-wrap items-center gap-1.5">
                <span
                  className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-extrabold ${
                    isSupp
                      ? "bg-amber-300 text-slate-950"
                      : "bg-white/15 text-white ring-1 ring-white/25"
                  }`}
                >
                  {isSupp ? (
                    <Leaf className="h-3.5 w-3.5" aria-hidden="true" />
                  ) : (
                    <Pill className="h-3.5 w-3.5" aria-hidden="true" />
                  )}
                  {data?.category_label || (locale === "en" ? "Quick Monograph" : "Ficha Rápida")}
                </span>
                {data?.atc_code && (
                  <span className="rounded-full bg-white/10 px-2 py-0.5 font-mono-code text-[10px] text-teal-100">
                    ATC {data.atc_code}
                  </span>
                )}
              </div>
              <h2 id="quick-monograph-title" className="text-lg font-extrabold tracking-tight">
                {data?.display_name || query}
              </h2>
              {data && <p className="text-xs text-teal-100">{data.therapeutic_class}</p>}
            </div>
            <button
              type="button"
              onClick={onClose}
              aria-label="Cerrar ficha rápida"
              className="inline-flex min-h-[38px] min-w-[38px] items-center justify-center rounded-xl bg-white/10 text-white hover:bg-white/20"
            >
              <X className="h-5 w-5" aria-hidden="true" />
            </button>
          </div>
        </div>

        {/* Scrollable Content */}
        <div className="flex-1 space-y-4 overflow-y-auto p-4 text-xs sm:p-5">
          {loading && (
            <div className="flex items-center justify-center gap-2 py-12 text-sm font-semibold text-teal-900">
              <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
              {locale === "en"
                ? "Loading bibliographic reference…"
                : locale === "pt"
                  ? "Carregando ficha bibliográfica…"
                  : "Cargando ficha rápida bibliográfica…"}
            </div>
          )}

          {error && !loading && (
            <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-amber-950">
              {error}
            </div>
          )}

          {data && !loading && (
            <>
              {/* Clear Supplement vs Medication Notice */}
              {data.supplement_disclaimer && (
                <div className="flex items-start gap-2 rounded-xl border-2 border-emerald-300 bg-emerald-50/90 p-3 text-emerald-950">
                  <Leaf className="mt-0.5 h-4 w-4 shrink-0 text-emerald-800" aria-hidden="true" />
                  <p className="font-semibold leading-relaxed">{data.supplement_disclaimer}</p>
                </div>
              )}

              {/* Dual Regulatory Status Callout (Registered Medication vs. OTC Supplement, e.g. Vigisom vs. Melatonina) */}
              {data.dual_regulatory_status && data.regulatory_status_note_es && (
                <div className="rounded-xl border border-indigo-200 bg-indigo-50/80 p-3 text-indigo-950">
                  <div className="flex flex-wrap items-center gap-1.5 font-extrabold">
                    <Pill className="h-3.5 w-3.5 shrink-0 text-indigo-700" aria-hidden="true" />
                    <span>
                      {locale === "en"
                        ? "Dual Regulatory Status: Registered Medication vs. Dietary Supplement"
                        : locale === "pt"
                          ? "Duplo Status Regulatório: Medicamento Registrado vs. Suplemento"
                          : "Doble estatus regulatorio: Medicamento registrado vs. Suplemento"}
                    </span>
                  </div>
                  <p className="mt-1 leading-relaxed text-slate-800">{data.regulatory_status_note_es}</p>
                  {((data.rx_brand_examples && data.rx_brand_examples.length > 0) ||
                    (data.supplement_examples && data.supplement_examples.length > 0)) && (
                    <div className="mt-2 grid gap-2 sm:grid-cols-2">
                      {data.rx_brand_examples && data.rx_brand_examples.length > 0 && (
                        <div className="rounded-lg bg-white px-2.5 py-1.5 ring-1 ring-indigo-200">
                          <div className="text-[10px] font-extrabold uppercase tracking-wide text-indigo-800">
                            {locale === "en" ? "Registered medication forms" : "Como medicamento registrado"}
                          </div>
                          <div className="mt-0.5 text-[11px] font-semibold text-slate-900">
                            {data.rx_brand_examples.join(" · ")}
                          </div>
                        </div>
                      )}
                      {data.supplement_examples && data.supplement_examples.length > 0 && (
                        <div className="rounded-lg bg-white px-2.5 py-1.5 ring-1 ring-emerald-200">
                          <div className="text-[10px] font-extrabold uppercase tracking-wide text-emerald-800">
                            {locale === "en" ? "Dietary supplement forms" : "Como suplemento / venta libre"}
                          </div>
                          <div className="mt-0.5 text-[11px] font-semibold text-slate-900">
                            {data.supplement_examples.join(" · ")}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* Practical tips & red flags */}
              {(data.practical_tips.length > 0 || data.red_flag_symptoms.length > 0) && (
                <div className="grid gap-3 sm:grid-cols-2">
                  {data.practical_tips.length > 0 && (
                    <div className="rounded-xl border border-teal-200 bg-teal-50/50 p-3">
                      <div className="font-extrabold text-teal-950">
                        {locale === "en"
                          ? "Practical administration"
                          : locale === "pt"
                            ? "Uso prático"
                            : "Uso práctico y administración"}
                      </div>
                      <ul className="mt-1.5 list-disc space-y-1 pl-4 text-slate-800">
                        {data.practical_tips.map((tip) => (
                          <li key={tip}>{tip}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {data.red_flag_symptoms.length > 0 && (
                    <div className="rounded-xl border border-rose-200 bg-rose-50/60 p-3">
                      <div className="flex items-center gap-1 font-extrabold text-rose-950">
                        <AlertTriangle className="h-3.5 w-3.5 text-rose-700" aria-hidden="true" />
                        {locale === "en"
                          ? "Official leaflet warning signs"
                          : locale === "pt"
                            ? "Sinais de alerta na bula oficial"
                            : "Señales de alerta descritas en prospecto"}
                      </div>
                      <ul className="mt-1.5 list-disc space-y-1 pl-4 text-rose-950">
                        {data.red_flag_symptoms.map((rf) => (
                          <li key={rf}>{rf}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {/* 0. GUIDELINE MATCH & RECOMMENDATION GRADE (Professional lens ONLY!) */}
              {viewMode === "professional" && data.guideline_matches && data.guideline_matches.length > 0 && (
                <section className="space-y-2 rounded-2xl border border-indigo-200 bg-indigo-50/50 p-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="flex items-center gap-1.5 text-sm font-extrabold text-indigo-950">
                      <Layers className="h-4 w-4 text-indigo-700" aria-hidden="true" />
                      {locale === "en"
                        ? "Guideline Position & Recommendation Grade"
                        : locale === "pt"
                          ? "Posição em Diretrizes e Grau de Recomendação"
                          : "Línea de Tratamiento y Grado de Recomendación en Guías"}
                    </h3>
                  </div>
                  {data.guideline_matches.map((gm) => (
                    <div
                      key={`mono-gm-${gm.drug_inn_en}`}
                      className="rounded-xl border border-indigo-200/80 bg-white p-3 space-y-1.5"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-1.5">
                        <span className="font-extrabold text-slate-900">{gm.condition_label_es}</span>
                        {gm.official_source_url && (
                          <a
                            href={gm.official_source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 text-[11px] font-bold text-indigo-800 hover:underline"
                          >
                            {gm.guideline_short_es}
                            <ExternalLink className="h-3 w-3" aria-hidden="true" />
                          </a>
                        )}
                      </div>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-extrabold text-emerald-950 ring-1 ring-emerald-300">
                          {gm.treatment_line_label_es}
                        </span>
                        {gm.recommendation_grade_es && (
                          <span
                            title={gm.grade_system_note_es}
                            className="inline-flex items-center gap-1 rounded-md bg-indigo-900 px-2 py-0.5 text-[10px] font-extrabold text-white"
                          >
                            <Award className="h-3 w-3 text-amber-300" aria-hidden="true" />
                            {gm.recommendation_grade_es}
                          </span>
                        )}
                      </div>
                      <p className="text-xs leading-relaxed text-slate-700">{gm.clinical_rationale_es}</p>
                      {gm.grade_system_note_es && (
                        <p className="text-[10px] text-slate-500">{gm.grade_system_note_es}</p>
                      )}
                    </div>
                  ))}
                </section>
              )}

              {/* 1. RENAL TABLE (eGFR/CrCl — No-SaMD bibliographic) */}
              <section className="space-y-2 rounded-2xl border border-slate-200 bg-slate-50/60 p-3.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="flex items-center gap-1.5 text-sm font-extrabold text-slate-900">
                    <BookOpen className="h-4 w-4 text-teal-700" aria-hidden="true" />
                    {locale === "en"
                      ? "Renal Reference Table (eGFR / CrCl · Bibliographic)"
                      : locale === "pt"
                        ? "Referência Renal (TFGe / ClCr · Bibliográfica)"
                        : "Tabla Bibliográfica Renal (TFGe / CrCl · SmPC §4.2)"}
                  </h3>
                  <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-slate-600 ring-1 ring-slate-200">
                    No-SaMD · 0 % PHI
                  </span>
                </div>
                <p className="text-[11px] text-slate-600">{data.renal_note}</p>
                <div className="space-y-1.5">
                  {data.renal_brackets.map((row) => (
                    <div
                      key={row.bracket_label}
                      className={`grid gap-1 rounded-xl border px-3 py-2 sm:grid-cols-[120px_1fr] sm:items-start ${BRACKET_TONE[row.status]}`}
                    >
                      <span className="font-mono-code text-[11px] font-extrabold">{row.bracket_label}</span>
                      <span className="leading-relaxed">{row.guidance_text}</span>
                    </div>
                  ))}
                </div>
              </section>

              {/* 2. HEPATIC TABLE (Child-Pugh A/B/C) */}
              <section className="space-y-2 rounded-2xl border border-slate-200 bg-slate-50/60 p-3.5">
                <h3 className="text-sm font-extrabold text-slate-900">
                  {locale === "en"
                    ? "Hepatic Reference Table (Child-Pugh A / B / C)"
                    : locale === "pt"
                      ? "Referência Hepática (Child-Pugh A / B / C)"
                      : "Tabla Bibliográfica Hepática (Child-Pugh A / B / C)"}
                </h3>
                <p className="text-[11px] text-slate-600">{data.hepatic_note}</p>
                <div className="space-y-1.5">
                  {data.hepatic_brackets.map((row) => (
                    <div
                      key={row.bracket_label}
                      className={`grid gap-1 rounded-xl border px-3 py-2 sm:grid-cols-[150px_1fr] sm:items-start ${BRACKET_TONE[row.status]}`}
                    >
                      <span className="font-bold">{row.bracket_label}</span>
                      <span className="leading-relaxed">{row.guidance_text}</span>
                    </div>
                  ))}
                </div>
              </section>

              {/* 3. PREGNANCY BY TRIMESTER (PLLR) & LACTATION SEMAPHORE */}
              <div className="grid gap-3 md:grid-cols-2">
                <section className={`space-y-2 rounded-2xl border p-3.5 ${PREG_TONE[data.pregnancy.overall_status]}`}>
                  <div className="flex items-center gap-1.5 text-sm font-extrabold">
                    <Baby className="h-4 w-4 shrink-0" aria-hidden="true" />
                    {locale === "en"
                      ? "Pregnancy by Trimester (PLLR)"
                      : locale === "pt"
                        ? "Gravidez por Trimestre (PLLR)"
                        : "Embarazo por Trimestre (PLLR / SmPC §4.6)"}
                  </div>
                  <div className="inline-block rounded-full bg-white/80 px-2.5 py-0.5 text-[11px] font-extrabold">
                    {data.pregnancy.overall_label}
                  </div>
                  <p className="leading-relaxed">{data.pregnancy.clinical_summary}</p>
                  <ul className="space-y-1 rounded-xl bg-white/75 p-2.5 text-[11px] text-slate-800">
                    <li>
                      <strong>1.º trim.:</strong> {data.pregnancy.trimester_1}
                    </li>
                    <li>
                      <strong>2.º trim.:</strong> {data.pregnancy.trimester_2}
                    </li>
                    <li>
                      <strong>3.º trim.:</strong> {data.pregnancy.trimester_3}
                    </li>
                  </ul>
                </section>

                <section className={`space-y-2 rounded-2xl border p-3.5 ${LACT_TONE[data.lactation.status]}`}>
                  <div className="flex items-center gap-1.5 text-sm font-extrabold">
                    <HeartHandshake className="h-4 w-4 shrink-0" aria-hidden="true" />
                    {locale === "en"
                      ? "Breastfeeding / Lactation"
                      : locale === "pt"
                        ? "Amamentação / Lactação"
                        : "Lactancia Materna (Semáforo Oficial)"}
                  </div>
                  <div className="inline-block rounded-full bg-white/80 px-2.5 py-0.5 text-[11px] font-extrabold">
                    {data.lactation.status_label}
                  </div>
                  <p className="leading-relaxed">{data.lactation.summary}</p>
                  <p className="rounded-xl bg-white/75 p-2.5 text-[11px] font-medium text-slate-800">
                    {data.lactation.practical_tip}
                  </p>
                </section>
              </div>

              {/* Missed Dose Bibliographic Guide ("¿Olvidé una toma?") */}
              {data.product_category !== "supplement" && (() => {
                const missed = getMissedDoseAdvice(data.inn_en);
                return (
                  <section className="space-y-1.5 rounded-2xl border border-amber-200 bg-amber-50/50 p-3.5 text-xs">
                    <h3 className="font-extrabold text-amber-950">
                      ¿Olvidé una toma? · {missed.group_label_es}
                    </h3>
                    <p className="leading-relaxed text-slate-800">{missed.short_rule_es}</p>
                    <p className="font-bold text-rose-900">{missed.never_double_note_es}</p>
                    <p className="text-[11px] text-slate-600">{missed.when_to_call_md_es}</p>
                  </section>
                );
              })()}

              {/* Official Regulator Links */}
              <div className="rounded-xl border border-slate-200 bg-white p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 font-bold text-slate-800">
                    <ShieldCheck className="h-4 w-4 text-teal-700" aria-hidden="true" />
                    {locale === "en"
                      ? "Official primary sources"
                      : locale === "pt"
                        ? "Fontes oficiais primárias"
                        : "Fuentes oficiales primarias"}
                  </span>
                  <span className="text-[10px] text-slate-500">
                    Rev. {data.last_reviewed_iso} · Referencia bibliográfica (No-SaMD)
                  </span>
                </div>
                <div className="mt-2 flex flex-wrap gap-2">
                  {data.official_links.map((lnk) => (
                    <a
                      key={lnk.label}
                      href={lnk.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 rounded-lg border border-teal-200 bg-teal-50 px-2.5 py-1.5 text-[11px] font-bold text-teal-950 transition hover:bg-teal-100"
                    >
                      {lnk.label}
                      <ExternalLink className="h-3 w-3" aria-hidden="true" />
                    </a>
                  ))}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
