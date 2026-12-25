"use client";

import { useState } from "react";
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowRightLeft,
  Check,
  CheckCircle2,
  Clock,
  Coffee,
  Copy,
  ExternalLink,
  Info,
  Lightbulb,
  Siren,
  Stethoscope,
  Store,
} from "lucide-react";
import { copyTextSafe } from "@/lib/mobileUtils";
import type {
  ExposureAlert,
  FaersPairSignal,
  InteractionFinding,
  ViewMode,
} from "@/lib/types";

interface InteractionPanelProps {
  interactions: InteractionFinding[];
  exposureAlerts: ExposureAlert[];
  faersPairs: FaersPairSignal[];
  drugsCount: number;
  unresolvedCount: number;
  hasPartialCoverage: boolean;
  viewMode: ViewMode;
}

const OWNER_BADGE = {
  pharmacist: {
    label: "Resolvible hoy en farmacia",
    style: "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300",
    Icon: Store,
  },
  prescriber: {
    label: "Requiere evaluación médica",
    style: "bg-indigo-100 text-indigo-950 ring-1 ring-indigo-300",
    Icon: Stethoscope,
  },
  shared: {
    label: "Farmacia o médico",
    style: "bg-teal-100 text-teal-950 ring-1 ring-teal-300",
    Icon: Store,
  },
};

