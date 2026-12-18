"use client";

import { useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  BookOpenCheck,
  CalendarRange,
  Check,
  CheckCircle2,
  Clock,
  FolderHeart,
  PackagePlus,
  Pill,
  X,
} from "lucide-react";
import { isRowDueOnDate } from "@/lib/alarmScheduler";
import {
  computeLiveStockDaysLeft,
  DAILY_TAKEN_UPDATED_EVENT,
  getTodayLocalYmd,
  loadDailyTakenDoses,
  markSlotDosesTaken,
  toggleDailyTakenDose,
  type DailyTakenDoseMap,
} from "@/lib/mobileUtils";
import { parseTimeToMinutes } from "@/lib/scheduleSpacingGuard";
import {
  buildDefaultPrintableScheduleConfig,
  resolveBandsForRow,
  resolveScheduleRow,
  VISUAL_PILLBOX_BANDS,
  type VisualPillboxBandId,
} from "@/lib/schedulePrintUtils";
import type {
  AnalyzeResponse,
  PrintableScheduleConfig,
} from "@/lib/types";

interface TodayQuickBarProps {
  result: AnalyzeResponse;
  scheduleConfig: PrintableScheduleConfig | null;
  activeProfileLabel: string | null;
  profileKey: string;
  onJumpToPillbox: () => void;
  onJumpToGuidelines?: () => void;
  showGuidelinesButton?: boolean;
  onRefillDrugStock?: (drugInnEn: string, addDays: number) => void;
}

function pickCurrentOrNextBandId(): VisualPillboxBandId {
  const hr = new Date().getHours();
  if (hr < 8) return "ayunas";
  if (hr < 12) return "manana";
  if (hr < 17) return "mediodia";
  if (hr < 21) return "cena";
  return "noche";
}

