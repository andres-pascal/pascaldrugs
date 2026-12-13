"use client";

import { useId, useMemo, useState } from "react";
import { Activity, ChevronDown, ChevronUp, Clock, Lock, Plus, Search, X } from "lucide-react";
import { filterSymptomSuggestions } from "@/lib/symptomSuggestions";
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
  passiveSymptomText?: string;
  passiveSymptomTiming?: "new_after_med" | "ongoing" | "unclear";
  onChangePassiveSymptom?: (
    text: string,
    timing: "new_after_med" | "ongoing" | "unclear",
  ) => void;
}

export function CareContextForm({
  careContext,
  symptomOptions,
  adherenceBarrierOptions = [],
  viewMode,
  onChange,
  passiveSymptomText = "",
  passiveSymptomTiming = "new_after_med",
  onChangePassiveSymptom,
}: CareContextFormProps) {
  const [open, setOpen] = useState(
    careContext.observed_symptoms.length > 0 ||
      careContext.adherence_barriers.length > 0 ||
      passiveSymptomText.trim().length > 0,
  );
  const [symptomDraft, setSymptomDraft] = useState("");
  const panelId = useId();

  const liveSuggestions = useMemo(
    () => filterSymptomSuggestions(symptomDraft, 6),
    [symptomDraft],
  );

  const toggleSymptom = (code: string) => {
    const exists = careContext.observed_symptoms.some((s) => s.code === code);
    const nextList: ObservedSymptomInput[] = exists
      ? careContext.observed_symptoms.filter((s) => s.code !== code)
      : [...careContext.observed_symptoms, { code, onset: "new_after_med", onset_days: null }];
    onChange({ ...careContext, observed_symptoms: nextList });
  };

  const addFreeSymptomText = (phrase: string) => {
    const clean = phrase.trim();
    if (!clean || !onChangePassiveSymptom) return;
    const existing = passiveSymptomText.trim();
    if (existing.toLowerCase().includes(clean.toLowerCase())) {
      setSymptomDraft("");
      return;
    }
    const combined = existing ? `${existing}; ${clean}` : clean;
    onChangePassiveSymptom(combined.slice(0, 320), passiveSymptomTiming);
    setSymptomDraft("");
  };

  const handleSelectSuggestion = (label: string, structuredCode?: string) => {
    if (structuredCode && symptomOptions.some((o) => o.code === structuredCode)) {
      if (!careContext.observed_symptoms.some((s) => s.code === structuredCode)) {
        toggleSymptom(structuredCode);
      }
      setSymptomDraft("");
      return;
    }
    addFreeSymptomText(label);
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

  const hasFreeSymptom = passiveSymptomText.trim().length > 0;
  const totalSelected =
    careContext.observed_symptoms.length +
    careContext.adherence_barriers.length +
    (hasFreeSymptom ? 1 : 0);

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
            ? "¿Notaste algún síntoma nuevo en casa? (opcional — escribe o selecciona)"
            : viewMode === "professional"
              ? "Síntomas reportados por paciente/cuidador (escritura libre + catálogo RAM/DDI)"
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
          {/* Interactive Type-Ahead Symptom Input (Anti-nocebo: suggestions appear ONLY as user types >=2 chars) */}
          {onChangePassiveSymptom && (
            <div className="space-y-2 rounded-xl border border-teal-200/80 bg-white p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <label
                  htmlFor="care-symptom-typeahead"
                  className="text-xs font-bold text-slate-900"
                >
                  Escribe cualquier molestia con tus palabras (sugerencias al escribir):
                </label>
                <span className="inline-flex items-center gap-1 text-[11px] text-slate-500">
                  <Lock className="h-3 w-3 text-teal-700" aria-hidden="true" />
                  Solo en memoria (0 % guardado)
                </span>
              </div>
              <div className="relative">
                <div className="flex gap-2">
                  <div className="relative flex-1">
                    <Search
                      className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400"
                      aria-hidden="true"
                    />
                    <input
                      id="care-symptom-typeahead"
                      type="text"
                      maxLength={140}
                      value={symptomDraft}
                      onChange={(e) => setSymptomDraft(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" && symptomDraft.trim().length >= 2) {
                          e.preventDefault();
                          addFreeSymptomText(symptomDraft);
                        }
                      }}
                      placeholder="Ej.: temblor en manos, inquietud, sabor metálico, calambres, orina oscura, insomnio…"
                      className="min-h-[42px] w-full rounded-xl border border-slate-300 bg-slate-50/70 py-2 pl-8 pr-3 text-base text-slate-900 placeholder:text-slate-400 focus:border-teal-700 focus:bg-white focus:outline-none focus:ring-2 focus:ring-teal-600/20 sm:min-h-0 sm:text-xs"
                    />
                  </div>
                  <button
                    type="button"
                    disabled={symptomDraft.trim().length < 2}
                    onClick={() => addFreeSymptomText(symptomDraft)}
                    className="inline-flex min-h-[42px] shrink-0 items-center gap-1 rounded-xl bg-teal-800 px-3.5 py-2 text-xs font-bold text-white hover:bg-teal-900 disabled:cursor-not-allowed disabled:opacity-40 sm:min-h-0"
                  >
                    <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                    Agregar
                  </button>
                </div>

                {liveSuggestions.length > 0 && (
                  <div
                    role="listbox"
                    aria-label="Sugerencias de síntomas coincidentes"
                    className="mt-1.5 overflow-hidden rounded-xl border border-teal-200 bg-white shadow-md"
                  >
                    <div className="border-b border-slate-100 bg-slate-50 px-3 py-1 text-[10px] font-semibold text-slate-500">
                      Sugerencias coincidentes (clic para agregar) — o pulsa Enter para usar tu texto tal cual
                    </div>
                    <ul className="divide-y divide-slate-100">
                      {liveSuggestions.map((item) => (
                        <li key={item.label}>
                          <button
                            type="button"
                            onClick={() => handleSelectSuggestion(item.label, item.structuredCode)}
                            className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-xs text-slate-800 hover:bg-teal-50"
                          >
                            <span className="font-medium">{item.label}</span>
                            <span className="shrink-0 rounded-full bg-teal-50 px-2 py-0.5 text-[10px] font-semibold text-teal-800">
                              + Seleccionar
                            </span>
                          </button>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>

              {hasFreeSymptom && (
                <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-200 bg-amber-50/70 px-3 py-2 text-xs">
                  <div className="min-w-0 flex-1 text-amber-950">
                    <span className="font-bold">Molestia escrita a revisar: </span>
                    <span>{passiveSymptomText}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      aria-label="Cuándo comenzó la molestia escrita"
                      value={passiveSymptomTiming}
                      onChange={(e) =>
                        onChangePassiveSymptom(
                          passiveSymptomText,
                          e.target.value as "new_after_med" | "ongoing" | "unclear",
                        )
                      }
                      className="min-h-[38px] rounded-lg border border-amber-300 bg-white px-2.5 py-1 text-base font-medium text-slate-800 sm:min-h-0 sm:text-[11px]"
                    >
                      <option value="new_after_med">Empezó hace poco</option>
                      <option value="ongoing">Ya lo tenía antes</option>
                      <option value="unclear">No estoy seguro/a</option>
                    </select>
                    <button
                      type="button"
                      onClick={() => onChangePassiveSymptom("", "new_after_med")}
                      aria-label="Quitar molestia escrita"
                      className="rounded-lg p-1 text-amber-900 hover:bg-amber-200/70"
                    >
                      <X className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Quick structured symptom buttons */}
          <div className="space-y-1.5">
            <div className="text-[11px] font-semibold text-slate-600">
              O marca rápidamente entre los motivos más frecuentes:
            </div>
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
                        className="min-h-[38px] rounded-lg border border-slate-300 bg-slate-50 px-2 py-1 text-base sm:min-h-0 sm:text-xs"
                      >
                        <option value="new_after_med">Recién empezó con el remedio</option>
                        <option value="ongoing">Ya lo tenía desde antes</option>
                        <option value="unclear">No estoy seguro/a</option>
                      </select>
                      <select
                        aria-label={`Hace cuántos días notas ${meta?.label_es || obs.code}`}
                        value={obs.onset_days != null ? String(obs.onset_days) : ""}
                        onChange={(e) => updateOnsetDays(obs.code, e.target.value)}
                        className="min-h-[38px] rounded-lg border border-slate-300 bg-slate-50 px-2 py-1 text-base sm:min-h-0 sm:text-xs"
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
