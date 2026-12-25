"use client";

import { useState } from "react";
import {
  Ban,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  Clock,
  GitBranch,
  Layers,
  ListFilter,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Star,
  Triangle,
  X,
  Zap,
} from "lucide-react";
import {
  BAP_PYRAMID_TIERS,
  getBapPyramidTierMeta,
} from "@/lib/graphTutorial";
import {
  groupUniverseOptions,
  type ProblemUniverseView,
} from "@/lib/viableUniverse";
import type {
  AdrTolerabilityClusterProfile,
  ClinicalLensDescriptor,
  ClinicalLensId,
  ClinicalRiskProfileDelta,
  DecisionGeometryKind,
  EvidencePyramidLevel,
  ProblemResolutionOption,
  TransitionPkProtocol,
} from "@/lib/types";

const DEFAULT_LENS_DESCRIPTORS: readonly ClinicalLensDescriptor[] = [
  {
    lens_id: "bap_mbe_balanced",
    label_es: "BAP-MBE Equilibrado",
    short_label_es: "Equilibrado BAP",
    clinical_focus_es: "Equilibrio estándar entre evidencia de guías MBE (Nivel I–II) y reducción de choques agudos/orgánicos.",
  },
  {
    lens_id: "acute_organ_safety",
    label_es: "Menor Riesgo Agudo / Órgano",
    short_label_es: "Agudo / Órgano",
    clinical_focus_es: "Maximiza margen en alertas críticas D1 y convergencia sobre riñón, hígado, QTc, sangrado y electrolitos.",
  },
  {
    lens_id: "minimal_mechanistic_friction",
    label_es: "Mínima Fricción Mecanística",
    short_label_es: "Mecanismo CYP/PD",
    clinical_focus_es: "Prioriza vías ortogonales verificadas (cero cruces CYP/transportadores/pH/cationes y baja disrupción).",
  },
  {
    lens_id: "pk_stability_washout",
    label_es: "Estabilidad PK / Vida Media y Lavado",
    short_label_es: "PK / Lavado t½",
    clinical_focus_es: "Prioriza eliminación ágil/reversible, ausencia de colas ultra-largas/MBI y bajo margen de acumulación NTI.",
  },
  {
    lens_id: "low_ram_tolerability",
    label_es: "Menor Carga RAM / Tolerabilidad",
    short_label_es: "Baja carga RAM",
    clinical_focus_es: "Reduce carga anticolinérgica (ACB), sedación/conducción, alertas geriátricas Beers y clústeres de intolerancia.",
  },
];

interface ClinicalLensSelectorBarProps {
  activeLensId: ClinicalLensId;
  lenses?: ClinicalLensDescriptor[] | null;
  onSelectLens: (lensId: ClinicalLensId) => void;
}

/** 0 ms 5-Lens Clinical Prioritization Bar (all projections of ONE BAP-Rx equation · G1-G5 & Pyramid invariant). */
export function ClinicalLensSelectorBar({
  activeLensId,
  lenses,
  onSelectLens,
}: ClinicalLensSelectorBarProps) {
  const list = lenses && lenses.length > 0 ? lenses : DEFAULT_LENS_DESCRIPTORS;
  const activeMeta = list.find((l) => l.lens_id === activeLensId) || list[0];
  return (
    <div className="rounded-xl border border-indigo-200/80 bg-white/95 px-3 py-2 text-[10.5px]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="font-extrabold text-indigo-950">🎯 Enfoque clínico BAP-Rx:</span>
          {list.map((l) => {
            const isActive = l.lens_id === activeLensId;
            return (
              <button
                key={l.lens_id}
                type="button"
                onClick={() => onSelectLens(l.lens_id)}
                title={l.clinical_focus_es}
                className={`rounded-full px-2.5 py-0.5 text-[10px] font-extrabold transition ${
                  isActive
                    ? "bg-indigo-900 text-amber-200 shadow-2xs ring-1 ring-amber-300/60"
                    : "bg-indigo-50 text-indigo-900 ring-1 ring-indigo-200 hover:bg-indigo-100"
                }`}
              >
                {l.short_label_es}
              </button>
            );
          })}
        </div>
        <span className="text-[9.5px] font-semibold text-slate-500">
          Barreras G1–G5 y Pirámide I–IV inmutables
        </span>
      </div>
      {activeMeta && (
        <p className="mt-1 text-[10px] text-slate-600">
          <strong className="text-indigo-900">{activeMeta.label_es}:</strong> {activeMeta.clinical_focus_es}
        </p>
      )}
    </div>
  );
}

interface DecisionGeometryBadgeProps {
  geometry?: DecisionGeometryKind;
  summaryEs?: string;
}