export function TodayQuickBar({
  result,
  scheduleConfig,
  activeProfileLabel,
  profileKey,
  onJumpToPillbox,
  onJumpToGuidelines,
  showGuidelinesButton = false,
  onRefillDrugStock,
}: TodayQuickBarProps) {
  const [dismissed, setDismissed] = useState(false);
  const [takenToday, setTakenToday] = useState<DailyTakenDoseMap>(() =>
    typeof window !== "undefined" ? loadDailyTakenDoses(profileKey) : {},
  );

  useEffect(() => {
    setTakenToday(loadDailyTakenDoses(profileKey));
    const onTakenUpdated = () => {
      setTakenToday(loadDailyTakenDoses(profileKey));
    };
    window.addEventListener(DAILY_TAKEN_UPDATED_EVENT, onTakenUpdated);
    return () => window.removeEventListener(DAILY_TAKEN_UPDATED_EVENT, onTakenUpdated);
  }, [profileKey]);

  const effectiveCfg = useMemo(
    () => scheduleConfig || buildDefaultPrintableScheduleConfig(result.daily_schedule),
    [scheduleConfig, result.daily_schedule],
  );

  const { activeBand, allDailyKeys, lowStockItems } = useMemo(() => {
    const bandBuckets: Record<
      VisualPillboxBandId,
      Array<{ drugEs: string; innEn: string; doseText: string; timeLabel: string; doseKey: string }>
    > = { ayunas: [], manana: [], mediodia: [], cena: [], noche: [] };
    const dailyKeys: string[] = [];
    const lowStock: Array<{ innEn: string; drugEs: string; daysLeft: number }> = [];
    const seenStock = new Set<string>();

    const sched = result.daily_schedule;
    if (sched) {
      for (const slot of sched.slots) {
        if (slot.slot_id === "hold_confirm") continue;
        for (const item of slot.items) {
          const row = resolveScheduleRow(item, slot.suggested_time_es, effectiveCfg, slot.slot_id);
          const { bands, isNonDaily, effectiveSlotId } = resolveBandsForRow(slot.slot_id, row);
          if (!seenStock.has(item.drug_inn_en)) {
            seenStock.add(item.drug_inn_en);
            const liveDays = computeLiveStockDaysLeft(row.stock_days_left, row.stock_updated_at_iso);
            if (liveDays !== null && liveDays <= 7) {
              lowStock.push({ innEn: item.drug_inn_en, drugEs: item.drug_inn_es, daysLeft: liveDays });
            }
          }
          if (isNonDaily) {
            // Surface weekly_fixed meds on their exact due weekday so TodayQuickBar never misses weekly Methotrexate/Alendronate!
            if (effectiveSlotId === "weekly_fixed") {
              const dueCheck = isRowDueOnDate(
                effectiveSlotId,
                row.weekly_day_es,
                row.cadence_mode,
                row.weekdays,
                effectiveCfg.startDateIso,
                row.duration_days,
                new Date(),
              );
              if (dueCheck.isWeeklyToday) {
                const mins =
                  parseTimeToMinutes(row.weekly_time_hhmm || "") ??
                  parseTimeToMinutes(row.times_text || "") ??
                  9 * 60;
                const hh = Math.floor(mins / 60);
                const mm = mins % 60;
                const hhmm = `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}`;
                const targetBand: VisualPillboxBandId =
                  hh < 7 ? "ayunas" : hh < 12 ? "manana" : hh < 17 ? "mediodia" : hh < 21 ? "cena" : "noche";
                const doseKey = `weekly:${item.drug_inn_en.trim().toLowerCase()}`;
                dailyKeys.push(doseKey);
                bandBuckets[targetBand].push({
                  drugEs: `${item.drug_inn_es} (Semanal hoy)`,
                  innEn: item.drug_inn_en,
                  doseText: row.dose_text,
                  timeLabel: hhmm,
                  doseKey,
                });
              }
            }
            continue;
          }
          // Honor specific_weekdays & alternate_days so meds not scheduled for today stay out of "Hoy · Mis tomas"
          const dailyDue = isRowDueOnDate(
            effectiveSlotId,
            row.weekly_day_es,
            row.cadence_mode,
            row.weekdays,
            effectiveCfg.startDateIso,
            row.duration_days,
            new Date(),
          );
          if (!dailyDue.due) continue;
          for (const b of bands) {
            const doseKey = `${item.drug_inn_es.trim().toLowerCase()}::${b.bandId}::${b.timeLabel}`;
            dailyKeys.push(doseKey);
            bandBuckets[b.bandId].push({
              drugEs: item.drug_inn_es,
              innEn: item.drug_inn_en,
              doseText: row.dose_text,
              timeLabel: b.timeLabel,
              doseKey,
            });
          }
        }
      }
    }

    const preferredId = pickCurrentOrNextBandId();
    const order = VISUAL_PILLBOX_BANDS.map((b) => b.id);
    const startIdx = Math.max(0, order.indexOf(preferredId));
    const rotated = [...order.slice(startIdx), ...order.slice(0, startIdx)];
    let chosenId: VisualPillboxBandId | null = null;
    for (const bid of rotated) {
      if (bandBuckets[bid].length > 0) {
        chosenId = bid;
        break;
      }
    }
    const chosenBandDef = chosenId
      ? VISUAL_PILLBOX_BANDS.find((b) => b.id === chosenId) || null
      : null;

    return {
      activeBand: chosenBandDef ? { def: chosenBandDef, items: bandBuckets[chosenBandDef.id] } : null,
      allDailyKeys: dailyKeys,
      lowStockItems: lowStock,
    };
  }, [result.daily_schedule, effectiveCfg]);

  if (dismissed || (!activeBand && lowStockItems.length === 0)) return null;

  const isSafetyHoldActive =
    result.passive_adr_assessment?.triage_level === "urgent_er" ||
    result.before_first_dose?.verdict === "hold_and_confirm";

  if (isSafetyHoldActive) {
    return (
      <section
        aria-label="Pausa de seguridad antes de marcar tomas"
        className="no-print flex flex-wrap items-center justify-between gap-2 rounded-2xl border-2 border-rose-400 bg-rose-50/90 px-4 py-3 text-xs text-rose-950 shadow-xs"
      >
        <div className="flex items-start gap-2">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
          <div>
            <strong className="font-extrabold">
              Pausa de seguridad activa · «Marcar tomas» desactivado hoy
            </strong>
            <p className="mt-0.5 text-[11px] text-rose-900">
              Hay una alerta prioritaria (síntoma urgente, alergia, embarazo o cruce mayor): confirma las indicaciones del resumen antes de dar o marcar la próxima toma.
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={onJumpToPillbox}
          className="inline-flex min-h-[34px] items-center gap-1 rounded-xl bg-rose-800 px-3 py-1.5 text-xs font-bold text-white hover:bg-rose-900"
        >
          <CalendarRange className="h-3.5 w-3.5" aria-hidden="true" />
          Ver qué pausar en Pastillero
        </button>
      </section>
    );
  }

  const doneCount = allDailyKeys.filter((k) => Boolean(takenToday[k])).length;
  const totalCount = allDailyKeys.length;
  const bandKeys = activeBand ? activeBand.items.map((i) => i.doseKey) : [];
  const bandAllDone = bandKeys.length > 0 && bandKeys.every((k) => Boolean(takenToday[k]));

  const handleToggleOne = (doseKey: string) => {
    setTakenToday(toggleDailyTakenDose(profileKey, doseKey));
  };

  const handleMarkWholeBand = () => {
    if (bandKeys.length === 0) return;
    setTakenToday(markSlotDosesTaken(profileKey, bandKeys));
  };

  return (
    <section
      aria-label="Hoy · Mis tomas"
      className="no-print rounded-2xl border-2 border-teal-300 bg-gradient-to-br from-teal-50 via-white to-emerald-50/50 p-4 shadow-sm"
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-teal-800 px-3 py-1 text-xs font-extrabold text-white">
            <Clock className="h-3.5 w-3.5" aria-hidden="true" />
            Hoy · Mis tomas ({getTodayLocalYmd()})
          </span>
          {activeProfileLabel && (
            <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-1 text-xs font-bold text-amber-950 ring-1 ring-amber-300">
              <FolderHeart className="h-3.5 w-3.5 text-amber-700" aria-hidden="true" />
              {activeProfileLabel}
            </span>
          )}
          {totalCount > 0 && (
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-bold text-emerald-950 ring-1 ring-emerald-300">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
              {doneCount}/{totalCount} tomas marcadas hoy
            </span>
          )}
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={onJumpToPillbox}
            className="inline-flex min-h-[34px] items-center gap-1 rounded-xl bg-teal-800 px-3 py-1.5 text-xs font-bold text-white hover:bg-teal-900"
          >
            <CalendarRange className="h-3.5 w-3.5" aria-hidden="true" />
            Abrir Pastillero
          </button>
          {showGuidelinesButton && onJumpToGuidelines && (
            <button
              type="button"
              onClick={onJumpToGuidelines}
              className="hidden min-h-[34px] items-center gap-1 rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-bold text-indigo-950 hover:bg-indigo-100 sm:inline-flex"
            >
              <BookOpenCheck className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
              Guías y líneas
            </button>
          )}
          <button
            type="button"
            onClick={() => setDismissed(true)}
            aria-label="Ocultar tarjeta de tomas de hoy"
            className="inline-flex h-[34px] w-[34px] items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-500 hover:bg-slate-50"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      </div>

      {/* Low Stock / Refill Alert */}
      {lowStockItems.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-xs text-amber-950">
          <div className="flex flex-wrap items-center gap-1.5 font-semibold">
            <AlertTriangle className="h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
            <span>
              Reserva baja:{" "}
              {lowStockItems
                .map((it) => `${it.drugEs.split(" (")[0]} (~${it.daysLeft} ${it.daysLeft === 1 ? "día" : "días"})`)
                .join(" · ")}{" "}
              — conviene renovar receta.
            </span>
          </div>
          {onRefillDrugStock && (
            <div className="flex flex-wrap gap-1.5">
              {lowStockItems.map((it) => (
                <button
                  key={`refill-top-${it.innEn}`}
                  type="button"
                  onClick={() => onRefillDrugStock(it.innEn, 30)}
                  className="inline-flex items-center gap-1 rounded-lg bg-amber-800 px-2.5 py-1 text-[11px] font-bold text-white hover:bg-amber-900"
                >
                  <PackagePlus className="h-3 w-3" aria-hidden="true" />
                  +30 días {it.drugEs.split(" (")[0]}
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Current / Next Time Band with 1-Tap "Marcar toda la franja" */}
      {activeBand && (
        <div className="mt-3 rounded-xl border border-teal-200/80 bg-white p-3">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2">
            <div className="text-xs font-extrabold text-slate-900">
              Franja actual / próxima: <span className="text-teal-800">{activeBand.def.label_es}</span>{" "}
              <span className="font-mono-code text-[11px] font-normal text-slate-500">
                ({activeBand.def.hours_hint_es})
              </span>
            </div>
            <button
              type="button"
              onClick={handleMarkWholeBand}
              className={`inline-flex min-h-[34px] items-center gap-1.5 rounded-lg px-3 py-1 text-xs font-bold transition ${
                bandAllDone
                  ? "bg-emerald-700 text-white hover:bg-emerald-800"
                  : "border border-emerald-300 bg-emerald-50 text-emerald-950 hover:bg-emerald-100"
              }`}
            >
              <Check className="h-3.5 w-3.5" aria-hidden="true" />
              {bandAllDone ? "Franja completa ✓" : `Marcar toda la franja (${activeBand.items.length})`}
            </button>
          </div>

          <div className="mt-2.5 flex flex-wrap gap-2">
            {activeBand.items.map((it) => {
              const takenAt = takenToday[it.doseKey];
              return (
                <button
                  key={`today-chip-${it.doseKey}`}
                  type="button"
                  aria-pressed={Boolean(takenAt)}
                  onClick={() => handleToggleOne(it.doseKey)}
                  className={`inline-flex min-h-[38px] items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-bold transition ${
                    takenAt
                      ? "border-emerald-400 bg-emerald-600 text-white"
                      : "border-slate-200 bg-slate-50 text-slate-900 hover:border-teal-400 hover:bg-teal-50"
                  }`}
                >
                  {takenAt ? (
                    <Check className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  ) : (
                    <Pill className="h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
                  )}
                  <span>{it.drugEs.split(" (")[0]}</span>
                  {it.doseText && <span className="text-[11px] opacity-80">({it.doseText})</span>}
                  <span className="font-mono-code text-[10px] opacity-75">
                    {takenAt ? `✓ ${takenAt}` : it.timeLabel}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}
