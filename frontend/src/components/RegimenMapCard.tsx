"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import {
  ArrowRightLeft,
  Brain,
  CalendarClock,
  Check,
  CheckCircle2,
  Compass,
  Droplets,
  ExternalLink,
  GitBranch,
  Globe2,
  Handshake,
  HelpCircle,
  ListChecks,
  MessageSquarePlus,
  Network,
  Pill,
  Plus,
  PlusCircle,
  RefreshCw,
  Scale,
  Sparkles,
  Target,
  X,
} from "lucide-react";
import type {
  AnticholinergicBurdenSummary,
  FamilyAlternativeComparison,
  FamilyAlternativeOption,
  RegimenCoherenceSummary,
  RegimenGraphInsights,
  RegimenOptimizationPrompt,
  TherapeuticGoal,
  ViewMode,
} from "@/lib/types";

interface SelectedFamilyOption {
  queryValue: string;
  familyLabel: string;
  triggerDrugEs: string;
}

interface RegimenMapCardProps {
  coherence: RegimenCoherenceSummary | null | undefined;
  anticholinergicBurden?: AnticholinergicBurdenSummary | null;
  hideAcb?: boolean;
  familyComparisons?: FamilyAlternativeComparison[];
  graphInsights?: RegimenGraphInsights | null;
  currentMedications?: string[];
  maxMedications?: number;
  onIntegrateFamilyDrugs?: (
    drugsToAdd: string[],
    options: { runImmediately: boolean; replaceMedication?: string | null },
  ) => void;
  ribefSubregionNote?: string | null;
  viewMode: ViewMode;
}

const GOAL_BADGE_STYLE: Record<TherapeuticGoal, string> = {
  cure: "bg-emerald-100 text-emerald-950 ring-emerald-300",
  prevent_silent: "bg-teal-100 text-teal-950 ring-teal-300",
  control_symptoms: "bg-sky-100 text-sky-950 ring-sky-300",
  protect_other_drug: "bg-indigo-100 text-indigo-950 ring-indigo-300",
  replace_regulate: "bg-violet-100 text-violet-950 ring-violet-300",
};

const PROMPT_TYPE_LABEL: Record<RegimenOptimizationPrompt["prompt_type"], string> = {
  prescribing_cascade: "Posible efecto encadenado",
  protective_gap_start: "Protección a confirmar",
  incomplete_regimen: "Esquema a verificar completo",
  legacy_review: "Revisión de continuidad",
};

const PRM_LABEL: Record<RegimenOptimizationPrompt["prm_category"], string> = {
  need: "PRM Necesidad",
  effectiveness: "PRM Efectividad",
  safety: "PRM Seguridad",
};

