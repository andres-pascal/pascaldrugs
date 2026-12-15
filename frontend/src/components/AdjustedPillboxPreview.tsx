"use client";

import { useMemo } from "react";
import {
  AlertOctagon,
  CalendarDays,
  CalendarRange,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  Pill,
  Printer,
  SlidersHorizontal,
} from "lucide-react";
import {
  POSOLOGY_STATUS_META,
} from "@/lib/posologySafety";
import {
  buildDefaultPrintableScheduleConfig,
  computeEndDateShortEs,
  getShortFoodTag,
  resolveBandsForRow,
  resolveScheduleRow,
  VISUAL_PILLBOX_BANDS,
  type VisualPillboxBandId,
} from "@/lib/schedulePrintUtils";
import type {
  AgreedDrugPosology,
  DailySchedulePlan,
  PrintableScheduleConfig,
  PrintableScheduleRowOverride,
  ScheduleSlotGroup,
  ScheduleSlotItem,
} from "@/lib/types";

interface AdjustedPillboxPreviewProps {
  schedule: DailySchedulePlan | null;
  scheduleConfig?: PrintableScheduleConfig | null;
  agreedPosologies: AgreedDrugPosology[];
  hasUnackedCritical: boolean;
  isOpen: boolean;
  onToggleOpen: () => void;
  onPrintAdjustedPillbox: () => void;
  onJumpToFullPillbox?: () => void;
}

const BAND_HEADER_STYLE: Record<VisualPillboxBandId, string> = {
  ayunas: "bg-sky-100/90 text-sky-950 border-sky-300",
  manana: "bg-amber-100/90 text-amber-950 border-amber-300",
  mediodia: "bg-orange-100/80 text-orange-950 border-orange-300",
  cena: "bg-indigo-100/90 text-indigo-950 border-indigo-300",
  noche: "bg-slate-200/90 text-slate-950 border-slate-400",
};

