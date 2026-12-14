"use client";

import { useState } from "react";
import {
  Award,
  BookOpenCheck,
  CalendarClock,
  CalendarPlus,
  CheckCircle2,
  Compass,
  FlaskConical,
  Landmark,
  Printer,
  ShieldCheck,
  X,
} from "lucide-react";
import { downloadPlanIcs, formatResumeDateEs } from "@/lib/calendarIcs";
import type { AgreedActionPlan, PlanEvidenceBasisKind } from "@/lib/types";

const BASIS_BADGE_STYLE: Record<PlanEvidenceBasisKind, { label: string; style: string }> = {
  local_guideline: {
    label: "Guía Int. + Local",
    style: "bg-teal-50 text-teal-950 ring-teal-300",
  },
  international_guideline: {
    label: "Guía Internacional",
    style: "bg-indigo-50 text-indigo-950 ring-indigo-300",
  },
  ebm_exploratory: {
    label: "Base MBE",
    style: "bg-violet-50 text-violet-950 ring-violet-300",
  },
  mechanism_function: {
    label: "Función / Mecanismo",
    style: "bg-sky-50 text-sky-950 ring-sky-300",
  },
  ddi_pgx: {
    label: "Seguridad DDI / PGx",
    style: "bg-amber-50 text-amber-950 ring-amber-300",
  },
  clinical_monitoring: {
    label: "Seguimiento clínico",
    style: "bg-slate-100 text-slate-800 ring-slate-300",
  },
};

interface AgreedPlanBannerProps {
  plan: AgreedActionPlan | null;
  onPrintAgreedPlan: () => void;
  onDismiss: () => void;
}