/** Surfaces whether all 5 BAP-Rx lenses agree (Consenso Robusto) or have an Explicit Pareto Trade-off. */
export function DecisionGeometryBadge({ geometry, summaryEs }: DecisionGeometryBadgeProps) {
  if (!geometry || !summaryEs) return null;
  const cfg =
    geometry === "robust_consensus"
      ? {
          wrap: "border-emerald-200 bg-emerald-50/75 text-emerald-950",
          pill: "bg-emerald-800 text-white",
          label: "✓ Consenso Robusto BAP",
        }
      : geometry === "explicit_tradeoff"
        ? {
            wrap: "border-violet-200 bg-violet-50/75 text-violet-950",
            pill: "bg-violet-800 text-white",
            label: "⚖️ Trade-off Explícito · Pareto",
          }
        : {
            wrap: "border-amber-200 bg-amber-50/75 text-amber-950",
            pill: "bg-amber-800 text-white",
            label: "🛡️ Viabilidad Restringida",
          };
  return (
    <div className={`flex flex-wrap items-center gap-1.5 rounded-lg border px-2.5 py-1 text-[10px] ${cfg.wrap}`}>
      <span className={`rounded-full px-2 py-0.5 text-[9.5px] font-extrabold ${cfg.pill}`}>
        {cfg.label}
      </span>
      <span className="font-semibold">{summaryEs}</span>
    </div>
  );
}

interface AdrTolerabilityClustersCardProps {
  profile?: AdrTolerabilityClusterProfile | null;
}

/** 7-Cluster Additive Mechanistic RAM & Tolerability Panel (100% offline catalog · ZERO raw FAERS totals). */
export function AdrTolerabilityClustersCard({ profile }: AdrTolerabilityClustersCardProps) {
  if (!profile || !profile.clusters?.length) return null;
  return (
    <div className="rounded-xl border border-teal-200 bg-teal-50/40 p-2.5 text-[10.5px]">
      <div className="flex flex-wrap items-center justify-between gap-1.5">
        <span className="font-extrabold text-teal-950">
          🛡️ 7 Clústeres Aditivos de Tolerabilidad / RAM (mecanístico · sin sesgo de volumen FAERS)
        </span>
        <span className="rounded-full bg-white px-2 py-0.5 text-[9.5px] font-bold text-teal-900 ring-1 ring-teal-200">
          {profile.overall_tolerability_band_es}
        </span>
      </div>
      <div className="mt-2 grid grid-cols-1 gap-1.5 sm:grid-cols-2 lg:grid-cols-4">
        {profile.clusters.map((cl) => {
          const tone =
            cl.band === "elevado"
              ? "border-rose-300 bg-rose-50 text-rose-950"
              : cl.band === "moderado"
                ? "border-amber-300 bg-amber-50 text-amber-950"
                : "border-slate-200 bg-white text-slate-700";
          return (
            <div key={cl.cluster_id} className={`rounded-lg border px-2 py-1 ${tone}`}>
              <div className="flex items-center justify-between gap-1">
                <span className="font-extrabold text-[10px] leading-tight">{cl.label_es}</span>
                <span className="rounded bg-white/80 px-1 py-0.5 text-[9px] font-black uppercase">
                  {cl.band}
                </span>
              </div>
              {cl.contributing_drugs_es.length > 0 && (
                <div className="mt-0.5 text-[9.5px] opacity-85 truncate">
                  {cl.contributing_drugs_es.join(", ")}
                </div>
              )}
            </div>
          );
        })}
      </div>
      {profile.regulatory_flags_es.length > 0 && (
        <div className="mt-1.5 text-[9.5px] font-semibold text-teal-900">
          Señales regulatorias: {profile.regulatory_flags_es.join(" · ")}
        </div>
      )}
    </div>
  );
}

interface TransitionPkProtocolBadgeProps {
  protocol?: TransitionPkProtocol | null;
  compact?: boolean;
}

/** Automatic SmPC/FDA SPL §12.3 PK Transition, Washout & Steady-State Card (No-SaMD · 0% PHI). */
export function TransitionPkProtocolBadge({
  protocol,
  compact = false,
}: TransitionPkProtocolBadgeProps) {
  if (!protocol) return null;
  return (
    <div
      className={`rounded-lg border border-cyan-300 bg-cyan-50/75 text-cyan-950 ${
        compact ? "px-2 py-1 text-[10px]" : "px-2.5 py-1.5 text-[10.5px]"
      } space-y-0.5`}
    >
      <div className="flex flex-wrap items-center gap-1.5 font-extrabold text-cyan-950">
        <Clock className="h-3 w-3 shrink-0 text-cyan-800" aria-hidden="true" />
        <span>Guardia PK de Transición: {protocol.headline_es}</span>
        {protocol.washout_driver_label_es && (
          <span className="rounded-full bg-white/85 px-1.5 py-0.5 text-[9px] font-bold text-cyan-900 ring-1 ring-cyan-300">
            {protocol.washout_driver_label_es}
          </span>
        )}
      </div>
      {protocol.washout_window_es && (
        <div>
          <strong>Lavado / transición:</strong> {protocol.washout_window_es}
        </div>
      )}
      {protocol.steady_state_recheck_es && (
        <div>
          <strong>Estado estacionario:</strong> {protocol.steady_state_recheck_es}
        </div>
      )}
      {protocol.accumulation_caution_es && (
        <div className="font-semibold text-amber-950">
          ⚠️ {protocol.accumulation_caution_es}
        </div>
      )}
      {protocol.agility_note_es && (
        <div className="text-cyan-900">
          <strong>Cinética en agudos:</strong> {protocol.agility_note_es}
        </div>
      )}
      {protocol.source_citation_es && !compact && (
        <div className="text-[9.5px] opacity-80">Fuente: {protocol.source_citation_es}</div>
      )}
    </div>
  );
}