export function InteractionPanel({
  interactions,
  exposureAlerts,
  faersPairs,
  drugsCount,
  unresolvedCount,
  hasPartialCoverage,
  viewMode,
}: InteractionPanelProps) {
  const showEmptyDrugPair = interactions.length === 0;
  const isPro = viewMode === "professional";
  const [copiedCiteKey, setCopiedCiteKey] = useState<string | null>(null);

  // NEVER collapse any severity === "major" or actionability_tier === "avoid_modify" interaction!
  const isGenericSecondaryReference = (inter: InteractionFinding) =>
    inter.severity !== "major" &&
    inter.actionability_tier !== "avoid_modify" &&
    !inter.spacing_solvable &&
    (inter.actionability_tier === "reference_only" ||
      inter.source.toLowerCase().includes("openfda drug label"));

  const shouldCollapseSecondary =
    interactions.length > 4 ||
    interactions.some((i) => i.actionability_tier === "avoid_modify");
  const primaryInteractions = shouldCollapseSecondary
    ? interactions.filter((i) => !isGenericSecondaryReference(i))
    : interactions;
  const secondaryInteractions = shouldCollapseSecondary
    ? interactions.filter((i) => isGenericSecondaryReference(i))
    : [];

  const handleCopyCitation = async (inter: InteractionFinding, key: string) => {
    const cite = `${inter.drug_a_es} + ${inter.drug_b_es} — ${inter.title_es}. Fuente: ${inter.source}${
      inter.evidence_url ? ` (${inter.evidence_url})` : ""
    }`;
    const ok = await copyTextSafe(cite);
    if (ok) {
      setCopiedCiteKey(key);
      setTimeout(() => setCopiedCiteKey((prev) => (prev === key ? null : prev)), 2200);
    }
  };

  const renderInteractionCard = (inter: InteractionFinding, idx: number) => {
    const isTier1 = inter.actionability_tier === "avoid_modify";
    const isRefOnly = inter.actionability_tier === "reference_only";
    const ownerCfg = OWNER_BADGE[inter.resolution_owner] || OWNER_BADGE.prescriber;
    const OwnerIcon = ownerCfg.Icon;

    return (
      <article
        key={`${inter.finding_id || inter.drug_a_en}-${idx}`}
        className={`rounded-2xl border p-4 shadow-2xs print-break-inside-avoid ${
          isTier1
            ? "border-rose-300 bg-rose-50/60"
            : isRefOnly
              ? "border-slate-200 bg-slate-50/80"
              : "border-amber-300 bg-amber-50/60"
        }`}
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-bold ${
                isTier1
                  ? "bg-rose-700 text-white"
                  : isRefOnly
                    ? "bg-emerald-100 text-emerald-950 ring-1 ring-emerald-300"
                    : "bg-amber-200 text-amber-950 ring-1 ring-amber-400"
              }`}
            >
              {isTier1 ? (
                <AlertOctagon className="h-3.5 w-3.5" aria-hidden="true" />
              ) : isRefOnly ? (
                <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
              ) : (
                <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
              )}
              {isTier1
                ? "Prioritario · Revisar"
                : isRefOnly
                  ? "Referencia / Bajo riesgo"
                  : "Ajustar o Vigilar"}
            </span>
            <span className="text-sm font-bold text-slate-900">
              {inter.drug_a_es} + {inter.drug_b_es}
            </span>

            {inter.interaction_context === "new_vs_chronic" && (
              <span className="rounded-full bg-amber-800 px-2 py-0.5 text-[11px] font-bold text-white">
                Nuevo × Habitual
              </span>
            )}

            {inter.is_often_intentional && (
              <span className="rounded-full bg-teal-100 px-2 py-0.5 text-[11px] font-semibold text-teal-950 ring-1 ring-teal-300">
                Suele indicarse a propósito
              </span>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold ${ownerCfg.style}`}
            >
              <OwnerIcon className="h-3 w-3" aria-hidden="true" />
              {ownerCfg.label}
            </span>
            {isPro && (
              <>
                <span className="rounded bg-white px-2 py-0.5 font-mono-code text-xs font-semibold text-slate-800 ring-1 ring-slate-300">
                  {inter.mechanism_type}
                </span>
                {inter.shared_pathways.map((p) => (
                  <span
                    key={p}
                    className="rounded bg-white px-2 py-0.5 font-mono-code text-xs text-teal-900 ring-1 ring-teal-300"
                  >
                    {p}
                  </span>
                ))}
              </>
            )}
          </div>
        </div>

        {/* Plain title for Patient/Caregiver vs technical title for Professional */}
        <h3 className="mt-2 text-sm font-bold text-slate-900">
          {isPro ? inter.title_es : inter.patient_title_es || inter.title_es}
        </h3>

        <p className="mt-1 text-xs leading-relaxed text-slate-800">
          {viewMode === "caregiver"
            ? inter.caregiver_summary_es || inter.patient_summary_es
            : isPro
              ? inter.clinical_detail_es
              : inter.patient_summary_es}
        </p>

        {/* Dose-gated confirmation badge */}
        {inter.dose_note_es && (
          <div className="mt-2 rounded-lg bg-white px-3 py-1.5 text-xs font-semibold text-teal-950 ring-1 ring-teal-300">
            Nota por dosis ingresada: {inter.dose_note_es}
          </div>
        )}

        {/* Explicit spacing vs non-spacing callout */}
        {inter.spacing_note_es && (
          <div
            className={`mt-2 inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-[11px] font-semibold ${
              inter.spacing_solvable
                ? "bg-emerald-100 text-emerald-950"
                : "bg-slate-200/80 text-slate-900"
            }`}
          >
            <Clock className="h-3 w-3 shrink-0" aria-hidden="true" />
            {inter.spacing_note_es}
          </div>
        )}

        <div className="mt-3 grid gap-2.5 sm:grid-cols-2">
          {inter.red_flag_symptoms_es.length > 0 && (
            <div className="rounded-xl bg-white p-3 ring-1 ring-rose-200">
              <div className="mb-1 flex items-center gap-1.5 text-xs font-bold text-rose-900">
                <Siren className="h-3.5 w-3.5 text-rose-700" aria-hidden="true" />
                Señales de alarma a vigilar
              </div>
              <ul className="list-disc space-y-0.5 pl-4 text-xs text-slate-800">
                {inter.red_flag_symptoms_es.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </div>
          )}

          <div
            className={`rounded-xl bg-white p-3 ring-1 ring-slate-200 ${
              inter.red_flag_symptoms_es.length === 0 ? "sm:col-span-2" : ""
            }`}
          >
            <div className="mb-1 text-xs font-bold text-teal-950">
              {isPro
                ? "Manejo clínico sugerido"
                : "Qué conversar con tu médico o farmacéutico"}
            </div>
            <p className="text-xs leading-relaxed text-slate-800">{inter.management_es}</p>
            {inter.alternative_discussion_es && (
              <div className="mt-2 flex items-start gap-1.5 rounded-lg bg-teal-50 p-2 text-xs text-teal-950 ring-1 ring-teal-200">
                <Lightbulb className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-800" aria-hidden="true" />
                <span>{inter.alternative_discussion_es}</span>
              </div>
            )}
            {(inter.source || inter.evidence_url) && (
              <div className="mt-2 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-1.5 text-xs font-medium text-slate-600">
                <span>
                  Fuente: {inter.source}
                  {inter.source_section ? ` · ${inter.source_section}` : ""}
                  {inter.last_reviewed_iso ? ` (rev. ${inter.last_reviewed_iso})` : ""}
                </span>
                <div className="flex flex-wrap items-center gap-2">
                  {inter.evidence_url && (
                    <a
                      href={inter.evidence_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 font-semibold text-teal-800 underline decoration-teal-400 underline-offset-2 hover:text-teal-950"
                    >
                      Fuente oficial
                      <ExternalLink className="h-3 w-3" aria-hidden="true" />
                    </a>
                  )}
                  {isPro && (
                    <button
                      type="button"
                      onClick={() => void handleCopyCitation(inter, `${inter.finding_id || idx}`)}
                      className="inline-flex items-center gap-1 rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700 transition hover:bg-slate-200"
                    >
                      {copiedCiteKey === `${inter.finding_id || idx}` ? (
                        <>
                          <Check className="h-3 w-3 text-emerald-700" aria-hidden="true" />
                          Cita copiada
                        </>
                      ) : (
                        <>
                          <Copy className="h-3 w-3" aria-hidden="true" />
                          Copiar cita
                        </>
                      )}
                    </button>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </article>
    );
  };

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <ArrowRightLeft className="h-4 w-4 text-teal-800" aria-hidden="true" />
          {isPro
            ? `Interacciones Concomitantes PK/PD (${interactions.length})`
            : `Cruces entre tus medicamentos (${interactions.length})`}
        </h2>
      </div>

      {showEmptyDrugPair ? (
        <div
          className={`rounded-2xl border p-4 text-sm ${
            drugsCount < 2 || unresolvedCount > 0 || hasPartialCoverage
              ? "border-amber-200 bg-amber-50/70 text-amber-950"
              : "border-emerald-200 bg-emerald-50/50 text-emerald-950"
          }`}
        >
          <div className="flex items-start gap-2 font-medium">
            <Info className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <span>
              {drugsCount < 2
                ? "Ingresa al menos 2 medicamentos para evaluar interacciones concomitantes entre fármacos."
                : unresolvedCount > 0 || hasPartialCoverage
                  ? "No se detectaron interacciones entre los medicamentos con perfil completo, pero existen fármacos sin resolver o con cobertura parcial que deben revisarse con tu médico o farmacéutico."
                  : "No se detectaron interacciones concomitantes mayores o moderadas entre los medicamentos analizados."}
            </span>
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          {primaryInteractions.map((inter, idx) => renderInteractionCard(inter, idx))}
          {secondaryInteractions.length > 0 && (
            <details className="rounded-2xl border border-slate-200 bg-slate-50/80 p-3.5 text-xs">
              <summary className="cursor-pointer font-bold text-slate-800">
                Ver {secondaryInteractions.length} interacciones secundarias / notas de referencia en ficha oficial
              </summary>
              <div className="mt-3 space-y-3">
                {secondaryInteractions.map((inter, idx) => renderInteractionCard(inter, idx + 100))}
              </div>
            </details>
          )}
        </div>
      )}

      {/* Food, Alcohol, Herbal & Supplement Exposure Alerts */}
      {exposureAlerts.length > 0 && (
        <div className="space-y-2.5 pt-1">
          <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900">
            <Coffee className="h-4 w-4 text-teal-800" aria-hidden="true" />
            Interacciones con hábitos, alimentos o suplementos ({exposureAlerts.length})
          </h3>
          <div className="grid gap-3 md:grid-cols-2">
            {exposureAlerts.map((ex, idx) => (
              <article
                key={`${ex.exposure}-${ex.drug_inn_en}-${idx}`}
                className={`rounded-xl border p-3.5 print-break-inside-avoid ${
                  ex.severity === "major"
                    ? "border-rose-300 bg-rose-50/60"
                    : "border-amber-300 bg-amber-50/60"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                        ex.severity === "major"
                          ? "bg-rose-700 text-white"
                          : "bg-amber-200 text-amber-950 ring-1 ring-amber-400"
                      }`}
                    >
                      {ex.exposure_label_es}
                    </span>
                    <span className="text-xs font-bold text-slate-900">{ex.drug_inn_es}</span>
                  </div>
                  {ex.spacing_solvable && (
                    <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-950">
                      Se resuelve separando horas
                    </span>
                  )}
                </div>
                <div className="mt-1.5 text-xs font-bold text-slate-900">{ex.title_es}</div>
                <p className="mt-1 text-xs leading-relaxed text-slate-800">
                  {viewMode === "caregiver"
                    ? ex.caregiver_summary_es || ex.patient_summary_es
                    : isPro
                      ? ex.clinical_detail_es
                      : ex.patient_summary_es}
                </p>
                <p className="mt-2 rounded-lg bg-white px-2.5 py-1.5 text-xs font-semibold text-teal-950 ring-1 ring-black/5">
                  Consejo práctico: {ex.practical_advice_es}
                </p>
              </article>
            ))}
          </div>
        </div>
      )}

      {/* Empirical OpenFDA FAERS Co-Reported Pair Signals (Professional View) */}
      {isPro && faersPairs.length > 0 && (
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs print-break-inside-avoid">
          <div className="mb-2 flex items-center gap-2 text-xs font-bold text-slate-900">
            <Activity className="h-4 w-4 text-teal-800" aria-hidden="true" />
            Señales empíricas de co-reporte concomitante (OpenFDA FAERS)
          </div>
          <div className="grid gap-2.5 sm:grid-cols-2">
            {faersPairs.map((pair, idx) => (
              <div
                key={`${pair.drug_a_es}-${pair.drug_b_es}-${idx}`}
                className="rounded-xl bg-slate-50 p-3 text-xs ring-1 ring-slate-200"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-slate-900">
                    {pair.drug_a_es} + {pair.drug_b_es}
                  </span>
                  <span className="font-mono-code font-semibold text-teal-900">
                    n={pair.co_reported_count.toLocaleString("es-ES")}
                  </span>
                </div>
                <div className="mt-0.5 text-xs text-slate-600">{pair.scope_label_es}</div>
                {pair.top_co_reactions_es.length > 0 && (
                  <p className="mt-1.5 text-xs text-slate-800">
                    Eventos clínicos frecuentes en co-reportes: {pair.top_co_reactions_es.join(" · ")}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
