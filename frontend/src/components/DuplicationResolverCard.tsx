"use client";

import { useState } from "react";
import {
  AlertOctagon,
  Award,
  BookOpenCheck,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Landmark,
  RefreshCw,
  Scale,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  XCircle,
} from "lucide-react";
import type {
  AgreedDrugPosology,
  AgreedPlanDecision,
  DuplicateIngredientAlert,
  DuplicateResolutionCandidate,
} from "@/lib/types";

interface DuplicationResolverCardProps {
  duplicateAlerts: DuplicateIngredientAlert[];
  countryNameEs: string;
  currentPosologies: AgreedDrugPosology[];
  currentDecisions: AgreedPlanDecision[];
  onResolveSameClass: (params: {
    dup: DuplicateIngredientAlert;
    keepCandidate: DuplicateResolutionCandidate;
    stopCandidates: DuplicateResolutionCandidate[];
  }) => void;
  onConfirmExactReconciliation: (dup: DuplicateIngredientAlert) => void;
  onReanalyzeWithoutDuplicates?: (params: {
    keepNameEs: string;
    removeQueries: string[];
    dup: DuplicateIngredientAlert;
  }) => void;
}

/** Check whether a same-class duplication has already been resolved in Step 2 Posologies (<= 1 active drug). */
export function getDuplicationResolutionState(
  dup: DuplicateIngredientAlert,
  currentPosologies: AgreedDrugPosology[],
  currentDecisions: AgreedPlanDecision[],
): {
  isResolved: boolean;
  keptInnEn: string | null;
  stoppedInnsEn: string[];
} {
  if (dup.duplication_kind !== "same_class" || !dup.involved_inns_en || dup.involved_inns_en.length < 2) {
    const exactId = `dup_exact_${dup.inn_en.toLowerCase()}`;
    const confirmed = currentDecisions.some((d) => d.option_id === exactId);
    return { isResolved: confirmed, keptInnEn: confirmed ? dup.inn_en : null, stoppedInnsEn: [] };
  }

  const posByInn = new Map(currentPosologies.map((p) => [p.drug_inn_en.toLowerCase(), p]));
  const activeInClass: string[] = [];
  const stoppedInClass: string[] = [];

  for (const inn of dup.involved_inns_en) {
    const row = posByInn.get(inn.toLowerCase());
    if (row && (row.status === "stop" || row.status === "pause")) {
      stoppedInClass.push(inn);
    } else {
      activeInClass.push(inn);
    }
  }

  return {
    isResolved: activeInClass.length <= 1,
    keptInnEn: activeInClass.length === 1 ? activeInClass[0] : null,
    stoppedInnsEn: stoppedInClass,
  };
}

