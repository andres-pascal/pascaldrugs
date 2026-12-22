"use client";

import { useState } from "react";
import {
  AlertOctagon,
  Award,
  BookOpenCheck,
  CalendarClock,
  CalendarPlus,
  CheckCircle2,
  Compass,
  Dna,
  Droplets,
  FlaskConical,
  Landmark,
  Pill,
  Printer,
  ShieldCheck,
  X,
} from "lucide-react";
import { downloadPlanIcs, formatResumeDateEs } from "@/lib/calendarIcs";
import {
  computeLiquidEquivalence,
  formatNumberClean,
  getFrequencyLabel,
  hasAgreedPlanContent,
  POSOLOGY_STATUS_META,
  WEEKDAY_FULL_ES,
} from "@/lib/posologySafety";
import type { AgreedActionPlan, PlanEvidenceBasisKind } from "@/lib/types";

const BASIS_BADGE_STYLE: Record<PlanEvidenceBasisKind, { label: string; style: string }> = {
  duplication: {
    label: "Duplicidad resuelta",
    style: "bg-rose-50 text-rose-950 ring-rose-300",
  },
  hospital_4axis: {
    label: "Ajuste 4-Ejes Hospitalario",
    style: "bg-indigo-100 text-indigo-950 ring-indigo-300",
  },
  pgx_adjustment: {
    label: "Ajuste Farmacogenético (PGx)",
    style: "bg-indigo-100 text-indigo-950 ring-indigo-300",
  },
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
  hasUnackedCritical?: boolean;
  onPrintAgreedPlan: () => void;
  onDismiss: () => void;
}

