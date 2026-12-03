"use client";

import { useId, useState } from "react";
import { Activity, ChevronDown, ChevronUp, Clock } from "lucide-react";
import type {
  CareContextInput,
  ObservedSymptomInput,
  ObservedSymptomOption,
  ViewMode,
} from "@/lib/types";

interface CareContextFormProps {
  careContext: CareContextInput;
  symptomOptions: ObservedSymptomOption[];
  adherenceBarrierOptions?: { code: string; label_es: string }[];
  viewMode: ViewMode;
  onChange: (next: CareContextInput) => void;
}

export function CareContextForm({
  careContext,
  symptomOptions,
  adherenceBarrierOptions = [],
  viewMode,
  onChange,
}: CareContextFormProps) {
  const [open, setOpen] = useState(
    careContext.observed_symptoms.length > 0 || careContext.adherence_barriers.length > 0,
  );
  const panelId = useId();

  const toggleSymptom = (code: string) => {
    const exists = careContext.observed_symptoms.some((s) => s.code === code);
    const nextList: ObservedSymptomInput[] = exists
      ? careContext.observed_symptoms.filter((s) => s.code !== code)
      : [...careContext.observed_symptoms, { code, onset: "new_after_med", onset_days: null }];
    onChange({ ...careContext, observed_symptoms: nextList });
  };

  const updateOnset = (code: string, onset: ObservedSymptomInput["onset"]) => {
    onChange({
      ...careContext,
      observed_symptoms: careContext.observed_symptoms.map((s) =>
        s.code === code ? { ...s, onset } : s,
      ),
    });
  };

  const updateOnsetDays = (code: string, rawVal: string) => {
    const parsed = rawVal ? Number(rawVal) : null;
    onChange({
      ...careContext,
      observed_symptoms: careContext.observed_symptoms.map((s) =>
        s.code === code ? { ...s, onset_days: parsed } : s,
      ),
    });
  };

  const toggleBarrier = (code: string) => {
    const exists = careContext.adherence_barriers.includes(code);
    onChange({
      ...careContext,
      adherence_barriers: exists
        ? careContext.adherence_barriers.filter((b) => b !== code)
        : [...careContext.adherence_barriers, code],
    });
  };

  const totalSelected =
    careContext.observed_symptoms.length + careContext.adherence_barriers.length;

  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          aria-expanded={open}
          aria-controls={panelId}
          onClick={() => setOpen((o) => !o)}
          className="inline-flex items-center gap-2 text-xs font-semibold text-slate-900 hover:text-teal-900"
        >
          <Activity className="h-4 w-4 text-amber-700" aria-hidden="true" />
          {viewMode === "caregiver"
            ? "¿Notaste algún síntoma nuevo en casa? (opcional — Pascal lo cruza con los medicamentos)"
            : viewMode === "professional"
              ? "Síntomas reportados por paciente/cuidador (correlación RAM/DDI)"
              : "¿Has notado algún síntoma nuevo desde que tomas estos remedios? (opcional)"}
          {totalSelected > 0 && (
            <span className="rounded-full bg-amber-700 px-2 py-0.5 text-[11px] font-bold text-white">
              {totalSelected}
            </span>
          )}
          {open ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>

        {/* LATAM vs Spain dinner timing toggle for 24h pillbox */}
        <div className="inline-flex items-center gap-1.5 text-xs text-slate-700">
          <Clock className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
          <span className="hidden sm:inline">Horario comidas:</span>
          <div className="inline-flex rounded-lg border border-slate-300 bg-white p-0.5">
            <button
              type="button"
              aria-pressed={careContext.dinner_style === "latam"}
              onClick={() => onChange({ ...careContext, dinner_style: "latam" })}
              className={`rounded-md px-2 py-0.5 text-[11px] font-semibold transition ${
                careContext.dinner_style === "latam"
                  ? "bg-teal-800 text-white"
                  : "text-slate-700 hover:bg-slate-100"
              }`}
            >
              LATAM (19:30)
            </button>
            <button
              type="button"
              aria-pressed={careContext.dinner_style === "spain"}
              onClick={() => onChange({ ...careContext, dinner_style: "spain" })}
              className={`rounded-md px-2 py-0.5 text-[11px] font-semibold transition ${
                careContext.dinner_style === "spain"
                  ? "bg-teal-800 text-white"
                  : "text-slate-700 hover:bg-slate-100"
              }`}
            >
              España (21:30)
            </button>
          </div>
        </div>
      </div>

      {open && (
        <div id={panelId} className="mt-3 space-y-3 border-t border-slate-200 pt-3">
          <div className="flex flex-wrap gap-1.5">
            {symptomOptions.map((sym) => {
              const active = careContext.observed_symptoms.some((s) => s.code === sym.code);
              return (
                <button
                  key={sym.code}
                  type="button"
                  aria-pressed={active}
                  onClick={() => toggleSymptom(sym.code)}
                  className={`rounded-lg px-2.5 py-1.5 text-left text-xs font-semibold transition ${
                    active
                      ? "bg-amber-700 text-white shadow-2xs"
                      : "bg-white text-slate-800 ring-1 ring-slate-300 hover:bg-amber-50"
                  }`}
                >
                  {sym.label_es}
                </button>
              );
            })}
          </div>

          {careContext.observed_symptoms.length > 0 && (
            <div className="space-y-1.5 rounded-lg bg-white p-2.5 ring-1 ring-amber-200">
              <div className="text-[11px] font-semibold text-amber-950">
                ¿Cuándo empezó cada síntoma seleccionado?
              </div>
              {careContext.observed_symptoms.map((obs) => {
                const meta = symptomOptions.find((s) => s.code === obs.code);
                return (
                  <div
                    key={obs.code}
                    className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-800"
                  >
                    <span className="font-medium">{meta?.label_es || obs.code}</span>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <select
                        aria-label={`Inicio de ${meta?.label_es || obs.code}`}
                        value={obs.onset}
                        onChange={(e) =>
                          updateOnset(obs.code, e.target.value as ObservedSymptomInput["onset"])
                        }
                        className="rounded-lg border border-slate-300 bg-slate-50 px-2 py-1 text-xs"
                      >
                        <option value="new_after_med">Recién empezó con el remedio</option>
                        <option value="ongoing">Ya lo tenía desde antes</option>
                        <option value="unclear">No estoy seguro/a</option>
                      </select>
                      <select
                        aria-label={`Hace cuántos días notas ${meta?.label_es || obs.code}`}
                        value={obs.onset_days != null ? String(obs.onset_days) : ""}
                        onChange={(e) => updateOnsetDays(obs.code, e.target.value)}
                        className="rounded-lg border border-slate-300 bg-slate-50 px-2 py-1 text-xs"
                      >
                        <option value="">¿Hace cuánto?</option>
                        <option value="2">1–2 días</option>
                        <option value="5">3–7 días</option>
                        <option value="14">1–4 semanas</option>
                        <option value="45">&gt;1 mes</option>
                      </select>
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {adherenceBarrierOptions.length > 0 && (
            <div className="space-y-2 border-t border-slate-200 pt-2.5">
              <div className="text-[11px] font-semibold text-slate-700">
                ¿Alguna dificultad práctica en casa o coordinación? (opcional):
              </div>
              <div className="flex flex-wrap gap-1.5">
                {adherenceBarrierOptions.map((bar) => {
                  const active = careContext.adherence_barriers.includes(bar.code);
                  return (
                    <button
                      key={bar.code}
                      type="button"
                      aria-pressed={active}
                      onClick={() => toggleBarrier(bar.code)}
                      className={`rounded-lg px-2.5 py-1.5 text-left text-xs font-semibold transition ${
                        active
                          ? "bg-teal-800 text-white shadow-2xs"
                          : "bg-white text-slate-800 ring-1 ring-slate-300 hover:bg-teal-50"
                      }`}
                    >
                      {bar.label_es}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
