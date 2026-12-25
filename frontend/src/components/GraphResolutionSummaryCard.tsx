"use client";

import { useMemo, useState } from "react";
import {
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  RotateCcw,
  ShieldCheck,
  Star,
  X,
} from "lucide-react";
import {
  BapEvidencePyramidCard,
  RiskProfileDeltaStrip,
  TransitionPkProtocolBadge,
} from "@/components/GraphEvidencePyramidGuide";
import { getBapPyramidTierMeta } from "@/lib/graphTutorial";
import type { FullResolutionBundle, GraphResolutionStep } from "@/lib/types";

interface GraphResolutionSummaryCardProps {
  bundle: FullResolutionBundle;
  baselineMedications: string[];
  mode: "preview" | "applied";
  reanalyzed?: boolean;
  sourceLabel?: string;
  defaultExpanded?: boolean;
  onUndo?: () => void;
  onDismiss?: () => void;
}

const PASSIVE_ACTIONS = new Set(["monitor_keep", "schedule_space"]);

function isStepActiveChange(st: GraphResolutionStep): boolean {
  return !PASSIVE_ACTIONS.has(st.action_type);
}

function normalizeDrugKey(name: string): string {
  return name
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim()
    .toLowerCase();
}

function renderBeforeAfterPill(st: GraphResolutionStep) {
  if (st.action_type === "switch_drug" && st.replacement_drug_es) {
    return (
      <span className="inline-flex flex-wrap items-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50/80 px-2 py-0.5 text-[10.5px]">
        <span className="font-semibold text-rose-800 line-through">{st.source_drug_es}</span>
        <ArrowRight className="h-3 w-3 shrink-0 text-emerald-700" aria-hidden="true" />
        <span className="font-extrabold text-emerald-950">{st.replacement_drug_es}</span>
      </span>
    );
  }
  if (st.action_type === "deprescribe") {
    return (
      <span className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2 py-0.5 text-[10.5px] font-bold text-rose-900">
        <span>Retirar</span>
        <span className="line-through">{st.source_drug_es}</span>
      </span>
    );
  }
  if (st.action_type === "pause_temporary") {
    return (
      <span className="inline-flex items-center gap-1 rounded-lg border border-amber-300 bg-amber-50 px-2 py-0.5 text-[10.5px] font-bold text-amber-950">
        <span>Pausar</span>
        <span>{st.source_drug_es}</span>
        {st.suggested_resume_days ? <span>({st.suggested_resume_days} d)</span> : null}
      </span>
    );
  }
  if ((st.action_type === "add_enabler" || st.action_type === "add_prophylaxis") && st.replacement_drug_es) {
    return (
      <span className="inline-flex items-center gap-1 rounded-lg border border-teal-200 bg-teal-50 px-2 py-0.5 text-[10.5px] font-extrabold text-teal-950">
        + Añadir {st.replacement_drug_es}
      </span>
    );
  }
  if (st.action_type === "formulation_switch") {
    return (
      <span className="inline-flex items-center gap-1 rounded-lg border border-violet-200 bg-violet-50 px-2 py-0.5 text-[10.5px] font-bold text-violet-950">
        Ajuste formulación · {st.source_drug_es}
      </span>
    );
  }
  if (st.action_type === "dose_adjust") {
    return (
      <span className="inline-flex items-center gap-1 rounded-lg border border-sky-200 bg-sky-50 px-2 py-0.5 text-[10.5px] font-bold text-sky-950">
        Ajuste dosis · {st.source_drug_es}
      </span>
    );
  }
  if (st.action_type === "schedule_space") {
    return (
      <span className="inline-flex items-center gap-1 rounded-lg border border-teal-200 bg-teal-50 px-2 py-0.5 text-[10.5px] font-bold text-teal-950">
        Separar horario · {st.source_drug_es}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-lg border border-amber-200 bg-amber-50/70 px-2 py-0.5 text-[10.5px] font-bold text-amber-950">
      Mantener · {st.source_drug_es}
    </span>
  );
}

/**
 * Unified "Lo que tenía → Lo que cambió + Nivel de evidencia (I–IV)" reconciliation summary
 * rendered BOTH in Paso 3 preview of RegimenOptimizerModal and immediately after finishing the Graph.
 */
export function GraphResolutionSummaryCard({
  bundle,
  baselineMedications,
  mode,
  reanalyzed = false,
  sourceLabel,
  defaultExpanded = true,
  onUndo,
  onDismiss,
}: GraphResolutionSummaryCardProps) {
  const [expanded, setExpanded] = useState(defaultExpanded);
  const [pyramidDrawerOpen, setPyramidDrawerOpen] = useState(false);

  const { activeSteps, passiveSteps, unchangedMeds, pyramidChips } = useMemo(() => {
    const active: GraphResolutionStep[] = [];
    const passive: GraphResolutionStep[] = [];
    const touchedKeys = new Set<string>();
    const countsByLevel: Record<string, number> = {
      nivel_1_mbe_direct: 0,
      nivel_2_protocol_pgx: 0,
      nivel_3_mechanistic_bridge: 0,
      nivel_4_exploratory_anchor: 0,
    };

    for (const st of bundle.steps) {
      touchedKeys.add(normalizeDrugKey(st.source_drug_es));
      touchedKeys.add(normalizeDrugKey(st.source_drug_inn_en));
      const lvl = st.evidence_pyramid_level || (isStepActiveChange(st) ? "nivel_2_protocol_pgx" : "nivel_4_exploratory_anchor");
      if (lvl in countsByLevel) countsByLevel[lvl] += 1;
      if (isStepActiveChange(st)) {
        active.push(st);
      } else {
        passive.push(st);
      }
    }

    const unchanged = baselineMedications.filter((med) => {
      const k = normalizeDrugKey(med);
      return k.length > 0 && !touchedKeys.has(k);
    });

    const chips = (
      [
        "nivel_1_mbe_direct",
        "nivel_2_protocol_pgx",
        "nivel_3_mechanistic_bridge",
        "nivel_4_exploratory_anchor",
      ] as const
    )
      .map((lvl) => ({
        lvl,
        count: bundle.evidence_pyramid_counts?.[lvl] ?? countsByLevel[lvl] ?? 0,
        meta: getBapPyramidTierMeta(lvl),
      }))
      .filter((x) => x.count > 0);

    return { activeSteps: active, passiveSteps: passive, unchangedMeds: unchanged, pyramidChips: chips };
  }, [bundle, baselineMedications]);

  const renderStepRow = (st: GraphResolutionStep, isActive: boolean) => {
    const tier = getBapPyramidTierMeta(
      st.evidence_pyramid_level || (isActive ? "nivel_2_protocol_pgx" : "nivel_4_exploratory_anchor"),
    );
    const subtitle =
      st.suggested_timing_note_es ||
      st.mbe_basis_es ||
      st.mechanism_basis_es ||
      "Cobertura de patologías y fármacos ancla preservada.";

    return (
      <div
        key={`gs:${mode}:${st.option_id}`}
        className={`flex flex-wrap items-start justify-between gap-2 rounded-lg border px-2.5 py-2 text-[11px] ${
          isActive
            ? "border-indigo-300/80 bg-indigo-50/45"
            : "border-slate-200 bg-white"
        }`}
      >
        <div className="min-w-0 flex-1 space-y-0.5">
          <div className="flex flex-wrap items-center gap-1.5">
            {st.is_bap_recommended && (
              <span className="inline-flex items-center gap-0.5 rounded-full bg-indigo-900 px-1.5 py-0.5 text-[9.5px] font-extrabold text-amber-200">
                <Star className="h-2.5 w-2.5 fill-amber-300 text-amber-300" aria-hidden="true" />
                BAP #1
              </span>
            )}
            <span
              className={`rounded-full px-1.5 py-0.5 text-[9.5px] font-extrabold ring-1 ${tier.pillClass}`}
              title={`${tier.fullTitleEs} — ${tier.weightBandEs}`}
            >
              Nivel {tier.roman}
            </span>
            <span className="font-extrabold text-slate-900">{st.summary_es}</span>
          </div>
          <p className="text-[10px] leading-snug text-slate-600">{subtitle}</p>
          {st.monitoring_thresholds_es && st.monitoring_thresholds_es.length > 0 && (
            <p className="text-[10px] font-semibold text-teal-900">
              Umbrales: {st.monitoring_thresholds_es.join(" · ")}
            </p>
          )}
          {st.transition_pk_protocol && (
            <div className="pt-1">
              <TransitionPkProtocolBadge protocol={st.transition_pk_protocol} compact />
            </div>
          )}
        </div>
        <div className="shrink-0">{renderBeforeAfterPill(st)}</div>
      </div>
    );
  };

  return (
    <section
      role={mode === "applied" ? "status" : undefined}
      aria-label="Resumen de cambios del Grafo y nivel de evidencia"
      className={`no-print rounded-2xl border shadow-2xs ${
        mode === "applied"
          ? "mb-4 border-indigo-300 bg-white px-4 py-3 text-xs"
          : "border-indigo-200 bg-white px-3 py-2 text-[11px]"
      }`}
    >
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          className="inline-flex min-w-0 flex-wrap items-center gap-1.5 text-left font-extrabold text-indigo-950"
        >
          {expanded ? (
            <ChevronUp className="h-4 w-4 shrink-0 text-indigo-700" aria-hidden="true" />
          ) : (
            <ChevronDown className="h-4 w-4 shrink-0 text-indigo-700" aria-hidden="true" />
          )}
          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
          <span>
            {mode === "applied"
              ? reanalyzed
                ? "Resumen del Grafo aplicado y re-analizado · Lo que tenía → Lo que cambió"
                : "Resumen del Grafo aplicado al Plan · Lo que tenía → Lo que cambió"
              : "Vista previa consolidada · Lo que tenía → Lo que cambia"}
          </span>
          <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-extrabold text-emerald-950 ring-1 ring-emerald-300">
            {bundle.status_badge_es}
          </span>
          {sourceLabel && mode === "applied" && (
            <span className="hidden text-[10.5px] font-semibold text-slate-500 sm:inline">
              · {sourceLabel}
            </span>
          )}
        </button>

        <div className="flex flex-wrap items-center gap-1.5">
          {pyramidChips.map(({ lvl, count, meta }) => (
            <button
              key={lvl}
              type="button"
              onClick={() => setPyramidDrawerOpen((v) => !v)}
              title="Ver detalle de la Pirámide de Evidencia del Grafo (Niveles I–IV)"
              className={`rounded-full px-2 py-0.5 text-[9.5px] font-extrabold ring-1 transition hover:opacity-90 ${meta.pillClass}`}
            >
              Nivel {meta.roman}: {count}
            </button>
          ))}
          {mode === "applied" && onUndo && (
            <button
              type="button"
              onClick={onUndo}
              className="inline-flex items-center gap-1 rounded-lg border border-indigo-300 bg-indigo-50 px-2.5 py-1 text-[11px] font-extrabold text-indigo-950 transition hover:bg-indigo-100"
            >
              <RotateCcw className="h-3 w-3" aria-hidden="true" />
              Deshacer
            </button>
          )}
          {mode === "applied" && onDismiss && (
            <button
              type="button"
              aria-label="Cerrar resumen del Grafo"
              onClick={onDismiss}
              className="rounded-lg p-1 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
            >
              <X className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
          )}
        </div>
      </div>

      {pyramidDrawerOpen && (
        <div className="mt-2">
          <BapEvidencePyramidCard
            compact
            counts={bundle.evidence_pyramid_counts}
            summaryEs={bundle.pyramid_shift_vs_mbe_es || bundle.bap_pyramid_summary_es}
          />
        </div>
      )}

      {expanded && (
        <div
          className={`mt-2.5 space-y-2.5 border-t border-slate-100 pt-2.5 ${
            mode === "preview" ? "max-h-48 overflow-y-auto pr-1" : ""
          }`}
        >
          {/* 1. Active Changes: Before -> After + Evidence Level */}
          {activeSteps.length > 0 && (
            <div className="space-y-1.5">
              <div className="text-[10px] font-extrabold uppercase tracking-wide text-emerald-900">
                Cambios aplicados / propuestos · Antes → Después ({activeSteps.length})
              </div>
              {activeSteps.map((st) => renderStepRow(st, true))}
            </div>
          )}

          {/* 2. Surveillance / No Active Switch (Nivel IV) */}
          {passiveSteps.length > 0 && (
            <div className="space-y-1.5">
              <div className="text-[10px] font-extrabold uppercase tracking-wide text-slate-700">
                Sin cambiar principio activo / vigilancia ({passiveSteps.length})
              </div>
              {passiveSteps.map((st) => renderStepRow(st, false))}
            </div>
          )}

          {/* 3. Unchanged Baseline Medications (full transparency of "lo que tenía") */}
          {unchangedMeds.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-slate-200/80 bg-slate-50/75 px-3 py-1.5 text-[10.5px] text-slate-700">
              <span className="inline-flex items-center gap-1 font-extrabold text-slate-800">
                <ShieldCheck className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                Conservados sin cambio ({unchangedMeds.length}):
              </span>
              {unchangedMeds.map((med) => (
                <span
                  key={`keep:${med}`}
                  className="rounded-full border border-slate-200 bg-white px-2 py-0.5 text-[10px] font-semibold text-slate-800"
                >
                  {med}
                </span>
              ))}
            </div>
          )}

          {mode === "applied" && bundle.risk_profile_delta && (
            <RiskProfileDeltaStrip delta={bundle.risk_profile_delta} compact />
          )}
        </div>
      )}
    </section>
  );
}