interface BapOptionBadgesProps {
  isBapRecommended?: boolean;
  evidencePyramidLevel?: EvidencePyramidLevel;
  bapEvidenceWeightLabelEs?: string;
  bapViabilityBandEs?: string;
}

/** Transparent No-SaMD badges shown on every optimizer option card (Guided Flow + Per-Drug). */
export function BapOptionBadges({
  isBapRecommended,
  evidencePyramidLevel,
  bapEvidenceWeightLabelEs,
  bapViabilityBandEs,
}: BapOptionBadgesProps) {
  const tier = getBapPyramidTierMeta(evidencePyramidLevel);
  return (
    <>
      {isBapRecommended && (
        <span
          className="inline-flex items-center gap-1 rounded-full bg-indigo-900 px-2 py-0.5 text-[10px] font-extrabold text-amber-200 ring-1 ring-amber-300/60 shadow-2xs"
          title={
            bapViabilityBandEs
              ? `Opción priorizada por ecuación Bellman–Aubin–Pascal (BAP): ${bapViabilityBandEs}`
              : "Opción priorizada por ecuación Bellman–Aubin–Pascal (BAP)"
          }
        >
          <Star className="h-2.5 w-2.5 fill-amber-300 text-amber-300" aria-hidden="true" />
          Recomendada BAP
        </span>
      )}
      {evidencePyramidLevel && (
        <span
          className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[9.5px] font-extrabold ring-1 ${tier.pillClass}`}
          title={bapEvidenceWeightLabelEs || `${tier.fullTitleEs} — ${tier.weightBandEs}`}
        >
          <Triangle className="h-2.5 w-2.5 fill-current" aria-hidden="true" />
          {tier.shortTitleEs}
        </span>
      )}
    </>
  );
}

interface RiskProfileDeltaStripProps {
  delta?: ClinicalRiskProfileDelta | null;
  compact?: boolean;
}

/** Explicit 4-dimension clinical risk breakdown (D1-D4 · No-SaMD) replacing opaque '-% riesgo'. */
export function RiskProfileDeltaStrip({ delta, compact = false }: RiskProfileDeltaStripProps) {
  if (!delta) return null;

  const d1Drop = delta.d1_acute_before - delta.d1_acute_after;
  const d1Tone =
    d1Drop > 0
      ? "bg-emerald-50 text-emerald-950 ring-emerald-300"
      : d1Drop < 0
        ? "bg-rose-50 text-rose-950 ring-rose-300"
        : "bg-slate-50 text-slate-800 ring-slate-200";

  const d2Tone =
    delta.d2_organ_status === "relieved"
      ? "bg-emerald-50 text-emerald-950 ring-emerald-300"
      : delta.d2_organ_status === "tradeoff_caution"
        ? "bg-amber-50 text-amber-950 ring-amber-300"
        : delta.d2_organ_status === "worsened_vulnerable"
          ? "bg-rose-50 text-rose-950 ring-rose-300"
          : "bg-slate-50 text-slate-700 ring-slate-200";

  const d3Tone =
    delta.d3_coverage_status === "preserved_or_restored"
      ? "bg-teal-50 text-teal-950 ring-teal-300"
      : delta.d3_coverage_status === "needs_protocol_adjustment"
        ? "bg-amber-50 text-amber-950 ring-amber-300"
        : "bg-rose-50 text-rose-950 ring-rose-300";

  const d4Tone =
    delta.d4_chronic_status === "reduced"
      ? "bg-emerald-50 text-emerald-950 ring-emerald-300"
      : delta.d4_chronic_status === "increased"
        ? "bg-amber-50 text-amber-950 ring-amber-300"
        : "bg-slate-50 text-slate-700 ring-slate-200";

  return (
    <div
      className={`flex flex-wrap items-center gap-1 ${compact ? "pt-0.5" : "pt-1"}`}
      title={`Desglose explícito de riesgo (D1 Agudo · D2 Órganos · D3 Cobertura · D4 Crónico): ${delta.headline_es}`}
    >
      <span className={`rounded-md px-1.5 py-0.5 text-[9.5px] font-bold ring-1 ${d1Tone}`}>
        <strong>D1</strong> {delta.d1_summary_es}
      </span>
      <span className={`rounded-md px-1.5 py-0.5 text-[9.5px] font-bold ring-1 ${d2Tone}`}>
        <strong>D2</strong> {delta.d2_summary_es}
      </span>
      <span className={`rounded-md px-1.5 py-0.5 text-[9.5px] font-bold ring-1 ${d3Tone}`}>
        <strong>D3</strong> {delta.d3_summary_es}
      </span>
      <span className={`rounded-md px-1.5 py-0.5 text-[9.5px] font-bold ring-1 ${d4Tone}`}>
        <strong>D4</strong> {delta.d4_summary_es}
      </span>
    </div>
  );
}

interface ViableUniverseDrawerProps {
  problemId: string;
  universe: ProblemUniverseView;
  selectedOptionId?: string | null;
  expanded: boolean;
  onToggleExpand: () => void;
  onSelectOption: (optionId: string) => void;
  onCrossOutDrug: (innEn: string, displayEs: string) => void;
  onRestoreDrug: (innEn: string) => void;
}

/** Expandable full viable universe drawer with 1-click stock deselection (0 ms client re-crowning). */
export function ViableUniverseDrawer({
  problemId,
  universe,
  selectedOptionId,
  expanded,
  onToggleExpand,
  onSelectOption,
  onCrossOutDrug,
  onRestoreDrug,
}: ViableUniverseDrawerProps) {
  const hasExtra = universe.overflowAvailable.length > 0;
  const hasCrossed = universe.crossedOutOptions.length > 0;
  const hasAnySwaps = universe.allOptions.some(
    (o) => (o.action_type === "switch_drug" || o.action_type === "add_enabler") && o.replacement_drug_inn_en,
  );
  if (!hasExtra && !hasCrossed && (!hasAnySwaps || universe.allOptions.length <= 2)) {
    return null;
  }

  const availableAll = [...universe.primaryVisible, ...universe.overflowAvailable];
  const buckets = groupUniverseOptions(availableAll);

  const renderRow = (opt: ProblemResolutionOption) => {
    const tier = getBapPyramidTierMeta(opt.evidence_pyramid_level);
    const isPicked = selectedOptionId === opt.option_id;
    const isEffectiveWinner = universe.effectiveBapWinnerId === opt.option_id;
    const canCrossOut =
      (opt.action_type === "switch_drug" || opt.action_type === "add_enabler") &&
      Boolean(opt.replacement_drug_inn_en);

    return (
      <div
        key={`uni:${problemId}:${opt.option_id}`}
        className={`flex flex-wrap items-center justify-between gap-2 rounded-lg border px-2.5 py-1.5 text-[10.5px] ${
          isPicked
            ? "border-indigo-400 bg-indigo-50/75"
            : "border-slate-200 bg-white hover:border-indigo-200"
        }`}
      >
        <div className="min-w-0 flex-1 space-y-0.5">
          <div className="flex flex-wrap items-center gap-1">
            {isEffectiveWinner && (
              <span className="inline-flex items-center gap-0.5 rounded-full bg-indigo-900 px-1.5 py-0.5 text-[9px] font-extrabold text-amber-200">
                <Star className="h-2.5 w-2.5 fill-amber-300 text-amber-300" aria-hidden="true" />
                BAP #1
              </span>
            )}
            <span className={`rounded-full px-1.5 py-0.5 text-[9px] font-extrabold ring-1 ${tier.pillClass}`}>
              Nivel {tier.roman}
            </span>
            <span className="font-extrabold text-slate-900">{opt.title_es}</span>
          </div>
          {opt.risk_profile_delta && (
            <div className="text-[9.5px] text-slate-600">{opt.risk_profile_delta.headline_es}</div>
          )}
        </div>
        <div className="flex items-center gap-1 shrink-0">
          <button
            type="button"
            onClick={() => onSelectOption(opt.option_id)}
            className={`rounded-md px-2 py-1 text-[10px] font-extrabold transition ${
              isPicked
                ? "bg-indigo-800 text-white"
                : "bg-indigo-50 text-indigo-900 ring-1 ring-indigo-200 hover:bg-indigo-100"
            }`}
          >
            {isPicked ? "✓ Elegida" : "Elegir"}
          </button>
          {canCrossOut && (
            <button
              type="button"
              onClick={() =>
                onCrossOutDrug(
                  opt.replacement_drug_inn_en!,
                  opt.replacement_drug_es || opt.replacement_drug_inn_en!,
                )
              }
              title="Tachar al instante (sin recargar toda la pantalla) si este medicamento no está disponible en tu centro"
              className="inline-flex items-center gap-1 rounded-md bg-white px-2 py-1 text-[10px] font-extrabold text-amber-900 ring-1 ring-amber-300 hover:bg-amber-100"
            >
              <Ban className="h-3 w-3" aria-hidden="true" />
              No hay aquí
            </button>
          )}
        </div>
      </div>
    );
  };

  return (
    <div className="rounded-xl border border-indigo-200/80 bg-indigo-50/35 px-3 py-2 text-[11px]">
      <button
        type="button"
        onClick={onToggleExpand}
        className="flex w-full items-center justify-between gap-2 text-left font-extrabold text-indigo-950 hover:text-indigo-800"
      >
        <span className="inline-flex flex-wrap items-center gap-1.5">
          <ListFilter className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
          <span>
            Universo completo viable ({universe.allAvailableCount} disponibles
            {hasExtra ? `, +${universe.overflowAvailable.length} adicionales` : ""}
            {hasCrossed ? ` · ${universe.crossedOutOptions.length} sin stock aquí` : ""})
          </span>
          <span className="rounded-full bg-white px-2 py-0.5 text-[9.5px] font-bold text-indigo-800 ring-1 ring-indigo-200">
            Tachar sin stock en 1 clic · 0 ms
          </span>
        </span>
        {expanded ? (
          <ChevronUp className="h-4 w-4 shrink-0 text-indigo-700" aria-hidden="true" />
        ) : (
          <ChevronDown className="h-4 w-4 shrink-0 text-indigo-700" aria-hidden="true" />
        )}
      </button>

      {expanded && (
        <div className="mt-2.5 space-y-2.5 border-t border-indigo-200/70 pt-2">
          {buckets.mbeDirect.length > 0 && (
            <div className="space-y-1">
              <div className="text-[9.5px] font-extrabold uppercase tracking-wide text-emerald-900">
                Sustitutos MBE directos · Niveles I–II ({buckets.mbeDirect.length})
              </div>
              {buckets.mbeDirect.map(renderRow)}
            </div>
          )}

          {buckets.mechanistic.length > 0 && (
            <div className="space-y-1">
              <div className="text-[9.5px] font-extrabold uppercase tracking-wide text-sky-900">
                Alternativas mecanísticas / puente · Nivel III ({buckets.mechanistic.length})
              </div>
              {buckets.mechanistic.map(renderRow)}
            </div>
          )}

          {buckets.nonSwap.length > 0 && (
            <div className="space-y-1">
              <div className="text-[9.5px] font-extrabold uppercase tracking-wide text-slate-700">
                Sin cambiar principio activo / vigilancia ({buckets.nonSwap.length})
              </div>
              {buckets.nonSwap.map(renderRow)}
            </div>
          )}

          {hasCrossed && (
            <div className="space-y-1 border-t border-amber-200 pt-2">
              <div className="text-[9.5px] font-extrabold uppercase tracking-wide text-amber-900">
                Tachadas por falta de stock ({universe.crossedOutOptions.length})
              </div>
              {universe.crossedOutOptions.map((opt) => (
                <div
                  key={`uni-x:${problemId}:${opt.option_id}`}
                  className="flex items-center justify-between gap-2 rounded-lg border border-amber-200 bg-amber-50/60 px-2.5 py-1 text-[10.5px] text-slate-600"
                >
                  <span className="line-through">{opt.title_es}</span>
                  {opt.replacement_drug_inn_en && (
                    <button
                      type="button"
                      onClick={() => onRestoreDrug(opt.replacement_drug_inn_en!)}
                      className="inline-flex items-center gap-1 rounded-md bg-white px-2 py-0.5 text-[10px] font-extrabold text-amber-950 ring-1 ring-amber-300 hover:bg-amber-100"
                    >
                      <RotateCcw className="h-3 w-3" aria-hidden="true" />
                      Restaurar
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

interface BapEvidencePyramidCardProps {
  counts?: Record<string, number> | null;
  summaryEs?: string;
  compact?: boolean;
}

/** Visual 4-Level Evidence Pyramid of the Conflict Graph in parallel with EBM hierarchy (No-SaMD · 0 % PHI). */
export function BapEvidencePyramidCard({
  counts,
  summaryEs,
  compact = false,
}: BapEvidencePyramidCardProps) {
  const [mathOpen, setMathOpen] = useState(false);

  return (
    <div
      className={`rounded-xl border border-indigo-200 bg-gradient-to-b from-indigo-50/55 via-white to-slate-50/70 ${
        compact ? "p-2.5" : "p-3.5"
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <span className="inline-flex h-6 w-6 items-center justify-center rounded-lg bg-indigo-900 text-amber-200">
            <Triangle className="h-3.5 w-3.5 fill-amber-200/30" aria-hidden="true" />
          </span>
          <div>
            <div className="text-[11.5px] font-extrabold text-indigo-950">
              Pirámide de Evidencia del Grafo · Ecuación BAP (Bellman–Aubin–Pascal)
            </div>
            {!compact && (
              <p className="text-[10px] text-slate-600">
                Paralelo a la pirámide de Medicina Basada en la Evidencia (MBE): mayor peso epistémico en la cúspide, menor incertidumbre.
              </p>
            )}
          </div>
        </div>
        <button
          type="button"
          onClick={() => setMathOpen((v) => !v)}
          className="rounded-lg border border-indigo-200 bg-white px-2 py-1 text-[10px] font-bold text-indigo-900 hover:bg-indigo-50"
        >
          {mathOpen ? "Ocultar lógica BAP" : "¿Cómo pesa BAP?"}
        </button>
      </div>

      {/* Stepped visual pyramid (Apex Nivel I -> Base Nivel IV) */}
      <div className={`mt-2.5 flex flex-col items-center ${compact ? "gap-1" : "gap-1.5"}`}>
        {BAP_PYRAMID_TIERS.map((tier) => {
          const stepCount = counts?.[tier.level] ?? 0;
          const isActive = stepCount > 0;
          return (
            <div
              key={tier.level}
              className={`${tier.widthClass} rounded-lg border px-2.5 ${
                compact ? "py-1" : "py-1.5"
              } transition ${tier.barClass} ${
                isActive ? "ring-2 ring-indigo-500/45 shadow-2xs" : "opacity-90"
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-1.5">
                <div className="flex items-center gap-1.5 min-w-0">
                  <span className="inline-flex h-4.5 min-w-[20px] items-center justify-center rounded bg-white/80 px-1 text-[9.5px] font-black shadow-2xs">
                    {tier.roman}
                  </span>
                  <span className="text-[10.5px] font-extrabold truncate">
                    {compact ? tier.shortTitleEs : tier.fullTitleEs}
                  </span>
                </div>
                <div className="flex items-center gap-1.5 shrink-0">
                  <span className="rounded-full bg-white/75 px-1.5 py-0.5 text-[9px] font-bold">
                    {tier.weightBandEs}
                  </span>
                  {counts && (
                    <span
                      className={`rounded-full px-1.5 py-0.5 text-[9.5px] font-extrabold ${
                        isActive ? "bg-indigo-900 text-amber-200" : "bg-white/60 text-slate-500"
                      }`}
                    >
                      {stepCount} {stepCount === 1 ? "paso" : "pasos"}
                    </span>
                  )}
                </div>
              </div>
              {!compact && (
                <p className="mt-0.5 text-[10px] leading-snug opacity-90">
                  {tier.clinicalMeaningEs}
                </p>
              )}
            </div>
          );
        })}
      </div>

      {summaryEs && (
        <p className="mt-2 text-[10px] font-semibold text-indigo-950/90">
          {summaryEs}
        </p>
      )}

      {mathOpen && (
        <div className="mt-2 rounded-lg border border-indigo-200 bg-white p-2.5 text-[10.5px] leading-relaxed text-slate-700 space-y-1.5">
          <p className="font-extrabold text-indigo-950">
            Cómo decide la proyección BAP-Rx (Bellman–Aubin–Pascal):
          </p>
          <ol className="list-decimal space-y-1 pl-4">
            <li>
              <strong>Barrera de Viabilidad de Aubin (Puertas G1–G5):</strong> Ninguna opción con contraindicación orgánica, alergia, duplicidad o abandono de patología puede compensarse matemáticamente; queda fuera del conjunto viable.
            </li>
            <li>
              <strong>Variable de Peso Epistémico (Pirámide Niveles I–IV):</strong> Cada opción recibe un peso epistémico y banda de incertidumbre según su nivel en la pirámide. Ante igual reducción de choques, <strong>Nivel I (MBE directa)</strong> supera estrictamente a <strong>Nivel III (Puente mecanístico)</strong> y <strong>Nivel IV (Vigilancia)</strong>.
            </li>
            <li>
              <strong>Operador Credal Pascaliano (★ Recomendada BAP):</strong> Evalúa la incertidumbre de forma asimétrica (aversión al riesgo no documentado) y corona la alternativa más segura y con mayor respaldo verificable. La decisión final siempre corresponde al clínico tratante (No-SaMD).
            </li>
          </ol>
        </div>
      )}
    </div>
  );
}

interface GraphOptimizerTutorialModalProps {
  open: boolean;
  onClose: (dontShowAgain: boolean) => void;
  pyramidCounts?: Record<string, number> | null;
}

const TUTORIAL_STEPS = [
  {
    id: "graph_hubs",
    badge: "Paso 1 de 4 · Topología del Grafo",
    title: "Cómo leer el Grafo de Conflictos y detectar el Nodo Hub",
    icon: GitBranch,
    bullets: [
      {
        lead: "Nodos y aristas de choque:",
        body: "Cada medicamento activo aparece conectado con los otros fármacos o con estados clínicos vulnerables (renal, hepático, QTc, sonda, PGx) con los que colisiona.",
      },
      {
        lead: "Nodo Hub prioritario:",
        body: "Es el fármaco que concentra más choques simultáneos. Atender primero el Hub suele ser el cambio de menor disrupción en todo el esquema.",
      },
      {
        lead: "Anclas protegidas (candado):",
        body: "Terapias críticas (trasplante, anticoagulación en válvula mecánica, antiepilépticos, VIH, oncología) quedan protegidas: el motor busca primero ajustar al acompañante.",
      },
    ],
    tip: "Consejo de uso: en pacientes con 10–30 fármacos, empieza siempre por los nodos Hub resaltados en el Paso 1 o activa el lente «Triage Urgencias».",
  },
  {
    id: "cascade_triage",
    badge: "Paso 2 de 4 · Efecto Cascada",
    title: "Aprovecha el Efecto Cascada (⚡) y el filtro rápido de guardia",
    icon: Zap,
    bullets: [
      {
        lead: "1 cambio limpia múltiples problemas:",
        body: "Las opciones marcadas con «⚡ Limpia +N problema(s) más» resuelven de golpe varios choques en cascada sin obligarte a editar cada par uno por uno.",
      },
      {
        lead: "Triage Urgencias vs Conciliación completa:",
        body: "Usa «Triage Urgencias» en guardia o UCI para resolver primero los choques críticos/mayores en <90 segundos, o «Conciliación completa» en consultorio.",
      },
      {
        lead: "Contexto clínico y petitorio local:",
        body: "El botón «Contexto / Excluir» te permite declarar condiciones clave (ej. H. pylori, IC-FEr, válvula mecánica) o marcar fármacos sin stock en tu centro.",
      },
    ],
    tip: "Si un medicamento aparece sin alternativa en su misma clase, el motor activa automáticamente el Rescate por Guía MBE (otra línea terapéutica o habilitador).",
  },
  {
    id: "bap_pyramid",
    badge: "Paso 3 de 4 · Pirámide de Evidencia BAP",
    title: "Qué significa «★ Recomendada BAP» y los Niveles I a IV",
    icon: Triangle,
    bullets: [],
    tip: "BAP prioriza siempre la opción viable con mayor respaldo MBE y menor incertidumbre epistémica. Puedes cambiar cualquier selección libremente: el verificador en vivo recalcula todo al instante.",
  },
  {
    id: "apply_reanalyze",
    badge: "Paso 4 de 4 · Cierre Seguro",
    title: "Verifica choques cruzados, aplica al Plan y re-analiza en 1 clic",
    icon: ShieldCheck,
    bullets: [
      {
        lead: "Verificación conjunta en vivo:",
        body: "Al seleccionar opciones en los problemas 1..N, el motor simula el esquema completo resultante para asegurar 0 choques nuevos entre reemplazos.",
      },
      {
        lead: "Umbrales de vigilancia explícitos:",
        body: "Si un conflicto involucra un fármaco ancla irreducible (Nivel IV), verás los paraclínicos y umbrales concretos de seguimiento en la vista previa consolidada.",
      },
      {
        lead: "Traslado limpio a Posología y HCE:",
        body: "Pulsa «Aplicar y Re-analizar todos» para trasladar los cambios al esquema y horario, siempre con botón «Deshacer» en 1 clic si deseas volver al esquema original.",
      },
    ],
    tip: "Puedes reabrir esta guía y la Pirámide BAP en cualquier momento desde el botón «? Guía del Grafo y BAP» en la barra superior.",
  },
] as const;

/** Interactive 4-step Graph & BAP Evidence Pyramid tutorial (auto-opens once, skippable in 1 click for emergencies). */
export function GraphOptimizerTutorialModal({
  open,
  onClose,
  pyramidCounts,
}: GraphOptimizerTutorialModalProps) {
  const [stepIdx, setStepIdx] = useState(0);
  const [dontShowAgain, setDontShowAgain] = useState(true);

  if (!open) return null;

  const step = TUTORIAL_STEPS[stepIdx] ?? TUTORIAL_STEPS[0];
  const Icon = step.icon;
  const isFirst = stepIdx === 0;
  const isLast = stepIdx === TUTORIAL_STEPS.length - 1;

  return (
    <div
      className="fixed inset-0 z-[70] flex items-center justify-center bg-slate-950/70 p-3 backdrop-blur-xs sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="graph-tutorial-title"
    >
      <div className="flex max-h-[92vh] w-full max-w-2xl flex-col overflow-hidden rounded-2xl border border-indigo-200 bg-white shadow-2xl">
        {/* Top bar */}
        <div className="flex items-start justify-between gap-3 bg-gradient-to-r from-indigo-950 via-indigo-900 to-teal-900 px-5 py-3.5 text-white">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1 rounded-full bg-amber-400/20 px-2.5 py-0.5 text-[10.5px] font-extrabold text-amber-200 ring-1 ring-amber-300/40">
                <BookOpen className="h-3 w-3" aria-hidden="true" />
                Guía Rápida · Grafo y Pirámide BAP
              </span>
              <span className="rounded-full bg-white/15 px-2 py-0.5 text-[10px] font-bold text-indigo-100">
                {step.badge}
              </span>
            </div>
            <h3 id="graph-tutorial-title" className="text-sm font-extrabold sm:text-base">
              {step.title}
            </h3>
          </div>
          <button
            type="button"
            onClick={() => onClose(dontShowAgain)}
            className="inline-flex shrink-0 items-center gap-1 rounded-xl bg-white/15 px-2.5 py-1.5 text-[11px] font-bold text-white transition hover:bg-white/25"
            aria-label="Omitir tutorial y entrar directo"
          >
            Omitir
            <X className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </div>

        {/* Step progress pills */}
        <div className="flex items-center gap-1.5 border-b border-slate-100 bg-slate-50 px-5 py-2">
          {TUTORIAL_STEPS.map((st, idx) => (
            <button
              key={st.id}
              type="button"
              onClick={() => setStepIdx(idx)}
              className={`flex-1 rounded-full py-1 text-[10.5px] font-extrabold transition ${
                idx === stepIdx
                  ? "bg-indigo-900 text-white shadow-2xs"
                  : idx < stepIdx
                    ? "bg-emerald-100 text-emerald-900 hover:bg-emerald-200"
                    : "bg-slate-200/80 text-slate-600 hover:bg-slate-200"
              }`}
            >
              {idx + 1}. {idx === 0 ? "Grafo y Hub" : idx === 1 ? "Cascada ⚡" : idx === 2 ? "Pirámide BAP" : "Aplicar"}
            </button>
          ))}
        </div>

        {/* Body */}
        <div className="flex-1 space-y-3 overflow-y-auto px-5 py-4">
          {step.id === "bap_pyramid" ? (
            <div className="space-y-3">
              <div className="flex items-center gap-2 rounded-xl border border-indigo-200 bg-indigo-50/70 px-3 py-2 text-xs text-indigo-950">
                <Sparkles className="h-4 w-4 shrink-0 text-indigo-700" aria-hidden="true" />
                <span>
                  El distintivo <strong>★ Recomendada BAP</strong> señala la opción viable con mejor balance entre eliminación de choques y <strong>peso epistémico en la pirámide</strong>.
                </span>
              </div>
              <BapEvidencePyramidCard counts={pyramidCounts} />
            </div>
          ) : (
            <div className="space-y-2.5">
              <div className="flex items-center gap-2 text-xs font-bold text-indigo-900">
                <span className="inline-flex h-8 w-8 items-center justify-center rounded-xl bg-indigo-100 text-indigo-800">
                  <Icon className="h-4 w-4" aria-hidden="true" />
                </span>
                <span>Claves prácticas para sacarle máximo provecho en consulta o guardia:</span>
              </div>
              <ul className="space-y-2">
                {step.bullets.map((b) => (
                  <li
                    key={b.lead}
                    className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50/70 p-3 text-xs leading-relaxed text-slate-700"
                  >
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
                    <span>
                      <strong className="text-slate-950">{b.lead}</strong> {b.body}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex items-start gap-2 rounded-xl border border-teal-200 bg-teal-50/70 px-3 py-2.5 text-[11px] font-medium text-teal-950">
            <Layers className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
            <span>{step.tip}</span>
          </div>
        </div>

        {/* Footer */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 bg-slate-50 px-5 py-3">
          <label className="inline-flex cursor-pointer items-center gap-2 text-[11px] font-semibold text-slate-700">
            <input
              type="checkbox"
              checked={dontShowAgain}
              onChange={(e) => setDontShowAgain(e.target.checked)}
              className="h-3.5 w-3.5 rounded border-slate-300 text-indigo-800 focus:ring-indigo-500"
            />
            No abrir automáticamente la próxima vez
          </label>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => onClose(dontShowAgain)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              Omitir (entrar directo)
            </button>
            {!isFirst && (
              <button
                type="button"
                onClick={() => setStepIdx((i) => Math.max(0, i - 1))}
                className="inline-flex items-center gap-1 rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-2 text-xs font-bold text-indigo-900 hover:bg-indigo-100"
              >
                <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
                Anterior
              </button>
            )}
            {!isLast ? (
              <button
                type="button"
                onClick={() => setStepIdx((i) => Math.min(TUTORIAL_STEPS.length - 1, i + 1))}
                className="inline-flex items-center gap-1 rounded-xl bg-indigo-900 px-3.5 py-2 text-xs font-extrabold text-white shadow-xs hover:bg-indigo-950"
              >
                Siguiente
                <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            ) : (
              <button
                type="button"
                onClick={() => onClose(dontShowAgain)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-teal-800 px-4 py-2 text-xs font-extrabold text-white shadow-xs hover:bg-teal-900"
              >
                <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                Entrar al Optimizador
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
