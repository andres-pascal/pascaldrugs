"use client";

import { useState } from "react";
import {
  AlertOctagon,
  AlertTriangle,
  CalendarDays,
  CheckCircle2,
  Clock,
  Eye,
  Info,
  Pill,
  Printer,
  RotateCcw,
  ShieldAlert,
  SlidersHorizontal,
  Sparkles,
  Utensils,
} from "lucide-react";
import {
  buildDefaultPrintableScheduleConfig,
  computeEndDateShortEs,
  DURATION_QUICK_OPTIONS,
  FOOD_PRESETS,
  formatShortDateEs,
  FREQUENCY_PRESETS,
  resolveScheduleRow,
} from "@/lib/schedulePrintUtils";
import type {
  AnalyzeResponse,
  DailySchedulePlan,
  PrintableScheduleConfig,
  PrintableScheduleRowOverride,
  ScheduleSlotGroup,
  ViewMode,
} from "@/lib/types";
import { PrintableScheduleSheetBody } from "./PrintSheetRenderer";

interface DailyPillboxScheduleProps {
  schedule: DailySchedulePlan | null;
  viewMode: ViewMode;
  isChildUnder12?: boolean;
  fullData?: AnalyzeResponse | null;
  analyzedAt?: string;
  scheduleConfig?: PrintableScheduleConfig | null;
  onChangeScheduleConfig?: (next: PrintableScheduleConfig) => void;
  onPrintFridgeSheet?: () => void;
}

const NON_DAILY_SLOT_IDS = new Set(["weekly_fixed", "single_dose", "prn_as_needed"]);

