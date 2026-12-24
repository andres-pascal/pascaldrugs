"use client";

import { useMemo, useState } from "react";
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Clock,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Volume2,
} from "lucide-react";
import { buildTodayAlarmOccurrences } from "@/lib/alarmScheduler";
import { DEFAULT_MEDICATION_ALARM_PREFS } from "@/lib/alarmTypes";
import { getTodayLocalYmd } from "@/lib/mobileUtils";
import {
  clearTodayDominoShifts,
  computeSafeDominoShift,
  loadTodayDominoShifts,
  saveTodayDominoShifts,
  type DominoShiftEntry,
  type SafeDominoPlan,
} from "@/lib/safeDominoScheduler";
import type {
  DailySchedulePlan,
  PrintableScheduleConfig,
  ViewMode,
} from "@/lib/types";

interface PatientMyDayCardProps {
  schedule: DailySchedulePlan;
  scheduleConfig: PrintableScheduleConfig;
  takenToday: Record<string, string>;
  viewMode: ViewMode;
  profileKey?: string;
  onToggleDoseTaken: (doseTakenKey: string) => void;
}

/**
 * Directional "Mi Día" card for Patients and Caregivers (v2.45.0 · 0 % PHI · 100 % Offline).
 * Surfaces ONE primary current/next dose above the pillbox grid with >=54px touch controls:
 *   - ✓ YA LO TOMÉ (atomic confirmation)
 *   - ⏰ Más tarde (runs Safe Domino spacing protection for today only)
 *   - 🔊 Escuchar (offline browser SpeechSynthesis TTS)
 */