export function DuplicationResolverCard({
  duplicateAlerts,
  countryNameEs,
  currentPosologies,
  currentDecisions,
  onResolveSameClass,
  onConfirmExactReconciliation,
  onReanalyzeWithoutDuplicates,
}: DuplicationResolverCardProps) {
  const [expandedByKey, setExpandedByKey] = useState<Record<string, boolean>>({});

  if (!duplicateAlerts || duplicateAlerts.length === 0) return null;

  const majorOrSameClass = duplicateAlerts.filter(
    (d) => d.severity === "major" || d.duplication_kind === "same_class",
  );
  if (majorOrSameClass.length === 0) return null;

  return (
    <div className="space-y-3" data-testid="duplication-resolver-section">
      {majorOrSameClass.map((dup, idx) => {
        const key = `${dup.class_id || dup.inn_en}_${idx}`;
        const state = getDuplicationResolutionState(dup, currentPosologies, currentDecisions);
        // Open by default when unresolved; collapsible once resolved
        const isOpen = expandedByKey[key] ?? !state.isResolved;
        const candidates = dup.head_to_head_candidates || [];
        const isSameClass = dup.duplication_kind === "same_class" && candidates.length >= 2;
        const keptCandidate = state.keptInnEn
          ? candidates.find((c) => c.inn_en.toLowerCase() === state.keptInnEn?.toLowerCase()) || null
          : null;
        const stoppedCandidates = candidates.filter((c) =>
          state.stoppedInnsEn.includes(c.inn_en),
        );

        return (
          <div
            key={key}
            className={`rounded-2xl border-2 p-4 shadow-xs transition ${
              state.isResolved
                ? "border-emerald-300 bg-emerald-50/70"
                : "border-rose-400 bg-rose-50/85"
            }`}
          >
            {/* Header Strip */}
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-1.5">
                  {state.isResolved ? (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-800 px-2.5 py-0.5 text-[10px] font-extrabold text-white">
                      <CheckCircle2 className="h-3 w-3 text-emerald-200" aria-hidden="true" />
                      DUPLICIDAD RESUELTA EN EL PLAN
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-full bg-rose-700 px-2.5 py-0.5 text-[10px] font-extrabold text-white">
                      <AlertOctagon className="h-3 w-3 text-amber-200" aria-hidden="true" />
                      ACCIÓN OBLIGATORIA · NO DEJAR DUPLICADO ACTIVO
                    </span>
                  )}
                  <span className="inline-flex items-center gap-1 rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-slate-800 ring-1 ring-slate-300">
                    <Scale className="h-3 w-3 text-indigo-700" aria-hidden="true" />
                    Comparador Cabeza-a-Cabeza (Guías + {countryNameEs})
                  </span>
                </div>

                <h3
                  className={`text-sm font-extrabold ${
                    state.isResolved ? "text-emerald-950" : "text-rose-950"
                  }`}
                >
                  {dup.title_es}
                </h3>

                {state.isResolved && isSameClass && keptCandidate ? (
                  <p className="text-xs font-semibold text-emerald-900">
                    Decisión aplicada en Posología y Pastillero:{" "}
                    <strong>mantener solo {keptCandidate.inn_es}</strong> ·{" "}
                    <span className="text-rose-800">
                      suspender {stoppedCandidates.map((c) => c.inn_es).join(" y ")}
                    </span>
                    .
                  </p>
                ) : (
                  <p className="text-xs leading-relaxed text-slate-800">
                    {dup.resolution_summary_es || dup.clinical_detail_es}
                  </p>
                )}
              </div>

              <button
                type="button"
                onClick={() =>
                  setExpandedByKey((prev) => ({ ...prev, [key]: !isOpen }))
                }
                className="inline-flex min-h-[32px] items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-[11px] font-bold text-slate-800 ring-1 ring-slate-300 transition hover:bg-slate-50"
              >
                {isOpen ? (
                  <>
                    <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
                    Ocultar comparativa
                  </>
                ) : (
                  <>
                    <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
                    {state.isResolved ? "Cambiar elección / ver comparativa" : "Abrir comparador"}
                  </>
                )}
              </button>
            </div>

            {/* Quick Re-analyze strip once resolved */}
            {state.isResolved &&
              isSameClass &&
              keptCandidate &&
              stoppedCandidates.length > 0 &&
              onReanalyzeWithoutDuplicates && (
                <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-white/90 px-3 py-2 text-xs">
                  <span className="text-slate-700">
                    ¿Quieres también retirar{" "}
                    <strong>{stoppedCandidates.map((c) => c.inn_es).join(", ")}</strong> del análisis
                    activo para recalcular todo el caso sin el duplicado?
                  </span>
                  <button
                    type="button"
                    onClick={() =>
                      onReanalyzeWithoutDuplicates({
                        keepNameEs: keptCandidate.inn_es,
                        removeQueries: stoppedCandidates.map((c) => c.input_query || c.inn_es),
                        dup,
                      })
                    }
                    className="inline-flex min-h-[32px] items-center gap-1.5 rounded-lg bg-teal-800 px-3 py-1 text-[11px] font-bold text-white transition hover:bg-teal-900"
                  >
                    <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                    Re-analizar dejando solo {keptCandidate.inn_es}
                  </button>
                </div>
              )}

            {/* Expanded Head-to-Head Side-by-Side Module */}
            {isOpen && isSameClass && (
              <div className="mt-3 space-y-2.5">
                <div className="grid gap-3 md:grid-cols-2">
                  {candidates.map((cand) => {
                    const isKept = state.keptInnEn?.toLowerCase() === cand.inn_en.toLowerCase();
                    const isStopped = state.stoppedInnsEn.includes(cand.inn_en);
                    const otherCandidates = candidates.filter((o) => o.inn_en !== cand.inn_en);

                    const fitBadgeCls =
                      cand.profile_fit_status === "preferred"
                        ? "bg-emerald-100 text-emerald-950 ring-emerald-300"
                        : cand.profile_fit_status === "avoid"
                          ? "bg-rose-100 text-rose-950 ring-rose-300"
                          : cand.profile_fit_status === "caution"
                            ? "bg-amber-100 text-amber-950 ring-amber-300"
                            : "bg-sky-100 text-sky-950 ring-sky-300";

                    return (
                      <div
                        key={cand.inn_en}
                        className={`flex flex-col justify-between rounded-xl border-2 bg-white p-3.5 shadow-2xs transition ${
                          isKept
                            ? "border-emerald-600 ring-2 ring-emerald-200"
                            : isStopped
                              ? "border-rose-200 bg-rose-50/30 opacity-85"
                              : cand.profile_fit_status === "preferred"
                                ? "border-indigo-300"
                                : "border-slate-200"
                        }`}
                      >
                        <div className="space-y-2.5">
                          {/* Candidate Title & Fit Badges */}
                          <div className="flex flex-wrap items-start justify-between gap-1.5">
                            <div>
                              <div className="flex flex-wrap items-center gap-1.5">
                                <span className="text-sm font-extrabold text-slate-950">
                                  {cand.inn_es}
                                </span>
                                {cand.is_chronic && (
                                  <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-700 ring-1 ring-slate-300">
                                    Crónico previo
                                  </span>
                                )}
                                {isKept && (
                                  <span className="inline-flex items-center gap-0.5 rounded-full bg-emerald-700 px-2 py-0.5 text-[10px] font-extrabold text-white">
                                    <Check className="h-3 w-3" aria-hidden="true" />
                                    ELEGIDO EN PLAN
                                  </span>
                                )}
                                {isStopped && (
                                  <span className="inline-flex items-center gap-0.5 rounded-full bg-rose-700 px-2 py-0.5 text-[10px] font-extrabold text-white">
                                    <XCircle className="h-3 w-3" aria-hidden="true" />
                                    SUSPENDIDO
                                  </span>
                                )}
                              </div>
                              <p className="mt-0.5 text-[11px] font-medium text-slate-600">
                                {cand.mechanism_note_es}
                              </p>
                            </div>
                          </div>

                          <div className="flex flex-wrap gap-1.5">
                            <span
                              className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-extrabold ring-1 ${fitBadgeCls}`}
                            >
                              <Sparkles className="h-2.5 w-2.5 shrink-0" aria-hidden="true" />
                              {cand.preference_badge_es}
                            </span>
                            {cand.guideline_grade_es && (
                              <span className="inline-flex items-center gap-1 rounded-md bg-indigo-900 px-2 py-0.5 text-[10px] font-extrabold text-white">
                                <Award className="h-2.5 w-2.5 text-amber-300" aria-hidden="true" />
                                {cand.guideline_grade_es}
                              </span>
                            )}
                          </div>

                          {/* 4 Transparent Clinical Criteria */}
                          <div className="space-y-1.5 rounded-lg bg-slate-50/90 p-2.5 text-[11px] ring-1 ring-slate-200/80">
                            <div className="flex items-start gap-1.5">
                              <BookOpenCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-indigo-700" aria-hidden="true" />
                              <div>
                                <span className="font-bold text-slate-900">Guías: </span>
                                <span className="text-slate-700">{cand.guideline_alignment_es}</span>
                                {cand.official_source_url && (
                                  <>
                                    {" "}
                                    <a
                                      href={cand.official_source_url}
                                      target="_blank"
                                      rel="noopener noreferrer"
                                      className="font-bold text-indigo-800 underline hover:text-indigo-950"
                                    >
                                      (Fuente)
                                    </a>
                                  </>
                                )}
                              </div>
                            </div>
                            <div className="flex items-start gap-1.5">
                              <Landmark className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
                              <div>
                                <span className="font-bold text-slate-900">Disponibilidad local: </span>
                                <span className="text-slate-700">{cand.local_availability_es}</span>
                              </div>
                            </div>
                            <div className="flex items-start gap-1.5">
                              {cand.major_ddi_count > 0 ? (
                                <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-700" aria-hidden="true" />
                              ) : (
                                <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-700" aria-hidden="true" />
                              )}
                              <div>
                                <span className="font-bold text-slate-900">Cruces con resto del esquema: </span>
                                <span
                                  className={
                                    cand.major_ddi_count > 0
                                      ? "font-bold text-rose-800"
                                      : "text-slate-700"
                                  }
                                >
                                  {cand.ddi_summary_es}
                                </span>
                              </div>
                            </div>
                            <div className="flex items-start gap-1.5">
                              <Stethoscope className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-700" aria-hidden="true" />
                              <div>
                                <span className="font-bold text-slate-900">Perfil / PGx: </span>
                                <span className="text-slate-700">
                                  {cand.renal_hepatic_note_es}
                                  {cand.pgx_note_es ? ` · ${cand.pgx_note_es}` : ""}
                                </span>
                              </div>
                            </div>
                          </div>

                          {/* Pros & Cons */}
                          <div className="space-y-1 text-[11px]">
                            {cand.pros_es.slice(0, 2).map((p) => (
                              <div key={p} className="flex items-start gap-1 text-emerald-900">
                                <span className="font-extrabold text-emerald-700">+</span>
                                <span>{p}</span>
                              </div>
                            ))}
                            {cand.cons_es.slice(0, 2).map((c) => (
                              <div key={c} className="flex items-start gap-1 text-amber-950">
                                <span className="font-extrabold text-rose-700">−</span>
                                <span>{c}</span>
                              </div>
                            ))}
                          </div>
                        </div>

                        {/* 1-Click Resolution Action Button */}
                        <button
                          type="button"
                          onClick={() =>
                            onResolveSameClass({
                              dup,
                              keepCandidate: cand,
                              stopCandidates: otherCandidates,
                            })
                          }
                          className={`mt-3 inline-flex min-h-[40px] w-full items-center justify-center gap-1.5 rounded-xl px-3 py-2 text-xs font-extrabold transition ${
                            isKept
                              ? "bg-emerald-700 text-white hover:bg-emerald-800"
                              : cand.profile_fit_status === "avoid"
                                ? "border border-rose-300 bg-rose-50 text-rose-900 hover:bg-rose-100"
                                : "bg-indigo-800 text-white shadow-2xs hover:bg-indigo-900"
                          }`}
                        >
                          <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
                          {isKept
                            ? `Elegido: mantener solo ${cand.inn_es}`
                            : `Dejar solo ${cand.inn_es} (suspender ${otherCandidates.map((o) => o.inn_es).join(" y ")})`}
                        </button>
                      </div>
                    );
                  })}
                </div>

                <p className="text-[10.5px] leading-relaxed text-slate-600">
                  <strong>Apoyo transparente a la conciliación (No-SaMD):</strong> Pascal compara los
                  fármacos duplicados con base en guías internacionales, cobertura local ({countryNameEs}),
                  cruces DDI activos y el perfil clínico ingresado. La decisión final corresponde siempre al
                  profesional prescriptor.
                </p>
              </div>
            )}

            {/* Exact-Ingredient Duplication (e.g. Lipitor + Atorvastatina or Zaldiar + Tapsin) */}
            {isOpen && !isSameClass && (
              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-rose-200 bg-white p-3 text-xs">
                <div className="space-y-0.5 text-slate-800">
                  <div className="font-bold">
                    Fuentes duplicadas del mismo principio activo ({dup.inn_es}):{" "}
                    <span className="text-rose-900">{dup.source_inputs.join(" + ")}</span>
                  </div>
                  <p className="text-[11px] text-slate-600">{dup.caregiver_action_es}</p>
                </div>
                <button
                  type="button"
                  onClick={() => onConfirmExactReconciliation(dup)}
                  className={`inline-flex min-h-[36px] items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-extrabold transition ${
                    state.isResolved
                      ? "bg-emerald-700 text-white"
                      : "bg-rose-700 text-white hover:bg-rose-800"
                  }`}
                >
                  <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
                  {state.isResolved
                    ? "Conciliación confirmada (1 sola caja)"
                    : `Confirmar: dejar 1 sola presentación de ${dup.inn_es}`}
                </button>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