export function DailyPillboxSchedule({
  schedule,
  viewMode,
  isChildUnder12 = false,
  fullData,
  analyzedAt = "",
  scheduleConfig,
  onChangeScheduleConfig,
  onPrintFridgeSheet,
}: DailyPillboxScheduleProps) {
  const [showEditor, setShowEditor] = useState(false);
  const [showPrintPreview, setShowPrintPreview] = useState(false);

  if (!schedule || schedule.slots.length === 0) return null;

  const activeConfig: PrintableScheduleConfig =
    scheduleConfig ?? buildDefaultPrintableScheduleConfig(schedule);

  const holdSlot: ScheduleSlotGroup | undefined = schedule.slots.find(
    (s) => s.slot_id === "hold_confirm" && s.items.length > 0,
  );
  const dailySlots = schedule.slots.filter(
    (s) => s.slot_id !== "hold_confirm" && !NON_DAILY_SLOT_IDS.has(s.slot_id) && s.items.length > 0,
  );
  const nonDailySlots = schedule.slots.filter(
    (s) => NON_DAILY_SLOT_IDS.has(s.slot_id) && s.items.length > 0,
  );
  const editableEntries = [...dailySlots, ...nonDailySlots].flatMap((slot) =>
    slot.items.map((item) => ({ slot, item })),
  );

  const updateConfig = (patch: Partial<PrintableScheduleConfig>) => {
    if (!onChangeScheduleConfig) return;
    onChangeScheduleConfig({ ...activeConfig, ...patch });
  };

  const updateRow = (
    drugInnEn: string,
    slotSuggestedTime: string,
    item: ScheduleSlotGroup["items"][number],
    patch: Partial<PrintableScheduleRowOverride>,
  ) => {
    if (!onChangeScheduleConfig) return;
    const base = resolveScheduleRow(item, slotSuggestedTime, activeConfig);
    onChangeScheduleConfig({
      ...activeConfig,
      rowOverrides: {
        ...activeConfig.rowOverrides,
        [drugInnEn]: { ...base, ...patch },
      },
    });
  };

  const handleResetDefaults = () => {
    if (!onChangeScheduleConfig) return;
    onChangeScheduleConfig(buildDefaultPrintableScheduleConfig(schedule));
  };

  const preloadedInteractions = schedule.preloaded_interactions_es || [];
  const preloadedRecommendations = schedule.preloaded_recommendations_es || [];

  return (
    <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Clock className="h-5 w-5 text-teal-800" aria-hidden="true" />
            {isChildUnder12
              ? "Guía de tomas, días y horarios infantiles (confirmar mL según peso)"
              : viewMode === "caregiver"
                ? "Pastillero, días y horarios sugeridos (imprimible)"
                : viewMode === "professional"
                  ? "Esquema posológico imprimible (días, horarios, comidas e interacciones)"
                  : "Tu horario de medicamentos (días, horas y comidas)"}
          </h2>
          <p className="mt-0.5 text-xs text-slate-600">
            {isChildUnder12
              ? "Las dosis pediátricas se miden siempre con jeringa en mL según peso; puedes ajustar días y horarios antes de imprimir."
              : "Precargado con horarios, días estimados, tomas con/sin comida, interacciones y recomendaciones prácticas. Puedes ajustarlo y generar el PDF en 1 clic."}
          </p>
        </div>

        <div className="no-print flex flex-wrap items-center gap-2">
          {onChangeScheduleConfig && editableEntries.length > 0 && (
            <button
              type="button"
              onClick={() => setShowEditor((prev) => !prev)}
              aria-expanded={showEditor}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition ${
                showEditor
                  ? "border-indigo-400 bg-indigo-50 text-indigo-950"
                  : "border-slate-300 bg-slate-50 text-slate-800 hover:border-teal-300 hover:bg-teal-50/70"
              }`}
            >
              <SlidersHorizontal className="h-3.5 w-3.5" aria-hidden="true" />
              {showEditor ? "Ocultar personalizador" : "Personalizar días y horarios"}
            </button>
          )}
          {fullData && (
            <button
              type="button"
              onClick={() => setShowPrintPreview((prev) => !prev)}
              aria-expanded={showPrintPreview}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition ${
                showPrintPreview
                  ? "border-amber-400 bg-amber-50 text-amber-950"
                  : "border-slate-300 bg-white text-slate-800 hover:border-amber-300 hover:bg-amber-50/60"
              }`}
            >
              <Eye className="h-3.5 w-3.5" aria-hidden="true" />
              {showPrintPreview ? "Ocultar vista previa PDF" : "Vista previa de la hoja"}
            </button>
          )}
          {onPrintFridgeSheet && (
            <button
              type="button"
              onClick={onPrintFridgeSheet}
              className="inline-flex items-center gap-1.5 rounded-xl border border-teal-700 bg-teal-700 px-3.5 py-1.5 text-xs font-semibold text-white shadow-xs transition hover:bg-teal-800"
            >
              <Printer className="h-3.5 w-3.5" aria-hidden="true" />
              Imprimir Horario (PDF)
            </button>
          )}
        </div>
      </div>

      {/* LIVE ON-SCREEN PAPER PREVIEW OF THE EXACT PRINTED SHEET */}
      {showPrintPreview && fullData && (
        <div className="no-print space-y-2.5 rounded-2xl border-2 border-slate-300 bg-slate-100/90 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-bold text-slate-800">
              Vista previa exacta de la hoja imprimible (se actualiza en vivo con tus cambios)
            </span>
            {onPrintFridgeSheet && (
              <button
                type="button"
                onClick={onPrintFridgeSheet}
                className="inline-flex items-center gap-1 rounded-lg bg-teal-700 px-3 py-1 text-[11px] font-bold text-white hover:bg-teal-800"
              >
                <Printer className="h-3.5 w-3.5" aria-hidden="true" />
                Imprimir / Guardar PDF
              </button>
            )}
          </div>
          <div className="rounded-xl border border-slate-300 bg-white p-5 shadow-md">
            <PrintableScheduleSheetBody
              data={fullData}
              analyzedAt={analyzedAt}
              scheduleConfig={activeConfig}
            />
          </div>
        </div>
      )}

      {/* INTERACTIVE PRINTABLE SCHEDULE CUSTOMIZER (100% client-side, 0% PHI) */}
      {showEditor && onChangeScheduleConfig && editableEntries.length > 0 && (
        <div className="no-print space-y-4 rounded-2xl border-2 border-indigo-200 bg-indigo-50/40 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-indigo-200/80 pb-3">
            <div>
              <h3 className="flex items-center gap-1.5 text-sm font-bold text-indigo-950">
                <SlidersHorizontal className="h-4 w-4 text-indigo-700" aria-hidden="true" />
                Personalizador del horario para imprimir (precargado por Pascal)
              </h3>
              <p className="text-[11px] text-slate-700">
                Ajusta los días exactos, frecuencia, horarios, comidas o notas clínicas de tu receta. Los cambios se
                reflejan al instante al pulsar <strong>Imprimir Horario (PDF)</strong> y no salen de tu navegador.
              </p>
            </div>
            <button
              type="button"
              onClick={handleResetDefaults}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-100"
            >
              <RotateCcw className="h-3 w-3" aria-hidden="true" />
              Restablecer precargados
            </button>
          </div>

          {/* Global print controls: Start date, checklist type, preloaded sections toggles */}
          <div className="grid gap-3 rounded-xl border border-indigo-100 bg-white p-3 text-xs sm:grid-cols-2 lg:grid-cols-3">
            <div className="space-y-1">
              <label htmlFor="schedule-start-date" className="block font-bold text-slate-800">
                Fecha de inicio del horario
              </label>
              <input
                id="schedule-start-date"
                type="date"
                value={activeConfig.startDateIso}
                onChange={(e) => updateConfig({ startDateIso: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs text-slate-900 focus:border-teal-600 focus:outline-none"
              />
              <span className="block text-[10px] text-slate-500">
                Calcula automáticamente el día de término para ciclos finitos.
              </span>
            </div>

            <div className="space-y-1">
              <span className="block font-bold text-slate-800">Casillas de control al imprimir</span>
              <div className="flex flex-wrap gap-1.5">
                {(
                  [
                    { id: "days_grid", label: "Por días (D1–D14)" },
                    { id: "weekdays", label: "Semanal (L–D)" },
                    { id: "none", label: "Sin casillas" },
                  ] as const
                ).map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => updateConfig({ checklistMode: opt.id })}
                    className={`rounded-lg px-2.5 py-1 text-[11px] font-semibold transition ${
                      activeConfig.checklistMode === opt.id
                        ? "bg-teal-700 text-white"
                        : "border border-slate-300 bg-slate-50 text-slate-700 hover:bg-slate-100"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-1.5">
              <span className="block font-bold text-slate-800">Bloques precargados en el PDF</span>
              <label className="flex items-center gap-1.5 text-[11px] text-slate-700">
                <input
                  type="checkbox"
                  checked={activeConfig.includeInteractions}
                  onChange={(e) => updateConfig({ includeInteractions: e.target.checked })}
                  className="rounded border-slate-300 text-teal-700"
                />
                Interacciones y separaciones ({preloadedInteractions.length})
              </label>
              <label className="flex items-center gap-1.5 text-[11px] text-slate-700">
                <input
                  type="checkbox"
                  checked={activeConfig.includeRecommendations}
                  onChange={(e) => updateConfig({ includeRecommendations: e.target.checked })}
                  className="rounded border-slate-300 text-teal-700"
                />
                Recomendaciones prácticas ({preloadedRecommendations.length})
              </label>
              <label className="flex items-center gap-1.5 text-[11px] text-slate-700">
                <input
                  type="checkbox"
                  checked={activeConfig.includeUrgentAlarms}
                  onChange={(e) => updateConfig({ includeUrgentAlarms: e.target.checked })}
                  className="rounded border-slate-300 text-teal-700"
                />
                Señales de urgencias y no suspender
              </label>
            </div>
          </div>

          {/* Per-drug editable schedule cards */}
          <div className="space-y-2.5">
            {editableEntries.map(({ slot, item }) => {
              const row = resolveScheduleRow(item, slot.suggested_time_es, activeConfig);
              const endShort = computeEndDateShortEs(activeConfig.startDateIso, row.duration_days);
              return (
                <div
                  key={`edit-${item.drug_inn_en}`}
                  className="space-y-2.5 rounded-xl border border-slate-200 bg-white p-3.5 shadow-2xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2">
                    <div className="flex items-center gap-2">
                      <Pill className="h-4 w-4 text-teal-700" aria-hidden="true" />
                      <span className="text-xs font-extrabold text-slate-900">{item.drug_inn_es}</span>
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                          item.is_chronic ? "bg-slate-100 text-slate-700" : "bg-teal-100 text-teal-900"
                        }`}
                      >
                        {item.is_chronic ? "Habitual" : "Nuevo"}
                      </span>
                    </div>
                    {endShort && row.duration_days ? (
                      <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-[11px] font-bold text-teal-900 ring-1 ring-teal-200">
                        {row.duration_days} días · {formatShortDateEs(activeConfig.startDateIso).slice(0, 5)} →{" "}
                        {endShort}
                      </span>
                    ) : (
                      <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700">
                        {row.duration_label_es}
                      </span>
                    )}
                  </div>

                  <div className="grid gap-2.5 text-xs md:grid-cols-2 lg:grid-cols-4">
                    {/* Dose */}
                    <div className="space-y-1">
                      <label className="block text-[11px] font-bold text-slate-700">Dosis (opcional)</label>
                      <input
                        type="text"
                        value={row.dose_text}
                        onChange={(e) =>
                          updateRow(item.drug_inn_en, slot.suggested_time_es, item, {
                            dose_text: e.target.value,
                          })
                        }
                        placeholder="Ej: 500 mg / 1 comp."
                        className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs text-slate-900 focus:border-teal-600 focus:outline-none"
                      />
                    </div>

                    {/* Frequency + auto-times */}
                    <div className="space-y-1">
                      <label className="block text-[11px] font-bold text-slate-700">Frecuencia</label>
                      <select
                        value={
                          FREQUENCY_PRESETS.some((p) => p.label === row.frequency_label_es)
                            ? row.frequency_label_es
                            : "__custom__"
                        }
                        onChange={(e) => {
                          const chosen = FREQUENCY_PRESETS.find((p) => p.label === e.target.value);
                          if (chosen) {
                            updateRow(item.drug_inn_en, slot.suggested_time_es, item, {
                              frequency_label_es: chosen.label,
                              times_text: chosen.defaultTimes,
                            });
                          }
                        }}
                        className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-900 focus:border-teal-600 focus:outline-none"
                      >
                        {!FREQUENCY_PRESETS.some((p) => p.label === row.frequency_label_es) && (
                          <option value="__custom__">{row.frequency_label_es}</option>
                        )}
                        {FREQUENCY_PRESETS.map((p) => (
                          <option key={p.label} value={p.label}>
                            {p.label}
                          </option>
                        ))}
                      </select>
                    </div>

                    {/* Exact Times */}
                    <div className="space-y-1">
                      <label className="block text-[11px] font-bold text-slate-700">Horarios exactos</label>
                      <input
                        type="text"
                        value={row.times_text}
                        onChange={(e) =>
                          updateRow(item.drug_inn_en, slot.suggested_time_es, item, {
                            times_text: e.target.value,
                          })
                        }
                        placeholder="Ej: 08:00 · 20:00"
                        className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 font-mono-code text-xs text-slate-900 focus:border-teal-600 focus:outline-none"
                      />
                    </div>

                    {/* Duration in days */}
                    <div className="space-y-1">
                      <label className="block text-[11px] font-bold text-slate-700">Por cuántos días</label>
                      <div className="flex items-center gap-1.5">
                        <input
                          type="number"
                          min={1}
                          max={365}
                          value={row.duration_days ?? ""}
                          onChange={(e) => {
                            const raw = e.target.value.trim();
                            if (!raw) {
                              updateRow(item.drug_inn_en, slot.suggested_time_es, item, {
                                duration_days: null,
                                duration_label_es: "Uso continuo (crónico)",
                              });
                            } else {
                              const n = Math.max(1, Math.min(365, Number(raw) || 1));
                              updateRow(item.drug_inn_en, slot.suggested_time_es, item, {
                                duration_days: n,
                                duration_label_es: n === 1 ? "1 día (dosis única)" : `${n} días`,
                              });
                            }
                          }}
                          placeholder="Días"
                          className="w-20 rounded-lg border border-slate-300 px-2 py-1.5 text-xs text-slate-900 focus:border-teal-600 focus:outline-none"
                        />
                        <input
                          type="text"
                          value={row.duration_label_es}
                          onChange={(e) =>
                            updateRow(item.drug_inn_en, slot.suggested_time_es, item, {
                              duration_label_es: e.target.value,
                            })
                          }
                          aria-label={`Etiqueta de duración para ${item.drug_inn_es}`}
                          className="min-w-0 flex-1 rounded-lg border border-slate-300 px-2 py-1.5 text-xs text-slate-900 focus:border-teal-600 focus:outline-none"
                        />
                      </div>
                    </div>
                  </div>

                  {/* Quick duration buttons */}
                  <div className="flex flex-wrap items-center gap-1">
                    <span className="mr-1 text-[10px] font-semibold text-slate-500">Duración rápida:</span>
                    {DURATION_QUICK_OPTIONS.map((opt) => (
                      <button
                        key={opt.label}
                        type="button"
                        onClick={() =>
                          updateRow(item.drug_inn_en, slot.suggested_time_es, item, {
                            duration_days: opt.days,
                            duration_label_es: opt.text,
                          })
                        }
                        className={`rounded-md px-2 py-0.5 text-[10px] font-semibold transition ${
                          row.duration_days === opt.days && row.duration_label_es === opt.text
                            ? "bg-teal-700 text-white"
                            : "bg-slate-100 text-slate-700 hover:bg-teal-50 hover:text-teal-900"
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>

                  {/* Food + Preloaded Interaction/Recommendation notes */}
                  <div className="grid gap-2.5 text-xs md:grid-cols-2">
                    <div className="space-y-1">
                      <label className="block text-[11px] font-bold text-slate-700">
                        Tomar con o sin comidas (precargado)
                      </label>
                      <select
                        value={FOOD_PRESETS.includes(row.food_instruction_es) ? row.food_instruction_es : "__custom__"}
                        onChange={(e) => {
                          if (e.target.value !== "__custom__") {
                            updateRow(item.drug_inn_en, slot.suggested_time_es, item, {
                              food_instruction_es: e.target.value,
                            });
                          }
                        }}
                        className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1 text-[11px] text-slate-800 focus:border-teal-600 focus:outline-none"
                      >
                        {!FOOD_PRESETS.includes(row.food_instruction_es) && (
                          <option value="__custom__">Indicación precargada / personalizada</option>
                        )}
                        {FOOD_PRESETS.map((fp) => (
                          <option key={fp} value={fp}>
                            {fp}
                          </option>
                        ))}
                      </select>
                      <input
                        type="text"
                        value={row.food_instruction_es}
                        onChange={(e) =>
                          updateRow(item.drug_inn_en, slot.suggested_time_es, item, {
                            food_instruction_es: e.target.value,
                          })
                        }
                        className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-[11px] text-slate-900 focus:border-teal-600 focus:outline-none"
                      />
                    </div>

                    <div className="space-y-1">
                      <label className="block text-[11px] font-bold text-slate-700">
                        Interacción / recomendación precargada (editable)
                      </label>
                      <input
                        type="text"
                        value={row.interaction_note_es}
                        onChange={(e) =>
                          updateRow(item.drug_inn_en, slot.suggested_time_es, item, {
                            interaction_note_es: e.target.value,
                          })
                        }
                        placeholder="Interacción relevante (si aplica)"
                        className="w-full rounded-lg border border-rose-200 bg-rose-50/40 px-2.5 py-1 text-[11px] text-rose-950 placeholder:text-slate-400 focus:border-rose-400 focus:outline-none"
                      />
                      <input
                        type="text"
                        value={row.recommendation_es}
                        onChange={(e) =>
                          updateRow(item.drug_inn_en, slot.suggested_time_es, item, {
                            recommendation_es: e.target.value,
                          })
                        }
                        placeholder="Recomendación práctica (ej: completar días, no triturar)"
                        className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-[11px] text-slate-900 placeholder:text-slate-400 focus:border-teal-600 focus:outline-none"
                      />
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Optional clinician/caregiver note + print trigger */}
          <div className="flex flex-wrap items-end justify-between gap-3 rounded-xl border border-indigo-200 bg-white p-3">
            <div className="min-w-[240px] flex-1 space-y-1">
              <label htmlFor="schedule-custom-note" className="block text-[11px] font-bold text-slate-800">
                Nota adicional para imprimir al pie (opcional · solo en tu navegador)
              </label>
              <input
                id="schedule-custom-note"
                type="text"
                maxLength={220}
                value={activeConfig.customFooterNote}
                onChange={(e) => updateConfig({ customFooterNote: e.target.value })}
                placeholder="Ej: Control médico con exámenes al terminar el ciclo · Traer este horario al próximo control."
                className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs text-slate-900 placeholder:text-slate-400 focus:border-teal-600 focus:outline-none"
              />
            </div>
            {onPrintFridgeSheet && (
              <button
                type="button"
                onClick={onPrintFridgeSheet}
                className="inline-flex items-center gap-1.5 rounded-xl bg-teal-700 px-4 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-teal-800"
              >
                <Printer className="h-4 w-4" aria-hidden="true" />
                Imprimir / Guardar PDF ahora
              </button>
            )}
          </div>
        </div>
      )}

      {/* SAFETY HOLD BOX: Never schedule allergies, contraindications, duplicate PPIs, pediatric aspirin or high-risk non-Rx in active pillbox */}
      {holdSlot && (
        <div className="rounded-2xl border-2 border-dashed border-rose-400 bg-rose-50/90 p-4">
          <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2 border-b border-rose-200 pb-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-bold text-rose-950">
              <AlertOctagon className="h-4 w-4 text-rose-800" aria-hidden="true" />
              {holdSlot.label_es}
            </span>
            <span className="rounded-full bg-rose-800 px-2.5 py-0.5 text-[11px] font-bold text-white">
              {holdSlot.suggested_time_es}
            </span>
          </div>
          <div className="grid gap-2 sm:grid-cols-2">
            {holdSlot.items.map((item) => (
              <div
                key={`hold-${item.drug_inn_en}`}
                className="rounded-xl bg-white p-3 ring-1 ring-rose-300"
              >
                <div className="flex flex-wrap items-center justify-between gap-1">
                  <span className="inline-flex items-center gap-1 text-xs font-bold text-rose-950">
                    <Pill className="h-3.5 w-3.5 text-rose-700" aria-hidden="true" />
                    {item.drug_inn_es}
                  </span>
                </div>
                <p className="mt-1 text-[11px] text-slate-800">{item.food_instruction_es}</p>
                {item.interaction_note_es && (
                  <p className="mt-1 text-[11px] font-semibold text-rose-900">{item.interaction_note_es}</p>
                )}
                {item.badges_es.length > 0 && (
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {item.badges_es.map((badge) => (
                      <span
                        key={badge}
                        className="rounded-md bg-rose-100 px-1.5 py-0.5 text-[10px] font-bold text-rose-950 ring-1 ring-rose-300"
                      >
                        {badge}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Explicit Myth-Buster Callout: Interactions that CANNOT be solved by spacing hours (collapsible when >3 to prevent alert-wall fatigue!) */}
      {schedule.cannot_fix_by_spacing_es.length > 0 && (
        <div className="rounded-xl border border-rose-300 bg-rose-50/90 p-3.5 text-xs text-rose-950">
          <div className="mb-1 flex items-center gap-1.5 font-bold">
            <AlertOctagon className="h-4 w-4 shrink-0 text-rose-800" aria-hidden="true" />
            Importante: separar las horas NO evita estos cruces ({schedule.cannot_fix_by_spacing_es.length})
          </div>
          <ul className="space-y-1">
            {schedule.cannot_fix_by_spacing_es.slice(0, 3).map((line, idx) => (
              <li key={idx}>• {line}</li>
            ))}
          </ul>
          {schedule.cannot_fix_by_spacing_es.length > 3 && (
            <details className="mt-2 rounded-lg bg-white/80 px-2.5 py-1.5 ring-1 ring-rose-200">
              <summary className="cursor-pointer font-semibold text-rose-900">
                Ver los {schedule.cannot_fix_by_spacing_es.length - 3} cruces adicionales que tampoco se resuelven separando horas
              </summary>
              <ul className="mt-1.5 space-y-1 text-slate-800">
                {schedule.cannot_fix_by_spacing_es.slice(3).map((line, idx) => (
                  <li key={idx}>• {line}</li>
                ))}
              </ul>
            </details>
          )}
        </div>
      )}

      {/* Resolved Spacing Conflicts (e.g. Levothyroxine + Iron + Calcium) */}
      {schedule.spacing_conflicts_resolved_es.length > 0 && (
        <div className="rounded-xl border border-teal-200 bg-teal-50/80 p-3.5 text-xs text-teal-950">
          <div className="mb-1 flex items-center gap-1.5 font-bold">
            <Info className="h-4 w-4 shrink-0 text-teal-800" aria-hidden="true" />
            Reglas de separación aplicadas en este horario:
          </div>
          <ul className="space-y-1">
            {schedule.spacing_conflicts_resolved_es.map((rule, idx) => (
              <li key={idx}>• {rule}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Active 24-hour Daily Slots Grid */}
      {dailySlots.length > 0 && (
        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
          {dailySlots.map((slot) => (
            <div
              key={slot.slot_id}
              className="flex flex-col rounded-xl border border-slate-200 bg-slate-50/70 p-3.5"
            >
              <div className="mb-2.5 flex items-center justify-between gap-2 border-b border-slate-200 pb-2">
                <span className="text-xs font-bold text-slate-900">{slot.label_es}</span>
                <span className="shrink-0 rounded-full bg-teal-800 px-2 py-0.5 font-mono-code text-[11px] font-bold text-white">
                  ~{slot.suggested_time_es}
                </span>
              </div>

              <div className="space-y-2">
                {slot.items.map((item) => {
                  const row = resolveScheduleRow(item, slot.suggested_time_es, activeConfig);
                  const endShort = computeEndDateShortEs(activeConfig.startDateIso, row.duration_days);
                  return (
                    <div
                      key={`${slot.slot_id}-${item.drug_inn_en}`}
                      className="rounded-lg bg-white p-2.5 ring-1 ring-slate-200"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-1">
                        <span className="inline-flex items-center gap-1 text-xs font-bold text-slate-900">
                          <Pill className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                          {item.drug_inn_es}
                          {row.dose_text && (
                            <span className="font-mono-code text-[11px] font-normal text-slate-600">
                              ({row.dose_text})
                            </span>
                          )}
                        </span>
                        <span
                          className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                            item.is_chronic
                              ? "bg-slate-200 text-slate-800"
                              : "bg-teal-100 text-teal-900"
                          }`}
                        >
                          {item.is_chronic ? "Habitual" : "Nuevo"}
                        </span>
                      </div>

                      {/* Preloaded Duration + Frequency/Times pills */}
                      <div className="mt-1.5 flex flex-wrap gap-1 text-[10px]">
                        <span className="inline-flex items-center gap-1 rounded-md bg-teal-50 px-1.5 py-0.5 font-bold text-teal-950 ring-1 ring-teal-200">
                          <Clock className="h-2.5 w-2.5" aria-hidden="true" />
                          {row.frequency_label_es} ({row.times_text})
                        </span>
                        <span className="inline-flex items-center gap-1 rounded-md bg-indigo-50 px-1.5 py-0.5 font-bold text-indigo-950 ring-1 ring-indigo-200">
                          <CalendarDays className="h-2.5 w-2.5" aria-hidden="true" />
                          {row.duration_label_es}
                          {endShort ? ` · hasta ${endShort}` : ""}
                        </span>
                      </div>

                      <p className="mt-1.5 flex items-start gap-1 text-[11px] text-slate-700">
                        <Utensils className="mt-0.5 h-3 w-3 shrink-0 text-slate-500" aria-hidden="true" />
                        <span>{row.food_instruction_es}</span>
                      </p>

                      {row.interaction_note_es && (
                        <p className="mt-1 flex items-start gap-1 rounded bg-rose-50/80 px-1.5 py-1 text-[10px] font-semibold text-rose-950 ring-1 ring-rose-200">
                          <AlertTriangle className="mt-0.5 h-3 w-3 shrink-0 text-rose-700" aria-hidden="true" />
                          <span>{row.interaction_note_es}</span>
                        </p>
                      )}

                      {row.recommendation_es && (
                        <p className="mt-1 flex items-start gap-1 text-[10px] text-slate-600">
                          <CheckCircle2 className="mt-0.5 h-3 w-3 shrink-0 text-teal-700" aria-hidden="true" />
                          <span>{row.recommendation_es}</span>
                        </p>
                      )}

                      {item.badges_es.length > 0 && (
                        <div className="mt-1.5 flex flex-wrap gap-1">
                          {item.badges_es.map((badge) => (
                            <span
                              key={badge}
                              className={`rounded-md px-1.5 py-0.5 text-[10px] font-bold ${
                                badge.toLowerCase().includes("triturar") ||
                                badge.toLowerCase().includes("acostarse")
                                  ? "bg-rose-100 text-rose-900 ring-1 ring-rose-300"
                                  : "bg-amber-100 text-amber-950 ring-1 ring-amber-300"
                              }`}
                            >
                              {badge}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Non-Daily Lanes: Weekly Fixed (GLP-1), Single Dose (Fosfomycin/Fluconazole), PRN As-Needed */}
      {nonDailySlots.length > 0 && (
        <div className="space-y-2 border-t border-slate-100 pt-3">
          <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800">
            <CalendarDays className="h-4 w-4 text-indigo-700" aria-hidden="true" />
            Medicamentos que NO se toman todos los días (semanal, dosis única o solo si hay molestia)
          </div>
          <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {nonDailySlots.map((slot) => {
              const laneStyle =
                slot.slot_id === "weekly_fixed"
                  ? {
                      box: "border-indigo-200 bg-indigo-50/50",
                      pill: "bg-indigo-800 text-white",
                    }
                  : slot.slot_id === "single_dose"
                    ? {
                        box: "border-violet-200 bg-violet-50/50",
                        pill: "bg-violet-800 text-white",
                      }
                    : {
                        box: "border-amber-200 bg-amber-50/50",
                        pill: "bg-amber-800 text-white",
                      };
              return (
                <div
                  key={slot.slot_id}
                  className={`flex flex-col rounded-xl border p-3.5 ${laneStyle.box}`}
                >
                  <div className="mb-2.5 flex items-center justify-between gap-2 border-b border-slate-200/80 pb-2">
                    <span className="inline-flex items-center gap-1 text-xs font-bold text-slate-900">
                      <Sparkles className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                      {slot.label_es}
                    </span>
                    <span className={`shrink-0 rounded-full px-2 py-0.5 text-[11px] font-bold ${laneStyle.pill}`}>
                      {slot.suggested_time_es}
                    </span>
                  </div>
                  <div className="space-y-2">
                    {slot.items.map((item) => {
                      const row = resolveScheduleRow(item, slot.suggested_time_es, activeConfig);
                      return (
                        <div
                          key={`${slot.slot_id}-${item.drug_inn_en}`}
                          className="rounded-lg bg-white p-2.5 ring-1 ring-slate-200"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-1">
                            <span className="inline-flex items-center gap-1 text-xs font-bold text-slate-900">
                              <Pill className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                              {item.drug_inn_es}
                              {row.dose_text && (
                                <span className="font-mono-code text-[11px] font-normal text-slate-600">
                                  ({row.dose_text})
                                </span>
                              )}
                            </span>
                          </div>
                          <div className="mt-1 flex flex-wrap gap-1 text-[10px]">
                            <span className="rounded-md bg-indigo-50 px-1.5 py-0.5 font-bold text-indigo-950 ring-1 ring-indigo-200">
                              {row.duration_label_es}
                            </span>
                            <span className="rounded-md bg-slate-100 px-1.5 py-0.5 font-semibold text-slate-700">
                              {row.frequency_label_es}
                            </span>
                          </div>
                          <p className="mt-1 text-[11px] text-slate-700">{row.food_instruction_es}</p>
                          {row.interaction_note_es && (
                            <p className="mt-1 rounded bg-rose-50/80 px-1.5 py-1 text-[10px] font-semibold text-rose-950 ring-1 ring-rose-200">
                              {row.interaction_note_es}
                            </p>
                          )}
                          {row.recommendation_es && (
                            <p className="mt-1 text-[10px] text-slate-600">• {row.recommendation_es}</p>
                          )}
                          {item.badges_es.length > 0 && (
                            <div className="mt-1.5 flex flex-wrap gap-1">
                              {item.badges_es.map((badge) => (
                                <span
                                  key={badge}
                                  className="rounded-md bg-indigo-50 px-1.5 py-0.5 text-[10px] font-bold text-indigo-950 ring-1 ring-indigo-200"
                                >
                                  {badge}
                                </span>
                              ))}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Preloaded Printable Summary Preview (Interactions + Practical Recommendations) */}
      {(preloadedInteractions.length > 0 || preloadedRecommendations.length > 0) && (
        <div className="grid gap-3 border-t border-slate-100 pt-3 md:grid-cols-2">
          {preloadedInteractions.length > 0 && (
            <div className="rounded-xl border border-rose-200 bg-rose-50/50 p-3 text-xs">
              <div className="mb-1 flex items-center gap-1.5 font-bold text-rose-950">
                <AlertTriangle className="h-3.5 w-3.5 text-rose-700" aria-hidden="true" />
                Interacciones precargadas en el PDF ({preloadedInteractions.length})
              </div>
              <ul className="space-y-1 text-[11px] text-slate-800">
                {preloadedInteractions.slice(0, 4).map((line, i) => (
                  <li key={i}>• {line}</li>
                ))}
              </ul>
            </div>
          )}

          {preloadedRecommendations.length > 0 && (
            <div className="rounded-xl border border-teal-200 bg-teal-50/50 p-3 text-xs">
              <div className="mb-1 flex items-center gap-1.5 font-bold text-teal-950">
                <CheckCircle2 className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                Recomendaciones precargadas en el PDF ({preloadedRecommendations.length})
              </div>
              <ul className="space-y-1 text-[11px] text-slate-800">
                {preloadedRecommendations.slice(0, 4).map((line, i) => (
                  <li key={i}>• {line}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Swallowing / Crushing / Pillbox Safety Warnings */}
      {schedule.pillbox_warnings_es.length > 0 && (
        <div className="rounded-xl border border-amber-300 bg-amber-50/80 p-3 text-xs text-amber-950">
          <div className="mb-1 flex items-center gap-1.5 font-bold">
            <ShieldAlert className="h-4 w-4 shrink-0 text-amber-800" aria-hidden="true" />
            Precauciones de tragar, triturar o preparar pastillero:
          </div>
          <ul className="space-y-1">
            {schedule.pillbox_warnings_es.map((w, idx) => (
              <li key={idx}>• {w}</li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
