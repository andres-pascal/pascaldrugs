"use client";

import { useEffect, useState } from "react";
import { Compass, Dna, ExternalLink, Globe2, Landmark, ShieldCheck, User } from "lucide-react";
import type { PgxFinding, PhenotypeFrequency, ViewMode } from "@/lib/types";

interface PopulationChartProps {
  pgx: PgxFinding;
  viewMode: ViewMode;
  forcePrintOpen?: boolean;
}

const RISK_BAR_COLOR: Record<PhenotypeFrequency["clinical_risk_type"], string> = {
  efficacy_loss: "bg-indigo-600",
  increased_exposure: "bg-rose-600",
  normal: "bg-teal-600",
  variable: "bg-amber-600",
};

const RISK_BADGE_TEXT: Record<PhenotypeFrequency["clinical_risk_type"], string> = {
  efficacy_loss: "Posible menor efecto",
  increased_exposure: "Puede acumularse más",
  normal: "Procesamiento habitual",
  variable: "Variable",
};

function isSafeHttpUrl(url: string | null): url is string {
  return Boolean(url && /^https?:\/\//i.test(url));
}

function buildTenPersonArray(dist: PhenotypeFrequency[]): ("normal" | "efficacy_loss" | "increased_exposure")[] {
  const effPct = dist.filter((d) => d.clinical_risk_type === "efficacy_loss").reduce((acc, d) => acc + d.frequency_pct, 0);
  const expPct = dist.filter((d) => d.clinical_risk_type === "increased_exposure").reduce((acc, d) => acc + d.frequency_pct, 0);

  let effCount = effPct >= 5 ? Math.round(effPct / 10) : 0;
  let expCount = expPct >= 5 ? Math.round(expPct / 10) : 0;
  if (effCount + expCount > 10) {
    const scale = 10 / (effCount + expCount);
    effCount = Math.round(effCount * scale);
    expCount = 10 - effCount;
  }
  const normalCount = Math.max(0, 10 - effCount - expCount);

  return [
    ...Array<"normal">(normalCount).fill("normal"),
    ...Array<"efficacy_loss">(effCount).fill("efficacy_loss"),
    ...Array<"increased_exposure">(expCount).fill("increased_exposure"),
  ];
}

export function PopulationChart({ pgx, viewMode, forcePrintOpen = false }: PopulationChartProps) {
  const [selectedGroup, setSelectedGroup] = useState(pgx.reference_population);

  useEffect(() => {
    setSelectedGroup(pgx.reference_population);
  }, [pgx.reference_population]);

  const activeComparison = pgx.population_comparison.find(
    (c) => c.biogeographical_group === selectedGroup,
  );
  const distribution = activeComparison ? activeComparison.phenotypes : pgx.phenotype_distribution;
  const tenPeople = buildTenPersonArray(distribution);
  const nonNormalOutOf10 = tenPeople.filter((x) => x !== "normal").length;
  const isPro = viewMode === "professional";

  return (
    <div className="rounded-xl border border-teal-200 bg-teal-50/40 p-3.5 print-break-inside-avoid">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1 rounded-lg bg-teal-900 px-2.5 py-0.5 font-mono-code text-xs font-bold text-white">
            <Dna className="h-3.5 w-3.5" aria-hidden="true" />
            {pgx.gene}
          </span>
          {isPro && (
            <span className="rounded-full bg-white px-2.5 py-0.5 text-xs font-semibold text-teal-950 ring-1 ring-teal-300">
              {pgx.cpic_level.includes("FDA") || pgx.cpic_level.includes("AEMPS")
                ? pgx.cpic_level
                : `CPIC Nivel ${pgx.cpic_level}`}
            </span>
          )}
          {pgx.actionability_tier === "avoid_modify" ? (
            <span className="rounded-full bg-rose-700 px-2.5 py-0.5 text-xs font-bold text-white">
              {pgx.using_known_genotype ? "Genotipo propio accionable" : "Test previo recomendado"}
            </span>
          ) : (
            <span className="rounded-full bg-teal-100 px-2.5 py-0.5 text-xs font-semibold text-teal-950 ring-1 ring-teal-300">
              Contexto poblacional
            </span>
          )}
          {pgx.using_known_genotype && pgx.known_phenotype ? (
            <span className="rounded-full bg-indigo-700 px-2.5 py-0.5 text-xs font-bold text-white">
              Resultado ingresado: {pgx.known_phenotype}
            </span>
          ) : (
            <span className="text-xs font-medium text-slate-700">
              Referencia: <strong>{pgx.reference_population_es}</strong>
              {isPro && pgx.actionable_population_pct > 0
                ? ` (~${pgx.actionable_population_pct}% accionable)`
                : ""}
            </span>
          )}
        </div>

        {isPro && isSafeHttpUrl(pgx.guideline_url) && (
          <a
            href={pgx.guideline_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 text-xs font-semibold text-teal-900 underline hover:text-teal-950"
          >
            Guía oficial
            <ExternalLink className="h-3 w-3" aria-hidden="true" />
          </a>
        )}
      </div>

      {/* Main summary adapted to all 3 lenses */}
      <p className="mt-2 text-xs leading-relaxed text-slate-800">
        {viewMode === "caregiver"
          ? pgx.caregiver_summary_es || pgx.patient_summary_es
          : viewMode === "patient"
            ? pgx.patient_summary_es
            : pgx.clinical_detail_es}
      </p>

      {/* Anti-Fatalism Natural-Frequency 10-Person Icon Array (Patient & Caregiver primary visual!) */}
      {!isPro && distribution.length > 0 && !pgx.using_known_genotype && (
        <div className="mt-3 space-y-2.5 rounded-xl bg-white p-3.5 ring-1 ring-teal-200">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-bold text-slate-900">
              ¿Qué tan frecuente es esto en {pgx.reference_population_es}?
            </span>
            <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-[11px] font-semibold text-teal-950 ring-1 ring-teal-200">
              {nonNormalOutOf10 > 0
                ? `~${nonNormalOutOf10} de cada 10 personas`
                : `Menos de 1 de cada 10 personas (${pgx.actionable_population_pct}%)`}
            </span>
          </div>

          <div
            className="flex flex-wrap items-center gap-1.5 py-1"
            role="img"
            aria-label={`Representación de 10 personas: ${10 - nonNormalOutOf10} con respuesta habitual y ${nonNormalOutOf10} con procesamiento diferente`}
          >
            {tenPeople.map((kind, idx) => (
              <span
                key={idx}
                className={`inline-flex h-8 w-8 items-center justify-center rounded-lg ring-1 ${
                  kind === "normal"
                    ? "bg-teal-50 text-teal-700 ring-teal-200"
                    : kind === "efficacy_loss"
                      ? "bg-indigo-100 text-indigo-800 ring-indigo-300"
                      : "bg-rose-100 text-rose-800 ring-rose-300"
                }`}
              >
                <User className="h-4 w-4" aria-hidden="true" />
              </span>
            ))}
          </div>

          <div className="flex flex-wrap gap-3 text-[11px] text-slate-700">
            <span className="inline-flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-full bg-teal-600" aria-hidden="true" /> Respuesta habitual ({10 - nonNormalOutOf10}/10)
            </span>
            {tenPeople.includes("efficacy_loss") && (
              <span className="inline-flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded-full bg-indigo-600" aria-hidden="true" /> Posible menor efecto ({tenPeople.filter((x) => x === "efficacy_loss").length}/10)
              </span>
            )}
            {tenPeople.includes("increased_exposure") && (
              <span className="inline-flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded-full bg-rose-600" aria-hidden="true" /> Procesamiento más lento / mayor efecto ({tenPeople.filter((x) => x === "increased_exposure").length}/10)
              </span>
            )}
          </div>

          <div className="flex items-start gap-1.5 rounded-lg bg-slate-50 px-2.5 py-2 text-[11px] text-slate-700 ring-1 ring-slate-200">
            <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
            <span>
              <strong>Sin alarma innecesaria:</strong> estos son promedios de la población, <strong>NO significan que esto te vaya a pasar</strong> ni que debas dejar el remedio.
            </span>
          </div>
        </div>
      )}

      {/* How to monitor WITHOUT a genetic test (empowering LATAM + Spain reality) */}
      {pgx.how_to_monitor_without_test_es && (
        <div className="mt-2.5 flex items-start gap-2 rounded-lg bg-white px-3 py-2 text-xs text-slate-800 ring-1 ring-teal-200">
          <Compass className="mt-0.5 h-4 w-4 shrink-0 text-teal-800" aria-hidden="true" />
          <span>
            <strong className="text-teal-950">
              {isPro ? "Seguimiento clínico sin genotipado:" : "¿Cómo saber si aplica sin examen genético?"}
            </strong>{" "}
            {pgx.how_to_monitor_without_test_es}
          </span>
        </div>
      )}

      {/* Spain SNS Cartera Común note in Professional View */}
      {isPro && pgx.sns_spain_note_es && (
        <div className="mt-2 flex items-start gap-2 rounded-lg bg-indigo-50/70 px-3 py-2 text-xs text-indigo-950 ring-1 ring-indigo-200">
          <Landmark className="mt-0.5 h-4 w-4 shrink-0 text-indigo-800" aria-hidden="true" />
          <span>{pgx.sns_spain_note_es}</span>
        </div>
      )}

      {/* Detailed Percentage Bars: always open in Professional View; optional expandable in Patient/Caregiver View */}
      {distribution.length > 0 && (
        <details
          open={isPro || pgx.using_known_genotype || forcePrintOpen || undefined}
          className="mt-3 rounded-lg bg-white p-3 ring-1 ring-slate-200"
        >
          <summary className="cursor-pointer list-none">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="flex items-center gap-1.5 text-xs font-semibold text-slate-800">
                <Globe2 className="h-3.5 w-3.5 text-teal-800" aria-hidden="true" />
                {isPro
                  ? `Comparador biogeográfico poblacional (${pgx.gene} · CPIC CC0)`
                  : `Ver detalle por tipo de respuesta en ${pgx.reference_population_es}`}
              </span>
            </div>
          </summary>

          {isPro && pgx.population_comparison.length > 1 && (
            <div className="no-print mt-2.5 flex flex-wrap gap-1.5" role="group" aria-label="Comparar grupo biogeográfico">
              {pgx.population_comparison.map((comp) => (
                <button
                  key={comp.biogeographical_group}
                  type="button"
                  aria-pressed={selectedGroup === comp.biogeographical_group}
                  onClick={() => setSelectedGroup(comp.biogeographical_group)}
                  className={`min-h-[38px] rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                    selectedGroup === comp.biogeographical_group
                      ? "bg-teal-800 text-white"
                      : "bg-slate-100 text-slate-800 hover:bg-slate-200"
                  }`}
                >
                  {comp.label_es}
                </button>
              ))}
            </div>
          )}

          <div className="mt-3 space-y-2">
            {distribution.map((item) => {
              const isUserPhenotype =
                pgx.using_known_genotype && pgx.known_phenotype === item.phenotype;
              const displayLabel = isPro
                ? `${item.phenotype} · ${item.label_es}`
                : item.patient_label_es || item.label_es;
              return (
                <div
                  key={item.phenotype}
                  className={`space-y-1 rounded-lg ${
                    isUserPhenotype ? "bg-indigo-50 p-2 ring-1 ring-indigo-300" : ""
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 text-xs">
                    <span className="font-medium text-slate-800">
                      {displayLabel}
                      {isUserPhenotype && (
                        <span className="ml-1.5 rounded bg-indigo-700 px-1.5 py-0.5 text-xs font-bold text-white">
                          Resultado ingresado
                        </span>
                      )}
                      {item.clinical_risk_type !== "normal" && (
                        <span className="ml-1.5 text-xs font-semibold text-slate-600">
                          ({RISK_BADGE_TEXT[item.clinical_risk_type]})
                        </span>
                      )}
                    </span>
                    <span className="shrink-0 font-mono-code font-bold text-slate-900">
                      {item.frequency_pct.toFixed(item.frequency_pct < 1 ? 2 : 1)}%
                    </span>
                  </div>
                  <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100 ring-1 ring-slate-200">
                    <div
                      className={`h-full rounded-full transition-all ${RISK_BAR_COLOR[item.clinical_risk_type]}`}
                      style={{ width: `${Math.min(100, Math.max(2, item.frequency_pct))}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </details>
      )}

      {isPro && pgx.cpic_recommendations_raw.length > 0 && (
        <details
          open={forcePrintOpen || undefined}
          className="mt-2.5 rounded-lg bg-white px-3 py-2 text-xs text-slate-800 ring-1 ring-slate-200"
        >
          <summary className="cursor-pointer font-semibold text-teal-950">
            Recomendaciones desde CPIC API ({pgx.cpic_recommendations_raw.length})
          </summary>
          <ul className="mt-2 list-disc space-y-1 pl-4 text-slate-700">
            {pgx.cpic_recommendations_raw.map((rec, idx) => (
              <li key={idx}>{rec}</li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}