export function PatientMyDayCard({
  schedule,
  scheduleConfig,
  takenToday,
  viewMode,
  profileKey = "default",
  onToggleDoseTaken,
}: PatientMyDayCardProps) {
  const todayYmd = getTodayLocalYmd();
  const [dominoShifts, setDominoShifts] = useState<Record<string, DominoShiftEntry>>(() =>
    loadTodayDominoShifts(todayYmd),
  );
  const [delayPickerOpen, setDelayPickerOpen] = useState(false);
  const [previewDomino, setPreviewDomino] = useState<SafeDominoPlan | null>(null);
  const [speakingId, setSpeakingId] = useState<string | null>(null);

  const occurrences = useMemo(
    () =>
      buildTodayAlarmOccurrences(
        schedule,
        scheduleConfig,
        DEFAULT_MEDICATION_ALARM_PREFS,
        takenToday,
        new Date(),
        profileKey,
      ),
    [schedule, scheduleConfig, takenToday, profileKey],
  );

  // Map do_not_crush flags by INN from schedule items
  const doNotCrushByInn = useMemo(() => {
    const set = new Set<string>();
    for (const slot of schedule.slots) {
      for (const item of slot.items) {
        if (item.do_not_crush) set.add(item.drug_inn_en.trim().toLowerCase());
      }
    }
    return set;
  }, [schedule]);

  if (viewMode === "professional" || occurrences.length === 0) return null;

  const takenCount = occurrences.filter((o) => o.alreadyTaken).length;
  const totalCount = occurrences.length;
  const progressPct = Math.round((takenCount / Math.max(1, totalCount)) * 100);
  const pendingOccurrences = occurrences.filter((o) => !o.alreadyTaken);
  const activeShiftsCount = Object.keys(dominoShifts).length;

  // Pick the earliest pending occurrence today (taking any active today-only domino shift into account)
  const nextOcc = pendingOccurrences[0] || null;

  const getDisplayTime = (occId: string, fallbackHhmm: string): string =>
    dominoShifts[occId]?.shiftedHhmm || fallbackHhmm;

  const handleSpeakDose = (occ: (typeof occurrences)[number]) => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    try {
      window.speechSynthesis.cancel();
      const timeLabel = getDisplayTime(occ.occurrenceId, occ.hhmm);
      const text = [
        `Tu toma de las ${timeLabel}:`,
        occ.drugDisplayEs,
        occ.doseText ? `dosis ${occ.doseText}.` : ".",
        occ.foodInstructionEs ? `${occ.foodInstructionEs}.` : "",
        doNotCrushByInn.has(occ.drugInnEn) ? "Atención: no triturar ni partir esta pastilla." : "",
      ]
        .filter(Boolean)
        .join(" ");
      const utter = new SpeechSynthesisUtterance(text);
      utter.lang = "es-ES";
      utter.rate = 0.92;
      utter.onend = () => setSpeakingId(null);
      utter.onerror = () => setSpeakingId(null);
      setSpeakingId(occ.occurrenceId);
      window.speechSynthesis.speak(utter);
    } catch {
      setSpeakingId(null);
    }
  };

  const handlePreviewDelay = (minutes: number) => {
    if (!nextOcc) return;
    const plan = computeSafeDominoShift(nextOcc, occurrences, minutes, dominoShifts);
    setPreviewDomino(plan);
  };

  const handleApplyDomino = () => {
    if (!previewDomino || previewDomino.blockedDoubleDose) return;
    const next = saveTodayDominoShifts(todayYmd, previewDomino.shifts, dominoShifts);
    setDominoShifts(next);
    setPreviewDomino(null);
    setDelayPickerOpen(false);
  };

  const handleResetDomino = () => {
    setDominoShifts(clearTodayDominoShifts());
    setPreviewDomino(null);
    setDelayPickerOpen(false);
  };

  return (
    <div
      aria-label="Vista Mi Día del paciente"
      className="no-print space-y-3 rounded-2xl border-2 border-teal-300 bg-gradient-to-br from-teal-50/90 via-white to-sky-50/70 p-4 shadow-xs"
    >
      {/* Top Progress Strip */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-teal-900 px-3 py-1 text-xs font-extrabold text-white">
            <Clock className="h-3.5 w-3.5" aria-hidden="true" />
            {viewMode === "caregiver" ? "Turno de Hoy" : "Mi Día · Ahora me toca"}
          </span>
          <span className="text-xs font-extrabold text-teal-950">
            {takenCount} de {totalCount} {totalCount === 1 ? "toma lista" : "tomas listas"}
          </span>
        </div>
        {activeShiftsCount > 0 && (
          <button
            type="button"
            onClick={handleResetDomino}
            className="inline-flex items-center gap-1 rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1 text-[11px] font-bold text-amber-950 hover:bg-amber-100"
          >
            <RotateCcw className="h-3 w-3" aria-hidden="true" />
            Restablecer horarios de hoy ({activeShiftsCount})
          </button>
        )}
      </div>

      {/* Progress bar */}
      <div className="h-2 w-full overflow-hidden rounded-full bg-teal-100">
        <div
          className="h-full rounded-full bg-teal-700 transition-all duration-300"
          style={{ width: `${progressPct}%` }}
        />
      </div>

      {!nextOcc ? (
        <div className="flex items-center gap-3 rounded-xl border border-emerald-300 bg-emerald-50 p-3.5 text-sm font-extrabold text-emerald-950">
          <CheckCircle2 className="h-6 w-6 shrink-0 text-emerald-700" aria-hidden="true" />
          <span>¡Excelente! Todas tus tomas programadas de hoy ya están confirmadas.</span>
        </div>
      ) : (
        <div className="space-y-3 rounded-xl border border-teal-200 bg-white p-4 shadow-2xs">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div className="space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-lg bg-teal-100 px-2.5 py-0.5 font-mono-code text-sm font-extrabold text-teal-950">
                  {getDisplayTime(nextOcc.occurrenceId, nextOcc.hhmm)}
                </span>
                {dominoShifts[nextOcc.occurrenceId] && (
                  <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-bold text-amber-950 ring-1 ring-amber-300">
                    Efecto Dominó hoy (era {nextOcc.hhmm})
                  </span>
                )}
                {doNotCrushByInn.has(nextOcc.drugInnEn) && (
                  <span className="rounded-full bg-rose-100 px-2 py-0.5 text-[11px] font-extrabold text-rose-950 ring-1 ring-rose-300">
                    NO TRITURAR
                  </span>
                )}
              </div>
              <h3 className="text-lg font-extrabold text-slate-950">{nextOcc.drugDisplayEs}</h3>
              <p className="text-xs font-medium text-slate-700">
                {nextOcc.doseText ? <strong>{nextOcc.doseText}</strong> : "Dosis habitual"}
                {nextOcc.foodInstructionEs ? ` · ${nextOcc.foodInstructionEs}` : ""}
              </p>
            </div>
          </div>

          {/* 3 Large Accessible Thumb-Zone Action Buttons (>=54px) */}
          <div className="grid gap-2 sm:grid-cols-3">
            <button
              type="button"
              onClick={() => {
                setDelayPickerOpen(false);
                setPreviewDomino(null);
                onToggleDoseTaken(nextOcc.doseTakenKey);
              }}
              className="inline-flex min-h-[54px] items-center justify-center gap-2 rounded-xl bg-emerald-700 px-4 py-2.5 text-sm font-extrabold text-white shadow-xs transition hover:bg-emerald-800"
            >
              <Check className="h-5 w-5 shrink-0" aria-hidden="true" />
              {viewMode === "caregiver" ? "Confirmar dada" : "YA LO TOMÉ"}
            </button>
            <button
              type="button"
              aria-expanded={delayPickerOpen}
              onClick={() => {
                setDelayPickerOpen((s) => !s);
                setPreviewDomino(null);
              }}
              className="inline-flex min-h-[54px] items-center justify-center gap-2 rounded-xl border-2 border-amber-300 bg-amber-50 px-4 py-2.5 text-sm font-extrabold text-amber-950 transition hover:bg-amber-100"
            >
              <Clock className="h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
              Más tarde
            </button>
            <button
              type="button"
              onClick={() => handleSpeakDose(nextOcc)}
              className={`inline-flex min-h-[54px] items-center justify-center gap-2 rounded-xl border px-4 py-2.5 text-sm font-extrabold transition ${
                speakingId === nextOcc.occurrenceId
                  ? "border-indigo-700 bg-indigo-800 text-white"
                  : "border-slate-300 bg-slate-50 text-slate-900 hover:bg-slate-100"
              }`}
            >
              <Volume2 className="h-4 w-4 shrink-0" aria-hidden="true" />
              {speakingId === nextOcc.occurrenceId ? "Leyendo…" : "Escuchar"}
            </button>
          </div>

          {/* Safe Domino Delay Picker & Live Cascade Preview */}
          {delayPickerOpen && (
            <div className="space-y-2.5 rounded-xl border border-amber-300 bg-amber-50/70 p-3 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 font-extrabold text-amber-950">
                  <Sparkles className="h-3.5 w-3.5 text-amber-700" aria-hidden="true" />
                  Efecto Dominó Seguro (solo por hoy · protege ventanas de absorción):
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {[30, 60, 120].map((mins) => (
                    <button
                      key={`delay-${mins}`}
                      type="button"
                      onClick={() => handlePreviewDelay(mins)}
                      className={`rounded-lg px-2.5 py-1.5 text-xs font-extrabold transition ${
                        previewDomino?.delayMinutes === mins
                          ? "bg-amber-800 text-white"
                          : "bg-white text-amber-950 ring-1 ring-amber-300 hover:bg-amber-100"
                      }`}
                    >
                      +{mins < 60 ? `${mins} min` : `${mins / 60} h`}
                    </button>
                  ))}
                </div>
              </div>

              {previewDomino && (
                <div
                  className={`space-y-2 rounded-xl border p-3 ${
                    previewDomino.blockedDoubleDose
                      ? "border-rose-400 bg-rose-50 text-rose-950"
                      : "border-teal-300 bg-white text-slate-900"
                  }`}
                >
                  <p className="flex items-start gap-1.5 font-bold">
                    {previewDomino.blockedDoubleDose ? (
                      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
                    ) : (
                      <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
                    )}
                    <span>{previewDomino.summaryEs}</span>
                  </p>
                  {!previewDomino.blockedDoubleDose && (
                    <ul className="space-y-1 text-[11px] text-slate-700">
                      {previewDomino.shifts.map((sh) => (
                        <li key={`sh-${sh.occurrenceId}`} className="flex flex-wrap items-center gap-1.5">
                          <span className="font-extrabold text-slate-900">{sh.drugDisplayEs}:</span>
                          <span className="line-through opacity-70">{sh.originalHhmm}</span>
                          <span>→</span>
                          <span className="rounded bg-teal-100 px-1.5 py-0.5 font-mono-code font-extrabold text-teal-950">
                            {sh.shiftedHhmm}
                          </span>
                          <span>({sh.reasonEs})</span>
                        </li>
                      ))}
                    </ul>
                  )}
                  {previewDomino.eveningCautionEs && (
                    <p className="rounded-lg bg-amber-50 px-2.5 py-1.5 text-[11px] font-semibold text-amber-950 ring-1 ring-amber-300">
                      ⚠️ {previewDomino.eveningCautionEs}
                    </p>
                  )}
                  {!previewDomino.blockedDoubleDose && (
                    <div className="flex justify-end">
                      <button
                        type="button"
                        onClick={handleApplyDomino}
                        className="rounded-xl bg-teal-800 px-3.5 py-1.5 text-xs font-extrabold text-white hover:bg-teal-900"
                      >
                        Aplicar solo por hoy ✓
                      </button>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Remaining Today Quick Chips */}
      {pendingOccurrences.length > 1 && (
        <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
          <span className="font-bold text-slate-600">Más tarde hoy:</span>
          {pendingOccurrences.slice(1, 6).map((occ) => {
            const shifted = dominoShifts[occ.occurrenceId];
            return (
              <button
                key={`next-chip-${occ.occurrenceId}`}
                type="button"
                onClick={() => onToggleDoseTaken(occ.doseTakenKey)}
                title={`Confirmar toma de ${occ.drugDisplayEs}`}
                className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 font-bold ring-1 transition ${
                  shifted
                    ? "bg-amber-50 text-amber-950 ring-amber-300 hover:bg-amber-100"
                    : "bg-white text-slate-800 ring-slate-200 hover:bg-teal-50"
                }`}
              >
                <span className="font-mono-code text-[10px] text-teal-900">
                  {shifted ? shifted.shiftedHhmm : occ.hhmm}
                </span>
                <span>{occ.drugDisplayEs}</span>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
