"use client";

import { AlarmClock, BellRing, Check, Clock, ShieldAlert, X } from "lucide-react";
import type { ScheduledAlarmOccurrence } from "@/lib/alarmTypes";
import { useLocale } from "@/lib/i18n/LocaleContext";

interface ActiveAlarmToastProps {
  occurrence: ScheduledAlarmOccurrence | null;
  discreetMode: boolean;
  isSafetyHoldActive?: boolean;
  onMarkTaken: (occurrence: ScheduledAlarmOccurrence) => void;
  onSnooze10m: (occurrence: ScheduledAlarmOccurrence) => void;
  onDismissToday: (occurrence: ScheduledAlarmOccurrence) => void;
}

export function ActiveAlarmToast({
  occurrence,
  discreetMode,
  isSafetyHoldActive = false,
  onMarkTaken,
  onSnooze10m,
  onDismissToday,
}: ActiveAlarmToastProps) {
  const { locale } = useLocale();
  if (!occurrence) return null;

  const t = (es: string, en: string, pt: string) =>
    locale === "en" ? en : locale === "pt" ? pt : es;

  return (
    <div
      role="alert"
      aria-live="assertive"
      className="no-print fixed right-3 bottom-20 left-3 z-50 rounded-2xl border-2 border-teal-700 bg-white p-4 shadow-2xl sm:top-4 sm:right-4 sm:bottom-auto sm:left-auto sm:w-96"
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-start gap-2.5">
          <span
            className={`mt-0.5 inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${
              isSafetyHoldActive ? "bg-amber-600 text-white" : "bg-teal-800 text-white"
            }`}
            aria-hidden="true"
          >
            {isSafetyHoldActive ? <ShieldAlert className="h-5 w-5" /> : <BellRing className="h-5 w-5" />}
          </span>
          <div className="space-y-0.5">
            <div className="flex items-center gap-1.5 text-[11px] font-extrabold uppercase tracking-wide text-teal-800">
              <Clock className="h-3.5 w-3.5" aria-hidden="true" />
              <span>
                {t("Recordatorio de toma", "Medication reminder", "Lembrete de dose")} · {occurrence.hhmm}
              </span>
            </div>
            <div className="text-sm font-bold text-slate-900">
              {discreetMode
                ? t("Hora de tu toma programada (modo discreto)", "Scheduled dose due (discreet mode)", "Hora da sua dose (modo discreto)")
                : `${occurrence.drugDisplayEs}${occurrence.doseText ? ` · ${occurrence.doseText}` : ""}`}
            </div>
            {!discreetMode && occurrence.foodInstructionEs && (
              <p className="text-xs text-slate-600">{occurrence.foodInstructionEs}</p>
            )}
          </div>
        </div>
        <button
          type="button"
          onClick={() => onDismissToday(occurrence)}
          aria-label={t("Omitir aviso hoy", "Dismiss alert today", "Dispensar aviso hoje")}
          className="inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-700"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>

      {isSafetyHoldActive ? (
        <div className="mt-3 rounded-xl border border-amber-300 bg-amber-50 p-2.5 text-xs font-semibold text-amber-950">
          {t(
            "Hay una alerta prioritaria pendiente en tu esquema: confirma con tu médico o farmacéutico antes de tomar esta dosis.",
            "A priority safety alert is active on your regimen: confirm with your doctor or pharmacist before taking this dose.",
            "Há um alerta prioritário pendente: confirme com seu médico ou farmacêutico antes de tomar esta dose.",
          )}
        </div>
      ) : (
        <div className="mt-3 flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => onMarkTaken(occurrence)}
            className="inline-flex min-h-[38px] flex-1 items-center justify-center gap-1.5 rounded-xl bg-teal-800 px-3 py-1.5 text-xs font-bold text-white shadow-xs transition hover:bg-teal-900"
          >
            <Check className="h-4 w-4" aria-hidden="true" />
            {t("Marcar tomada", "Mark taken", "Marcar tomado")}
          </button>
          <button
            type="button"
            onClick={() => onSnooze10m(occurrence)}
            className="inline-flex min-h-[38px] items-center justify-center gap-1 rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-bold text-slate-800 hover:bg-slate-50"
          >
            <AlarmClock className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
            {t("+10 min", "+10 min", "+10 min")}
          </button>
          <button
            type="button"
            onClick={() => onDismissToday(occurrence)}
            className="inline-flex min-h-[38px] items-center justify-center rounded-xl px-2.5 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-100"
          >
            {t("Omitir", "Skip", "Pular")}
          </button>
        </div>
      )}
    </div>
  );
}