export function AgreedPlanBanner({
  plan,
  hasUnackedCritical = false,
  onPrintAgreedPlan,
  onDismiss,
}: AgreedPlanBannerProps) {
  const [confirmDismiss, setConfirmDismiss] = useState(false);

  if (!plan || !hasAgreedPlanContent(plan)) {
    return null;
  }
  const safePlan = plan;
  const allPosologies = safePlan.posologies || [];
  const statusRank = { start: 0, adjust: 1, keep: 2, pause: 3, stop: 4 };
  const activePosologies = allPosologies
    .filter((p) => p.status === "start" || p.status === "adjust" || p.status === "keep")
    .sort((a, b) => statusRank[a.status] - statusRank[b.status]);
  const stoppedOrPaused = allPosologies.filter((p) => p.status === "stop" || p.status === "pause");
  const canDownloadIcs =
    safePlan.decisions.some((d) => Boolean(d.resume_days)) ||
    allPosologies.some((p) => p.status !== "stop" && p.frequency_code !== "prn") ||
    safePlan.follow_up_labs.length > 0;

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
          {canDownloadIcs && (
            <button
              type="button"
              disabled={hasUnackedCritical}
              onClick={() => downloadPlanIcs(safePlan)}
              className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-indigo-300 bg-white px-3 py-1.5 text-xs font-bold text-indigo-950 hover:bg-indigo-100 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <CalendarPlus className="h-3.5 w-3.5" aria-hidden="true" />
              Recordatorio (.ics)
            </button>
          )}
          <button
            type="button"
            disabled={hasUnackedCritical}
            onClick={onPrintAgreedPlan}
            className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl bg-indigo-800 px-3 py-1.5 text-xs font-bold text-white hover:bg-indigo-900 disabled:cursor-not-allowed disabled:opacity-50"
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

      {/* Critical Posology Lock Guard (blocks Print/ICS until clinician resolves or validates) */}
      {hasUnackedCritical && (
        <div
          role="alert"
          className="mt-3 flex items-start gap-2 rounded-xl border-2 border-rose-500 bg-rose-50 p-3 text-xs font-bold text-rose-950"
        >
          <AlertOctagon className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
          <span>
            Bloqueo de seguridad activo: este borrador de plan contiene una alerta posológica crítica sin verificar por el profesional. La impresión y el calendario permanecen bloqueados hasta revisarlo en vista Profesional.
          </span>
        </div>
      )}

      {/* Agreed Posology Summary Block (Top Priority for Home Caregiver / Patient!) */}
      {(activePosologies.length > 0 || stoppedOrPaused.length > 0) && (
        <div className="mt-3 space-y-2.5">
          {activePosologies.length > 0 && (
            <div className="space-y-2 rounded-xl bg-white p-3 ring-1 ring-indigo-200">
              <div className="flex items-center gap-1.5 text-xs font-extrabold text-indigo-950">
                <Pill className="h-4 w-4 text-teal-700" aria-hidden="true" />
                Pauta acordada por medicamento ({activePosologies.length})
              </div>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                {activePosologies.map((p) => {
                  const isLiquid =
                    p.dose_unit === "mL" || p.dose_unit === "gotas" || Boolean(p.conc_mg && p.conc_ml);
                  const eq = computeLiquidEquivalence(p);
                  const isWeekly = p.frequency_code === "weekly";
                  return (
                    <div
                      key={`banner-pos-${p.drug_inn_en}`}
                      className="space-y-1 rounded-xl border border-slate-200 bg-slate-50/70 p-2.5 text-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-1">
                        <strong className="text-slate-900">{p.drug_display_es}</strong>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-extrabold ring-1 ${POSOLOGY_STATUS_META[p.status].badgeCls}`}
                        >
                          {POSOLOGY_STATUS_META[p.status].short_es}
                        </span>
                      </div>

                      <div className="font-extrabold text-teal-950">
                        {typeof p.dose_value === "number" && p.dose_value > 0
                          ? `${formatNumberClean(p.dose_value)} ${p.dose_unit || "mg"}`
                          : "Confirmar dosis"}
                        {p.frequency_code ? ` · ${getFrequencyLabel(p.frequency_code)}` : ""}
                        {p.duration_days && p.duration_days > 0
                          ? ` · ${p.duration_days} días (hasta ${formatResumeDateEs(safePlan.created_date_iso, p.duration_days)})`
                          : " · Continuo"}
                      </div>

                      {isWeekly && (
                        <div className="rounded-lg bg-amber-100 px-2 py-1 text-[11px] font-extrabold text-amber-950 ring-1 ring-amber-300">
                          SOLO 1 DÍA POR SEMANA: Todos los{" "}
                          {p.weekly_day ? WEEKDAY_FULL_ES[p.weekly_day] : "(confirmar día)"} — NO tomar a diario
                        </div>
                      )}

                      {isLiquid && (
                        <div className="flex items-start gap-1.5 rounded-lg bg-sky-100/80 px-2 py-1 text-[11px] font-bold text-sky-950 ring-1 ring-sky-300">
                          <Droplets className="mt-0.5 h-3.5 w-3.5 shrink-0 text-sky-800" aria-hidden="true" />
                          <span>
                            {p.conc_mg && p.conc_ml
                              ? `FRASCO: ${formatNumberClean(p.conc_mg)} mg/${formatNumberClean(p.conc_ml)} mL`
                              : "Confirmar concentración del frasco"}
                            {eq.mgPerDose !== null ? ` (= ${formatNumberClean(eq.mgPerDose)} mg/toma)` : ""}
                            {p.dose_unit === "mg" && eq.mlPerDose !== null
                              ? ` (= ${formatNumberClean(eq.mlPerDose)} mL/toma)`
                              : ""}{" "}
                            · Medir SIEMPRE con jeringa oral graduada en mL (nunca cuchara de cocina).
                          </span>
                        </div>
                      )}

                      {p.timing_note_es && (
                        <div className="text-[11px] text-slate-700">• {p.timing_note_es}</div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {stoppedOrPaused.length > 0 && (
            <div className="space-y-1.5 rounded-xl border-2 border-rose-400 bg-rose-50/90 p-3 text-xs text-rose-950">
              <div className="flex items-center gap-1.5 font-extrabold">
                <AlertOctagon className="h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
                Medicamentos SUSPENDIDOS o PAUSADOS (retirar / no tomar hoy)
              </div>
              <ul className="space-y-1">
                {stoppedOrPaused.map((p) => (
                  <li key={`banner-stop-${p.drug_inn_en}`} className="flex flex-wrap items-center gap-1.5">
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-extrabold ${
                        p.status === "stop"
                          ? "bg-rose-700 text-white"
                          : "bg-amber-700 text-white"
                      }`}
                    >
                      {p.status === "stop" ? "SUSPENDIDO" : "PAUSADO"}
                    </span>
                    <strong className={p.status === "stop" ? "line-through" : ""}>
                      {p.drug_display_es}
                    </strong>
                    <span>
                      {p.status === "stop"
                        ? "— Dejar de tomar y retirar del pastillero"
                        : p.resume_days
                          ? `— No tomar hoy · Reanudar el ${formatResumeDateEs(safePlan.created_date_iso, p.resume_days)} (tras ${p.resume_days} días)`
                          : "— No tomar hoy · Confirmar fecha de reanudación"}
                    </span>
                    {p.timing_note_es ? <span className="italic">({p.timing_note_es})</span> : null}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Pharmacogenomic Adjustment Constancia Block (returned from consultation!) */}
      {(safePlan.pgx_adjustments?.length ?? 0) > 0 && (
        <div className="mt-3 space-y-2 rounded-xl border-2 border-indigo-300 bg-white p-3 text-xs">
          <div className="flex items-center gap-1.5 font-extrabold text-indigo-950">
            <Dna className="h-4 w-4 text-indigo-700 shrink-0" aria-hidden="true" />
            Constancia de ajuste farmacogenético ({safePlan.pgx_adjustments!.length})
          </div>
          <ul className="space-y-1.5">
            {safePlan.pgx_adjustments!.map((adj) => {
              const isExp =
                adj.evidence_status === "exploratory_raw_unconfirmed" ||
                adj.action === "confirm_exploratory_lab";
              return (
                <li
                  key={adj.id}
                  className={`rounded-lg px-2.5 py-2 text-slate-900 ring-1 ${
                    isExp ? "bg-amber-50/80 ring-amber-300" : "bg-indigo-50/70 ring-indigo-200"
                  }`}
                >
                  <div className="flex flex-wrap items-center gap-1.5 font-bold">
                    <span
                      className={`rounded px-1.5 py-0.5 font-mono-code text-[10px] text-white ${
                        isExp ? "bg-amber-700" : "bg-indigo-800"
                      }`}
                    >
                      {adj.gene}
                      {adj.diplotype ? ` ${adj.diplotype}` : ""}
                      {adj.phenotype ? ` (${adj.phenotype})` : ""}
                      {isExp ? " · SIN CONFIRMAR" : ""}
                    </span>
                    <span>{adj.summary_es}</span>
                  </div>
                  {adj.evidence_basis_es && (
                    <div className={`mt-0.5 text-[11px] ${isExp ? "text-amber-950" : "text-indigo-900"}`}>
                      Respaldo: <strong>{adj.evidence_basis_es}</strong>
                    </div>
                  )}
                  {isExp && adj.technique_limitations_es && (
                    <div className="mt-0.5 text-[10.5px] text-amber-900">
                      Límite técnico: {adj.technique_limitations_es}
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
          <p className="text-[11px] text-slate-600">
            Tu equipo de salud adaptó esta pauta considerando tu perfil farmacogenético; sigue las dosis acordadas y nunca cambies un medicamento por tu cuenta.
          </p>
        </div>
      )}

      {safePlan.decisions.length > 0 && (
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
                        {dec.evidence_kind === "pgx_adjustment" ? (
                          <Dna className="h-3 w-3 shrink-0" aria-hidden="true" />
                        ) : dec.evidence_kind === "ebm_exploratory" ? (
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

      {safePlan.follow_up_labs.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center gap-1.5 text-xs">
          <span className="inline-flex items-center gap-1 font-bold text-indigo-950">
            <FlaskConical className="h-3.5 w-3.5" aria-hidden="true" />
            Exámenes pendientes:
          </span>
          {safePlan.follow_up_labs.map((lab) => (
            <span
              key={lab}
              className="rounded-lg bg-white px-2.5 py-0.5 font-semibold text-indigo-950 ring-1 ring-indigo-300"
            >
              {lab}
            </span>
          ))}
        </div>
      )}

      <p className="mt-3 border-t border-indigo-200 pt-2 text-[11px] leading-relaxed text-slate-600">
        <strong>Hoja informativa del plan acordado — no reemplaza la receta médica oficial vigente.</strong> Ante cualquier diferencia con el envase (especialmente concentración <code>mg/mL</code> en jarabes/gotas), confirma con tu médico o farmacéutico antes de administrar.
      </p>
    </section>
  );
}
