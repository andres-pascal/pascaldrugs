"use client";

import { useState } from "react";
import {
  AlertOctagon,
  AlertTriangle,
  CalendarDays,
  CalendarRange,
  CheckCircle2,
  Clock,
  Droplets,
  Eye,
  Info,
  LayoutGrid,
  Moon,
  Pill,
  Printer,
  RotateCcw,
  ShieldAlert,
  SlidersHorizontal,
  Sparkles,
  Stethoscope,
  Sun,
  Sunrise,
  Sunset,
  Utensils,
  Zap,
} from "lucide-react";
import {
  buildClinicianDosingSuggestionEs,
  buildDefaultPrintableScheduleConfig,
  computeEndDateShortEs,
  DURATION_QUICK_OPTIONS,
  FOOD_PRESETS,
  FOOD_QUICK_CHIPS,
  formatShortDateEs,
  FREQUENCY_PRESETS,
  getShortFoodTag,
  PILLBOX_SLOT_OPTIONS,
  resolveBandsForRow,
  resolveScheduleRow,
  VISUAL_PILLBOX_BANDS,
  WEEKDAY_COLUMNS_ES,
  type VisualPillboxBandId,
} from "@/lib/schedulePrintUtils";
import type {
  AnalyzeResponse,
  DailySchedulePlan,
  PrintableScheduleConfig,
  PrintableScheduleRowOverride,
  ScheduleSlotGroup,
  ScheduleSlotId,
  ScheduleSlotItem,
  ViewMode,
} from "@/lib/types";
import { PillboxMobileHandoff } from "./PillboxMobileHandoff";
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
  caregiverShareUrl?: string;
}

const BAND_STYLES: Record<
  VisualPillboxBandId,
  { box: string; header: string; pill: string; iconColor: string }
> = {
  ayunas: {
    box: "border-sky-200 bg-sky-50/60",
    header: "border-sky-200/80 text-sky-950",
    pill: "bg-sky-800 text-white",
    iconColor: "text-sky-700",
  },
  manana: {
    box: "border-amber-200 bg-amber-50/55",
    header: "border-amber-200/80 text-amber-950",
    pill: "bg-amber-700 text-white",
    iconColor: "text-amber-600",
  },
  mediodia: {
    box: "border-emerald-200 bg-emerald-50/55",
    header: "border-emerald-200/80 text-emerald-950",
    pill: "bg-emerald-800 text-white",
    iconColor: "text-emerald-700",
  },
  cena: {
    box: "border-orange-200 bg-orange-50/55",
    header: "border-orange-200/80 text-orange-950",
    pill: "bg-orange-700 text-white",
    iconColor: "text-orange-600",
  },
  noche: {
    box: "border-indigo-200 bg-indigo-50/55",
    header: "border-indigo-200/80 text-indigo-950",
    pill: "bg-indigo-800 text-white",
    iconColor: "text-indigo-700",
  },
};

function BandIcon({ bandId, className = "h-4 w-4" }: { bandId: VisualPillboxBandId; className?: string }) {
  switch (bandId) {
    case "ayunas":
      return <Sunrise className={className} aria-hidden="true" />;
    case "manana":
      return <Sun className={className} aria-hidden="true" />;
    case "mediodia":
      return <Utensils className={className} aria-hidden="true" />;
    case "cena":
      return <Sunset className={className} aria-hidden="true" />;
    case "noche":
      return <Moon className={className} aria-hidden="true" />;
  }
}

function FoodTagBadge({ foodInstruction }: { foodInstruction: string }) {
  const tag = getShortFoodTag(foodInstruction);
  const cls =
    tag.tone === "fasting"
      ? "bg-sky-100 text-sky-950 ring-sky-300"
      : tag.tone === "before"
        ? "bg-amber-100 text-amber-950 ring-amber-300"
        : tag.tone === "with_food"
          ? "bg-emerald-100 text-emerald-950 ring-emerald-300"
          : tag.tone === "separate"
            ? "bg-violet-100 text-violet-950 ring-violet-300"
            : "bg-slate-100 text-slate-700 ring-slate-200";
  return (
    <span className={`inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[10px] font-bold ring-1 ${cls}`}>
      {tag.tone === "fasting" ? (
        <Droplets className="h-2.5 w-2.5 shrink-0" aria-hidden="true" />
      ) : tag.tone === "before" ? (
        <Clock className="h-2.5 w-2.5 shrink-0" aria-hidden="true" />
      ) : (
        <Utensils className="h-2.5 w-2.5 shrink-0" aria-hidden="true" />
      )}
      {tag.label}
    </span>
  );
}

