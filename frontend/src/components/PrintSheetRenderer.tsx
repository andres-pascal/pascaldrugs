"use client";

import { Fragment } from "react";
import { formatResumeDateEs } from "@/lib/calendarIcs";
import {
  buildDefaultPrintableScheduleConfig,
  computeEndDateShortEs,
  formatShortDateEs,
  getShortFoodTag,
  parseDoseLinesForRow,
  resolveBandsForRow,
  resolveScheduleRow,
  VISUAL_PILLBOX_BANDS,
  WEEKDAY_COLUMNS_ES,
  type VisualPillboxBandId,
} from "@/lib/schedulePrintUtils";
import type {
  AgreedActionPlan,
  AnalyzeResponse,
  PrintableScheduleConfig,
  PrintTemplateMode,
  SymptomJournalEntry,
  ViewMode,
} from "@/lib/types";
import { QrCodeSvg } from "./QrCodeSvg";

interface PrintSheetRendererProps {
  data: AnalyzeResponse;
  templateMode: PrintTemplateMode;
  analyzedAt: string;
  agreedPlan: AgreedActionPlan | null;
  proQrUrl: string;
  caregiverQrUrl: string;
  journalEntries?: SymptomJournalEntry[];
  scheduleConfig?: PrintableScheduleConfig | null;
  viewMode?: ViewMode;
}

const RENAL_ES: Record<string, string> = {
  normal: "",
  moderate_ckd: "ERC moderada",
  severe_ckd: "Insuficiencia renal avanzada",
};

const LEVEL_ES: Record<string, string> = {
  priority: "Vigilancia Prioritaria",
  moderate: "Atención Moderada",
  standard: "Vigilancia Estándar",
  incomplete: "Revisión Incompleta",
};