export function AdjustedPillboxPreview({
  schedule,
  scheduleConfig,
  agreedPosologies,
  hasUnackedCritical,
  isOpen,
  onToggleOpen,
  onPrintAdjustedPillbox,
  onJumpToFullPillbox,
}: AdjustedPillboxPreviewProps) {
  const posByKey = useMemo(() => {
    const map = new Map<string, AgreedDrugPosology>();
    for (const p of agreedPosologies) {
      map.set(p.drug_inn_en.trim().toLowerCase(), p);
      map.set(p.drug_display_es.trim().toLowerCase(), p);
    }
    return map;
  }, [agreedPosologies]);

  const effectiveCfg = useMemo(
    () => scheduleConfig || buildDefaultPrintableScheduleConfig(schedule),
    [scheduleConfig, schedule],
  );

  const { activeBands, bandBuckets, nonDailyEntries, holdItems, totalActiveDrugs, totalDailyDoses } =
    useMemo(() => {
      type BandEntry = {
        slot: ScheduleSlotGroup;
        item: ScheduleSlotItem;
        row: PrintableScheduleRowOverride;
        timeLabel: string;
        agreedPos: AgreedDrugPosology | null;
      };
      const buckets: Record<VisualPillboxBandId, BandEntry[]> = {
        ayunas: [],
        manana: [],
        mediodia: [],
        cena: [],
        noche: [],
      };
      const nonDaily: Array<{
        slotId: string;
        slotLabel: string;
        item: ScheduleSlotItem;
        row: PrintableScheduleRowOverride;
        agreedPos: AgreedDrugPosology | null;
      }> = [];
      const holds: ScheduleSlotItem[] = [];
      const activeInnSet = new Set<string>();

      if (schedule) {
        for (const slot of schedule.slots) {
          if (slot.slot_id === "hold_confirm") {
            holds.push(...slot.items);
            continue;
          }
          for (const item of slot.items) {
            activeInnSet.add(item.drug_inn_en.toLowerCase());
            const row = resolveScheduleRow(item, slot.suggested_time_es, effectiveCfg, slot.slot_id);
            const agreedPos =
              posByKey.get(item.drug_inn_en.trim().toLowerCase()) ||
              posByKey.get(item.drug_inn_es.trim().toLowerCase()) ||
              null;
            const resolved = resolveBandsForRow(slot.slot_id, row);
            if (resolved.isNonDaily) {
              nonDaily.push({
                slotId: resolved.effectiveSlotId,
                slotLabel:
                  resolved.effectiveSlotId === "weekly_fixed"
                    ? "1 vez por semana (día fijo)"
                    : resolved.effectiveSlotId === "single_dose"
                      ? "Dosis única"
                      : "Según necesidad (PRN)",
                item,
                row,
                agreedPos,
              });
            } else {
              for (const b of resolved.bands) {
                buckets[b.bandId].push({
                  slot,
                  item,
                  row,
                  timeLabel: b.timeLabel,
                  agreedPos,
                });
              }
            }
          }
        }
      }

      const activeBandDefs = VISUAL_PILLBOX_BANDS.filter((b) => buckets[b.id].length > 0);
      const dailyDoses = activeBandDefs.reduce((acc, b) => acc + buckets[b.id].length, 0);

      return {
        activeBands: activeBandDefs,
        bandBuckets: buckets,
        nonDailyEntries: nonDaily,
        holdItems: holds,
        totalActiveDrugs: activeInnSet.size,
        totalDailyDoses: dailyDoses,
      };
    }, [schedule, effectiveCfg, posByKey]);

  if (!schedule || (totalActiveDrugs === 0 && holdItems.length === 0)) return null;

  const missingDoseCount = agreedPosologies.filter(
    (p) =>
      (p.status === "start" || p.status === "adjust" || p.status === "keep") &&
      (typeof p.dose_value !== "number" || p.dose_value <= 0),
  ).length;

  return (
    <section
      id="pascal-adjusted-pillbox-preview"
      aria-label="Pastillero ajustado según Posología acordada"
      className="rounded-xl border-2 border-teal-300 bg-white p-3.5 shadow-2xs"
    >
      {/* Header / Toggle Row */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <button
          type="button"
          aria-expanded={isOpen}
          onClick={onToggleOpen}
          className="flex min-w-0 flex-1 items-center gap-2 text-left"
        >
          <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-teal-800 text-white">
            <CalendarRange className="h-4 w-4" aria-hidden="true" />
          </span>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-1.5 text-xs font-extrabold text-teal-950">
              <span>Pastillero ajustado (corroborar dosis y franjas horarias)</span>
              <span className="rounded-full bg-teal-100 px-2 py-0.5 text-[10px] font-extrabold text-teal-950 ring-1 ring-teal-300">
                {totalActiveDrugs} activo{totalActiveDrugs === 1 ? "" : "s"} · {totalDailyDoses} toma{totalDailyDoses === 1 ? "" : "s"}/día
              </span>
              {holdItems.length > 0 && (
                <span className="rounded-full bg-rose-100 px-2 py-0.5 text-[10px] font-extrabold text-rose-900 ring-1 ring-rose-300">
                  {holdItems.length} retirado{holdItems.length === 1 ? "" : "s"}
                </span>
              )}
            </div>
            <p className="mt-0.5 text-[11px] text-slate-600">
              Refleja en tiempo real tus medicamentos, dosis (mg/mcg/mL) y frecuencias confirmadas en <strong>2. Posología acordada</strong>.
            </p>
          </div>
          <span className="inline-flex items-center gap-1 rounded-lg bg-slate-100 px-2 py-1 text-[11px] font-bold text-slate-800 hover:bg-slate-200">
            {isOpen ? (
              <>
                Ocultar <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
              </>
            ) : (
              <>
                Abrir pastillero <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
              </>
            )}
          </span>
        </button>

        <button
          type="button"
          disabled={hasUnackedCritical}
          onClick={onPrintAdjustedPillbox}
          className="inline-flex min-h-[34px] items-center gap-1.5 rounded-xl bg-teal-800 px-3 py-1.5 text-xs font-bold text-white shadow-2xs transition hover:bg-teal-900 disabled:cursor-not-allowed disabled:opacity-45"
        >
          <Printer className="h-3.5 w-3.5" aria-hidden="true" />
          Imprimir Pastillero Ajustado
        </button>
      </div>

      {/* Expanded Live Corroboration Grid */}
      {isOpen && (
        <div className="mt-3 space-y-3 border-t border-teal-100 pt-3">
          {missingDoseCount > 0 && (
            <div className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-[11px] font-semibold text-amber-950">
              Nota de corroboración: hay {missingDoseCount} medicamento{missingDoseCount === 1 ? "" : "s"} activo{missingDoseCount === 1 ? "" : "s"} sin dosis numérica escrita en <strong>2. Posología acordada</strong>. Complétala arriba antes de imprimir el pastillero final.
            </div>
          )}

          {/* 5 Visual Daily Time Bands */}
          {activeBands.length > 0 && (
            <div
              className={`grid gap-2.5 ${
                activeBands.length === 1
                  ? "grid-cols-1"
                  : activeBands.length === 2
                    ? "sm:grid-cols-2"
                    : "sm:grid-cols-2 xl:grid-cols-3"
              }`}
            >
              {activeBands.map((band) => (
                <div
                  key={`adj-band-${band.id}`}
                  className="flex flex-col overflow-hidden rounded-xl border border-slate-200 bg-slate-50/60"
                >
                  <div
                    className={`flex items-center justify-between border-b px-2.5 py-1.5 text-xs font-extrabold ${BAND_HEADER_STYLE[band.id]}`}
                  >
                    <span>
                      {band.emoji} {band.short_es}
                    </span>
                    <span className="text-[10px] font-semibold opacity-80">{band.hours_hint_es}</span>
                  </div>
                  <ul className="space-y-2 p-2">
                    {bandBuckets[band.id].map((entry, idx) => {
                      const foodTag = getShortFoodTag(entry.row.food_instruction_es);
                      const endShort = computeEndDateShortEs(
                        effectiveCfg.startDateIso,
                        entry.row.duration_days,
                      );
                      const stMeta = entry.agreedPos
                        ? POSOLOGY_STATUS_META[entry.agreedPos.status]
                        : null;
                      return (
                        <li
                          key={`adj-${band.id}-${entry.item.drug_inn_en}-${idx}`}
                          className="rounded-lg border border-slate-200 bg-white p-2 text-xs shadow-2xs"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-1">
                            <span className="inline-flex items-center gap-1 font-extrabold text-slate-900">
                              <Pill className="h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
                              {entry.item.drug_inn_es.split(" (")[0]}
                            </span>
                            <span className="inline-flex items-center gap-1 rounded-md bg-slate-900 px-1.5 py-0.5 font-mono-code text-[10.5px] font-bold text-white">
                              <Clock className="h-2.5 w-2.5" aria-hidden="true" />
                              {entry.timeLabel}
                            </span>
                          </div>

                          <div className="mt-1 flex flex-wrap items-center gap-1">
                            {entry.row.dose_text ? (
                              <span className="inline-flex items-center gap-1 rounded-md bg-teal-50 px-1.5 py-0.5 text-[11px] font-extrabold text-teal-950 ring-1 ring-teal-300">
                                <CheckCircle2 className="h-3 w-3 text-teal-700" aria-hidden="true" />
                                {entry.row.dose_text}
                              </span>
                            ) : (
                              <span className="rounded-md bg-amber-50 px-1.5 py-0.5 text-[10.5px] font-bold text-amber-900 ring-1 ring-amber-300">
                                Confirmar dosis arriba
                              </span>
                            )}
                            {stMeta && (
                              <span
                                className={`rounded-full px-1.5 py-0.5 text-[9.5px] font-extrabold ring-1 ${stMeta.badgeCls}`}
                              >
                                {stMeta.short_es}
                              </span>
                            )}
                            <span className="rounded-md bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-700">
                              {foodTag.label}
                            </span>
                          </div>

                          <div className="mt-1 flex flex-col gap-0.5 text-[10.5px] text-slate-600">
                            <span>{entry.row.frequency_label_es}</span>
                            <span className="inline-flex items-center gap-1 font-semibold text-indigo-900">
                              <CalendarDays className="h-2.5 w-2.5 shrink-0" aria-hidden="true" />
                              {entry.row.duration_label_es}
                              {endShort ? ` (hasta ${endShort})` : ""}
                            </span>
                          </div>

                          {entry.item.liquid_verify_stamp_es && (
                            <div className="mt-1 rounded bg-sky-50 px-1.5 py-0.5 text-[10px] font-extrabold text-sky-950 ring-1 ring-sky-200">
                              🧪 {entry.item.liquid_verify_stamp_es}
                            </div>
                          )}
                        </li>
                      );
                    })}
                  </ul>
                </div>
              ))}
            </div>
          )}

          {/* Non-Daily Trays (Weekly / Single Dose / PRN) */}
          {nonDailyEntries.length > 0 && (
            <div className="rounded-xl border border-indigo-200 bg-indigo-50/50 p-2.5 text-xs">
              <div className="mb-1.5 font-extrabold text-indigo-950">
                Pautas no diarias (semanal / dosis única / según necesidad):
              </div>
              <div className="grid gap-1.5 sm:grid-cols-2">
                {nonDailyEntries.map((nd, idx) => (
                  <div
                    key={`adj-nd-${nd.item.drug_inn_en}-${idx}`}
                    className="rounded-lg border border-indigo-200 bg-white p-2"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-1">
                      <strong className="text-slate-900">{nd.item.drug_inn_es.split(" (")[0]}</strong>
                      <span className="rounded bg-indigo-100 px-1.5 py-0.5 text-[10px] font-extrabold text-indigo-950">
                        {nd.slotLabel}
                      </span>
                    </div>
                    <div className="mt-0.5 text-[11px] font-bold text-teal-950">
                      {nd.row.dose_text || "Confirmar dosis"} · {nd.row.times_text || nd.row.frequency_label_es}
                    </div>
                    {nd.slotId === "weekly_fixed" && (
                      <div className="mt-1 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-extrabold text-amber-950">
                        SOLO 1 VEZ POR SEMANA — NO tomar a diario
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Isolated Crimson Box: Stopped / Paused / Held Medications */}
          {holdItems.length > 0 && (
            <div className="rounded-xl border-2 border-rose-400 bg-rose-50/90 p-2.5 text-xs text-rose-950">
              <div className="flex items-center gap-1.5 font-extrabold">
                <AlertOctagon className="h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
                RETIRAR DEL PASTILLERO ACTIVO / NO TOMAR HOY ({holdItems.length}):
              </div>
              <ul className="mt-1.5 space-y-1">
                {holdItems.map((it) => (
                  <li
                    key={`adj-hold-${it.drug_inn_en}`}
                    className="flex flex-wrap items-center gap-1.5 rounded-lg bg-white/90 px-2 py-1 text-[11px] ring-1 ring-rose-200"
                  >
                    <strong className="text-rose-950 line-through">{it.drug_inn_es}</strong>
                    {it.badges_es[0] && (
                      <span className="rounded-full bg-rose-700 px-2 py-0.5 text-[9.5px] font-extrabold text-white">
                        {it.badges_es[0]}
                      </span>
                    )}
                    {it.recommendation_es && (
                      <span className="text-slate-700">{it.recommendation_es}</span>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Bottom Bar: Print + Open Full Pillbox Editor */}
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2">
            <p className="text-[11px] text-slate-600">
              Esta hoja impresa incluye el mapa visual de franjas, dosis exactas, casillas L–D y fármacos suspendidos.
            </p>
            <div className="flex flex-wrap items-center gap-2">
              {onJumpToFullPillbox && (
                <button
                  type="button"
                  onClick={onJumpToFullPillbox}
                  className="inline-flex min-h-[34px] items-center gap-1 rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-bold text-slate-800 hover:bg-slate-50"
                >
                  <SlidersHorizontal className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                  Personalizar horas / días en Pastillero
                </button>
              )}
              <button
                type="button"
                disabled={hasUnackedCritical}
                onClick={onPrintAdjustedPillbox}
                className="inline-flex min-h-[34px] items-center gap-1.5 rounded-xl bg-teal-800 px-3 py-1.5 text-xs font-bold text-white hover:bg-teal-900 disabled:cursor-not-allowed disabled:opacity-45"
              >
                <Printer className="h-3.5 w-3.5" aria-hidden="true" />
                Imprimir Pastillero Ajustado (1 pág.)
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
