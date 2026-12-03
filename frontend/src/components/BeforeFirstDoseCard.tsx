"use client";

import {
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  Copy,
  HelpCircle,
  MessageSquare,
  ShieldAlert,
} from "lucide-react";
import type {
  AllergyAlert,
  BeforeFirstDoseSummary,
  DuplicateIngredientAlert,
  ViewMode,
} from "@/lib/types";

interface BeforeFirstDoseCardProps {
  beforeFirstDose: BeforeFirstDoseSummary | null;
  duplicateAlerts: DuplicateIngredientAlert[];
  allergyAlerts?: AllergyAlert[];
  viewMode: ViewMode;
}

export function BeforeFirstDoseCard({
  beforeFirstDose,
  duplicateAlerts,
  allergyAlerts = [],
  viewMode,
}: BeforeFirstDoseCardProps) {
  if (!beforeFirstDose && duplicateAlerts.length === 0 && allergyAlerts.length === 0) return null;

  const verdictStyle = {
    hold_and_confirm: {
      border: "border-rose-300 bg-rose-50/90",
      badge: "bg-rose-800 text-white",
      badgeLabel: "Confirmar antes de la próxima toma",
      icon: AlertOctagon,
      iconColor: "text-rose-800",
    },
    caution_adjust_schedule: {
      border: "border-amber-300 bg-amber-50/90",
      badge: "bg-amber-800 text-white",
      badgeLabel: "Organizar horarios / vigilar",
      icon: AlertTriangle,
      iconColor: "text-amber-800",
    },
    no_major_new_clash: {
      border: "border-emerald-300 bg-emerald-50/80",
      badge: "bg-emerald-800 text-white",
      badgeLabel: "Sin choques mayores detectados",
      icon: CheckCircle2,
      iconColor: "text-emerald-800",
    },
    incomplete_check: {
      border: "border-slate-400 bg-slate-100",
      badge: "bg-slate-800 text-white",
      badgeLabel: "Revisión incompleta",
      icon: HelpCircle,
      iconColor: "text-slate-800",
    },
  };

  return (
    <div className="space-y-3">
      {/* Allergy & Excipient Intolerance Banner (visible in ALL 3 lenses!) */}
      {allergyAlerts.length > 0 && (
        <section className="rounded-2xl border-2 border-rose-500 bg-rose-50/95 p-4 shadow-sm">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-rose-800 text-white">
              <AlertOctagon className="h-5 w-5" aria-hidden="true" />
            </div>
            <div className="flex-1 space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-full bg-rose-800 px-2.5 py-0.5 text-xs font-bold text-white">
                  ALERTA DE ALERGIA / EXCIPIENTES ({allergyAlerts.length})
                </span>
                <span className="text-xs font-semibold text-rose-950">
                  Confirmar antes de tomar cualquier dosis
                </span>
              </div>
              {allergyAlerts.map((al, idx) => (
                <div
                  key={`${al.tag}-${al.drug_inn_en}-${idx}`}
                  className={`rounded-xl bg-white p-3 ring-1 ${
                    al.severity === "major" ? "ring-rose-300" : "ring-amber-300"
                  }`}
                >
                  <div className="flex flex-wrap items-center gap-2 text-xs font-bold text-slate-900">
                    <span>{al.label_es}</span>
                    <span className="rounded bg-rose-100 px-2 py-0.5 text-[11px] text-rose-950">
                      {al.drug_inn_es}
                    </span>
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-800">
                    {viewMode === "professional" ? al.clinical_detail_es : al.patient_summary_es}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* Hidden Active-Ingredient Duplication Banner (visible in ALL 3 lenses!) */}
      {duplicateAlerts.length > 0 && (
        <section className="rounded-2xl border-2 border-rose-400 bg-rose-50 p-4 shadow-sm">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-rose-800 text-white">
              <Copy className="h-5 w-5" aria-hidden="true" />
            </div>
            <div className="flex-1 space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-full bg-rose-800 px-2.5 py-0.5 text-xs font-bold text-white">
                  ¡DUPLICIDAD OCULTA DETECTADA!
                </span>
                <span className="text-xs font-semibold text-rose-900">
                  Mismo medicamento en cajas o marcas distintas
                </span>
              </div>
              {duplicateAlerts.map((dup) => (
                <div key={dup.inn_en} className="rounded-xl bg-white p-3 ring-1 ring-rose-200">
                  <div className="text-sm font-bold text-rose-950">{dup.title_es}</div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-800">
                    {viewMode === "professional"
                      ? dup.clinical_detail_es
                      : viewMode === "caregiver"
                        ? dup.caregiver_action_es
                        : dup.patient_summary_es}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* Moment A Verdict Card — enabled for BOTH Patient & Caregiver lenses! */}
      {beforeFirstDose && viewMode !== "professional" && (
        <section
          className={`rounded-2xl border p-4 shadow-xs ${verdictStyle[beforeFirstDose.verdict].border}`}
        >
          <div className="flex items-start gap-3">
            {(() => {
              const Icon = verdictStyle[beforeFirstDose.verdict].icon;
              return (
                <Icon
                  className={`mt-0.5 h-6 w-6 shrink-0 ${verdictStyle[beforeFirstDose.verdict].iconColor}`}
                  aria-hidden="true"
                />
              );
            })()}
            <div className="flex-1 space-y-2.5">
              <div className="flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-1 text-xs font-bold uppercase tracking-wide text-slate-700">
                  <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
                  {viewMode === "caregiver"
                    ? "Antes de dar la primera dosis"
                    : "Antes de tu próxima toma"}
                </span>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${verdictStyle[beforeFirstDose.verdict].badge}`}
                >
                  {verdictStyle[beforeFirstDose.verdict].badgeLabel}
                </span>
              </div>

              <p className="text-sm font-semibold leading-snug text-slate-900">
                {viewMode === "patient" && beforeFirstDose.headline_patient_es
                  ? beforeFirstDose.headline_patient_es
                  : beforeFirstDose.headline_caregiver_es}
              </p>

              {beforeFirstDose.clashing_pairs_es.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {beforeFirstDose.clashing_pairs_es.map((pair) => (
                    <span
                      key={pair}
                      className="rounded-lg bg-white px-2.5 py-1 text-xs font-bold text-rose-950 ring-1 ring-rose-300"
                    >
                      {pair}
                    </span>
                  ))}
                </div>
              )}

              {(() => {
                const qs =
                  viewMode === "patient" &&
                  beforeFirstDose.patient_quick_questions_es &&
                  beforeFirstDose.patient_quick_questions_es.length > 0
                    ? beforeFirstDose.patient_quick_questions_es
                    : beforeFirstDose.pharmacist_quick_questions_es;
                if (qs.length === 0) return null;
                return (
                  <div className="rounded-xl bg-white/95 p-3 ring-1 ring-slate-200">
                    <div className="mb-1.5 flex items-center gap-1.5 text-xs font-bold text-teal-950">
                      <MessageSquare className="h-3.5 w-3.5 text-teal-800" aria-hidden="true" />
                      Qué preguntar hoy en la farmacia o consulta:
                    </div>
                    <ul className="space-y-1 text-xs text-slate-800">
                      {qs.map((q, idx) => (
                        <li key={idx}>• {q}</li>
                      ))}
                    </ul>
                  </div>
                );
              })()}
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