export function AgreedPlanBanner({
  plan,
  onPrintAgreedPlan,
  onDismiss,
}: AgreedPlanBannerProps) {
  const [confirmDismiss, setConfirmDismiss] = useState(false);

  if (
    !plan ||
    (plan.decisions.length === 0 &&
      plan.follow_up_labs.length === 0 &&
      !(plan.guideline_references_es && plan.guideline_references_es.length > 0) &&
      !plan.clinician_note_es.trim())
  ) {
    return null;
  }

  return (
    <section className="rounded-2xl border-2 border-indigo-400 bg-indigo-50/90 p-4 shadow-sm sm:p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-800 px-3 py-0.5 text-xs font-bold text-white">
              <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
              Plan acordado en consulta
            </span>
            <span className="text-xs font-semibold text-indigo-900">
              Registrado el {plan.created_date_iso}
            </span>
          </div>
          <p className="text-xs text-slate-700">
            Estas fueron las indicaciones acordadas con tu profesional de salud para aplicar en casa:
          </p>
        </div>

        <div className="no-print flex flex-wrap items-center gap-2">
          {(plan.decisions.some((d) => Boolean(d.resume_days)) ||
            plan.follow_up_labs.length > 0) && (
            <button
              type="button"
              onClick={() => downloadPlanIcs(plan)}
              className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-indigo-300 bg-white px-3 py-1.5 text-xs font-bold text-indigo-950 hover:bg-indigo-100"
            >
              <CalendarPlus className="h-3.5 w-3.5" aria-hidden="true" />
              Recordatorio (.ics)
            </button>
          )}
          <button
            type="button"
            onClick={onPrintAgreedPlan}
            className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl bg-indigo-800 px-3 py-1.5 text-xs font-bold text-white hover:bg-indigo-900"
          >
            <Printer className="h-3.5 w-3.5" aria-hidden="true" />
            Imprimir Plan (1 pág.)
          </button>
          {confirmDismiss ? (
            <span className="inline-flex items-center gap-1 rounded-xl border border-rose-300 bg-white px-2 py-1 text-xs">
              <span className="font-semibold text-rose-900">¿Ocultar plan?</span>
              <button
                type="button"
                onClick={() => {
                  setConfirmDismiss(false);
                  onDismiss();
                }}
                className="min-h-[32px] rounded-lg bg-rose-700 px-2.5 py-1 font-bold text-white hover:bg-rose-800"
              >
                Sí
              </button>
              <button
                type="button"
                onClick={() => setConfirmDismiss(false)}
                className="min-h-[32px] rounded-lg px-2 py-1 font-semibold text-slate-700 hover:bg-slate-100"
              >
                No
              </button>
            </span>
          ) : (
            <button
              type="button"
              onClick={() => setConfirmDismiss(true)}
              aria-label="Cerrar plan acordado"
              className="inline-flex min-h-[40px] min-w-[40px] items-center justify-center rounded-xl text-slate-600 hover:bg-white hover:text-slate-900"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          )}
        </div>
      </div>

      {plan.decisions.length > 0 && (
        <ul className="mt-3 space-y-2">
          {plan.decisions.map((dec) => {
            const kindStyle = dec.evidence_kind
              ? BASIS_BADGE_STYLE[dec.evidence_kind]
              : null;
            return (
              <li
                key={dec.option_id}
                className="space-y-1.5 rounded-xl bg-white p-3 text-xs ring-1 ring-indigo-200"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-bold text-slate-900">
                    • [{dec.target_drug_es}] {dec.label_es}
                  </span>
                  {dec.resume_days && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-bold text-amber-950 ring-1 ring-amber-300">
                      <CalendarClock className="h-3 w-3" aria-hidden="true" />
                      Reanudar el {formatResumeDateEs(plan.created_date_iso, dec.resume_days)} (tras{" "}
                      {dec.resume_days} días)
                    </span>
                  )}
                </div>

                {(dec.evidence_basis_es || dec.evidence_grade_es) && (
                  <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                    {kindStyle && (
                      <span
                        className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 font-extrabold ring-1 ${kindStyle.style}`}
                      >
                        {dec.evidence_kind === "ebm_exploratory" ? (
                          <Compass className="h-3 w-3 shrink-0" aria-hidden="true" />
                        ) : dec.evidence_kind === "mechanism_function" ? (
                          <FlaskConical className="h-3 w-3 shrink-0" aria-hidden="true" />
                        ) : dec.evidence_kind === "local_guideline" ? (
                          <Landmark className="h-3 w-3 shrink-0" aria-hidden="true" />
                        ) : dec.evidence_kind === "ddi_pgx" ? (
                          <ShieldCheck className="h-3 w-3 shrink-0" aria-hidden="true" />
                        ) : (
                          <BookOpenCheck className="h-3 w-3 shrink-0" aria-hidden="true" />
                        )}
                        {kindStyle.label}
                      </span>
                    )}
                    {dec.evidence_basis_es && (
                      <span className="font-semibold text-slate-700">
                        Basado en: <strong className="text-slate-900">{dec.evidence_basis_es}</strong>
                      </span>
                    )}
                    {dec.evidence_grade_es && (
                      <span className="inline-flex items-center gap-1 rounded-md bg-indigo-900 px-2 py-0.5 text-[10px] font-extrabold text-white">
                        <Award className="h-2.5 w-2.5 text-amber-300" aria-hidden="true" />
                        {dec.evidence_grade_es}
                      </span>
                    )}
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}

      {plan.guideline_references_es && plan.guideline_references_es.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center gap-1.5 rounded-xl bg-white/90 px-3 py-2 text-[11px] ring-1 ring-teal-200">
          <span className="inline-flex items-center gap-1 font-extrabold text-teal-950">
            <BookOpenCheck className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
            Guías de respaldo del plan:
          </span>
          {plan.guideline_references_es.map((ref) => (
            <span
              key={ref}
              className="rounded-full bg-teal-50 px-2.5 py-0.5 font-bold text-teal-950 ring-1 ring-teal-300"
            >
              {ref}
            </span>
          ))}
        </div>
      )}

      {plan.clinician_note_es.trim() && (
        <div className="mt-3 rounded-xl bg-white p-3 text-xs text-slate-900 ring-1 ring-indigo-200">
          <strong className="text-indigo-950">Nota para casa:</strong> {plan.clinician_note_es}
        </div>
      )}

      {plan.follow_up_labs.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center gap-1.5 text-xs">
          <span className="inline-flex items-center gap-1 font-bold text-indigo-950">
            <FlaskConical className="h-3.5 w-3.5" aria-hidden="true" />
            Exámenes pendientes:
          </span>
          {plan.follow_up_labs.map((lab) => (
            <span
              key={lab}
              className="rounded-lg bg-white px-2.5 py-0.5 font-semibold text-indigo-950 ring-1 ring-indigo-300"
            >
              {lab}
            </span>
          ))}
        </div>
      )}
    </section>
  );
}
