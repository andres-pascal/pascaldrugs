"use client";

import { useMemo, useState } from "react";
import { CalendarPlus, Check, ClipboardCheck, Link2, Printer, QrCode, ShieldCheck } from "lucide-react";
import { downloadPlanIcs, formatResumeDateEs } from "@/lib/calendarIcs";
import { copyTextSafe } from "@/lib/mobileUtils";
import type {
  AgreedActionPlan,
  AgreedPlanDecision,
  AnalyzeResponse,
  TherapeuticOption,
} from "@/lib/types";
import { QrCodeSvg } from "./QrCodeSvg";

interface ActionPlanBuilderProps {
  data: AnalyzeResponse;
  agreedPlan: AgreedActionPlan | null;
  onChangePlan: (plan: AgreedActionPlan | null) => void;
  returnShareUrl: string;
  onPrintAgreedPlan: () => void;
}

export function ActionPlanBuilder({
  data,
  agreedPlan,
  onChangePlan,
  returnShareUrl,
  onPrintAgreedPlan,
}: ActionPlanBuilderProps) {
  const [copiedReturn, setCopiedReturn] = useState(false);

  const candidateOptions = useMemo<TherapeuticOption[]>(() => {
    const opts: TherapeuticOption[] = [];
    const seen = new Set<string>();
    for (const inter of data.interactions) {
      for (const alt of inter.structured_alternatives) {
        if (!seen.has(alt.option_id)) {
          seen.add(alt.option_id);
          opts.push(alt);
        }
      }
    }
    for (const ds of data.drugs) {
      for (const pgx of ds.pgx_findings) {
        for (const alt of pgx.structured_alternatives) {
          if (!seen.has(alt.option_id)) {
            seen.add(alt.option_id);
            opts.push(alt);
          }
        }
      }
    }
    if (opts.length === 0) {
      opts.push({
        option_id: "monitor_keep_current",
        action_type: "monitor_keep",
        target_drug_es: "Esquema completo",
        label_es: "Mantener esquema actual respetando horarios del pastillero y señales de vigilancia",
        rationale_es: "Sin modificaciones obligatorias; seguimiento clínico habitual.",
        public_formulary_friendly: true,
        monitoring_labs: [],
      });
    }
    return opts.slice(0, 8);
  }, [data]);

  const currentPlan: AgreedActionPlan = agreedPlan || {
    decisions: [],
    follow_up_labs: [],
    clinician_note_es: "",
    follow_up_days: 14,
    created_date_iso: new Date().toISOString().slice(0, 10),
  };

  const hasPlanContent =
    currentPlan.decisions.length > 0 ||
    currentPlan.follow_up_labs.length > 0 ||
    currentPlan.clinician_note_es.trim().length > 0;

  const toggleOption = (opt: TherapeuticOption) => {
    const exists = currentPlan.decisions.some((d) => d.option_id === opt.option_id);
    const nextDecisions: AgreedPlanDecision[] = exists
      ? currentPlan.decisions.filter((d) => d.option_id !== opt.option_id)
      : [
          ...currentPlan.decisions,
          {
            option_id: opt.option_id,
            action_type: opt.action_type,
            target_drug_es: opt.target_drug_es,
            label_es: opt.label_es,
            resume_days: opt.action_type === "pause_temporary" ? 14 : null,
          },
        ];
    onChangePlan({
      ...currentPlan,
      decisions: nextDecisions,
      created_date_iso: new Date().toISOString().slice(0, 10),
    });
  };

  const updateResumeDays = (optionId: string, days: number | null) => {
    onChangePlan({
      ...currentPlan,
      decisions: currentPlan.decisions.map((d) =>
        d.option_id === optionId ? { ...d, resume_days: days } : d,
      ),
    });
  };

  const toggleLab = (labName: string) => {
    const exists = currentPlan.follow_up_labs.includes(labName);
    onChangePlan({
      ...currentPlan,
      follow_up_labs: exists
        ? currentPlan.follow_up_labs.filter((l) => l !== labName)
        : [...currentPlan.follow_up_labs, labName],
      created_date_iso: new Date().toISOString().slice(0, 10),
    });
  };

  const handleCopyReturn = async () => {
    const ok = await copyTextSafe(returnShareUrl);
    if (ok) {
      setCopiedReturn(true);
      setTimeout(() => setCopiedReturn(false), 2400);
    }
  };

  return (
    <section className="no-print space-y-4 rounded-2xl border border-indigo-300 bg-indigo-50/40 p-5 shadow-xs">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="flex items-center gap-2 text-base font-bold text-indigo-950">
            <ClipboardCheck className="h-5 w-5 text-indigo-800" aria-hidden="true" />
            Constructor de Plan Acordado en Consulta (Cierre de ciclo con casa)
          </h2>
          <p className="mt-0.5 text-xs text-slate-700">
            Marca las conductas acordadas con el paciente/cuidador en 1 clic: Pascal genera un <strong>QR de retorno sin datos personales</strong> y una hoja de 1 página para el hogar.
          </p>
        </div>

        {hasPlanContent && (
          <button
            type="button"
            onClick={() => onChangePlan(null)}
            className="rounded-lg px-2.5 py-1 text-xs font-semibold text-slate-600 underline hover:text-rose-800"
          >
            Reiniciar plan
          </button>
        )}
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        {/* Left 2 columns: structured options + labs + short note */}
        <div className="space-y-3 lg:col-span-2">
          <div className="space-y-2">
            <div className="text-xs font-bold text-slate-800">1. Conductas acordadas (selección rápida):</div>
            {candidateOptions.map((opt) => {
              const selected = currentPlan.decisions.find((d) => d.option_id === opt.option_id);
              return (
                <div
                  key={opt.option_id}
                  className={`rounded-xl border p-3 transition ${
                    selected
                      ? "border-indigo-500 bg-white ring-1 ring-indigo-300"
                      : "border-slate-200 bg-white/80 hover:bg-white"
                  }`}
                >
                  <label className="flex cursor-pointer items-start gap-2.5 text-xs">
                    <input
                      type="checkbox"
                      checked={Boolean(selected)}
                      onChange={() => toggleOption(opt)}
                      className="mt-0.5 h-4 w-4 rounded border-slate-400 text-indigo-700"
                    />
                    <div className="flex-1">
                      <div className="flex flex-wrap items-center gap-1.5 font-bold text-slate-900">
                        <span>{opt.label_es}</span>
                        {opt.public_formulary_friendly && (
                          <span className="rounded bg-emerald-100 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-900">
                            Formulario público
                          </span>
                        )}
                      </div>
                      <p className="mt-0.5 text-[11px] text-slate-600">{opt.rationale_es}</p>
                    </div>
                  </label>

                  {selected && opt.action_type === "pause_temporary" && (
                    <div className="mt-2 flex flex-wrap items-center gap-2 border-t border-slate-100 pl-6 pt-2 text-[11px] text-indigo-950">
                      <span className="font-semibold">Reanudar tras:</span>
                      {[7, 10, 14].map((d) => (
                        <button
                          key={d}
                          type="button"
                          onClick={() => updateResumeDays(opt.option_id, d)}
                          className={`rounded-md px-2 py-0.5 font-bold ${
                            selected.resume_days === d
                              ? "bg-indigo-700 text-white"
                              : "bg-slate-100 text-slate-800 hover:bg-slate-200"
                          }`}
                        >
                          {d} días
                        </button>
                      ))}
                      {selected.resume_days && (
                        <span className="font-bold text-amber-900">
                          → retomar el{" "}
                          {formatResumeDateEs(currentPlan.created_date_iso, selected.resume_days)}
                        </span>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {data.monitoring_orders.length > 0 && (
            <div className="space-y-1.5">
              <div className="text-xs font-bold text-slate-800">2. Exámenes de control solicitados:</div>
              <div className="flex flex-wrap gap-1.5">
                {data.monitoring_orders.map((ord) => {
                  const active = currentPlan.follow_up_labs.includes(ord.test_name_es);
                  return (
                    <button
                      key={ord.test_name_es}
                      type="button"
                      aria-pressed={active}
                      onClick={() => toggleLab(ord.test_name_es)}
                      className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                        active
                          ? "bg-indigo-800 text-white"
                          : "bg-white text-slate-800 ring-1 ring-slate-300 hover:bg-indigo-50"
                      }`}
                    >
                      {ord.test_name_es}
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          <div>
            <label htmlFor="clinician-note" className="mb-1 block text-xs font-bold text-slate-800">
              3. Indicación breve para casa (anónima — NO escribir nombre ni RUT/DNI):
            </label>
            <textarea
              id="clinician-note"
              rows={2}
              maxLength={140}
              value={currentPlan.clinician_note_es}
              onChange={(e) =>
                onChangePlan({
                  ...currentPlan,
                  clinician_note_es: e.target.value,
                  created_date_iso: new Date().toISOString().slice(0, 10),
                })
              }
              placeholder="Ej: Pausar atorvastatina 14 días durante Pylera y retomar el día 15. Control en 3 semanas."
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-base text-slate-900 sm:text-xs"
            />
          </div>
        </div>

        {/* Right column: Return QR + 1-page Print & Copy Link */}
        <div className="flex flex-col items-center justify-between gap-3 rounded-xl border border-indigo-200 bg-white p-4 text-center">
          <div className="space-y-1">
            <div className="inline-flex items-center gap-1 text-xs font-bold text-indigo-950">
              <QrCode className="h-4 w-4 text-indigo-800" aria-hidden="true" />
              QR de retorno para Paciente / Cuidador
            </div>
            <p className="text-[11px] text-slate-600">
              Al escanearlo en casa, Pascal abre la vista Cuidador con este Plan Acordado destacado arriba.
            </p>
          </div>

          <QrCodeSvg value={returnShareUrl} size={148} expandable label="Código QR con el Plan Acordado en Consulta" />

          <div className="flex w-full flex-col gap-2">
            <button
              type="button"
              onClick={onPrintAgreedPlan}
              className="inline-flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-xl bg-indigo-800 px-3 py-2 text-xs font-bold text-white hover:bg-indigo-900"
            >
              <Printer className="h-3.5 w-3.5" aria-hidden="true" />
              Imprimir Plan Acordado (1 pág.)
            </button>
            <button
              type="button"
              onClick={() => void handleCopyReturn()}
              className="inline-flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-xl border border-indigo-300 bg-indigo-50 px-3 py-2 text-xs font-semibold text-indigo-950 hover:bg-indigo-100"
            >
              {copiedReturn ? <Check className="h-3.5 w-3.5 text-emerald-700" /> : <Link2 className="h-3.5 w-3.5" />}
              {copiedReturn ? "¡Enlace de retorno copiado!" : "Copiar enlace de retorno (#case=)"}
            </button>
            {(currentPlan.decisions.some((d) => Boolean(d.resume_days)) ||
              currentPlan.follow_up_labs.length > 0) && (
              <button
                type="button"
                onClick={() => downloadPlanIcs(currentPlan)}
                className="inline-flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50"
              >
                <CalendarPlus className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                Descargar recordatorio (.ics)
              </button>
            )}
          </div>

          <p className="flex items-center gap-1 text-[10px] text-slate-500">
            <ShieldCheck className="h-3 w-3 shrink-0 text-teal-700" aria-hidden="true" />
            Enlace en fragmento #hash · Cero PHI en servidor
          </p>
        </div>
      </div>
    </section>
  );
}
