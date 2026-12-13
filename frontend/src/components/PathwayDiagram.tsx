"use client";

import { AlertTriangle, Dna, GitBranch, Zap } from "lucide-react";
import type { PathwayNode, PhenoconversionEvent, ViewMode } from "@/lib/types";

interface PathwayDiagramProps {
  pathways: PathwayNode[];
  phenoconversions: PhenoconversionEvent[];
  viewMode: ViewMode;
}

export function PathwayDiagram({ pathways, phenoconversions, viewMode }: PathwayDiagramProps) {
  if (pathways.length === 0) return null;
  const isPro = viewMode === "professional";

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <GitBranch className="h-4 w-4 text-teal-800" aria-hidden="true" />
            {isPro
              ? "Matriz Enzima / Transportador y Fenoconversión Capa 1×2 (DDGI)"
              : "Por qué se cruzan estos medicamentos en el organismo"}
          </h2>
          <p className="mt-0.5 text-xs text-slate-600">
            {isPro
              ? "Basado en FDA Table of Substrates, Inhibitors & Inducers y modelo de fenoconversión por Activity Score (Cicali et al.)."
              : "El hígado usa 'carriles' para procesar cada remedio. Cuando un medicamento frena el carril de otro, pueden acumularse o perder efecto aunque los tomes a distinta hora."}
          </p>
        </div>
      </div>

      {/* Phenoconversion events FIRST so clinicians on mobile see active CYP shift before benign pathways! */}
      {phenoconversions.length > 0 && (
        <div className="mb-4 rounded-xl border-2 border-amber-300 bg-amber-50/75 p-4">
          <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-amber-950">
            <Zap className="h-4 w-4 shrink-0 text-amber-800" aria-hidden="true" />
            {isPro
              ? "Eventos de Fenoconversión Detectados (Acoplamiento Capa 1 × Capa 2)"
              : "Efecto dominó entre medicamentos (separar horarios no lo evita)"}
          </div>
          <div className="space-y-2.5">
            {phenoconversions.map((ph, idx) => (
              <div
                key={`${ph.finding_id || ph.perpetrator_en}-${idx}`}
                className="rounded-lg bg-white p-3 text-xs shadow-2xs ring-1 ring-amber-300/80"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-bold text-slate-900">
                    {ph.perpetrator_es} → {ph.victim_es}
                  </span>
                  <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono-code text-xs font-semibold text-slate-800">
                    {ph.enzyme}
                  </span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                      ph.clinical_effect === "efficacy_loss"
                        ? "bg-indigo-100 text-indigo-950"
                        : ph.clinical_effect === "no_change_genetic_floor"
                          ? "bg-amber-200 text-amber-950"
                          : "bg-rose-100 text-rose-950"
                    }`}
                  >
                    {ph.clinical_effect === "efficacy_loss"
                      ? "Riesgo: menor eficacia"
                      : ph.clinical_effect === "no_change_genetic_floor"
                        ? "Efecto suelo genético (PM)"
                        : "Riesgo: acumulación / efectos adversos"}
                  </span>
                </div>

                {isPro && (
                  <div className="mt-1.5 flex flex-wrap gap-x-3 gap-y-1 font-mono-code text-xs text-slate-700">
                    <span>Basal: {ph.baseline_phenotype_example}</span>
                    <span>→ Efectivo: {ph.effective_phenotype_shift}</span>
                  </div>
                )}

                <p className="mt-1.5 leading-relaxed text-slate-800">
                  {viewMode === "caregiver"
                    ? ph.caregiver_summary_es || ph.patient_summary_es
                    : isPro
                      ? ph.clinical_detail_es
                      : ph.patient_summary_es}
                </p>

                {isPro && ph.shifted_population_note_es && (
                  <p className="mt-1.5 rounded bg-amber-50 px-2 py-1 text-xs font-medium text-amber-950">
                    {ph.shifted_population_note_es}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
        {pathways.map((node) => (
          <div
            key={node.enzyme}
            className={`rounded-xl border p-3.5 transition ${
              node.has_bottleneck
                ? "border-rose-300 bg-rose-50/50"
                : node.pgx_variable_gene
                  ? "border-teal-200 bg-teal-50/30"
                  : "border-slate-200 bg-slate-50/60"
            }`}
          >
            <div className="mb-2.5 flex flex-wrap items-center justify-between gap-1.5">
              <span className="font-mono-code text-sm font-bold text-slate-900">{node.enzyme}</span>
              <div className="flex flex-wrap items-center gap-1">
                {node.pgx_variable_gene && (
                  <span className="inline-flex items-center gap-0.5 rounded-full bg-teal-100 px-2 py-0.5 text-xs font-bold text-teal-950">
                    <Dna className="h-3 w-3" aria-hidden="true" />
                    Gen variable
                  </span>
                )}
                {node.has_bottleneck && (
                  <span className="inline-flex items-center gap-0.5 rounded-full bg-rose-700 px-2 py-0.5 text-xs font-bold text-white">
                    <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                    Cruce
                  </span>
                )}
              </div>
            </div>

            <div className="space-y-2 text-xs">
              {node.substrates.length > 0 && (
                <div>
                  <span className="font-semibold text-slate-700">
                    {isPro ? "Sustratos:" : "Procesados por esta vía:"}
                  </span>
                  <div className="mt-1 flex flex-wrap gap-1">
                    {node.substrates.map((s) => (
                      <span
                        key={s}
                        className="rounded-md bg-white px-2 py-0.5 text-xs font-medium text-slate-900 ring-1 ring-slate-300"
                      >
                        {s}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {node.inhibitors.length > 0 && (
                <div>
                  <span className="font-semibold text-rose-800">
                    {isPro ? "Inhibidores:" : "Frenan esta vía:"}
                  </span>
                  <div className="mt-1 flex flex-wrap gap-1">
                    {node.inhibitors.map((s) => (
                      <span
                        key={s}
                        className="rounded-md bg-rose-100 px-2 py-0.5 text-xs font-semibold text-rose-950"
                      >
                        {s}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {node.inducers.length > 0 && (
                <div>
                  <span className="font-semibold text-amber-900">
                    {isPro ? "Inductores:" : "Aceleran esta vía:"}
                  </span>
                  <div className="mt-1 flex flex-wrap gap-1">
                    {node.inducers.map((s) => (
                      <span
                        key={s}
                        className="rounded-md bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-950"
                      >
                        {s}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {(isPro ? node.bottleneck_summary_es : node.patient_summary_es) && (
              <p className="mt-2.5 border-t border-black/10 pt-2 text-xs leading-snug text-slate-800">
                {isPro
                  ? node.bottleneck_summary_es
                  : node.patient_summary_es || node.bottleneck_summary_es}
              </p>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