export function PrintableScheduleSheetBody({
  data,
  analyzedAt,
  scheduleConfig,
  viewMode = "patient",
}: {
  data: AnalyzeResponse;
  analyzedAt: string;
  scheduleConfig?: PrintableScheduleConfig | null;
  viewMode?: ViewMode;
}) {
  const drugMetaByEn = new Map(data.drugs.map((d) => [d.drug.inn_en, d.drug]));
  const pausedDrugs = data.drugs.filter((d) => d.drug.is_paused_by_md);
  const renalLabel = RENAL_ES[data.profile_echo.renal_status] || "";
  const profileLine = [
    `${data.country_context.country_name_es} (${data.country_context.primary_biogeographical_group_es})`,
    `${data.profile_echo.age_band} años`,
    data.profile_echo.pregnant ? "Embarazo" : "",
    data.profile_echo.lactating ? "Lactancia" : "",
    renalLabel,
    data.profile_echo.hepatic_status === "impaired" ? "Enfermedad hepática" : "",
  ]
    .filter(Boolean)
    .join(" · ");

  const allSlots = data.daily_schedule?.slots || [];
  const holdSlot = allSlots.find((s) => s.slot_id === "hold_confirm" && s.items.length > 0);
  const slots = allSlots.filter((s) => s.slot_id !== "hold_confirm" && s.items.length > 0);
  const cfg = scheduleConfig ?? buildDefaultPrintableScheduleConfig(data.daily_schedule);
  const allRows = slots.flatMap((slot) =>
    slot.items.map((item) => ({
      slot,
      item,
      row: resolveScheduleRow(item, slot.suggested_time_es, cfg, slot.slot_id),
    })),
  );
  // Build Visual Pillbox Compartment Strip for the Printed Fridge Sheet!
  const printBands: Record<VisualPillboxBandId, Array<{ name: string; dose: string; time: string; food: string }>> = {
    ayunas: [],
    manana: [],
    mediodia: [],
    cena: [],
    noche: [],
  };
  for (const r of allRows) {
    const res = resolveBandsForRow(r.slot.slot_id, r.row);
    if (!res.isNonDaily) {
      const foodTag = getShortFoodTag(r.row.food_instruction_es).label;
      for (const b of res.bands) {
        printBands[b.bandId].push({
          name: r.item.drug_inn_es.split(" (")[0],
          dose: r.row.dose_text,
          time: b.timeLabel,
          food: foodTag,
        });
      }
    }
  }
  const activePrintBands = VISUAL_PILLBOX_BANDS.filter((b) => printBands[b.id].length > 0);
  const maxFiniteDays = allRows.reduce((acc, r) => {
    const d = r.row.duration_days;
    return typeof d === "number" && d > acc ? d : acc;
  }, 0);
  const gridColumns: string[] =
    cfg.checklistMode === "none"
      ? []
      : cfg.checklistMode === "days_grid"
        ? Array.from({ length: Math.min(Math.max(maxFiniteDays || 7, 7), 14) }, (_, idx) => `D${idx + 1}`)
        : WEEKDAY_COLUMNS_ES.map((w) => w.code);

  const preloadedInteractions = data.daily_schedule?.preloaded_interactions_es || [];
  const preloadedRecommendations = data.daily_schedule?.preloaded_recommendations_es || [];
  const spacingRules = data.daily_schedule?.spacing_conflicts_resolved_es || [];
  const cannotSpace = data.daily_schedule?.cannot_fix_by_spacing_es || [];

  return (
    <div className="text-slate-950">
      {/* Header */}
      <div className="flex items-start justify-between border-b-2 border-slate-900 pb-2">
        <div>
          <h1 className="text-lg font-extrabold tracking-tight">
            HORARIO PERSONALIZADO DE MEDICAMENTOS (Pascal)
          </h1>
          <p className="text-xs text-slate-700">
            Inicio: <strong>{formatShortDateEs(cfg.startDateIso)}</strong> · Perfil anónimo: {profileLine} · Emitido:{" "}
            {analyzedAt}
          </p>
        </div>
        <div className="rounded border-2 border-rose-800 px-2.5 py-1 text-right">
          <div className="text-[10px] font-bold uppercase text-rose-900">Emergencias</div>
          <div className="text-sm font-extrabold text-rose-950">
            {data.country_context.emergency_number_es}
          </div>
        </div>
      </div>

      {/* Hold-Confirm Exclusion Box: NEVER put held/allergic/contraindicated meds into active schedule table! */}
      {holdSlot && (
        <div className="print-break-inside-avoid mt-2 rounded border-2 border-rose-700 bg-rose-50 p-2 text-xs text-rose-950">
          <strong>NO INCLUIR EN EL HORARIO ACTIVO HOY (confirmar antes con médico o farmacia):</strong>{" "}
          {holdSlot.items
            .map((it) => `${it.drug_inn_es}${it.badges_es[0] ? ` (${it.badges_es[0]})` : ""}`)
            .join(" · ")}
        </div>
      )}

      {/* Duplicate Warning */}
      {data.duplicate_alerts.length > 0 && (
        <div className="print-break-inside-avoid mt-2 rounded border-2 border-rose-700 bg-rose-50 p-2 text-xs font-bold text-rose-950">
          ATENCIÓN DUPLICIDAD DE CAJAS: {data.duplicate_alerts.map((d) => d.title_es).join(" | ")}
        </div>
      )}

      {/* Paused-by-MD Banner */}
      {pausedDrugs.length > 0 && (
        <div className="print-break-inside-avoid mt-2 rounded border border-rose-500 bg-rose-50 p-2 text-[11px] text-rose-950">
          <strong>PAUSADOS TEMPORALMENTE POR INDICACIÓN MÉDICA (dejar fuera hoy):</strong>{" "}
          {pausedDrugs.map((d) => d.drug.inn_es).join(", ")} — confirmar fecha de reanudación.
        </div>
      )}

      {/* Visual 5-Compartment Daily Pillbox Strip (instant visual map for fridge / patient / caregiver!) */}
      {activePrintBands.length > 0 && (
        <div className="print-break-inside-avoid mt-2.5">
          <div className="mb-1 text-[10px] font-extrabold uppercase tracking-wide text-slate-800">
            MAPA VISUAL DEL PASTILLERO DIARIO (FRANJAS DEL DÍA):
          </div>
          <div
            className="grid gap-1.5"
            style={{ gridTemplateColumns: `repeat(${Math.min(activePrintBands.length, 5)}, minmax(0, 1fr))` }}
          >
            {activePrintBands.map((band) => (
              <div key={`pband-${band.id}`} className="rounded border border-slate-500 bg-slate-50/70 p-1.5">
                <div className="border-b border-slate-300 pb-0.5 text-[10px] font-extrabold text-slate-950">
                  {band.short_es} <span className="font-normal text-slate-600">({band.hours_hint_es})</span>
                </div>
                <ul className="mt-1 space-y-0.5 text-[9.5px] leading-tight">
                  {printBands[band.id].map((p, i) => (
                    <li key={`${band.id}-${p.name}-${i}`}>
                      <strong>{p.name}</strong>
                      {p.dose ? ` ${p.dose}` : ""} · <span className="font-mono-code">{p.time}</span> ({p.food})
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Caregiver Multi-Dose Administration Time Log Banner */}
      {(viewMode === "caregiver" ||
        allRows.some(({ slot, row }) => parseDoseLinesForRow(row, row.slot_override || slot.slot_id).length >= 2)) && (
        <div className="print-break-inside-avoid mt-2 rounded border border-teal-600 bg-teal-50/60 px-2.5 py-1.5 text-[10px] text-teal-950">
          <strong>Registro de hora real para cuidador/casa:</strong> cuando un medicamento se toma{" "}
          <strong>2 o más veces al día</strong>, cada toma tiene su propia fila con casilla <strong>☐</strong> y espacio{" "}
          <strong>__:__</strong> para anotar la hora exacta en que se entregó (ej. 08:15 / 20:30).
        </div>
      )}

      {/* Optimized Medication Schedule Table (with per-dose sub-rows & write-in hour blanks for >=2x/day!) */}
      <div className="overflow-x-auto">
        <table className="mt-2 w-full border-collapse border border-slate-500 text-[11px]">
          <thead>
            <tr className="bg-slate-100 text-left">
              <th className="border border-slate-500 px-2 py-1.5">Medicamento y dosis</th>
              <th className="border border-slate-500 px-2 py-1.5">Toma / Hora sugerida</th>
              <th className="border border-slate-500 px-2 py-1.5">Por cuántos días</th>
              <th className="border border-slate-500 px-2 py-1.5">Con / sin comidas e indicaciones</th>
              {gridColumns.map((col) => (
                <th
                  key={col}
                  className={`border border-slate-500 px-0.5 text-center text-[9px] font-extrabold ${
                    cfg.checklistMode === "weekdays" ? "min-w-[34px]" : "w-6"
                  }`}
                >
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {allRows.map(({ slot, item, row }) => {
              const meta = drugMetaByEn.get(item.drug_inn_en);
              const endShort = computeEndDateShortEs(cfg.startDateIso, row.duration_days);
              const effectiveSlot = row.slot_override || slot.slot_id;
              const doseLines = parseDoseLinesForRow(row, effectiveSlot);
              const isMultiDose = doseLines.length >= 2;
              const showTimeBlankInCells = isMultiDose || viewMode === "caregiver";
              return (
                <Fragment key={`${slot.slot_id}-${item.drug_inn_en}`}>
                  {doseLines.map((dLine, dIdx) => (
                    <tr
                      key={`${slot.slot_id}-${item.drug_inn_en}-dose-${dLine.doseNumber}`}
                      className="print-break-inside-avoid"
                    >
                      {dIdx === 0 && (
                        <td
                          rowSpan={doseLines.length}
                          className="border border-slate-400 px-2 py-1.5 align-top"
                        >
                          <div className="text-xs font-extrabold text-slate-950">
                            {item.drug_inn_es}
                            {row.dose_text ? ` (${row.dose_text})` : ""}
                          </div>
                          {meta?.therapeutic_goal_label_es && (
                            <div className="mt-0.5 text-[9.5px] font-semibold text-teal-950">
                              Para: {meta.purpose_plain_es || meta.therapeutic_goal_label_es}
                            </div>
                          )}
                          <div className="mt-0.5 text-[9px] text-slate-600">{row.frequency_label_es}</div>
                        </td>
                      )}

                      {/* Dedicated Per-Dose Time + Blank Write-in Hour Line */}
                      <td className="border border-slate-400 px-2 py-1.5 align-top">
                        <div className="flex items-center justify-between gap-1">
                          <span className="text-[10px] font-bold text-slate-800">{dLine.label_es}</span>
                          <span className="font-mono-code text-[11px] font-extrabold text-slate-950">
                            {dLine.suggestedTime_es}
                          </span>
                        </div>
                        {showTimeBlankInCells && (
                          <div className="mt-1 border-t border-dashed border-slate-300 pt-0.5 text-[9px] font-semibold text-slate-600">
                            Hora dada: <span className="font-mono-code tracking-wider">____ : ____</span>
                          </div>
                        )}
                      </td>

                      {dIdx === 0 && (
                        <td
                          rowSpan={doseLines.length}
                          className="border border-slate-400 px-2 py-1.5 align-top"
                        >
                          <div className="font-bold text-slate-950">
                            {row.duration_days
                              ? `${row.duration_days} ${row.duration_days === 1 ? "día" : "días"}`
                              : row.duration_label_es}
                          </div>
                          {row.duration_days && (
                            <div className="text-[9.5px] text-slate-700">
                              {row.duration_label_es}
                              {endShort ? ` (hasta ${endShort})` : ""}
                            </div>
                          )}
                        </td>
                      )}

                      {dIdx === 0 && (
                        <td
                          rowSpan={doseLines.length}
                          className="border border-slate-400 px-2 py-1.5 align-top"
                        >
                          <div className="text-[10.5px] font-semibold text-slate-900">
                            {row.food_instruction_es}
                          </div>
                          {row.interaction_note_es && (
                            <div className="mt-0.5 text-[9.5px] font-bold text-rose-900">
                              ⚠ {row.interaction_note_es}
                            </div>
                          )}
                          {row.recommendation_es && (
                            <div className="mt-0.5 text-[9.5px] text-slate-700">• {row.recommendation_es}</div>
                          )}
                          {item.badges_es.length > 0 && (
                            <div className="mt-0.5 text-[9.5px] font-bold text-amber-950">
                              ★ {item.badges_es.join(" · ")}
                            </div>
                          )}
                        </td>
                      )}

                      {gridColumns.map((col, idx) => {
                        const isOutOfCourse =
                          cfg.checklistMode === "days_grid" &&
                          typeof row.duration_days === "number" &&
                          idx + 1 > row.duration_days;
                        const weeklyDayName = (row.weekly_day_es || "Domingo").toLowerCase();
                        const isWrongWeekdayForWeekly =
                          cfg.checklistMode === "weekdays" &&
                          effectiveSlot === "weekly_fixed" &&
                          WEEKDAY_COLUMNS_ES[idx]?.name.toLowerCase() !== weeklyDayName;
                        const muted = isOutOfCourse || isWrongWeekdayForWeekly;
                        return (
                          <td
                            key={`${col}-d${dLine.doseNumber}`}
                            className={`border border-slate-400 px-0.5 py-1 text-center align-middle ${
                              muted
                                ? "bg-slate-100 text-[10px] text-slate-300"
                                : effectiveSlot === "weekly_fixed"
                                  ? "bg-indigo-50 font-bold text-indigo-950"
                                  : "text-slate-700"
                            }`}
                          >
                            {muted ? (
                              "—"
                            ) : showTimeBlankInCells ? (
                              <div className="flex flex-col items-center leading-none">
                                <span className="text-[10px]">☐</span>
                                <span className="mt-1 font-mono-code text-[8px] text-slate-500">__:__</span>
                              </div>
                            ) : (
                              <span className="text-[11px]">☐</span>
                            )}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </Fragment>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Preloaded Interactions & Spacing Section */}
      {cfg.includeInteractions &&
        (preloadedInteractions.length > 0 || spacingRules.length > 0 || cannotSpace.length > 0) && (
          <div className="print-break-inside-avoid mt-2.5 rounded border border-rose-500 bg-rose-50/40 p-2 text-[10.5px]">
            <div className="font-extrabold text-rose-950">
              INTERACCIONES CLAVE Y REGLAS DE SEPARACIÓN (PRECARGADAS):
            </div>
            {preloadedInteractions.length > 0 && (
              <ul className="mt-1 space-y-0.5">
                {preloadedInteractions.slice(0, 5).map((line, i) => (
                  <li key={`pi-${i}`}>• {line}</li>
                ))}
              </ul>
            )}
            {spacingRules.length > 0 && (
              <div className="mt-1 border-t border-rose-200 pt-1 text-teal-950">
                <strong>Separaciones horarias aplicadas:</strong> {spacingRules.join(" · ")}
              </div>
            )}
            {cannotSpace.length > 0 && (
              <div className="mt-1 border-t border-rose-200 pt-1 font-semibold text-rose-950">
                <strong>Separar las horas NO evita estos cruces:</strong> {cannotSpace.slice(0, 2).join(" · ")}
              </div>
            )}
          </div>
        )}

      {/* Preloaded Practical Recommendations Section */}
      {cfg.includeRecommendations && (preloadedRecommendations.length > 0 || cfg.customFooterNote.trim()) && (
        <div className="print-break-inside-avoid mt-2 rounded border border-teal-600 bg-teal-50/40 p-2 text-[10.5px]">
          <div className="font-extrabold text-teal-950">
            RECOMENDACIONES PRÁCTICAS (COMIDAS, ALCOHOL, TABACO Y CUIDADOS):
          </div>
          {preloadedRecommendations.length > 0 && (
            <ul className="mt-1 space-y-0.5">
              {preloadedRecommendations.slice(0, 5).map((line, i) => (
                <li key={`pr-${i}`}>• {line}</li>
              ))}
            </ul>
          )}
          {cfg.customFooterNote.trim() && (
            <div className="mt-1.5 rounded bg-white px-2 py-1 text-[10.5px] font-bold text-slate-950 ring-1 ring-teal-300">
              Nota personalizada: {cfg.customFooterNote.trim()}
            </div>
          )}
        </div>
      )}

      {/* Safety Footer: Urgent ER + Never Stop Abruptly */}
      {cfg.includeUrgentAlarms && (
        <div className="print-break-inside-avoid mt-2 grid grid-cols-2 gap-2.5">
          <div className="rounded border border-rose-600 p-2 text-[10.5px]">
            <div className="font-extrabold text-rose-950">CUÁNDO IR A URGENCIAS HOY:</div>
            <ul className="mt-1 list-disc pl-4">
              {data.symptom_triage
                .filter((t) => t.tier === "urgent_er")
                .slice(0, 4)
                .map((t) => (
                  <li key={t.symptom_code}>{t.title_es}</li>
                ))}
            </ul>
          </div>
          <div className="rounded border border-slate-500 p-2 text-[10.5px]">
            <div className="font-extrabold text-slate-900">NO SUSPENDER POR CUENTA PROPIA:</div>
            <p className="mt-1">
              {data.drugs
                .filter((d) => d.drug.discontinuation_class === "never_stop_abruptly")
                .map((d) => d.drug.inn_es)
                .join(", ") || "Confirmar cualquier cambio con tu médico o farmacéutico."}
            </p>
            <p className="mt-1.5 text-[9.5px] text-slate-600">
              Guía orientativa de horarios y pastillero Pascal v1.1.0 · Confirmar siempre con la receta médica vigente.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}

export function PrintSheetRenderer({
  data,
  templateMode,
  analyzedAt,
  agreedPlan,
  proQrUrl,
  caregiverQrUrl,
  journalEntries = [],
  scheduleConfig,
  viewMode = "patient",
}: PrintSheetRendererProps) {
  const renalLabel = RENAL_ES[data.profile_echo.renal_status] || "";
  const profileLine = [
    `${data.country_context.country_name_es} (${data.country_context.primary_biogeographical_group_es})`,
    `${data.profile_echo.age_band} años`,
    data.profile_echo.pregnant ? "Embarazo" : "",
    data.profile_echo.lactating ? "Lactancia" : "",
    renalLabel,
    data.profile_echo.hepatic_status === "impaired" ? "Enfermedad hepática" : "",
  ]
    .filter(Boolean)
    .join(" · ");

  // 1. HOJA DE HORARIOS Y PASTILLERO OPTIMIZADA (DÍAS · HORARIOS · COMIDAS · INTERACCIONES · RECOMENDACIONES)
  if (templateMode === "fridge_pillbox") {
    return (
      <div className="print-sheet-root hidden text-slate-950">
        <PrintableScheduleSheetBody
          data={data}
          analyzedAt={analyzedAt}
          scheduleConfig={scheduleConfig}
          viewMode={viewMode}
        />
      </div>
    );
  }

  // 2. PLAN ACORDADO EN CONSULTA (1 PÁGINA PARA CASA CON QR DE RETORNO)
  if (templateMode === "agreed_plan") {
    return (
      <div className="print-sheet-root hidden text-slate-950">
        <div className="flex items-start justify-between gap-3 border-b-2 border-indigo-900 pb-2.5">
          <div>
            <h1 className="text-lg font-extrabold text-indigo-950">
              PLAN ACORDADO EN CONSULTA — GUÍA PARA CASA (Pascal)
            </h1>
            <p className="text-xs text-slate-700">
              Perfil anónimo: {profileLine} · Fecha: {agreedPlan?.created_date_iso || analyzedAt}
            </p>
            <p className="mt-0.5 text-[11px] font-semibold text-rose-900">
              Urgencias locales: {data.country_context.emergency_number_es}
            </p>
          </div>
          <div className="flex flex-col items-center">
            <QrCodeSvg value={caregiverQrUrl} size={92} label="QR Plan Acordado para casa" />
            <span className="mt-0.5 text-[9px] font-bold text-slate-700">Abrir en casa (Cuidador)</span>
          </div>
        </div>

        <div className="mt-3 rounded border-2 border-indigo-700 bg-indigo-50/50 p-3">
          <div className="text-xs font-extrabold uppercase text-indigo-950">
            1. Decisiones acordadas hoy con el profesional de salud
          </div>
          {agreedPlan && agreedPlan.decisions.length > 0 ? (
            <ul className="mt-1.5 space-y-1 text-xs">
              {agreedPlan.decisions.map((dec) => (
                <li key={dec.option_id} className="font-semibold">
                  ☑ [{dec.target_drug_es}] {dec.label_es}
                  {dec.resume_days
                    ? ` — REANUDAR EL ${formatResumeDateEs(agreedPlan.created_date_iso, dec.resume_days).toUpperCase()} (tras ${dec.resume_days} días)`
                    : ""}
                </li>
              ))}
            </ul>
          ) : (
            <div className="mt-2 space-y-3 text-xs text-slate-600">
              <div className="border-b border-dashed border-slate-400 pb-2">
                ☐ Mantener esquema actual / ☐ Ajustar dosis / ☐ Pausar temporalmente: _______________________
              </div>
              <div className="border-b border-dashed border-slate-400 pb-2">
                Fecha de reanudación o próximo control: _________________________________________________
              </div>
            </div>
          )}

          {agreedPlan?.clinician_note_es?.trim() && (
            <p className="mt-2 rounded bg-white p-2 text-xs font-semibold ring-1 ring-indigo-300">
              Indicación escrita: {agreedPlan.clinician_note_es}
            </p>
          )}
        </div>

        {/* Summary of Medications + Follow-up Labs */}
        <div className="mt-3 grid grid-cols-2 gap-3">
          <div className="rounded border border-slate-400 p-2.5 text-xs">
            <div className="font-extrabold text-slate-900">2. Lista de medicamentos revisados</div>
            <ul className="mt-1 space-y-0.5">
              {data.drugs.map((ds) => (
                <li key={ds.drug.inn_en}>
                  • <strong>{ds.drug.inn_es}</strong>{" "}
                  {ds.drug.raw_dose_text ? `(${ds.drug.raw_dose_text})` : ""}{" "}
                  [{ds.drug.is_chronic ? "Habitual" : "Nuevo"}] — {ds.drug.patient_role_es}
                </li>
              ))}
            </ul>
          </div>

          <div className="rounded border border-slate-400 p-2.5 text-xs">
            <div className="font-extrabold text-slate-900">3. Exámenes o controles pendientes</div>
            {agreedPlan && agreedPlan.follow_up_labs.length > 0 ? (
              <ul className="mt-1 list-disc pl-4">
                {agreedPlan.follow_up_labs.map((lab) => (
                  <li key={lab}>{lab}</li>
                ))}
              </ul>
            ) : data.monitoring_orders.length > 0 ? (
              <ul className="mt-1 list-disc pl-4">
                {data.monitoring_orders.slice(0, 4).map((m) => (
                  <li key={m.test_name_es}>
                    {m.test_name_es} ({m.timing_es})
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-1 text-slate-600">Controles habituales según indicación médica.</p>
            )}
          </div>
        </div>

        {/* 3-Tier Alarm Box */}
        <div className="mt-3 grid grid-cols-3 gap-2 text-[11px]">
          <div className="rounded border border-rose-600 bg-rose-50/40 p-2">
            <div className="font-extrabold text-rose-950">URGENCIAS HOY</div>
            <ul className="mt-1 list-disc pl-3.5">
              {data.symptom_triage
                .filter((t) => t.tier === "urgent_er")
                .slice(0, 3)
                .map((t) => (
                  <li key={t.symptom_code}>{t.title_es}</li>
                ))}
            </ul>
          </div>
          <div className="rounded border border-amber-600 bg-amber-50/40 p-2">
            <div className="font-extrabold text-amber-950">LLAMAR EN 24–48 H</div>
            <ul className="mt-1 list-disc pl-3.5">
              {data.symptom_triage
                .filter((t) => t.tier === "call_clinic_48h")
                .slice(0, 3)
                .map((t) => (
                  <li key={t.symptom_code}>{t.title_es}</li>
                ))}
            </ul>
          </div>
          <div className="rounded border border-emerald-600 bg-emerald-50/40 p-2">
            <div className="font-extrabold text-emerald-950">ESPERABLE (NO CORTAR)</div>
            <ul className="mt-1 list-disc pl-3.5">
              {data.symptom_triage
                .filter((t) => t.tier === "expected_home")
                .slice(0, 3)
                .map((t) => (
                  <li key={t.symptom_code}>{t.title_es}</li>
                ))}
            </ul>
          </div>
        </div>

        <p className="mt-3 border-t border-slate-300 pt-1.5 text-[10px] text-slate-600">
          {data.disclaimer_es}
        </p>
      </div>
    );
  }

  // 3. HOJA CLÍNICA DE CONSULTA / FARMACIA (1 PÁGINA CON QR PROFESIONAL)
  return (
    <div className="print-sheet-root hidden text-slate-950">
      <div className="flex items-start justify-between gap-3 border-b-2 border-slate-900 pb-2">
        <div>
          <h1 className="text-lg font-extrabold tracking-tight text-slate-950">
            PASCAL · HOJA DE CONSULTA Y CONCILIACIÓN (1 PÁGINA)
          </h1>
          <p className="text-xs text-slate-700">
            Perfil anónimo: {profileLine} · Nivel: <strong>{LEVEL_ES[data.overall_vigilance_level]}</strong> · Fecha: {analyzedAt}
          </p>
          {data.profile_echo.known_genotypes.length > 0 && (
            <p className="font-mono-code text-[11px] font-bold text-indigo-950">
              Genotipos ingresados:{" "}
              {data.profile_echo.known_genotypes.map((g) => `${g.gene}:${g.phenotype}`).join(", ")}
            </p>
          )}
        </div>
        <div className="flex flex-col items-center">
          <QrCodeSvg value={proQrUrl} size={90} label="QR Vista Profesional para médico o farmacéutico" />
          <span className="mt-0.5 text-[9px] font-bold text-slate-700">Abrir Vista Profesional</span>
        </div>
      </div>

      {/* Duplicate + Active Observed Symptoms */}
      {data.duplicate_alerts.length > 0 && (
        <div className="mt-2 rounded border-2 border-rose-700 bg-rose-50 p-2 text-xs font-bold text-rose-950">
          DUPLICIDAD DETECTADA: {data.duplicate_alerts.map((d) => d.title_es).join(" | ")}
        </div>
      )}
      {data.symptom_correlations.length > 0 && (
        <div className="mt-2 rounded border border-amber-600 bg-amber-50 p-2 text-[11px]">
          <strong>Síntomas reportados desde casa:</strong>{" "}
          {data.symptom_correlations.map((c) => c.clinical_note_es).join(" · ")}
        </div>
      )}

      {/* Compact Med Reconciliation Table */}
      <table className="mt-2.5 w-full border-collapse border border-slate-400 text-[11px]">
        <thead>
          <tr className="bg-slate-100 text-left">
            <th className="border border-slate-400 px-2 py-1">Principio activo (DCI)</th>
            <th className="border border-slate-400 px-2 py-1">Estado</th>
            <th className="border border-slate-400 px-2 py-1">Dosis</th>
            <th className="border border-slate-400 px-2 py-1">Motivo / Rol</th>
          </tr>
        </thead>
        <tbody>
          {data.drugs.map((ds) => (
            <tr key={ds.drug.inn_en}>
              <td className="border border-slate-400 px-2 py-1 font-bold">{ds.drug.inn_es}</td>
              <td className="border border-slate-400 px-2 py-1">
                {ds.drug.is_paused_by_md
                  ? "Pausado (MD)"
                  : ds.drug.treatment_stage === "prn_otc"
                    ? "Puntual"
                    : ds.drug.is_chronic
                      ? "Habitual"
                      : "Nuevo"}
                {ds.drug.prescriber_tag ? ` (${ds.drug.prescriber_tag})` : ""}
              </td>
              <td className="border border-slate-400 px-2 py-1 font-mono-code">
                {ds.drug.raw_dose_text || "—"}
              </td>
              <td className="border border-slate-400 px-2 py-1">
                {ds.drug.purpose_clinical_es || ds.drug.patient_role_es}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {/* Priority Findings (Tier 1 & 2) + PGx Context */}
      <div className="mt-2.5 grid grid-cols-2 gap-2.5 text-[11px]">
        <div className="rounded border border-slate-400 p-2">
          <div className="font-extrabold text-slate-900">
            Hallazgos clave ({data.interactions.length} DDI · {data.exposure_alerts.length} hábitos)
          </div>
          <ul className="mt-1 space-y-1">
            {data.interactions.slice(0, 5).map((inter, idx) => (
              <li key={idx}>
                • <strong>{inter.drug_a_es} + {inter.drug_b_es}</strong> ({inter.mechanism_type}):{" "}
                {inter.title_es}. <em>{inter.management_es}</em>
              </li>
            ))}
            {data.exposure_alerts.slice(0, 2).map((ex, idx) => (
              <li key={`ex-${idx}`}>
                • <strong>{ex.exposure_label_es} + {ex.drug_inn_es}</strong>: {ex.title_es}
              </li>
            ))}
            {data.interactions.length === 0 && data.exposure_alerts.length === 0 && (
              <li>Sin interacciones mayores o moderadas detectadas en este listado.</li>
            )}
          </ul>
        </div>

        <div className="space-y-2">
          <div className="rounded border border-slate-400 p-2">
            <div className="font-extrabold text-slate-900">Preguntas priorizadas del paciente/cuidador</div>
            <ol className="mt-1 list-decimal space-y-0.5 pl-4">
              {data.consultation_questions.slice(0, 4).map((q, idx) => (
                <li key={idx}>{q.question_es}</li>
              ))}
            </ol>
          </div>

          {data.monitoring_orders.length > 0 && (
            <div className="rounded border border-indigo-400 bg-indigo-50/40 p-2">
              <div className="font-extrabold text-indigo-950">Exámenes sugeridos a valorar</div>
              <ul className="mt-0.5 list-disc pl-4">
                {data.monitoring_orders.slice(0, 3).map((m) => (
                  <li key={m.test_name_es}>
                    <strong>{m.test_name_es}</strong> ({m.timing_es})
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>

      {/* Home Symptom Journal (if patient/caregiver logged notes locally!) */}
      {journalEntries.length > 0 && (
        <div className="mt-2 rounded border border-teal-600 bg-teal-50/40 p-2 text-[11px]">
          <div className="font-extrabold text-teal-950">
            Bitácora domiciliaria del paciente/cuidador (últimos registros):
          </div>
          <ul className="mt-0.5 space-y-0.5">
            {journalEntries.slice(0, 4).map((j) => (
              <li key={j.id}>
                • <strong>{j.dateIso}</strong> ({j.tag}): {j.note}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* SDM Clinician Decision Checkboxes */}
      <div className="mt-2.5 rounded border border-slate-600 p-2 text-[11px]">
        <div className="font-extrabold text-slate-900">
          Acuerdo en consulta (para marcar con el médico o farmacéutico):
        </div>
        <div className="mt-1.5 flex flex-wrap gap-x-4 gap-y-1">
          <span>☐ Mantener esquema con vigilancia</span>
          <span>☐ Pausar temporalmente hasta: _________</span>
          <span>☐ Ajustar dosis / cambiar fármaco</span>
          <span>☐ Solicitar examen de control</span>
        </div>
        <div className="mt-3 border-b border-dashed border-slate-400" />
      </div>

      <p className="mt-2 text-[9px] text-slate-600">
        Fuentes: {data.data_sources_used.join(" · ")}. {data.disclaimer_es}
      </p>
    </div>
  );
}