export function DailyPillboxSchedule({
  schedule,
  viewMode,
  isChildUnder12 = false,
  fullData,
  analyzedAt = "",
  scheduleConfig,
  onChangeScheduleConfig,
  onPrintFridgeSheet,
  caregiverShareUrl,
}: DailyPillboxScheduleProps) {
  const [showEditor, setShowEditor] = useState(false);
  const [showPrintPreview, setShowPrintPreview] = useState(false);
  const [displayTab, setDisplayTab] = useState<"pillbox" | "weekly_calendar">("pillbox");

  if (!schedule || schedule.slots.length === 0) return null;

  const activeConfig: PrintableScheduleConfig =
    scheduleConfig ?? buildDefaultPrintableScheduleConfig(schedule);

  const drugPurposeMap = new Map<string, string>();
  for (const ds of fullData?.drugs || []) {
    const label = ds.drug.purpose_plain_es || ds.drug.therapeutic_goal_label_es;
    if (label) drugPurposeMap.set(ds.drug.inn_en, label);
  }

  const holdSlot: ScheduleSlotGroup | undefined = schedule.slots.find(
    (s) => s.slot_id === "hold_confirm" && s.items.length > 0,
  );
  const activeSlots = schedule.slots.filter((s) => s.slot_id !== "hold_confirm" && s.items.length > 0);
  const editableEntries = activeSlots.flatMap((slot) =>
    slot.items.map((item) => ({
      slot,
      item,
      row: resolveScheduleRow(item, slot.suggested_time_es, activeConfig, slot.slot_id),
    })),
  );

  // Group all active entries dynamically into Visual Pillbox Bands + Non-Daily Trays (live with doctor edits!)
  type BandEntry = {
    slot: ScheduleSlotGroup;
    item: ScheduleSlotItem;
    row: PrintableScheduleRowOverride;
    timeLabel: string;
    totalBands: number;
  };
  const bandBuckets: Record<VisualPillboxBandId, BandEntry[]> = {
    ayunas: [],
    manana: [],
    mediodia: [],
    cena: [],
    noche: [],
  };
  const weeklyEntries: Array<{ slot: ScheduleSlotGroup; item: ScheduleSlotItem; row: PrintableScheduleRowOverride }> = [];
  const singleDoseEntries: Array<{ slot: ScheduleSlotGroup; item: ScheduleSlotItem; row: PrintableScheduleRowOverride }> = [];
  const prnEntries: Array<{ slot: ScheduleSlotGroup; item: ScheduleSlotItem; row: PrintableScheduleRowOverride }> = [];

  for (const entry of editableEntries) {
    const resolved = resolveBandsForRow(entry.slot.slot_id, entry.row);
    if (resolved.effectiveSlotId === "weekly_fixed") {
      weeklyEntries.push(entry);
    } else if (resolved.effectiveSlotId === "single_dose") {
      singleDoseEntries.push(entry);
    } else if (resolved.effectiveSlotId === "prn_as_needed") {
      prnEntries.push(entry);
    } else {
      for (const b of resolved.bands) {
        bandBuckets[b.bandId].push({
          ...entry,
          timeLabel: b.timeLabel,
          totalBands: resolved.bands.length,
        });
      }
    }
  }

  const activeVisualBands = VISUAL_PILLBOX_BANDS.filter((b) => bandBuckets[b.id].length > 0);
  const hasNonDaily = weeklyEntries.length > 0 || singleDoseEntries.length > 0 || prnEntries.length > 0;

  const updateConfig = (patch: Partial<PrintableScheduleConfig>) => {
    if (!onChangeScheduleConfig) return;
    onChangeScheduleConfig({ ...activeConfig, ...patch });
  };

  const updateRow = (
    drugInnEn: string,
    slotSuggestedTime: string,
    slotId: ScheduleSlotId,
    item: ScheduleSlotItem,
    patch: Partial<PrintableScheduleRowOverride>,
  ) => {
    if (!onChangeScheduleConfig) return;
    const base = resolveScheduleRow(item, slotSuggestedTime, activeConfig, slotId);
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
      {/* Header + Action Buttons */}
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            {viewMode === "professional" ? (
              <Stethoscope className="h-5 w-5 text-teal-800" aria-hidden="true" />
            ) : (
              <Clock className="h-5 w-5 text-teal-800" aria-hidden="true" />
            )}
            {isChildUnder12
              ? "Pastillero, calendario y horarios infantiles (confirmar mL según peso)"
              : viewMode === "caregiver"
                ? "Pastillero visual y calendario semanal (para casa · imprimible)"
                : viewMode === "professional"
                  ? "Pastillero visual y pauta imprimible para el paciente (editable)"
                  : "Tu pastillero visual y calendario semanal"}
          </h2>
          <p className="mt-0.5 text-xs text-slate-600">
            {isChildUnder12
              ? "Las dosis pediátricas se miden siempre con jeringa en mL según peso; puedes ajustar horarios, comidas y días antes de imprimir."
              : viewMode === "professional"
                ? "Ajusta la franja horaria, indicación con/sin alimentos, días exactos y recomendaciones personalizadas para entregar una hoja didáctica (pastillero + calendario L–D) al paciente."
                : "Organizado por momentos del día y calendario semanal para reconocer de un vistazo cómo y cuándo tomar cada remedio."}
          </p>
        </div>

        <div className="no-print flex flex-wrap items-center gap-2">
          {onChangeScheduleConfig && editableEntries.length > 0 && (
            <button
              type="button"
              onClick={() => setShowEditor((prev) => !prev)}
              aria-expanded={showEditor}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-bold transition ${
                showEditor
                  ? "border-indigo-500 bg-indigo-700 text-white"
                  : viewMode === "professional"
                    ? "border-indigo-400 bg-indigo-50 text-indigo-950 hover:bg-indigo-100"
                    : "border-slate-300 bg-slate-50 text-slate-800 hover:border-teal-300 hover:bg-teal-50/70"
              }`}
            >
              <SlidersHorizontal className="h-3.5 w-3.5" aria-hidden="true" />
              {showEditor
                ? "Cerrar editor de horarios"
                : viewMode === "professional"
                  ? "Ajustar franjas, comidas y nota médica"
                  : "Personalizar días y horarios"}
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
              {showPrintPreview ? "Ocultar vista previa PDF" : "Vista previa PDF"}
            </button>
          )}
          {onPrintFridgeSheet && (
            <button
              type="button"
              onClick={onPrintFridgeSheet}
              className="inline-flex items-center gap-1.5 rounded-xl border border-teal-700 bg-teal-700 px-3.5 py-1.5 text-xs font-bold text-white shadow-xs transition hover:bg-teal-800"
            >
              <Printer className="h-3.5 w-3.5" aria-hidden="true" />
              Imprimir Pastillero + Calendario (PDF)
            </button>
          )}
        </div>
      </div>

      {/* View Switcher: Visual Pillbox (by Day Moments) vs 7-Day Weekly Calendar (L–D) */}
      {(activeVisualBands.length > 0 || hasNonDaily) && (
        <div className="no-print flex flex-wrap items-center justify-between gap-2 rounded-xl bg-slate-50 p-1.5 ring-1 ring-slate-200/80">
          <div className="inline-flex rounded-lg bg-white p-0.5 ring-1 ring-slate-200" role="tablist" aria-label="Formato visual del horario">
            <button
              type="button"
              role="tab"
              aria-selected={displayTab === "pillbox"}
              onClick={() => setDisplayTab("pillbox")}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-bold transition ${
                displayTab === "pillbox"
                  ? "bg-teal-800 text-white shadow-2xs"
                  : "text-slate-700 hover:bg-slate-100"
              }`}
            >
              <LayoutGrid className="h-3.5 w-3.5" aria-hidden="true" />
              Pastillero visual (franjas del día)
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={displayTab === "weekly_calendar"}
              onClick={() => setDisplayTab("weekly_calendar")}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-bold transition ${
                displayTab === "weekly_calendar"
                  ? "bg-teal-800 text-white shadow-2xs"
                  : "text-slate-700 hover:bg-slate-100"
              }`}
            >
              <CalendarRange className="h-3.5 w-3.5" aria-hidden="true" />
              Calendario semanal (L–D)
            </button>
          </div>
          <span className="px-2 text-[11px] text-slate-600">
            Inicio: <strong>{formatShortDateEs(activeConfig.startDateIso)}</strong> · Ambos formatos se incluyen en el PDF imprimible
          </span>
        </div>
      )}

      {/* LIVE ON-SCREEN PAPER PREVIEW OF THE EXACT PRINTED SHEET */}
      {showPrintPreview && fullData && (
        <div className="no-print space-y-2.5 rounded-2xl border-2 border-slate-300 bg-slate-100/90 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-bold text-slate-800">
              Vista previa exacta de la hoja imprimible (pastillero visual + tabla/calendario — se actualiza en vivo)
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
              viewMode={viewMode}
            />
          </div>
        </div>
      )}

      {/* INTERACTIVE PHYSICIAN / PATIENT SCHEDULE CUSTOMIZER (100% client-side, 0% PHI) */}
      {showEditor && onChangeScheduleConfig && editableEntries.length > 0 && (
        <div className="no-print space-y-4 rounded-2xl border-2 border-indigo-200 bg-indigo-50/40 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-indigo-200/80 pb-3">
            <div>
              <h3 className="flex items-center gap-1.5 text-sm font-bold text-indigo-950">
                <SlidersHorizontal className="h-4 w-4 text-indigo-700" aria-hidden="true" />
                {viewMode === "professional"
                  ? "Editor prescriptor: franjas horarias, alimentos y recomendaciones para el paciente"
                  : "Personalizador del horario para imprimir (precargado por Pascal)"}
              </h3>
              <p className="text-[11px] text-slate-700">
                Mueve medicamentos entre franjas, elige en 1 clic si va <strong>antes de alimentos / en ayunas / con comida</strong>, ajusta
                días y escribe indicaciones personalizadas. El pastillero visual, el calendario L–D y el PDF se actualizan al instante (0 % PHI en servidor).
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
              <span className="block font-bold text-slate-800">Casillas de control en la hoja PDF</span>
              <div className="flex flex-wrap gap-1.5">
                {(
                  [
                    { id: "weekdays", label: "Calendario semanal (L–D)" },
                    { id: "days_grid", label: "Por días (D1–D14)" },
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

          {/* Per-drug editable schedule cards (with Slot Band + Weekly Day + 1-Click Meal Chips!) */}
          <div className="space-y-2.5">
            {editableEntries.map(({ slot, item, row }) => {
              const effectiveSlot = row.slot_override || slot.slot_id;
              const endShort = computeEndDateShortEs(activeConfig.startDateIso, row.duration_days);
              return (
                <div
                  key={`edit-${item.drug_inn_en}`}
                  className="space-y-2.5 rounded-xl border border-slate-200 bg-white p-3.5 shadow-2xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <Pill className="h-4 w-4 text-teal-700" aria-hidden="true" />
                      <span className="text-xs font-extrabold text-slate-900">{item.drug_inn_es}</span>
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                          item.is_chronic ? "bg-slate-100 text-slate-700" : "bg-teal-100 text-teal-900"
                        }`}
                      >
                        {item.is_chronic ? "Habitual" : "Nuevo"}
                      </span>
                      <FoodTagBadge foodInstruction={row.food_instruction_es} />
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

                  {viewMode === "professional" && (
                    <div className="flex items-start gap-2 rounded-lg border border-indigo-200 bg-indigo-50/60 px-2.5 py-1.5 text-[11px] text-indigo-950">
                      <Stethoscope className="mt-0.5 h-3.5 w-3.5 shrink-0 text-indigo-700" aria-hidden="true" />
                      <div>
                        <strong className="font-bold">Sugerencia clínica de toma: </strong>
                        {buildClinicianDosingSuggestionEs(item, effectiveSlot, row)}
                      </div>
                    </div>
                  )}

                  <div className="grid gap-2.5 text-xs md:grid-cols-2 lg:grid-cols-5">
                    {/* Pillbox Time Band Selector (Doctor can move drug to any time band!) */}
                    <div className="space-y-1">
                      <label className="block text-[11px] font-bold text-indigo-900">Franja del pastillero</label>
                      <select
                        value={effectiveSlot}
                        onChange={(e) => {
                          const nextSlot = e.target.value as ScheduleSlotId;
                          const opt = PILLBOX_SLOT_OPTIONS.find((o) => o.id === nextSlot);
                          const patch: Partial<PrintableScheduleRowOverride> = {
                            slot_override: nextSlot,
                          };
                          if (opt) {
                            patch.times_text = opt.defaultTime;
                          }
                          if (nextSlot === "weekly_fixed") {
                            patch.frequency_label_es = "1 vez por semana";
                            patch.weekly_day_es = row.weekly_day_es || "Domingo";
                          } else if (nextSlot === "single_dose") {
                            patch.frequency_label_es = "Dosis única";
                            patch.duration_days = 1;
                            patch.duration_label_es = "1 día (dosis única)";
                          } else if (nextSlot === "prn_as_needed") {
                            patch.frequency_label_es = "Solo si hay molestia (PRN)";
                          }
                          updateRow(item.drug_inn_en, slot.suggested_time_es, slot.slot_id, item, patch);
                        }}
                        className="w-full rounded-lg border border-indigo-300 bg-indigo-50/40 px-2 py-1.5 text-xs font-semibold text-slate-900 focus:border-teal-600 focus:outline-none"
                      >
                        {PILLBOX_SLOT_OPTIONS.map((opt) => (
                          <option key={opt.id} value={opt.id}>
                            {opt.label_es}
                          </option>
                        ))}
                      </select>
                      {effectiveSlot === "weekly_fixed" && (
                        <div className="flex items-center gap-1 pt-0.5">
                          <span className="text-[10px] font-semibold text-indigo-800">Día fijo:</span>
                          <select
                            value={row.weekly_day_es || "Domingo"}
                            onChange={(e) =>
                              updateRow(item.drug_inn_en, slot.suggested_time_es, slot.slot_id, item, {
                                weekly_day_es: e.target.value,
                                times_text: `Todos los ${e.target.value}`,
                              })
                            }
                            className="rounded border border-indigo-300 bg-white px-1.5 py-0.5 text-[11px] font-bold text-indigo-950"
                          >
                            {WEEKDAY_COLUMNS_ES.map((w) => (
                              <option key={w.name} value={w.name}>
                                {w.name}
                              </option>
                            ))}
                          </select>
                        </div>
                      )}
                    </div>

                    {/* Dose */}
                    <div className="space-y-1">
                      <label className="block text-[11px] font-bold text-slate-700">Dosis (opcional)</label>
                      <input
                        type="text"
                        value={row.dose_text}
                        onChange={(e) =>
                          updateRow(item.drug_inn_en, slot.suggested_time_es, slot.slot_id, item, {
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
                            updateRow(item.drug_inn_en, slot.suggested_time_es, slot.slot_id, item, {
                              frequency_label_es: chosen.label,
                              times_text: chosen.defaultTimes,
                              slot_override: chosen.label.includes("semana")
                                ? "weekly_fixed"
                                : chosen.label.includes("única")
                                  ? "single_dose"
                                  : chosen.label.includes("PRN")
                                    ? "prn_as_needed"
                                    : effectiveSlot === "weekly_fixed" ||
                                        effectiveSlot === "single_dose" ||
                                        effectiveSlot === "prn_as_needed"
                                      ? "with_breakfast"
                                      : effectiveSlot,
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
                          updateRow(item.drug_inn_en, slot.suggested_time_es, slot.slot_id, item, {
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
                              updateRow(item.drug_inn_en, slot.suggested_time_es, slot.slot_id, item, {
                                duration_days: null,
                                duration_label_es: "Uso continuo (crónico)",
                              });
                            } else {
                              const n = Math.max(1, Math.min(365, Number(raw) || 1));
                              updateRow(item.drug_inn_en, slot.suggested_time_es, slot.slot_id, item, {
                                duration_days: n,
                                duration_label_es: n === 1 ? "1 día (dosis única)" : `${n} días`,
                              });
                            }
                          }}
                          placeholder="Días"
                          className="w-16 rounded-lg border border-slate-300 px-2 py-1.5 text-xs text-slate-900 focus:border-teal-600 focus:outline-none"
                        />
                        <input
                          type="text"
                          value={row.duration_label_es}
                          onChange={(e) =>
                            updateRow(item.drug_inn_en, slot.suggested_time_es, slot.slot_id, item, {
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
                          updateRow(item.drug_inn_en, slot.suggested_time_es, slot.slot_id, item, {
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

                  {/* Food 1-Click Chips + Preloaded Interaction/Recommendation notes */}
                  <div className="grid gap-2.5 text-xs md:grid-cols-2">
                    <div className="space-y-1.5">
                      <label className="block text-[11px] font-bold text-slate-700">
                        Alimentos / tomas (1 clic o texto libre)
                      </label>
                      <div className="flex flex-wrap gap-1">
                        {FOOD_QUICK_CHIPS.map((fc) => {
                          const isSelected = row.food_instruction_es === fc.full;
                          return (
                            <button
                              key={fc.short}
                              type="button"
                              onClick={() =>
                                updateRow(item.drug_inn_en, slot.suggested_time_es, slot.slot_id, item, {
                                  food_instruction_es: fc.full,
                                })
                              }
                              className={`rounded-md px-2 py-0.5 text-[10px] font-semibold transition ${
                                isSelected
                                  ? "bg-teal-700 text-white"
                                  : "bg-slate-100 text-slate-700 hover:bg-teal-50 hover:text-teal-900"
                              }`}
                            >
                              {fc.short}
                            </button>
                          );
                        })}
                      </div>
                      <select
                        value={FOOD_PRESETS.includes(row.food_instruction_es) ? row.food_instruction_es : "__custom__"}
                        onChange={(e) => {
                          if (e.target.value !== "__custom__") {
                            updateRow(item.drug_inn_en, slot.suggested_time_es, slot.slot_id, item, {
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
                          updateRow(item.drug_inn_en, slot.suggested_time_es, slot.slot_id, item, {
                            food_instruction_es: e.target.value,
                          })
                        }
                        className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-[11px] text-slate-900 focus:border-teal-600 focus:outline-none"
                      />
                    </div>

                    <div className="space-y-1.5">
                      <label className="block text-[11px] font-bold text-slate-700">
                        Recomendación clínica e interacción para el paciente (editable)
                      </label>
                      <input
                        type="text"
                        value={row.recommendation_es}
                        onChange={(e) =>
                          updateRow(item.drug_inn_en, slot.suggested_time_es, slot.slot_id, item, {
                            recommendation_es: e.target.value,
                          })
                        }
                        placeholder="Ej: Tomar 30 min antes del desayuno con un vaso lleno de agua; no suspender."
                        className="w-full rounded-lg border border-teal-300 bg-teal-50/30 px-2.5 py-1.5 text-[11px] text-slate-900 placeholder:text-slate-400 focus:border-teal-600 focus:outline-none"
                      />
                      <input
                        type="text"
                        value={row.interaction_note_es}
                        onChange={(e) =>
                          updateRow(item.drug_inn_en, slot.suggested_time_es, slot.slot_id, item, {
                            interaction_note_es: e.target.value,
                          })
                        }
                        placeholder="Advertencia de cruce o separación (si aplica)"
                        className="w-full rounded-lg border border-rose-200 bg-rose-50/40 px-2.5 py-1 text-[11px] text-rose-950 placeholder:text-slate-400 focus:border-rose-400 focus:outline-none"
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
                Nota médica o indicación general para imprimir al pie (opcional · solo en tu navegador)
              </label>
              <input
                id="schedule-custom-note"
                type="text"
                maxLength={220}
                value={activeConfig.customFooterNote}
                onChange={(e) => updateConfig({ customFooterNote: e.target.value })}
                placeholder="Ej: Control con exámenes en 2 semanas · Traer este pastillero impreso al próximo control."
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
                Imprimir Pastillero + Calendario (PDF)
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

      {/* Explicit Myth-Buster Callout: Interactions that CANNOT be solved by spacing hours */}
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

      {/* Resolved Spacing Conflicts */}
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

      {/* TAB 1: VISUAL 5-COMPARTMENT DAILY PILLBOX (Sunrise / Morning / Midday / Dinner / Night) */}
      {displayTab === "pillbox" && activeVisualBands.length > 0 && (
        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
          {activeVisualBands.map((band) => {
            const st = BAND_STYLES[band.id];
            const itemsInBand = bandBuckets[band.id];
            return (
              <div
                key={band.id}
                className={`flex flex-col rounded-2xl border p-3.5 ${st.box}`}
              >
                <div className={`mb-2.5 flex items-center justify-between gap-2 border-b pb-2 ${st.header}`}>
                  <span className="inline-flex items-center gap-1.5 text-xs font-extrabold">
                    <BandIcon bandId={band.id} className={`h-4 w-4 ${st.iconColor}`} />
                    {band.label_es}
                  </span>
                  <span className={`shrink-0 rounded-full px-2 py-0.5 font-mono-code text-[10px] font-bold ${st.pill}`}>
                    {band.hours_hint_es}
                  </span>
                </div>

                <div className="space-y-2">
                  {itemsInBand.map(({ slot, item, row, timeLabel, totalBands }) => {
                    const endShort = computeEndDateShortEs(activeConfig.startDateIso, row.duration_days);
                    const purpose = drugPurposeMap.get(item.drug_inn_en);
                    return (
                      <div
                        key={`${band.id}-${item.drug_inn_en}`}
                        className="rounded-xl bg-white p-2.5 shadow-2xs ring-1 ring-slate-200/90"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-1">
                          <span className="inline-flex items-center gap-1 text-xs font-extrabold text-slate-900">
                            <Pill className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                            {item.drug_inn_es}
                            {row.dose_text && (
                              <span className="font-mono-code text-[11px] font-normal text-slate-600">
                                ({row.dose_text})
                              </span>
                            )}
                          </span>
                          <span className="rounded-md bg-slate-900 px-1.5 py-0.5 font-mono-code text-[10px] font-bold text-white">
                            {timeLabel}
                          </span>
                        </div>

                        {purpose && (
                          <div className="mt-0.5 text-[10.5px] font-semibold text-teal-900">
                            Para: {purpose}
                          </div>
                        )}

                        <div className="mt-1.5 flex flex-wrap gap-1 text-[10px]">
                          <FoodTagBadge foodInstruction={row.food_instruction_es} />
                          <span className="inline-flex items-center gap-1 rounded-md bg-indigo-50 px-1.5 py-0.5 font-bold text-indigo-950 ring-1 ring-indigo-200">
                            <CalendarDays className="h-2.5 w-2.5" aria-hidden="true" />
                            {row.duration_label_es}
                            {endShort ? ` · hasta ${endShort}` : ""}
                          </span>
                          {totalBands > 1 && (
                            <span className="rounded-md bg-slate-100 px-1.5 py-0.5 font-semibold text-slate-700">
                              {row.frequency_label_es}
                            </span>
                          )}
                        </div>

                        <p className="mt-1.5 text-[11px] leading-snug text-slate-700">
                          {row.food_instruction_es}
                        </p>

                        {viewMode === "professional" && (
                          <p className="mt-1.5 flex items-start gap-1 rounded-lg bg-indigo-50/75 px-2 py-1 text-[10.5px] leading-snug text-indigo-950 ring-1 ring-indigo-200">
                            <Stethoscope className="mt-0.5 h-3 w-3 shrink-0 text-indigo-700" aria-hidden="true" />
                            <span>
                              <strong>Sugerencia de toma:</strong>{" "}
                              {buildClinicianDosingSuggestionEs(item, row.slot_override || slot.slot_id, row)}
                            </span>
                          </p>
                        )}

                        {row.interaction_note_es && (
                          <p className="mt-1 flex items-start gap-1 rounded bg-rose-50/80 px-1.5 py-1 text-[10px] font-semibold text-rose-950 ring-1 ring-rose-200">
                            <AlertTriangle className="mt-0.5 h-3 w-3 shrink-0 text-rose-700" aria-hidden="true" />
                            <span>{row.interaction_note_es}</span>
                          </p>
                        )}

                        {row.recommendation_es && (
                          <p className="mt-1 flex items-start gap-1 text-[10.5px] text-slate-700">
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
                        {slot.slot_id === "before_breakfast" && band.id === "ayunas" && (
                          <span className="mt-1 inline-block text-[10px] font-medium text-sky-900">
                            ⏰ 30–60 min antes del desayuno
                          </span>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* TAB 2: VISUAL 7-DAY WEEKLY CALENDAR (L–D × Franjas del día) */}
      {displayTab === "weekly_calendar" && (activeVisualBands.length > 0 || hasNonDaily) && (
        <div className="space-y-3">
          <div className="overflow-x-auto rounded-2xl border border-slate-200">
            <table className="w-full min-w-[680px] border-collapse text-xs">
              <thead>
                <tr className="bg-slate-900 text-white">
                  <th className="w-44 border border-slate-700 px-3 py-2 text-left text-[11px] font-bold">
                    Momento del día
                  </th>
                  {WEEKDAY_COLUMNS_ES.map((day) => (
                    <th
                      key={day.code}
                      className="border border-slate-700 px-2 py-2 text-center text-[11px] font-bold"
                    >
                      <span className="block">{day.name.slice(0, 3)}</span>
                      <span className="text-[10px] font-normal text-slate-300">{day.code}</span>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {activeVisualBands.map((band) => {
                  const st = BAND_STYLES[band.id];
                  const itemsInBand = bandBuckets[band.id];
                  return (
                    <tr key={`cal-${band.id}`} className="align-top">
                      <td className={`border border-slate-200 p-2.5 ${st.box}`}>
                        <div className="flex items-center gap-1.5 font-extrabold text-slate-900">
                          <BandIcon bandId={band.id} className={`h-4 w-4 shrink-0 ${st.iconColor}`} />
                          <span>{band.short_es}</span>
                        </div>
                        <div className="mt-0.5 font-mono-code text-[10px] text-slate-600">
                          {band.hours_hint_es}
                        </div>
                      </td>
                      {WEEKDAY_COLUMNS_ES.map((day, dayIdx) => (
                        <td
                          key={`cal-${band.id}-${day.code}`}
                          className="border border-slate-200 bg-white p-1.5"
                        >
                          <div className="space-y-1">
                            {itemsInBand.map(({ item, row, timeLabel }) => {
                              const outOfShortCourse =
                                typeof row.duration_days === "number" &&
                                row.duration_days < 7 &&
                                dayIdx + 1 > row.duration_days;
                              if (outOfShortCourse) {
                                return (
                                  <div
                                    key={`${day.code}-${item.drug_inn_en}`}
                                    className="rounded bg-slate-50 px-1.5 py-0.5 text-center text-[10px] text-slate-300"
                                  >
                                    —
                                  </div>
                                );
                              }
                              const foodTag = getShortFoodTag(row.food_instruction_es);
                              return (
                                <div
                                  key={`${day.code}-${item.drug_inn_en}`}
                                  className="rounded-lg border border-teal-200 bg-teal-50/60 px-1.5 py-1 text-[10px] leading-tight text-slate-900"
                                >
                                  <div className="flex items-center justify-between gap-1 font-bold">
                                    <span className="truncate">{item.drug_inn_es.split(" (")[0]}</span>
                                    <span className="text-slate-500" aria-hidden="true">
                                      ☐
                                    </span>
                                  </div>
                                  <div className="mt-0.5 flex flex-wrap items-center gap-1 text-[9px] text-slate-600">
                                    <span className="font-mono-code font-semibold text-teal-900">{timeLabel}</span>
                                    <span>· {foodTag.label}</span>
                                  </div>
                                </div>
                              );
                            })}
                          </div>
                        </td>
                      ))}
                    </tr>
                  );
                })}

                {/* Weekly Fixed row inside the 7-day calendar (ONLY highlighted on the chosen weekday!) */}
                {weeklyEntries.length > 0 && (
                  <tr className="align-top">
                    <td className="border border-slate-200 bg-indigo-50/70 p-2.5">
                      <div className="flex items-center gap-1.5 font-extrabold text-indigo-950">
                        <CalendarDays className="h-4 w-4 shrink-0 text-indigo-700" aria-hidden="true" />
                        <span>1 vez / semana</span>
                      </div>
                      <div className="mt-0.5 text-[10px] font-semibold text-indigo-800">
                        Solo 1 día fijo (NO diario)
                      </div>
                    </td>
                    {WEEKDAY_COLUMNS_ES.map((day) => {
                      const matched = weeklyEntries.filter(
                        (e) => (e.row.weekly_day_es || "Domingo").toLowerCase() === day.name.toLowerCase(),
                      );
                      return (
                        <td
                          key={`cal-wk-${day.code}`}
                          className={`border border-slate-200 p-1.5 ${
                            matched.length > 0 ? "bg-indigo-50/50" : "bg-slate-50/40"
                          }`}
                        >
                          {matched.length === 0 ? (
                            <div className="py-1 text-center text-[10px] text-slate-300">—</div>
                          ) : (
                            <div className="space-y-1">
                              {matched.map(({ item, row }) => (
                                <div
                                  key={`wk-${day.code}-${item.drug_inn_en}`}
                                  className="rounded-lg border border-indigo-300 bg-indigo-100/80 px-1.5 py-1 text-[10px] font-bold text-indigo-950"
                                >
                                  <div className="flex items-center justify-between gap-1">
                                    <span className="truncate">{item.drug_inn_es.split(" (")[0]}</span>
                                    <span>☐</span>
                                  </div>
                                  <div className="mt-0.5 text-[9px] font-medium text-indigo-900">
                                    {getShortFoodTag(row.food_instruction_es).label}
                                  </div>
                                </div>
                              ))}
                            </div>
                          )}
                        </td>
                      );
                    })}
                  </tr>
                )}
              </tbody>
            </table>
          </div>
          <p className="text-[11px] text-slate-600">
            Consejo práctico: al imprimir, el paciente o cuidador puede marcar cada casilla <strong>☐</strong> al tomar su dosis y llevar la hoja al próximo control médico.
          </p>
        </div>
      )}

      {/* Non-Daily Lanes (shown clearly below Pillbox view, and for Single-Dose / PRN below Calendar too) */}
      {hasNonDaily && (
        <div className="space-y-2 border-t border-slate-100 pt-3">
          <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800">
            <CalendarDays className="h-4 w-4 text-indigo-700" aria-hidden="true" />
            Medicamentos que NO se toman todos los días (semanal, dosis única o solo si hay molestia)
          </div>
          <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {weeklyEntries.length > 0 && (
              <div className="flex flex-col rounded-xl border border-indigo-200 bg-indigo-50/50 p-3.5">
                <div className="mb-2 flex items-center justify-between gap-2 border-b border-indigo-200/80 pb-2">
                  <span className="inline-flex items-center gap-1 text-xs font-bold text-indigo-950">
                    <Sparkles className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                    1 vez por semana (día fijo)
                  </span>
                  <span className="rounded-full bg-indigo-800 px-2 py-0.5 text-[10px] font-bold text-white">
                    NO diario
                  </span>
                </div>
                <div className="space-y-2">
                  {weeklyEntries.map(({ item, row }) => (
                    <div key={`wk-card-${item.drug_inn_en}`} className="rounded-lg bg-white p-2.5 ring-1 ring-indigo-200">
                      <div className="flex flex-wrap items-center justify-between gap-1">
                        <span className="inline-flex items-center gap-1 text-xs font-bold text-slate-900">
                          <Pill className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                          {item.drug_inn_es}
                          {row.dose_text && <span className="font-mono-code text-[11px] font-normal text-slate-600">({row.dose_text})</span>}
                        </span>
                        <span className="rounded bg-indigo-100 px-1.5 py-0.5 text-[10px] font-bold text-indigo-950">
                          Día fijo: {row.weekly_day_es || "Domingo"}
                        </span>
                      </div>
                      <div className="mt-1 flex flex-wrap gap-1">
                        <FoodTagBadge foodInstruction={row.food_instruction_es} />
                      </div>
                      <p className="mt-1 text-[11px] text-slate-700">{row.food_instruction_es}</p>
                      {viewMode === "professional" && (
                        <p className="mt-1 flex items-start gap-1 rounded bg-indigo-50/75 px-1.5 py-1 text-[10px] text-indigo-950 ring-1 ring-indigo-200">
                          <Stethoscope className="mt-0.5 h-3 w-3 shrink-0 text-indigo-700" aria-hidden="true" />
                          <span>
                            <strong>Sugerencia de toma:</strong>{" "}
                            {buildClinicianDosingSuggestionEs(item, "weekly_fixed", row)}
                          </span>
                        </p>
                      )}
                      {row.recommendation_es && <p className="mt-1 text-[10px] text-slate-600">• {row.recommendation_es}</p>}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {singleDoseEntries.length > 0 && (
              <div className="flex flex-col rounded-xl border border-violet-200 bg-violet-50/50 p-3.5">
                <div className="mb-2 flex items-center justify-between gap-2 border-b border-violet-200/80 pb-2">
                  <span className="inline-flex items-center gap-1 text-xs font-bold text-violet-950">
                    <Sparkles className="h-3.5 w-3.5 text-violet-700" aria-hidden="true" />
                    Dosis única (toma puntual)
                  </span>
                  <span className="rounded-full bg-violet-800 px-2 py-0.5 text-[10px] font-bold text-white">
                    1 día
                  </span>
                </div>
                <div className="space-y-2">
                  {singleDoseEntries.map(({ item, row }) => (
                    <div key={`sd-card-${item.drug_inn_en}`} className="rounded-lg bg-white p-2.5 ring-1 ring-violet-200">
                      <div className="text-xs font-bold text-slate-900">
                        {item.drug_inn_es} {row.dose_text ? `(${row.dose_text})` : ""}
                      </div>
                      <p className="mt-1 text-[11px] text-slate-700">{row.food_instruction_es}</p>
                      {viewMode === "professional" && (
                        <p className="mt-1 flex items-start gap-1 rounded bg-indigo-50/75 px-1.5 py-1 text-[10px] text-indigo-950 ring-1 ring-indigo-200">
                          <Stethoscope className="mt-0.5 h-3 w-3 shrink-0 text-indigo-700" aria-hidden="true" />
                          <span>
                            <strong>Sugerencia de toma:</strong>{" "}
                            {buildClinicianDosingSuggestionEs(item, "single_dose", row)}
                          </span>
                        </p>
                      )}
                      {row.recommendation_es && <p className="mt-1 text-[10px] text-slate-600">• {row.recommendation_es}</p>}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {prnEntries.length > 0 && (
              <div className="flex flex-col rounded-xl border border-amber-200 bg-amber-50/50 p-3.5">
                <div className="mb-2 flex items-center justify-between gap-2 border-b border-amber-200/80 pb-2">
                  <span className="inline-flex items-center gap-1 text-xs font-bold text-amber-950">
                    <Zap className="h-3.5 w-3.5 text-amber-700" aria-hidden="true" />
                    Solo si hay molestia (PRN)
                  </span>
                  <span className="rounded-full bg-amber-800 px-2 py-0.5 text-[10px] font-bold text-white">
                    Fuera del fijo
                  </span>
                </div>
                <div className="space-y-2">
                  {prnEntries.map(({ item, row }) => (
                    <div key={`prn-card-${item.drug_inn_en}`} className="rounded-lg bg-white p-2.5 ring-1 ring-amber-200">
                      <div className="text-xs font-bold text-slate-900">
                        {item.drug_inn_es} {row.dose_text ? `(${row.dose_text})` : ""}
                      </div>
                      <div className="mt-1 flex flex-wrap gap-1">
                        <FoodTagBadge foodInstruction={row.food_instruction_es} />
                        <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-950">
                          {row.duration_label_es}
                        </span>
                      </div>
                      <p className="mt-1 text-[11px] text-slate-700">{row.food_instruction_es}</p>
                      {viewMode === "professional" && (
                        <p className="mt-1 flex items-start gap-1 rounded bg-indigo-50/75 px-1.5 py-1 text-[10px] text-indigo-950 ring-1 ring-indigo-200">
                          <Stethoscope className="mt-0.5 h-3 w-3 shrink-0 text-indigo-700" aria-hidden="true" />
                          <span>
                            <strong>Sugerencia de toma:</strong>{" "}
                            {buildClinicianDosingSuggestionEs(item, "prn_as_needed", row)}
                          </span>
                        </p>
                      )}
                      {row.recommendation_es && <p className="mt-1 text-[10px] text-slate-600">• {row.recommendation_es}</p>}
                    </div>
                  ))}
                </div>
              </div>
            )}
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

      {/* Mobile Handoff (Recurring .ics Alarms + WhatsApp + QR) & Physician Email to Family/Caregiver */}
      <PillboxMobileHandoff
        schedule={schedule}
        config={activeConfig}
        fullData={fullData}
        caregiverShareUrl={caregiverShareUrl}
        viewMode={viewMode}
      />
    </section>
  );
}
