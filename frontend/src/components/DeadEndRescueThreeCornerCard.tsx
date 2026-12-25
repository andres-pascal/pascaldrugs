"use client";

import React, { useState } from "react";
import { Ban, Compass, Lock, ShieldAlert, Sparkles } from "lucide-react";
import type {
  ConflictProblemItem,
  ExternalConditionAlternativeLineInput,
  Level2FamilyLocalCandidate,
} from "@/lib/types";

interface DeadEndRescueThreeCornerCardProps {
  problem: ConflictProblemItem;
  primarySourceInn: string;
  primarySourceLabelEs: string;
  onOpenMbeDrawer: (focusDrugInn?: string | null) => void;
  onSimulateCandidateInGraph: (line: ExternalConditionAlternativeLineInput) => void;
  onMarkLocalUnavailable: (innEn: string, displayEs: string) => void;
}

/**
 * Compact, actionable 3-Corner Dead-End Rescue Card (Ola 3 · v2.57.0 · No-SaMD · 0% PHI).
 * Replaces the 4 stacked read-only dead-end blocks with ONE 3-tab interactive rescue surface:
 *   - Esquina A: Ideal MBE + 2.ª–3.ª línea / Target Mechanistic Profile + CTA to MbeEscalationDrawer
 *   - Esquina B: Level-2 Validated Functional Family × Local Availability with 1-click "Probar en Grafo"
 *   - Esquina C: QuickXplain MUS Certificate + interactive MCS repair levers + specialist protocol
 *
 * Uses CSS `hidden` on inactive `role="tabpanel"` elements so clinicians see only ONE compact tab at a time
 * while keeping full ARIA tabpanel semantics & zero-unmount state preservation.
 */