export function RegimenMapCard({
  coherence,
  anticholinergicBurden,
  hideAcb = false,
  familyComparisons = [],
  graphInsights = null,
  currentMedications = [],
  maxMedications = 18,
  onIntegrateFamilyDrugs,
  ribefSubregionNote,
  viewMode,
}: RegimenMapCardProps) {
  const [selectedFamilyOpts, setSelectedFamilyOpts] = useState<SelectedFamilyOption[]>([]);
  const [replaceTarget, setReplaceTarget] = useState<string>("");

  const currentMedsLower = useMemo(
    () => new Set(currentMedications.map((m) => m.trim().toLowerCase())),
    [currentMedications],
  );

  const selectedLowerSet = useMemo(
    () => new Set(selectedFamilyOpts.map((s) => s.queryValue.toLowerCase())),
    [selectedFamilyOpts],
  );

  const triggerMedsLowerSet = useMemo(() => {
    const s = new Set<string>();
    for (const item of selectedFamilyOpts) {
      if (item.triggerDrugEs) {
        s.add(item.triggerDrugEs.split(" (")[0].trim().toLowerCase());
      }
    }
    return s;
  }, [selectedFamilyOpts]);

  const getSelectableQueries = (opt: FamilyAlternativeOption): string[] => {
    if (Array.isArray(opt.selectable_query_values)) {
      return opt.selectable_query_values;
    }
    if (opt.inn_en === "topical_nsaid") return [];
    return opt.inn_es
      .split("/")
      .map((part) => part.split("(")[0].replace(/\s+(tópico|tópica|oral|gel|nasal)$/i, "").trim())
      .filter(Boolean);
  };

  const toggleSelectFamilyOption = (
    queryValue: string,
    familyLabel: string,
    triggerDrugEs: string,
  ) => {
    const clean = queryValue.trim();
    if (!clean) return;
    const key = clean.toLowerCase();
    setSelectedFamilyOpts((prev) => {
      if (prev.some((p) => p.queryValue.toLowerCase() === key)) {
        return prev.filter((p) => p.queryValue.toLowerCase() !== key);
      }
      if (currentMedications.length + prev.length >= maxMedications && !replaceTarget) {
        return prev;
      }
      return [...prev, { queryValue: clean, familyLabel, triggerDrugEs }];
    });
  };

  const handleCommitFamilySelection = (runImmediately: boolean) => {
    if (!onIntegrateFamilyDrugs || selectedFamilyOpts.length === 0) return;
    const targets = selectedFamilyOpts.map((s) => s.queryValue);
    onIntegrateFamilyDrugs(targets, {
      runImmediately,
      replaceMedication: replaceTarget || null,
    });
    setSelectedFamilyOpts([]);
    setReplaceTarget("");
  };

  const maxAdditionalAllowed = Math.max(0, maxMedications - currentMedications.length + (replaceTarget ? 1 : 0));

  const showAcb = Boolean(
    !hideAcb &&
      anticholinergicBurden &&
      (anticholinergicBurden.total_acb_score >= 1 || anticholinergicBurden.sedative_count >= 2),
  );
  const hasBridgeInsights = Boolean(
    graphInsights &&
      (graphInsights.bridge_drugs.length > 0 || graphInsights.cross_specialty_span_count >= 2),
  );
  if (!coherence && !showAcb && familyComparisons.length === 0 && !hasBridgeInsights) return null;

  const isPro = viewMode === "professional";
  const hasMapContent = Boolean(
    coherence &&
      (coherence.goal_groups.length > 0 ||
        coherence.synergy_explanations.length > 0 ||
        coherence.timeline_milestones.length > 0 ||
        coherence.sick_day_rules_es.length > 0),
  );

  if (
    !hasMapContent &&
    !(coherence && coherence.optimization_prompts.length > 0) &&
    !showAcb &&
    familyComparisons.length === 0 &&
    !hasBridgeInsights
  ) {
    return null;
  }

  return (
    <div className="space-y-5">
      {/* 1. Serene Emerald/Teal Coherence & Horizon Map */}
      {hasMapContent && coherence && (
        <section className="space-y-4 rounded-2xl border border-emerald-200 bg-gradient-to-b from-emerald-50/60 to-white p-5 shadow-xs">
          <div className="flex flex-wrap items-start justify-between gap-2 border-b border-emerald-100 pb-3.5">
            <div>
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
                <Compass className="h-5 w-5 text-emerald-700" aria-hidden="true" />
                {isPro
                  ? "Coherencia del esquema, sinergias y horizontes terapéuticos"
                  : viewMode === "caregiver"
                    ? "Así trabajan juntos los medicamentos en casa"
                    : "Así trabajan tus medicamentos (objetivos y tiempos)"}
              </h2>
              <p className="mt-0.5 text-xs text-slate-700">{coherence.regime_headline_es}</p>
            </div>
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-1 text-[11px] font-semibold text-emerald-950 ring-1 ring-emerald-200">
              <Sparkles className="h-3 w-3" aria-hidden="true" />
              Mapa de tratamiento
            </span>
          </div>

          {/* Positive Synergies ("Por qué trabajan en equipo") */}
          {coherence.synergy_explanations.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-emerald-900">
                <Handshake className="h-4 w-4 text-emerald-700" aria-hidden="true" />
                Por qué estos medicamentos trabajan en equipo
              </div>
              <div className="grid gap-2.5 md:grid-cols-2">
                {coherence.synergy_explanations.map((syn) => (
                  <div
                    key={syn.synergy_id}
                    className="rounded-xl border border-emerald-200 bg-white p-3.5 shadow-2xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-1.5">
                      <span className="text-xs font-bold text-emerald-950">{syn.title_es}</span>
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-900 ring-1 ring-emerald-200">
                        <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                        Sinergia intencional
                      </span>
                    </div>
                    <div className="mt-1.5 flex flex-wrap gap-1">
                      {syn.drugs_es.map((d) => (
                        <span
                          key={d}
                          className="rounded-md bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-900"
                        >
                          {d}
                        </span>
                      ))}
                    </div>
                    <p className="mt-2 text-xs leading-relaxed text-slate-800">
                      {isPro ? syn.clinical_rationale_es : syn.patient_explanation_es}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Therapeutic Goal Groups */}
          {coherence.goal_groups.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-teal-900">
                <Target className="h-4 w-4 text-teal-700" aria-hidden="true" />
                Para qué sirve cada grupo y cómo sabrás si funciona
              </div>
              <div className="grid gap-3 md:grid-cols-2">
                {coherence.goal_groups.map((grp) => (
                  <div
                    key={grp.goal_key || grp.therapeutic_goal}
                    className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-2xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-1.5">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-bold ring-1 ${
                          GOAL_BADGE_STYLE[grp.therapeutic_goal]
                        }`}
                      >
                        {isPro ? grp.goal_title_clinical_es : grp.goal_title_patient_es}
                      </span>
                      <span className="text-[11px] font-semibold text-slate-600">
                        {grp.drugs_es.join(" · ")}
                      </span>
                    </div>

                    <dl className="mt-2.5 space-y-1.5 text-xs">
                      <div>
                        <dt className="inline font-bold text-slate-900">Cuándo se nota: </dt>
                        <dd className="inline text-slate-700">{grp.time_to_effect_es}</dd>
                      </div>
                      <div>
                        <dt className="inline font-bold text-slate-900">Cómo comprobar eficacia: </dt>
                        <dd className="inline text-slate-700">{grp.how_to_know_it_works_es}</dd>
                      </div>
                      {grp.expected_duration_review_es && (
                        <div className="rounded-lg bg-slate-50 px-2.5 py-1.5 text-[11px] text-slate-700 ring-1 ring-slate-200">
                          <strong>Horizonte / revisión:</strong> {grp.expected_duration_review_es}
                        </div>
                      )}
                    </dl>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Longitudinal Timeline Milestones */}
          {coherence.timeline_milestones.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-800">
                <CalendarClock className="h-4 w-4 text-teal-700" aria-hidden="true" />
                Qué esperar en los próximos días y controles
              </div>
              <div className="grid gap-2.5 sm:grid-cols-3">
                {coherence.timeline_milestones.map((ms) => (
                  <div
                    key={ms.window_label_es}
                    className="rounded-xl border border-teal-200/80 bg-teal-50/40 p-3 text-xs"
                  >
                    <div className="font-bold text-teal-950">{ms.window_label_es}</div>
                    <p className="mt-1 leading-relaxed text-slate-700">{ms.summary_es}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* SADMANS Sick-Day Rules Callout */}
          {coherence.sick_day_rules_es.length > 0 && (
            <div className="rounded-xl border border-amber-300 bg-amber-50/80 p-3.5 text-xs text-amber-950">
              <div className="mb-1.5 flex items-center gap-1.5 font-bold">
                <Droplets className="h-4 w-4 text-amber-800" aria-hidden="true" />
                {isPro
                  ? "Reglas de días enfermos (SADMANS — prevención de LRA y acidosis láctica)"
                  : "Cuidado especial en «días enfermos» (vómitos, diarrea fuerte o fiebre con poca ingesta)"}
              </div>
              <ul className="space-y-1 leading-relaxed">
                {coherence.sick_day_rules_es.map((rule, idx) => (
                  <li key={idx}>• {rule}</li>
                ))}
              </ul>
            </div>
          )}
          {/* RIBEF-CEIBA / Iberoamerican Subregional PGx Context (Professional or subtle note) */}
          {ribefSubregionNote && isPro && (
            <div className="flex items-start gap-2 rounded-xl border border-teal-200 bg-teal-50/50 p-3 text-xs text-teal-950">
              <Globe2 className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
              <span>{ribefSubregionNote}</span>
            </div>
          )}
        </section>
      )}

      {/* 1B. Quantitative Anticholinergic & Sedative Burden Meter (ACB / SEFH / DBI) */}
      {showAcb && anticholinergicBurden && (
        <section
          className={`rounded-2xl border p-4 shadow-xs ${
            anticholinergicBurden.risk_level === "high"
              ? "border-rose-300 bg-rose-50/70"
              : anticholinergicBurden.risk_level === "moderate"
                ? "border-amber-300 bg-amber-50/70"
                : "border-slate-200 bg-slate-50/70"
          }`}
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <Brain className="h-4 w-4 text-rose-700" aria-hidden="true" />
              {isPro
                ? "Carga anticolinérgica y sedante acumulada (Escala ACB / SEFH)"
                : "Carga sedante acumulada (riesgo de mareos, sueño o caídas)"}
            </div>
            <div className="flex flex-wrap items-center gap-1.5 text-xs font-bold">
              <span
                className={`rounded-full px-2.5 py-0.5 ${
                  anticholinergicBurden.risk_level === "high"
                    ? "bg-rose-800 text-white"
                    : anticholinergicBurden.risk_level === "moderate"
                      ? "bg-amber-700 text-white"
                      : "bg-emerald-800 text-white"
                }`}
              >
                {isPro ? `ACB = ${anticholinergicBurden.total_acb_score} (` : "Nivel sedante: "}
                {anticholinergicBurden.risk_level === "high"
                  ? isPro
                    ? "Alto ≥3)"
                    : "Alto"
                  : anticholinergicBurden.risk_level === "moderate"
                    ? isPro
                      ? "Moderado)"
                      : "Moderado"
                    : isPro
                      ? "Bajo)"
                      : "Bajo"}
              </span>
              {anticholinergicBurden.sedative_count > 0 && (
                <span className="rounded-full bg-white px-2.5 py-0.5 text-slate-800 ring-1 ring-slate-300">
                  {anticholinergicBurden.sedative_count}{" "}
                  {anticholinergicBurden.sedative_count === 1 ? "fármaco sedante" : "fármacos sedantes"}
                </span>
              )}
            </div>
          </div>

          <p className="mt-2 text-xs leading-relaxed text-slate-800">
            {isPro ? anticholinergicBurden.clinical_detail_es : anticholinergicBurden.patient_summary_es}
          </p>

          <div className="mt-2.5 flex flex-wrap gap-1.5">
            {anticholinergicBurden.items.map((it) => (
              <span
                key={it.drug_inn_en}
                className="rounded-lg bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-900 ring-1 ring-slate-300"
              >
                {it.drug_inn_es}
                {it.acb_score > 0 ? ` · ACB ${it.acb_score}` : ""}
                {it.is_sedative ? " · Sedante" : ""}
              </span>
            ))}
          </div>
        </section>
      )}

      {/* 1B.5 Specialty Bridge Drugs & Multilayer Graph Span */}
      {hasBridgeInsights && graphInsights && (
        <section className="space-y-3 rounded-2xl border border-indigo-200 bg-gradient-to-br from-indigo-50/60 via-white to-teal-50/40 p-4 shadow-xs">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900 sm:text-base">
                <GitBranch className="h-4.5 w-4.5 text-indigo-700" aria-hidden="true" />
                {isPro
                  ? "Fármacos Puente entre Especialidades (Grafo Farmacológico Multicapa)"
                  : "Medicamentos clave que cruzan varias especialidades"}
              </h2>
              <p className="mt-0.5 text-xs text-slate-600">
                {isPro
                  ? `Este esquema abarca ${graphInsights.cross_specialty_span_count} ${graphInsights.cross_specialty_span_count === 1 ? "comunidad terapéutica" : "comunidades terapéuticas"} (modularidad del cubo Q = ${graphInsights.modularity_q_reference.toFixed(3)}). Los fármacos puente requieren conciliación activa ante cualquier prescripción de otra especialidad.`
                  : "Algunos medicamentos de tu lista tienen muchos cruces posibles con remedios de otras especialidades; conviene revisarlos siempre que te indiquen un tratamiento nuevo."}
              </p>
            </div>
            <Link
              href="/grafo"
              className="inline-flex min-h-[34px] shrink-0 items-center gap-1.5 rounded-xl border border-indigo-200 bg-white px-3 py-1.5 text-xs font-bold text-indigo-900 shadow-2xs transition hover:border-teal-400 hover:bg-teal-50"
            >
              <Network className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
              Explorar Atlas del Grafo
            </Link>
          </div>

          {graphInsights.communities_touched.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
              <span className="font-bold text-slate-600">Áreas terapéuticas activas:</span>
              {graphInsights.communities_touched.map((c) => (
                <span
                  key={c.community_id}
                  className="inline-flex items-center gap-1 rounded-full bg-white px-2.5 py-0.5 font-semibold text-slate-800 ring-1 ring-slate-200"
                >
                  <span className="font-mono-code text-[10px] font-extrabold text-teal-800">
                    {c.community_id}
                  </span>
                  <span>{c.label_es}</span>
                  <span className="text-slate-500">({c.drugs_es.join(", ")})</span>
                </span>
              ))}
            </div>
          )}

          {graphInsights.bridge_drugs.length > 0 && (
            <div className="grid gap-2.5 md:grid-cols-2">
              {graphInsights.bridge_drugs.map((b) => (
                <div
                  key={`bridge-${b.inn_en}`}
                  className="space-y-1.5 rounded-xl border border-indigo-200/80 bg-white p-3 text-xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-1.5">
                    <span className="font-extrabold text-slate-900">{b.inn_es}</span>
                    <div className="flex flex-wrap items-center gap-1">
                      <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-extrabold text-amber-950 ring-1 ring-amber-300">
                        Conecta {b.communities_bridged_count} áreas
                      </span>
                      {isPro && (
                        <span className="rounded-full bg-indigo-100 px-2 py-0.5 font-mono-code text-[10px] font-bold text-indigo-950">
                          P={b.participation_coeff.toFixed(2)} · Brandes={b.betweenness_norm.toFixed(2)}
                        </span>
                      )}
                    </div>
                  </div>
                  <p className="leading-relaxed text-slate-700">
                    {isPro ? b.bridge_role_es : b.patient_tip_es}
                  </p>
                  {isPro && b.communities_bridged_labels_es.length > 0 && (
                    <div className="flex flex-wrap gap-1 pt-0.5">
                      {b.communities_bridged_labels_es.slice(0, 3).map((lbl) => (
                        <span
                          key={lbl}
                          className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-700"
                        >
                          {lbl}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {/* 1C. Side-by-Side Same-Family Safe Alternative Comparator (curated + graph low-clash substitutes!) */}
      {familyComparisons.length > 0 && (
        <section className="space-y-3 rounded-2xl border border-teal-200 bg-white p-5 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
            <div>
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
                <Scale className="h-5 w-5 text-teal-800" aria-hidden="true" />
                Comparador orientativo de opciones de la misma familia
              </h2>
              <p className="mt-0.5 text-xs text-slate-600">
                {isPro
                  ? "Evaluado en vivo frente a tu esquema actual (interacciones CYP, carga anticolinérgica, QT y disponibilidad genérica). Selecciona una o más opciones para sumarlas o probarlas dentro del análisis actual."
                  : "Comparación orientativa frente a tu lista actual (cruces, mareo/sueño, ritmo cardíaco y riñón). Puedes seleccionar opciones para simular cómo quedarían en este análisis y conversarlo en consulta."}
              </p>
            </div>
          </div>

          <div className="space-y-4">
            {familyComparisons.map((comp) => (
              <div key={comp.family_id} className="space-y-2 rounded-xl border border-slate-200 bg-slate-50/50 p-3.5">
                <div className="flex flex-wrap items-center justify-between gap-1.5">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-xs font-bold text-teal-950">{comp.family_label_es}</span>
                    {comp.is_graph_derived && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-indigo-100 px-2 py-0.5 text-[10px] font-extrabold text-indigo-950 ring-1 ring-indigo-300">
                        <Network className="h-3 w-3" aria-hidden="true" />
                        Motor de sustitutos · Grafo
                      </span>
                    )}
                  </div>
                  <span className="text-[11px] font-medium text-slate-600">{comp.trigger_reason_es}</span>
                </div>
                {comp.clash_reduction_badge_es && (
                  <div className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-50 px-2.5 py-1 text-[11px] font-bold text-emerald-950 ring-1 ring-emerald-300">
                    <Sparkles className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                    <span>{comp.clash_reduction_badge_es}</span>
                  </div>
                )}

                {/* Mobile Stacked Comparator Cards (< 640px — zero clipped "ACB" column!) */}
                <div className="space-y-2 sm:hidden">
                  {comp.options.map((opt) => {
                    const selectable = getSelectableQueries(opt);
                    const available = selectable.filter(
                      (q) => !opt.is_current_in_regimen && !currentMedsLower.has(q.toLowerCase()),
                    );
                    const anySelected = available.some((q) => selectedLowerSet.has(q.toLowerCase()));
                    return (
                      <div
                        key={`mob-opt-${opt.inn_en}`}
                        className={`rounded-xl border p-3 text-xs transition ${
                          anySelected
                            ? "border-teal-500 bg-teal-50/50 ring-1 ring-teal-300"
                            : opt.is_current_in_regimen
                              ? "border-amber-300 bg-amber-50/70"
                              : !opt.has_cyp_clash
                                ? "border-emerald-300 bg-emerald-50/40"
                                : "border-slate-200 bg-white"
                        }`}
                      >
                        <div className="flex flex-wrap items-center justify-between gap-1.5">
                          <span className="text-sm font-bold text-slate-900">{opt.inn_es}</span>
                          {opt.is_current_in_regimen && (
                            <span className="rounded bg-amber-200 px-2 py-0.5 text-[11px] font-bold text-amber-950">
                              Actual
                            </span>
                          )}
                        </div>
                        <p
                          className={`mt-1 text-xs font-semibold ${
                            opt.has_cyp_clash ? "text-rose-800" : "text-emerald-800"
                          }`}
                        >
                          {opt.cyp_note_es}
                        </p>
                        <dl className="mt-2 grid grid-cols-2 gap-1.5 border-t border-slate-200/70 pt-2 text-[11px]">
                          <div>
                            <dt className="font-semibold text-slate-500">
                              {isPro ? "Carga ACB" : "Sueño / mareo"}
                            </dt>
                            <dd className="font-mono-code font-bold text-slate-900">{opt.acb_score}</dd>
                          </div>
                          <div>
                            <dt className="font-semibold text-slate-500">
                              {isPro ? "Riesgo QT" : "Ritmo cardíaco"}
                            </dt>
                            <dd className="text-slate-900">{opt.qt_risk_es}</dd>
                          </div>
                          <div>
                            <dt className="font-semibold text-slate-500">Riñón</dt>
                            <dd className="text-slate-900">{opt.renal_note_es}</dd>
                          </div>
                          <div>
                            <dt className="font-semibold text-slate-500">
                              {isPro ? "Disponibilidad" : "Acceso"}
                            </dt>
                            <dd className="text-slate-700">{opt.public_formulary_es}</dd>
                          </div>
                        </dl>

                        {onIntegrateFamilyDrugs && !opt.is_current_in_regimen && (
                          <div className="mt-2.5 flex flex-wrap items-center gap-1.5 border-t border-slate-200/70 pt-2.5">
                            {available.length === 0 ? (
                              <span className="text-[11px] font-medium text-slate-500">
                                {selectable.length === 0 ? "Uso local orientativo" : "Ya está en tu lista"}
                              </span>
                            ) : (
                              <>
                                {available.map((q) => {
                                  const isSel = selectedLowerSet.has(q.toLowerCase());
                                  return (
                                    <button
                                      key={`mob-sel-${opt.inn_en}-${q}`}
                                      type="button"
                                      aria-pressed={isSel}
                                      onClick={() =>
                                        toggleSelectFamilyOption(q, comp.family_label_es, comp.trigger_drug_es)
                                      }
                                      className={`inline-flex min-h-[36px] items-center gap-1 rounded-lg px-2.5 py-1.5 text-[11px] font-extrabold transition ${
                                        isSel
                                          ? "bg-teal-800 text-white shadow-2xs ring-2 ring-teal-300"
                                          : "bg-white text-teal-950 ring-1 ring-teal-300 hover:bg-teal-50"
                                      }`}
                                    >
                                      {isSel ? (
                                        <Check className="h-3.5 w-3.5 shrink-0 text-amber-300" aria-hidden="true" />
                                      ) : (
                                        <Plus className="h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
                                      )}
                                      {available.length > 1
                                        ? isSel
                                          ? `${q} seleccionado`
                                          : `Seleccionar ${q}`
                                        : isSel
                                          ? "Seleccionado"
                                          : "Seleccionar"}
                                    </button>
                                  );
                                })}
                                {available.length === 1 && !anySelected && (
                                  <button
                                    type="button"
                                    onClick={() =>
                                      onIntegrateFamilyDrugs([available[0]], {
                                        runImmediately: true,
                                        replaceMedication: null,
                                      })
                                    }
                                    className="inline-flex min-h-[36px] items-center gap-1 rounded-lg bg-teal-800 px-2.5 py-1.5 text-[11px] font-extrabold text-white transition hover:bg-teal-900"
                                  >
                                    <RefreshCw className="h-3 w-3 shrink-0" aria-hidden="true" />
                                    Sumar y re-analizar
                                  </button>
                                )}
                              </>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>

                {/* Desktop Table (sm+) */}
                <div className="hidden overflow-x-auto rounded-lg border border-slate-200 bg-white sm:block">
                  <table className="w-full border-collapse text-left text-xs">
                    <thead className="bg-slate-100 text-[11px] font-bold uppercase text-slate-700">
                      <tr>
                        <th className="px-2.5 py-2">Opción</th>
                        <th className="px-2.5 py-2">Cruce con tu esquema actual</th>
                        <th className="px-2.5 py-2">{isPro ? "ACB" : "Sueño / mareo"}</th>
                        <th className="px-2.5 py-2">{isPro ? "QT" : "Ritmo cardíaco"}</th>
                        <th className="px-2.5 py-2">Riñón</th>
                        <th className="px-2.5 py-2">{isPro ? "Disponibilidad pública" : "Acceso habitual"}</th>
                        {onIntegrateFamilyDrugs && (
                          <th className="px-2.5 py-2 text-right">Probar en análisis</th>
                        )}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200">
                      {comp.options.map((opt) => {
                        const selectable = getSelectableQueries(opt);
                        const available = selectable.filter(
                          (q) => !opt.is_current_in_regimen && !currentMedsLower.has(q.toLowerCase()),
                        );
                        const anySelected = available.some((q) => selectedLowerSet.has(q.toLowerCase()));
                        return (
                          <tr
                            key={opt.inn_en}
                            className={
                              anySelected
                                ? "bg-teal-50/70"
                                : opt.is_current_in_regimen
                                  ? "bg-amber-50/60"
                                  : !opt.has_cyp_clash
                                    ? "bg-emerald-50/30"
                                    : ""
                            }
                          >
                            <td className="px-2.5 py-2 font-bold text-slate-900">
                              {opt.inn_es}
                              {opt.is_current_in_regimen && (
                                <span className="ml-1.5 rounded bg-amber-200 px-1.5 py-0.5 text-[10px] font-bold text-amber-950">
                                  Actual
                                </span>
                              )}
                            </td>
                            <td className="px-2.5 py-2">
                              <span
                                className={
                                  opt.has_cyp_clash
                                    ? "font-semibold text-rose-800"
                                    : "font-semibold text-emerald-800"
                                }
                              >
                                {opt.cyp_note_es}
                              </span>
                            </td>
                            <td className="px-2.5 py-2 font-mono-code">{opt.acb_score}</td>
                            <td className="px-2.5 py-2">{opt.qt_risk_es}</td>
                            <td className="px-2.5 py-2">{opt.renal_note_es}</td>
                            <td className="px-2.5 py-2 text-[11px] text-slate-700">{opt.public_formulary_es}</td>
                            {onIntegrateFamilyDrugs && (
                              <td className="px-2.5 py-2 text-right">
                                {opt.is_current_in_regimen ? (
                                  <span className="inline-flex items-center rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-950">
                                    En tu esquema
                                  </span>
                                ) : available.length === 0 ? (
                                  <span className="text-[10px] font-medium text-slate-500">
                                    {selectable.length === 0 ? "Uso local" : "En tu lista"}
                                  </span>
                                ) : (
                                  <div className="inline-flex flex-wrap items-center justify-end gap-1">
                                    {available.map((q) => {
                                      const isSel = selectedLowerSet.has(q.toLowerCase());
                                      return (
                                        <button
                                          key={`desk-sel-${opt.inn_en}-${q}`}
                                          type="button"
                                          aria-pressed={isSel}
                                          onClick={() =>
                                            toggleSelectFamilyOption(q, comp.family_label_es, comp.trigger_drug_es)
                                          }
                                          className={`inline-flex min-h-[28px] items-center gap-1 whitespace-nowrap rounded-lg px-2 py-1 text-[11px] font-extrabold transition ${
                                            isSel
                                              ? "bg-teal-800 text-white ring-2 ring-teal-300"
                                              : "bg-white text-teal-950 ring-1 ring-teal-300 hover:bg-teal-50"
                                          }`}
                                        >
                                          {isSel ? (
                                            <Check className="h-3 w-3 shrink-0 text-amber-300" aria-hidden="true" />
                                          ) : (
                                            <Plus className="h-3 w-3 shrink-0 text-teal-700" aria-hidden="true" />
                                          )}
                                          {available.length > 1 ? q : isSel ? "Seleccionado" : "Seleccionar"}
                                        </button>
                                      );
                                    })}
                                    {available.length === 1 && !anySelected && (
                                      <button
                                        type="button"
                                        title={`Sumar ${available[0]} al análisis actual y re-analizar ahora`}
                                        onClick={() =>
                                          onIntegrateFamilyDrugs([available[0]], {
                                            runImmediately: true,
                                            replaceMedication: null,
                                          })
                                        }
                                        className="inline-flex min-h-[28px] items-center gap-1 whitespace-nowrap rounded-lg bg-teal-800 px-2 py-1 text-[11px] font-bold text-white transition hover:bg-teal-900"
                                      >
                                        <RefreshCw className="h-3 w-3 shrink-0" aria-hidden="true" />
                                        Probar
                                      </button>
                                    )}
                                  </div>
                                )}
                              </td>
                            )}
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>

                <p className="text-[11px] font-medium text-slate-600">{comp.shared_decision_note_es}</p>
              </div>
            ))}
          </div>

          {/* Sticky Selection & Re-Analysis Action Bar for Same-Family Comparator */}
          {onIntegrateFamilyDrugs && selectedFamilyOpts.length > 0 && (
            <div
              role="region"
              aria-label="Opciones seleccionadas del comparador de familia para re-analizar"
              className="sticky bottom-16 z-20 rounded-2xl border-2 border-teal-600 bg-white/98 p-3.5 shadow-xl backdrop-blur-md sm:bottom-3 sm:p-4"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-teal-800 px-2.5 py-0.5 text-[11px] font-extrabold text-white">
                  <Scale className="h-3 w-3 text-amber-300" aria-hidden="true" />
                  Seleccionados del comparador ({selectedFamilyOpts.length})
                </span>
                <button
                  type="button"
                  onClick={() => {
                    setSelectedFamilyOpts([]);
                    setReplaceTarget("");
                  }}
                  className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] font-bold text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                >
                  <X className="h-3 w-3" aria-hidden="true" />
                  Limpiar
                </button>
              </div>

              <p className="mt-1 text-xs font-semibold text-slate-700">
                {isPro
                  ? "Intégralos al análisis actual como nuevos fármacos (o en reemplazo de uno existente) para re-evaluar interacciones, horarios y seguridad."
                  : "Simulación orientativa para comparar cómo encajan en tu análisis actual y llevarlo a consulta (no cambies tu tratamiento sin indicación médica)."}
              </p>

              <div className="mt-2.5 flex flex-wrap gap-1.5">
                {selectedFamilyOpts.map((item) => (
                  <span
                    key={`fam-tray-${item.queryValue}`}
                    className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2.5 py-1 text-xs font-extrabold text-teal-950 ring-1 ring-teal-300"
                  >
                    <Pill className="h-3 w-3 shrink-0 text-teal-700" aria-hidden="true" />
                    {item.queryValue}
                    <button
                      type="button"
                      aria-label={`Quitar ${item.queryValue}`}
                      onClick={() =>
                        setSelectedFamilyOpts((prev) =>
                          prev.filter((p) => p.queryValue.toLowerCase() !== item.queryValue.toLowerCase()),
                        )
                      }
                      className="ml-0.5 rounded-full p-0.5 text-teal-800 hover:bg-teal-200/70"
                    >
                      <X className="h-3 w-3" aria-hidden="true" />
                    </button>
                  </span>
                ))}
              </div>

              {currentMedications.length > 0 && (
                <div className="mt-2.5 flex flex-wrap items-center gap-2 rounded-xl border border-teal-200/80 bg-teal-50/40 px-2.5 py-2 text-[11px]">
                  <label
                    htmlFor="pascal-family-replace-select"
                    className="inline-flex items-center gap-1 font-extrabold text-teal-950"
                  >
                    <ArrowRightLeft className="h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
                    ¿Cómo integrarlo?
                  </label>
                  <select
                    id="pascal-family-replace-select"
                    value={replaceTarget}
                    onChange={(e) => setReplaceTarget(e.target.value)}
                    className="min-w-0 max-w-full flex-1 rounded-lg border border-teal-300 bg-white px-2.5 py-1 text-xs font-bold text-slate-900 focus:border-teal-600 focus:outline-none sm:flex-none"
                  >
                    <option value="">Sumar como nuevo remedio al análisis actual</option>
                    {currentMedications.map((med) => {
                      const isTrigger = triggerMedsLowerSet.has(med.trim().toLowerCase());
                      return (
                        <option key={`fam-rep-${med}`} value={med}>
                          Reemplazar «{med}»{isTrigger ? " (misma familia)" : ""}
                        </option>
                      );
                    })}
                  </select>
                  {maxAdditionalAllowed < selectedFamilyOpts.length && (
                    <span className="font-bold text-amber-800">(Tope {maxMedications} medicamentos por consulta)</span>
                  )}
                </div>
              )}

              <div className="mt-3 flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => handleCommitFamilySelection(true)}
                  className="inline-flex min-h-[38px] items-center gap-1.5 rounded-xl bg-teal-800 px-3.5 py-2 text-xs font-extrabold text-white shadow-xs transition hover:bg-teal-900"
                >
                  <RefreshCw className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  {replaceTarget
                    ? `Reemplazar y re-analizar esquema (${selectedFamilyOpts.length})`
                    : `Sumar y re-analizar esquema (+${selectedFamilyOpts.length})`}
                </button>
                <button
                  type="button"
                  onClick={() => handleCommitFamilySelection(false)}
                  className="inline-flex min-h-[38px] items-center gap-1.5 rounded-xl border border-indigo-300 bg-indigo-50 px-3.5 py-2 text-xs font-extrabold text-indigo-950 transition hover:bg-indigo-100"
                >
                  <PlusCircle className="h-3.5 w-3.5 shrink-0 text-indigo-700" aria-hidden="true" />
                  Solo agregar a la búsqueda (+{selectedFamilyOpts.length})
                </button>
              </div>
            </div>
          )}
        </section>
      )}

      {/* 2. Separate Soft Indigo Shared-Decision-Making (SDM) Optimization Prompts */}
      {coherence && coherence.optimization_prompts.length > 0 && (
        <section className="space-y-3 rounded-2xl border border-indigo-200 bg-indigo-50/40 p-5 shadow-xs">
          <div className="flex flex-wrap items-start justify-between gap-2 border-b border-indigo-100 pb-3">
            <div>
              <h2 className="flex items-center gap-2 text-base font-bold text-indigo-950">
                <MessageSquarePlus className="h-5 w-5 text-indigo-700" aria-hidden="true" />
                {isPro
                  ? "Oportunidades de optimización terapéutica (Cascadas · START · Revisión de continuidad)"
                  : "Temas útiles para conversar en tu próximo control"}
              </h2>
              <p className="mt-0.5 text-xs text-slate-700">
                {isPro
                  ? "Señales condicionales orientadas a revisión farmacoterapéutica estructurada (Método Dáder / STOPP-START); validar contexto clínico antes de modificar."
                  : "No son urgencias ni razones para suspender nada hoy: son preguntas valiosas que ayudan a revisar si tu tratamiento puede ser aún más seguro o simple."}
              </p>
            </div>
          </div>

          <div className="space-y-3">
            {coherence.optimization_prompts.map((prompt) => (
              <div
                key={prompt.prompt_id}
                className="rounded-xl border border-indigo-200 bg-white p-4 shadow-2xs"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-full bg-indigo-100 px-2.5 py-0.5 text-[11px] font-bold text-indigo-950">
                    {PROMPT_TYPE_LABEL[prompt.prompt_type]}
                  </span>
                  {isPro && (
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-800">
                      {PRM_LABEL[prompt.prm_category]}
                    </span>
                  )}
                  <span className="text-xs font-bold text-slate-900">{prompt.title_es}</span>
                </div>

                {prompt.drugs_es.length > 0 && (
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {prompt.drugs_es.map((d) => (
                      <span
                        key={d}
                        className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-800"
                      >
                        {d}
                      </span>
                    ))}
                  </div>
                )}

                <p className="mt-2 text-xs leading-relaxed text-slate-800">
                  {isPro ? prompt.clinical_rationale_es : prompt.patient_explanation_es}
                </p>

                <div className="mt-2.5 grid gap-2 sm:grid-cols-2">
                  <div className="rounded-lg bg-slate-50 p-2.5 text-xs text-slate-700 ring-1 ring-slate-200">
                    <div className="mb-0.5 flex items-center gap-1 font-bold text-slate-900">
                      <HelpCircle className="h-3.5 w-3.5 text-slate-600" aria-hidden="true" />
                      Cuándo sí es intencional y correcto
                    </div>
                    <p className="leading-snug">{prompt.when_intentional_es}</p>
                  </div>
                  <div className="rounded-lg bg-indigo-50/70 p-2.5 text-xs text-indigo-950 ring-1 ring-indigo-200">
                    <div className="mb-0.5 font-bold">Pregunta lista para tu médico o farmacéutico</div>
                    <p className="leading-snug font-medium">&ldquo;{prompt.shared_decision_question_es}&rdquo;</p>
                  </div>
                </div>

                {/* Bruyere / Deprescribing.org SDM Tapering Conversation Steps */}
                {prompt.tapering_guide_steps_es && prompt.tapering_guide_steps_es.length > 0 && (
                  <details className="mt-2.5 rounded-lg border border-teal-200 bg-teal-50/50 p-2.5 text-xs text-teal-950">
                    <summary className="flex cursor-pointer items-center gap-1.5 font-bold">
                      <ListChecks className="h-3.5 w-3.5 text-teal-800" aria-hidden="true" />
                      Guía de conversación paso a paso para reducción gradual (solo con médico)
                    </summary>
                    <ul className="mt-2 space-y-1 pl-4 text-slate-800 list-disc">
                      {prompt.tapering_guide_steps_es.map((step, idx) => (
                        <li key={idx}>{step}</li>
                      ))}
                    </ul>
                  </details>
                )}

                {prompt.evidence_url && (
                  <div className="mt-2 text-right">
                    <a
                      href={prompt.evidence_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 text-[11px] font-semibold text-indigo-800 underline hover:text-indigo-950"
                    >
                      Ver guía clínica de referencia
                      <ExternalLink className="h-3 w-3" aria-hidden="true" />
                    </a>
                  </div>
                )}
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
