"use client";

import { useState } from "react";
import {
  BookOpen,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  GitBranch,
  Layers,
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
import type { EvidencePyramidLevel } from "@/lib/types";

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