export function DeadEndRescueThreeCornerCard({
  problem,
  primarySourceInn,
  primarySourceLabelEs,
  onOpenMbeDrawer,
  onSimulateCandidateInGraph,
  onMarkLocalUnavailable,
}: DeadEndRescueThreeCornerCardProps) {
  const hasLevel2 = (problem.level2_family_fallback?.length ?? 0) > 0;
  const hasMus = Boolean(problem.mus_certificate);
  const hasTmp = Boolean(problem.target_mechanistic_profile);
  const hasPareto = Boolean(problem.three_corner_pareto);

  const [activeCorner, setActiveCorner] = useState<"A" | "B" | "C">(
    hasLevel2 ? "B" : hasTmp || hasPareto ? "A" : "C",
  );

  if (!hasLevel2 && !hasMus && !hasTmp && !hasPareto) {
    return null;
  }

  const handleSimulateL2 = (cand: Level2FamilyLocalCandidate) => {
    if (!primarySourceInn) return;
    onSimulateCandidateInGraph({
      line_id: `l2_probe_${primarySourceInn}_to_${cand.inn_en}`.slice(0, 64),
      line_tier: "2L",
      line_label_es: `Respaldo local Nivel 2 (${cand.family_label_es}): ${cand.display_es}`.slice(0, 160),
      required_inns_en: [cand.inn_en],
      replaces_inns_en: [primarySourceInn],
      guideline_citation_es: `${cand.family_label_es} · ${cand.availability_badge_es}`.slice(0, 160),
      evidence_grade_es: "Nivel 2 · Familia Funcional Validada (E2)",
      is_enabler_addon: false,
      monitoring_thresholds_es: [cand.smpc_verification_note_es.slice(0, 136)],
    });
  };

  const handleSimulateReferenceMol = (refName: string) => {
    const clean = refName.split("(")[0].trim();
    if (!clean || !primarySourceInn) return;
    onSimulateCandidateInGraph({
      line_id: `e3_probe_${primarySourceInn}_to_${clean.toLowerCase().replace(/\s+/g, "_")}`.slice(0, 64),
      line_tier: "2L",
      line_label_es: `Prueba de referencia MBE: ${clean} en lugar de ${primarySourceLabelEs}`.slice(0, 160),
      required_inns_en: [clean],
      replaces_inns_en: [primarySourceInn],
      guideline_citation_es:
        problem.target_mechanistic_profile?.guideline_basis_es || "Referencia mecanística MBE",
      evidence_grade_es: "Referencia MBE en callejón",
      is_enabler_addon: false,
      monitoring_thresholds_es: ["Confirmar disponibilidad local y ficha técnica oficial."],
    });
  };

  return (
    <div
      data-testid="dead-end-three-corner-card"
      className="rounded-xl border-2 border-indigo-200 bg-white shadow-2xs"
    >
      {/* Compact Header + Direct CTA to MBE / Pascal Clínico Drawer */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-t-xl border-b border-indigo-100 bg-gradient-to-r from-indigo-50 via-sky-50 to-rose-50/60 px-3 py-2">
        <div className="flex flex-wrap items-center gap-1.5 text-[11px] font-extrabold text-slate-900">
          <Lock className="h-3.5 w-3.5 text-rose-700" />
          <span>Rescate en Callejón · 3 Esquinas Accionables (A / B / C)</span>
          {problem.mus_certificate && (
            <span className="rounded-full bg-rose-100 px-2 py-0.5 text-[9.5px] font-extrabold text-rose-900">
              {problem.mus_certificate.mus_constraints.length} restricción(es) ·{" "}
              {problem.mus_certificate.solver_runtime_ms.toFixed(1)} ms
            </span>
          )}
        </div>
        <button
          type="button"
          onClick={() => onOpenMbeDrawer(primarySourceInn)}
          className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-800 px-2.5 py-1 text-[10.5px] font-extrabold text-white shadow-2xs hover:bg-indigo-900"
        >
          <Compass className="h-3.5 w-3.5" />
          Escalar 2.ª–3.ª línea (MBE / Pascal Clínico)
        </button>
      </div>

      {/* 3 Corner Tabs */}
      <div role="tablist" className="grid grid-cols-1 border-b border-slate-200 bg-slate-50/70 text-[10.5px] font-extrabold sm:grid-cols-3">
        <button
          type="button"
          role="tab"
          aria-selected={activeCorner === "A"}
          onClick={() => setActiveCorner("A")}
          className={`border-b-2 px-2 py-2 text-center transition ${
            activeCorner === "A"
              ? "border-emerald-700 bg-emerald-50/70 text-emerald-950"
              : "border-transparent text-slate-600 hover:bg-white"
          }`}
        >
          Esquina A · Ideal MBE (gestión de acceso)
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={activeCorner === "B"}
          onClick={() => setActiveCorner("B")}
          className={`border-b-2 px-2 py-2 text-center transition ${
            activeCorner === "B"
              ? "border-sky-700 bg-sky-50/70 text-sky-950"
              : "border-transparent text-slate-600 hover:bg-white"
          }`}
        >
          Esquina B · Mejor respaldo local (Nivel 2)
          {hasLevel2 ? ` (${problem.level2_family_fallback?.length})` : ""}
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={activeCorner === "C"}
          onClick={() => setActiveCorner("C")}
          className={`border-b-2 px-2 py-2 text-center transition ${
            activeCorner === "C"
              ? "border-rose-700 bg-rose-50/70 text-rose-950"
              : "border-transparent text-slate-600 hover:bg-white"
          }`}
        >
          Esquina C · Protocolo + Especialista (Nivel 3)
        </button>
      </div>

      {/* Tab Body (inactive panels stay hidden in CSS so screen shows ONLY 1 compact corner!) */}
      <div className="p-3 text-[11px]">
        {/* CORNER A: Ideal MBE + Target Mechanistic Profile + Clickable Reference Molecules */}
        <div
          role="tabpanel"
          className={activeCorner === "A" ? "space-y-2.5 text-emerald-950" : "hidden"}
        >
          {problem.three_corner_pareto && (
            <div className="rounded-lg border border-emerald-200 bg-emerald-50/70 p-2.5">
              <div className="font-extrabold text-emerald-900">
                Línea MBE de referencia y gestión de acceso
              </div>
              <p className="mt-0.5 text-emerald-950">
                {problem.three_corner_pareto.corner_a_ideal_guideline_es}
              </p>
            </div>
          )}

          {problem.target_mechanistic_profile && (
            <div className="space-y-1.5 rounded-lg border border-amber-200 bg-amber-50/70 p-2.5 text-amber-950">
              <div className="flex flex-wrap items-center justify-between gap-1.5">
                <span className="font-extrabold">
                  🎯 Perfil mecanístico objetivo (sin alternativa directa disponible)
                </span>
                <span className="rounded-full bg-amber-200 px-2 py-0.5 text-[9.5px] font-extrabold">
                  E3 · Orientación mecanística
                </span>
              </div>
              <div>
                <strong>Objetivo terapéutico:</strong>{" "}
                {problem.target_mechanistic_profile.therapeutic_goal_es}
              </div>
              {problem.target_mechanistic_profile.required_mechanisms_es.length > 0 && (
                <div>
                  <strong>Mecanismo buscado:</strong>{" "}
                  {problem.target_mechanistic_profile.required_mechanisms_es.join(" · ")}
                </div>
              )}
              {problem.target_mechanistic_profile.excluded_pathways_es.length > 0 && (
                <div>
                  <strong>Vías a evitar:</strong>{" "}
                  {problem.target_mechanistic_profile.excluded_pathways_es.join(" · ")}
                </div>
              )}
              {problem.target_mechanistic_profile.example_reference_inns_es.length > 0 && (
                <div className="space-y-1 pt-0.5">
                  <div className="font-bold">
                    Moléculas de referencia en guías (clic para simular concomitancia en Grafo):
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {problem.target_mechanistic_profile.example_reference_inns_es.map((mol) => (
                      <button
                        key={`ref:${problem.problem_id}:${mol}`}
                        type="button"
                        onClick={() => handleSimulateReferenceMol(mol)}
                        className="inline-flex items-center gap-1 rounded-full bg-emerald-800 px-2.5 py-0.5 text-[10.5px] font-extrabold text-white hover:bg-emerald-900"
                      >
                        <Sparkles className="h-3 w-3" />
                        Probar {mol}
                      </button>
                    ))}
                  </div>
                </div>
              )}
              {problem.target_mechanistic_profile.guideline_basis_es && (
                <div className="text-[10.5px]">
                  <strong>Respaldo de guías:</strong>{" "}
                  {problem.target_mechanistic_profile.guideline_basis_es}
                </div>
              )}
              <div className="text-[10px] text-amber-900/90">
                {problem.target_mechanistic_profile.no_samd_disclaimer_es}
              </div>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-indigo-200 bg-indigo-50/50 px-2.5 py-2">
            <span className="text-[10.5px] font-semibold text-indigo-950">
              ¿Necesitas explorar otro peldaño de guía (ej. Escalera del dolor OMS, HTA 2.ª/3.ª línea o Pascal Clínico)?
            </span>
            <button
              type="button"
              onClick={() => onOpenMbeDrawer(primarySourceInn)}
              className="inline-flex items-center gap-1 rounded-md bg-indigo-700 px-2.5 py-1 text-[10.5px] font-extrabold text-white hover:bg-indigo-800"
            >
              <Compass className="h-3 w-3" />
              Explorar 32 Guías MBE / Clínico
            </button>
          </div>
        </div>

        {/* CORNER B: Level-2 Validated Functional Family x Local Availability */}
        <div
          role="tabpanel"
          data-testid="level2-family-local-band"
          className={activeCorner === "B" ? "space-y-2 text-sky-950" : "hidden"}
        >
          {hasLevel2 ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-1.5">
                <span className="font-extrabold">
                  🧭 Nivel 2 · Respaldo por Familia Funcional Validada × Disponibilidad Local
                </span>
                <span className="rounded-full bg-sky-200 px-2 py-0.5 text-[9.5px] font-extrabold text-sky-950">
                  E2 · Mecanística (No equivale a guía MBE)
                </span>
              </div>
              <p className="text-[10.5px] font-semibold text-sky-900">
                Aproximación farmacológica filtrada por conservación de diana (τ ≥ 0,60), vía compatible con el entorno y acceso local. Verificar indicación aprobada y ficha técnica antes de conciliar.
              </p>
              <div className="space-y-1.5">
                {(problem.level2_family_fallback || []).map((cand) => (
                  <div
                    key={`l2:${problem.problem_id}:${cand.inn_en}`}
                    className="rounded-lg border border-sky-200 bg-sky-50/40 p-2.5"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="space-y-0.5">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="text-xs font-extrabold text-slate-950">
                            {cand.display_es}
                          </span>
                          <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-extrabold text-emerald-950">
                            −{cand.risk_reduction_pct} % riesgo en simulación
                          </span>
                          <span className="rounded-full bg-sky-100 px-2 py-0.5 text-[10px] font-bold text-sky-900">
                            {cand.conservation_band_es}
                          </span>
                          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-700">
                            {cand.route_class_es}
                          </span>
                        </div>
                        <div className="text-[10.5px] text-slate-700">
                          <strong>Familia validada:</strong> {cand.family_label_es}
                          {cand.bridge_rationale_es ? ` · Puente: ${cand.bridge_rationale_es}` : ""}
                        </div>
                        <div className="text-[10.5px] font-semibold text-teal-900">
                          🏥 {cand.availability_badge_es}
                          {cand.formulation_note_es ? ` — ${cand.formulation_note_es}` : ""}
                        </div>
                        <div className="text-[10px] text-amber-900">
                          ⚠️ {cand.non_guideline_notice_es} {cand.smpc_verification_note_es}
                        </div>
                      </div>
                      <div className="flex shrink-0 flex-col gap-1">
                        <button
                          type="button"
                          onClick={() => handleSimulateL2(cand)}
                          className="inline-flex items-center justify-center gap-1 rounded-md bg-sky-800 px-2.5 py-1 text-[10px] font-extrabold text-white hover:bg-sky-900"
                        >
                          ⚡ Probar en Grafo
                        </button>
                        <button
                          type="button"
                          onClick={() => onMarkLocalUnavailable(cand.inn_en, cand.display_es)}
                          className="inline-flex items-center justify-center gap-1 rounded-md bg-white px-2 py-1 text-[10px] font-extrabold text-sky-950 ring-1 ring-sky-300 hover:bg-sky-100"
                        >
                          <Ban className="h-3 w-3" />
                          No disponible aquí
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="rounded-lg border border-sky-200 bg-sky-50/60 p-2.5 text-sky-950">
              <p>
                {problem.three_corner_pareto?.corner_b_summary_es ||
                  "Ninguna alternativa de familia funcional validada supera el umbral de conservación de diana (τ ≥ 0,60) con disponibilidad local para este escenario."}
              </p>
              <button
                type="button"
                onClick={() => onOpenMbeDrawer(primarySourceInn)}
                className="mt-2 inline-flex items-center gap-1 rounded-md bg-indigo-700 px-2.5 py-1 text-[10.5px] font-extrabold text-white hover:bg-indigo-800"
              >
                <Compass className="h-3 w-3" />
                Buscar 2.ª/3.ª línea en Guías MBE
              </button>
            </div>
          )}
        </div>

        {/* CORNER C: QuickXplain MUS Certificate + MCS Repair Levers + Specialist */}
        <div
          role="tabpanel"
          data-testid="level3-mus-certificate"
          className={activeCorner === "C" ? "space-y-2 text-rose-950" : "hidden"}
        >
          {problem.mus_certificate && (
            <>
              <div className="flex flex-wrap items-center justify-between gap-1.5">
                <span className="font-extrabold text-rose-950">
                  🔒 Nivel 3 · Certificado de Callejón Sin Salida (QuickXplain MUS)
                </span>
                <span className="rounded-full bg-rose-200 px-2 py-0.5 text-[9.5px] font-extrabold text-rose-950">
                  {problem.mus_certificate.mus_constraints.length} restricción(es) en choque ·{" "}
                  {problem.mus_certificate.solver_runtime_ms.toFixed(1)} ms
                </span>
              </div>
              <p className="font-semibold text-rose-900">{problem.mus_certificate.headline_es}</p>
              <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                {problem.mus_certificate.mus_constraints.map((mc) => (
                  <div
                    key={mc.constraint_id}
                    className="rounded-lg border border-rose-200 bg-rose-50/50 px-2.5 py-1.5 text-[10.5px]"
                  >
                    <div className="flex items-center gap-1.5 font-extrabold text-rose-950">
                      <span className="rounded bg-rose-700 px-1.5 py-0.5 text-[9.5px] text-white">
                        {mc.category_code}
                      </span>
                      <span>{mc.label_es}</span>
                    </div>
                    <p className="mt-0.5 text-[10px] text-slate-700">{mc.explanation_es}</p>
                  </div>
                ))}
              </div>
              {problem.mus_certificate.mcs_levers.length > 0 && (
                <div className="rounded-lg border border-amber-200 bg-amber-50/80 px-2.5 py-2 text-[10.5px] text-amber-950">
                  <div className="font-extrabold">Palancas de desbloqueo (Cortes Mínimos MCS):</div>
                  <ul className="mt-1 space-y-1">
                    {problem.mus_certificate.mcs_levers.map((lv) => (
                      <li key={lv.lever_id} className="flex flex-wrap items-center justify-between gap-2">
                        <span>
                          <strong>{lv.action_label_es}</strong> — {lv.unlocks_hint_es}
                        </span>
                        <button
                          type="button"
                          onClick={() => onOpenMbeDrawer(primarySourceInn)}
                          className="rounded bg-amber-900 px-2 py-0.5 text-[9.5px] font-extrabold text-white hover:bg-amber-950"
                        >
                          🧭 Explorar vía MBE
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </>
          )}

          {problem.three_corner_pareto && (
            <div className="rounded-lg border border-rose-200 bg-white p-2.5 text-[10.5px]">
              <div className="flex items-center gap-1.5 font-extrabold text-rose-900">
                <ShieldAlert className="h-3.5 w-3.5" />
                Protocolo + Especialista (Nivel 3)
              </div>
              <p className="mt-0.5 text-slate-800">
                {problem.three_corner_pareto.corner_c_irreducible_protocol_es}
              </p>
              <p className="mt-1 font-semibold text-indigo-900">
                {problem.three_corner_pareto.corner_c_specialist_referral_es}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
