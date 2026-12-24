"use client";

import { Fragment } from "react";
import { APP_VERSION, IS_NATIVE_SHELL, SITE_URL } from "@/lib/brand";
import { formatResumeDateEs } from "@/lib/calendarIcs";
import { formatProfileClinicalMarkersEs } from "@/lib/mobileUtils";
import {
  computeLiquidEquivalence,
  formatNumberClean,
  getFrequencyLabel,
  POSOLOGY_STATUS_META,
  WEEKDAY_FULL_ES,
} from "@/lib/posologySafety";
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
import { hasActiveBrandingContent } from "@/lib/proLicense";
import type {
  AgreedActionPlan,
  AnalyzeResponse,
  PrintableScheduleConfig,
  PrintSafetyAudit,
  PrintTemplateMode,
  ProClinicBranding,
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
  proBranding?: ProClinicBranding | null;
  isProActive?: boolean;
  printSafetyAudit?: PrintSafetyAudit | null;
}

/**
 * High-Visibility Final Pre-Print Safety Verification Stamp rendered across ALL 4 print templates.
 * Clearly communicates in writing (both color and B&W printers) whether the final printed regimen
 * passed all interaction checks OR lists every persisting interaction/alert in a prominent bordered box.
 */
function PrintFinalSafetyAuditBox({ audit }: { audit?: PrintSafetyAudit | null }) {
  if (!audit) return null;

  const isBlocking = audit.status === "persisting_alerts";
  const isCaution = audit.status === "passed_with_cautions";
  const isDocumentedAnchorOnly = audit.status === "passed_with_documented_monitoring";
  const documentedAnchors = audit.documented_anchor_items || [];
  const wrapClass = isBlocking
    ? "border-[2.5px] border-rose-800 bg-rose-50 text-rose-950"
    : isCaution
      ? "border-2 border-amber-700 bg-amber-50/85 text-amber-950"
      : isDocumentedAnchorOnly
        ? "border-2 border-teal-800 bg-teal-50/75 text-teal-950"
        : "border-2 border-emerald-800 bg-emerald-50/75 text-emerald-950";
  const badgeClass = isBlocking
    ? "bg-rose-800 text-white"
    : isCaution
      ? "bg-amber-700 text-white"
      : isDocumentedAnchorOnly
        ? "bg-teal-800 text-white"
        : "bg-emerald-800 text-white";
  const statusGlyph = isBlocking ? "⛔" : isCaution ? "⚠" : isDocumentedAnchorOnly ? "🛡️" : "✓";

  return (
    <div className={`mt-2 rounded-lg p-2.5 text-[10.5px] leading-snug ${wrapClass}`}>
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-current/20 pb-1">
        <div className="flex items-center gap-1.5 text-[11px] font-extrabold uppercase tracking-tight">
          <span className={`inline-block rounded px-1.5 py-0.5 text-[9.5px] font-extrabold ${badgeClass}`}>
            {statusGlyph}{" "}
            {isBlocking
              ? "ALERTA PERSISTENTE"
              : isCaution
                ? "APROBADO CON PRECAUCIONES"
                : isDocumentedAnchorOnly
                  ? "VIGILANCIA ANCLA DOCUMENTADA"
                  : "VERIFICACIÓN APROBADA"}
          </span>
          <span>{audit.headline_es}</span>
        </div>
        <span className="font-mono-code text-[9px] font-bold opacity-85">
          Evaluado: {audit.verified_at_es}
        </span>
      </div>

      <p className="mt-1 text-[10px] font-semibold">{audit.summary_es}</p>

      <div className="mt-1 text-[9.5px]">
        <strong>Esquema final verificado ({audit.evaluated_active_drugs_es.length} activos):</strong>{" "}
        {audit.evaluated_active_drugs_es.join(", ") || "—"}
        {audit.stopped_or_paused_drugs_es.length > 0 && (
          <>
            {" · "}
            <strong>Retirados / pausados excluidos:</strong>{" "}
            {audit.stopped_or_paused_drugs_es.join(", ")}
          </>
        )}
      </div>

      {/* Written list of persisting Major / Critical Interactions & Alerts */}
      {audit.blocking_items.length > 0 && (
        <div className="mt-1.5 rounded border border-rose-700 bg-white px-2 py-1.5 text-slate-950">
          <div className="text-[10px] font-extrabold uppercase text-rose-900">
            INTERACCIONES / ALERTAS QUE PERSISTEN POR ESCRITO ({audit.blocking_items.length}):
          </div>
          <ul className="mt-1 space-y-1 text-[10px]">
            {audit.blocking_items.slice(0, 20).map((item) => (
              <li key={item.id} className="border-b border-rose-100 pb-0.5 last:border-0">
                <strong>
                  [{item.severity === "critical" ? "CRÍTICA" : "MAYOR"} · {item.category_label_es}]{" "}
                  {item.drugs_label_es}:
                </strong>{" "}
                {item.title_es}
                {item.action_note_es ? ` — ${item.action_note_es}` : ""}
              </li>
            ))}
            {audit.blocking_items.length > 20 && (
              <li className="font-bold text-rose-900">
                +{audit.blocking_items.length - 20} alerta(s) mayor(es)/crítica(s) adicional(es) — revisar ficha digital completa.
              </li>
            )}
          </ul>
        </div>
      )}

      {/* Written list of Peldaño 5 Documented Anchor Monitoring Protocols */}
      {documentedAnchors.length > 0 && (
        <div className="mt-1.5 rounded border border-teal-700 bg-white px-2 py-1.5 text-slate-950">
          <div className="text-[9.5px] font-extrabold uppercase text-teal-900">
            VIGILANCIA DOCUMENTADA EN PLAN — ANCLA PROTEGIDA ({documentedAnchors.length}):
          </div>
          <ul className="mt-0.5 space-y-1 text-[9.5px]">
            {documentedAnchors.slice(0, 10).map((item) => (
              <li key={item.id} className="border-b border-teal-100 pb-0.5 last:border-0">
                <strong>[ANCLA PROTEGIDA · {item.drugs_label_es}]</strong> {item.title_es}
                {item.documented_decision_label_es
                  ? ` — Plan acordado: ${item.documented_decision_label_es}`
                  : ""}
                {item.documented_monitoring_cues_es && item.documented_monitoring_cues_es.length > 0
                  ? ` · Controles: ${item.documented_monitoring_cues_es.join(", ")}`
                  : ""}
              </li>
            ))}
            {documentedAnchors.length > 10 && (
              <li className="font-bold text-teal-900">
                +{documentedAnchors.length - 10} ancla(s) documentada(s) adicional(es).
              </li>
            )}
          </ul>
        </div>
      )}

      {/* Written list of persisting Moderate Interactions / Spacing Rules */}
      {audit.caution_items.length > 0 && (
        <div className="mt-1.5 rounded border border-amber-600 bg-white px-2 py-1 text-slate-950">
          <div className="text-[9.5px] font-extrabold uppercase text-amber-900">
            PRECAUCIONES DE VIGILANCIA / SEPARACIÓN HORARIA ({audit.caution_items.length}):
          </div>
          <ul className="mt-0.5 space-y-0.5 text-[9.5px]">
            {audit.caution_items.slice(0, 10).map((item) => (
              <li key={item.id}>
                • <strong>[{item.category_label_es}] {item.drugs_label_es}:</strong> {item.title_es}
                {item.action_note_es ? ` — ${item.action_note_es}` : ""}
              </li>
            ))}
            {audit.caution_items.length > 10 && (
              <li className="font-bold text-amber-900">
                +{audit.caution_items.length - 10} precaución(es) adicional(es) en ficha digital.
              </li>
            )}
          </ul>
        </div>
      )}

      {/* Visible Written Clinical Constancia Space */}
      {(isBlocking || isCaution || isDocumentedAnchorOnly || Boolean(audit.clinician_ack_note_es?.trim())) && (
        <div className="mt-1.5 rounded border border-dashed border-current/50 bg-white/90 px-2 py-1.5 text-[10px] text-slate-950">
          {audit.clinician_ack_note_es?.trim() ? (
            <div>
              <strong>Constancia / plan clínico asumido:</strong> {audit.clinician_ack_note_es.trim()}
            </div>
          ) : isDocumentedAnchorOnly ? (
            <div className="font-semibold text-teal-950">
              Constancia de vigilancia registrada en el Plan Acordado (Peldaño 5 · ancla protegida).
            </div>
          ) : (
            <div className="space-y-1">
              <div className="font-bold">
                Constancia clínica / plan de vigilancia (si se mantiene la combinación):
              </div>
              <div className="h-4 border-b border-slate-400" />
            </div>
          )}
        </div>
      )}

      <div className="mt-1 text-[8.5px] opacity-80">{audit.no_samd_footer_es}</div>
    </div>
  );
}

function PrintProLetterhead({
  branding,
  isProActive,
}: {
  branding?: ProClinicBranding | null;
  isProActive?: boolean;
}) {
  if (!isProActive || !branding || !hasActiveBrandingContent(branding)) return null;
  return (
    <div className="mb-2.5 flex items-center justify-between gap-3 rounded-lg border-2 border-indigo-900 bg-indigo-50/40 px-3 py-2">
      <div className="flex items-center gap-3">
        {branding.logo_data_url && (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={branding.logo_data_url}
            alt="Logo clínica"
            className="h-11 w-11 rounded object-contain"
          />
        )}
        <div>
          {branding.clinic_or_pharmacy.trim() && (
            <div className="text-xs font-extrabold uppercase tracking-wide text-slate-950">
              {branding.clinic_or_pharmacy.trim()}
            </div>
          )}
          <div className="text-[11px] font-bold text-indigo-950">
            {branding.clinician_name.trim()}
            {branding.specialty_or_role.trim() ? ` · ${branding.specialty_or_role.trim()}` : ""}
            {branding.registration_number.trim() ? ` · ${branding.registration_number.trim()}` : ""}
          </div>
          {branding.contact_line.trim() && (
            <div className="text-[10px] text-slate-700">{branding.contact_line.trim()}</div>
          )}
        </div>
      </div>
      <div className="text-right text-[9.5px] font-semibold text-indigo-900">
        Documento emitido con<br />
        <strong>Pascal Pro Clínico</strong>
      </div>
    </div>
  );
}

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
  agreedPlan = null,
  caregiverQrUrl = null,
  viewMode = "patient",
  proBranding = null,
  isProActive = false,
  printSafetyAudit = null,
}: {
  data: AnalyzeResponse;
  analyzedAt: string;
  scheduleConfig?: PrintableScheduleConfig | null;
  agreedPlan?: AgreedActionPlan | null;
  caregiverQrUrl?: string | null;
  viewMode?: ViewMode;
  proBranding?: ProClinicBranding | null;
  isProActive?: boolean;
  printSafetyAudit?: PrintSafetyAudit | null;
}) {
  const hasAgreedPosologies = Boolean(agreedPlan?.posologies && agreedPlan.posologies.length > 0);
  const drugMetaByEn = new Map(data.drugs.map((d) => [d.drug.inn_en, d.drug]));
  const pausedDrugs = data.drugs.filter((d) => d.drug.is_paused_by_md);
  const markers = formatProfileClinicalMarkersEs(data.profile_echo);
  const profileLine = [
    `${data.country_context.country_name_es} (${data.country_context.primary_biogeographical_group_es})`,
    ...markers.summaryTokens,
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
      <PrintProLetterhead branding={proBranding} isProActive={isProActive} />
      {/* Header */}
      <div className="flex items-start justify-between gap-3 border-b-2 border-slate-900 pb-2">
        <div>
          <h1 className="text-lg font-extrabold tracking-tight">
            {hasAgreedPosologies
              ? "PASTILLERO AJUSTADO EN CONSULTA — DOSIS Y FRANJAS HORARIAS (Pascal)"
              : "HORARIO PERSONALIZADO DE MEDICAMENTOS (Pascal)"}
          </h1>
          <p className="text-xs text-slate-700">
            Inicio: <strong>{formatShortDateEs(cfg.startDateIso)}</strong> · Perfil anónimo: {profileLine} · Emitido:{" "}
            {analyzedAt}
          </p>
          {hasAgreedPosologies && (
            <p className="mt-0.5 text-[10px] font-extrabold text-teal-900">
              ✓ Dosis (mg/mcg/mL), frecuencias y medicamentos suspendidos corroborados con 2. Posología acordada
            </p>
          )}
        </div>
        <div className="flex items-start gap-2">
          {hasAgreedPosologies && caregiverQrUrl && (
            <div className="flex flex-col items-center">
              <QrCodeSvg value={caregiverQrUrl} size={68} label="QR Pastillero Ajustado" />
              <span className="text-[8px] font-bold text-slate-700">Abrir en casa</span>
            </div>
          )}
          <div className="rounded border-2 border-rose-800 px-2.5 py-1 text-right">
            <div className="text-[10px] font-bold uppercase text-rose-900">Emergencias</div>
            <div className="text-sm font-extrabold text-rose-950">
              {data.country_context.emergency_number_es}
            </div>
          </div>
        </div>
      </div>

      {/* Final Pre-Print Safety Verification Stamp (Fridge Pillbox / Pastillero Ajustado) */}
      <PrintFinalSafetyAuditBox audit={printSafetyAudit} />

      {/* Hold-Confirm Exclusion Box: NEVER put held/allergic/contraindicated/stopped meds into active schedule table! */}
      {holdSlot && (
        <div className="print-break-inside-avoid mt-2 rounded border-2 border-rose-700 bg-rose-50 p-2 text-xs text-rose-950">
          <strong>
            {hasAgreedPosologies
              ? "SUSPENDIDOS / PAUSADOS — RETIRAR DEL PASTILLERO ACTIVO / NO TOMAR HOY:"
              : "NO INCLUIR EN EL HORARIO ACTIVO HOY (confirmar antes con médico o farmacia):"}
          </strong>{" "}
          {holdSlot.items
            .map(
              (it) =>
                `${it.drug_inn_es}${it.badges_es[0] ? ` (${it.badges_es[0]})` : ""}${
                  it.recommendation_es && hasAgreedPosologies ? ` — ${it.recommendation_es}` : ""
                }`,
            )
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
                          {item.liquid_verify_stamp_es && (
                            <div className="mt-0.5 rounded border border-sky-700 bg-sky-50 px-1 py-0.5 text-[9px] font-extrabold text-sky-950">
                              🧪 {item.liquid_verify_stamp_es}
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
                        const isWrongWeekdayForSpecific =
                          cfg.checklistMode === "weekdays" &&
                          row.cadence_mode === "specific_weekdays" &&
                          Array.isArray(row.weekdays) &&
                          row.weekdays.length > 0 &&
                          !row.weekdays
                            .map((w) => w.toUpperCase())
                            .includes(WEEKDAY_COLUMNS_ES[idx]?.code || "");
                        const isSkippedAlternateDay =
                          row.cadence_mode === "alternate_days" && idx % 2 === 1;
                        const muted =
                          isOutOfCourse ||
                          isWrongWeekdayForWeekly ||
                          isWrongWeekdayForSpecific ||
                          isSkippedAlternateDay;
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

      {/* Compact PGx Adjustment Constancia Strip inside Adjusted Fridge Pillbox */}
      {(agreedPlan?.pgx_adjustments?.length ?? 0) > 0 && (
        <div className="print-break-inside-avoid mt-2 rounded border border-indigo-600 bg-indigo-50/50 p-2 text-[10.5px]">
          <div className="font-extrabold text-indigo-950">
            AJUSTE FARMACOGENÉTICO ACORDADO EN CONSULTA (PGx):
          </div>
          <ul className="mt-0.5 space-y-0.5">
            {agreedPlan!.pgx_adjustments!.map((adj) => {
              const isExp =
                adj.evidence_status === "exploratory_raw_unconfirmed" ||
                adj.action === "confirm_exploratory_lab";
              return (
                <li key={`pb-pgx-${adj.id}`}>
                  • <strong>{adj.gene}{adj.phenotype ? ` (${adj.phenotype})` : ""}{isExp ? " [SIN CONFIRMAR]" : ""}:</strong>{" "}
                  {adj.summary_es}
                </li>
              );
            })}
          </ul>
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
              {isProActive && proBranding?.footer_signature?.trim()
                ? `${proBranding.footer_signature.trim()} · `
                : ""}
              Guía orientativa de horarios y pastillero Pascal v{APP_VERSION} · Confirmar siempre con la receta médica vigente.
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
  proBranding = null,
  isProActive = false,
  printSafetyAudit = null,
}: PrintSheetRendererProps) {
  const markers = formatProfileClinicalMarkersEs(data.profile_echo);
  const profileLine = [
    `${data.country_context.country_name_es} (${data.country_context.primary_biogeographical_group_es})`,
    ...markers.summaryTokens,
  ]
    .filter(Boolean)
    .join(" · ");

  // 0. DOSSIER CLÍNICO COMPLETO / PASE DE VISITA (Pascal Pro Clínico — cero recortes en Tier 1/2!)
  if (templateMode === "clinical_dossier") {
    const brief = data.clinical_brief_30s;
    const tier1 = data.interactions.filter((i) => i.actionability_tier === "avoid_modify");
    const tier2 = data.interactions.filter((i) => i.actionability_tier === "adjust_monitor");
    const pheno = data.phenoconversions || [];
    const pgxAll = data.drugs.flatMap((d) => d.pgx_findings || []);
    return (
      <div className="print-sheet-root hidden text-slate-950">
        <PrintProLetterhead branding={proBranding} isProActive={isProActive} />
        <div className="flex items-start justify-between border-b-2 border-slate-900 pb-2">
          <div>
            <h1 className="text-base font-extrabold tracking-tight">
              DOSSIER CLÍNICO DE CONCILIACIÓN FARMACOTERAPÉUTICA · PASE DE VISITA
            </h1>
            <p className="text-[11px] text-slate-700">
              Perfil anónimo: <strong>{profileLine}</strong> · Fecha: {analyzedAt} · Nivel global:{" "}
              <strong>{LEVEL_ES[data.overall_vigilance_level] || data.overall_vigilance_level}</strong>
            </p>
          </div>
          {proQrUrl && (
            <div className="flex flex-col items-center">
              <QrCodeSvg value={proQrUrl} size={58} />
              <span className="mt-0.5 text-[8px] font-bold">Abrir caso (0 % PHI)</span>
            </div>
          )}
        </div>

        {/* Final Pre-Print Safety Verification Stamp (Clinical Dossier) */}
        <PrintFinalSafetyAuditBox audit={printSafetyAudit} />

        {/* 4-Axis Hospital Safety, Comfort/LET & Longitudinal Delta Summary in Clinical Dossier */}
        {data.hospital_safety && (
          <div className="mt-2 rounded border border-indigo-700 bg-indigo-50/50 p-2 text-[10px]">
            <div className="font-extrabold text-indigo-950">
              EVALUACIÓN HOSPITALARIA 4-EJES ({data.hospital_safety.critical_count} crítica(s) · {data.hospital_safety.major_count} mayor(es)
              {data.hospital_safety.care_goal === "comfort_palliative_let"
                ? ` · MODO CONFORT / LET (${data.hospital_safety.attenuated_findings_count || 0} preventiva(s) atenuada(s))`
                : ""}
              ):
            </div>
            <p className="mt-0.5 text-slate-900">{data.hospital_safety.summary_headline_clinical_es}</p>
            {data.hospital_safety.do_not_crush_drugs_es.length > 0 && (
              <p className="mt-0.5 font-bold text-rose-900">
                NO TRITURAR (SNG/PEG): {data.hospital_safety.do_not_crush_drugs_es.join(", ")}
              </p>
            )}
            {data.hospital_safety.npo_or_route_bridge_drugs_es.length > 0 && (
              <p className="mt-0.5 font-bold text-indigo-900">
                Puente parenteral / NPO: {data.hospital_safety.npo_or_route_bridge_drugs_es.join(", ")}
              </p>
            )}
            {data.longitudinal_delta && (
              <p className="mt-0.5 text-sky-950">
                <strong>Delta longitudinal:</strong> {data.longitudinal_delta.headline_es}
              </p>
            )}
          </div>
        )}

        {/* Critical Allergies & Duplicates */}
        {((data.allergy_alerts?.length || 0) > 0 || (data.duplicate_alerts?.length || 0) > 0) && (
          <div className="mt-2 rounded border-2 border-rose-700 bg-rose-50/70 p-2 text-[10.5px]">
            <div className="font-extrabold text-rose-950">
              ALERTAS CRÍTICAS DE CONCILIACIÓN (ALERGIA / DUPLICIDAD):
            </div>
            <ul className="mt-1 space-y-0.5">
              {(data.allergy_alerts || []).map((al, i) => (
                <li key={`dos-al-${i}`}>
                  • <strong>{al.label_es}</strong> ({al.drug_inn_es}): {al.clinical_detail_es}
                </li>
              ))}
              {(data.duplicate_alerts || []).map((dup, i) => (
                <li key={`dos-dup-${i}`}>
                  • <strong>{dup.title_es}</strong> ({dup.source_inputs.join(" + ")}): {dup.clinical_detail_es}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Complete Reconciliation Table */}
        <table className="mt-2.5 w-full border-collapse text-[10px]">
          <thead>
            <tr className="bg-slate-200 text-left">
              <th className="border border-slate-400 px-1.5 py-1">Principio activo (DCI / ATC)</th>
              <th className="border border-slate-400 px-1.5 py-1">Dosis / Etapa</th>
              <th className="border border-slate-400 px-1.5 py-1">Indicación / Prescriptor</th>
              <th className="border border-slate-400 px-1.5 py-1">Vigilancia y alertas clave</th>
            </tr>
          </thead>
          <tbody>
            {data.drugs.map((ds) => (
              <tr key={`dos-med-${ds.drug.inn_en}`}>
                <td className="border border-slate-300 px-1.5 py-1 font-bold">
                  {ds.drug.inn_es}
                  {ds.drug.atc_code ? ` [${ds.drug.atc_code}]` : ""}
                  {ds.drug.is_paused_by_md ? " [PAUSADO]" : ""}
                </td>
                <td className="border border-slate-300 px-1.5 py-1">
                  {ds.drug.raw_dose_text || "—"} · {ds.drug.is_chronic ? "Crónico" : "Nuevo/Agudo"}
                </td>
                <td className="border border-slate-300 px-1.5 py-1">
                  {ds.drug.purpose_clinical_es || ds.drug.therapeutic_class_es}
                  {ds.drug.prescriber_tag ? ` (${ds.drug.prescriber_tag})` : ""}
                </td>
                <td className="border border-slate-300 px-1.5 py-1">
                  <strong>{LEVEL_ES[ds.vigilance_level] || ds.vigilance_level}</strong>
                  {ds.reasons_clinical_es.length > 0
                    ? `: ${ds.reasons_clinical_es.slice(0, 2).join(" | ")}`
                    : ""}
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {/* PRM Dáder + ACB/Sedative Burden */}
        <div className="mt-2.5 grid grid-cols-2 gap-2.5 text-[10px]">
          <div className="rounded border border-slate-400 p-2">
            <div className="font-extrabold text-slate-900">
              Clasificación PRM (Método Dáder / SEFAC)
            </div>
            <ul className="mt-1 space-y-0.5">
              {(brief?.prm_safety_bullets_es || []).map((b, i) => (
                <li key={`s-${i}`}>• <strong>[Seguridad]</strong> {b}</li>
              ))}
              {(brief?.prm_effectiveness_bullets_es || []).map((b, i) => (
                <li key={`e-${i}`}>• <strong>[Efectividad]</strong> {b}</li>
              ))}
              {(brief?.prm_need_bullets_es || []).map((b, i) => (
                <li key={`n-${i}`}>• <strong>[Necesidad]</strong> {b}</li>
              ))}
              {(!brief ||
                ((brief.prm_safety_bullets_es?.length ?? 0) === 0 &&
                  (brief.prm_effectiveness_bullets_es?.length ?? 0) === 0 &&
                  (brief.prm_need_bullets_es?.length ?? 0) === 0)) && (
                <li>Sin PRM críticos identificados en este esquema.</li>
              )}
            </ul>
          </div>
          <div className="space-y-2">
            {data.anticholinergic_burden && (
              <div className="rounded border border-slate-400 p-2">
                <div className="font-extrabold text-slate-900">
                  Carga Anticolinérgica y Sedante (ACB = {data.anticholinergic_burden.total_acb_score} ·{" "}
                  {data.anticholinergic_burden.sedative_count} sedantes)
                </div>
                <p className="mt-0.5">{data.anticholinergic_burden.clinical_detail_es}</p>
              </div>
            )}
            {data.monitoring_orders.length > 0 && (
              <div className="rounded border border-indigo-400 bg-indigo-50/40 p-2">
                <div className="font-extrabold text-indigo-950">
                  Plan de Monitoreo y Laboratorios ({data.monitoring_orders.length})
                </div>
                <ul className="mt-0.5 list-disc pl-4">
                  {data.monitoring_orders.map((m) => (
                    <li key={`dos-lab-${m.test_name_es}`}>
                      <strong>{m.test_name_es}</strong> ({m.timing_es}) — {m.rationale_es}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {(data.clinical_guidelines?.length ?? 0) > 0 && (
              <div className="rounded border border-teal-500 bg-teal-50/40 p-2">
                <div className="font-extrabold text-teal-950">
                  Guías Clínicas Internacionales de Referencia ({data.clinical_guidelines?.length})
                </div>
                <ul className="mt-0.5 list-disc pl-4">
                  {(data.clinical_guidelines ?? []).slice(0, 4).map((g) => (
                    <li key={`dos-guide-${g.guideline_id}`}>
                      <strong>{g.title_es}</strong> ({g.organization}, {g.evidence_year}) — {g.monitoring_anchors_es[0] || g.first_line_summary_es.slice(0, 120)}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>

        {/* ALL Tier 1 & Tier 2 DDIs (ZERO truncation!) */}
        <div className="mt-2.5 rounded border border-slate-500 p-2 text-[10px]">
          <div className="font-extrabold text-slate-900">
            Interacciones Concomitantes Completas (Tier 1: {tier1.length} · Tier 2: {tier2.length})
          </div>
          {tier1.length === 0 && tier2.length === 0 ? (
            <p className="mt-1">Sin interacciones mayores o moderadas detectadas en este listado.</p>
          ) : (
            <ul className="mt-1 space-y-1">
              {[...tier1, ...tier2].map((inter, idx) => (
                <li key={`dos-ddi-${idx}`} className="border-b border-slate-200 pb-1 last:border-0">
                  <strong>
                    [{inter.actionability_tier === "avoid_modify" ? "TIER 1" : "TIER 2"}]{" "}
                    {inter.drug_a_es} + {inter.drug_b_es}
                  </strong>{" "}
                  ({inter.mechanism_type} · {inter.shared_pathways.join(", ")}): {inter.title_es}.{" "}
                  <span>{inter.clinical_detail_es}</span>{" "}
                  {inter.alternative_discussion_es && (
                    <em> · Alternativa: {inter.alternative_discussion_es}</em>
                  )}{" "}
                  <span className="text-slate-600">[{inter.source}]</span>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Pharmacogenomic Adjustment Constancia in Clinical Dossier */}
        {(agreedPlan?.pgx_adjustments?.length ?? 0) > 0 && (
          <div className="mt-2 rounded border-2 border-indigo-700 bg-indigo-50/50 p-2 text-[10px]">
            <div className="font-extrabold text-indigo-950">
              CONSTANCIA DE AJUSTE FARMACOGENÉTICO (PGx · PLAN ACORDADO):
            </div>
            <ul className="mt-1 space-y-0.5">
              {agreedPlan!.pgx_adjustments!.map((adj) => {
                const isExp =
                  adj.evidence_status === "exploratory_raw_unconfirmed" ||
                  adj.action === "confirm_exploratory_lab";
                return (
                  <li key={`dos-pgx-adj-${adj.id}`}>
                    • <strong>[{adj.gene}{adj.diplotype ? ` ${adj.diplotype}` : ""}{adj.phenotype ? ` · ${adj.phenotype}` : ""}{isExp ? " · DATOS CRUDOS SIN CONFIRMAR" : ""}]</strong>{" "}
                    {adj.summary_es} <span className="text-slate-600">({adj.evidence_basis_es})</span>
                    {adj.targeted_test_name_es && (
                      <div className="pl-3 text-[9px] font-semibold text-indigo-950">
                        Prueba dirigida de referencia: {adj.targeted_test_name_es}
                      </div>
                    )}
                    {isExp && adj.technique_limitations_es && (
                      <div className="pl-3 text-[9px] text-amber-950">
                        Límite técnico: {adj.technique_limitations_es}
                      </div>
                    )}
                  </li>
                );
              })}
            </ul>
          </div>
        )}

        {/* Phenoconversion & PGx Summary */}
        {(pheno.length > 0 || pgxAll.length > 0) && (
          <div className="mt-2.5 grid grid-cols-2 gap-2.5 text-[10px]">
            {pheno.length > 0 && (
              <div className="rounded border border-slate-400 p-2">
                <div className="font-extrabold text-slate-900">Fenoconversión CYP / Transportadores</div>
                <ul className="mt-1 space-y-0.5">
                  {pheno.map((ev, i) => (
                    <li key={`dos-ph-${i}`}>
                      • <strong>{ev.perpetrator_es} → {ev.victim_es}</strong> ({ev.enzyme}):{" "}
                      {ev.effective_phenotype_shift}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {pgxAll.length > 0 && (
              <div className="rounded border border-slate-400 p-2">
                <div className="font-extrabold text-slate-900">
                  Contexto Farmacogenómico ({data.country_context.primary_biogeographical_group_es})
                </div>
                <ul className="mt-1 space-y-0.5">
                  {pgxAll.slice(0, 6).map((p, i) => (
                    <li key={`dos-pgx-${i}`}>
                      • <strong>{p.drug_inn_es} / {p.gene}</strong> (
                      {p.evidence_status === "exploratory_raw_unconfirmed"
                        ? `Datos crudos SIN CONFIRMAR: ${p.known_phenotype || "no excluyente"}`
                        : p.using_known_genotype
                          ? `Genotipo confirmado: ${p.known_phenotype}`
                          : `~${p.actionable_population_pct.toFixed(0)}% accionable`}
                      ): {p.clinical_detail_es}
                      {p.confidence_profile && !p.confidence_profile.is_current_data_adequate && (
                        <span className="text-indigo-950">
                          {" "}
                          [{p.confidence_profile.certainty_label_pro_es} → {p.confidence_profile.targeted_test_name_es} ({p.confidence_profile.typical_tat_es})]
                        </span>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        <p className="mt-2.5 border-t border-slate-300 pt-1.5 text-[9px] text-slate-600">
          {proBranding?.footer_signature?.trim() ? `${proBranding.footer_signature.trim()} · ` : ""}
          Fuentes: {data.data_sources_used.join(" · ")}. {data.disclaimer_es}
        </p>
      </div>
    );
  }

  // 1. HOJA DE HORARIOS Y PASTILLERO OPTIMIZADA (DÍAS · HORARIOS · COMIDAS · INTERACCIONES · RECOMENDACIONES)
  if (templateMode === "fridge_pillbox") {
    return (
      <div className="print-sheet-root hidden text-slate-950">
        <PrintableScheduleSheetBody
          data={data}
          analyzedAt={analyzedAt}
          scheduleConfig={scheduleConfig}
          agreedPlan={agreedPlan}
          caregiverQrUrl={caregiverQrUrl}
          viewMode={viewMode}
          proBranding={proBranding}
          isProActive={isProActive}
          printSafetyAudit={printSafetyAudit}
        />
      </div>
    );
  }

  // 2. PLAN ACORDADO EN CONSULTA (1 PÁGINA PARA CASA CON QR DE RETORNO)
  if (templateMode === "agreed_plan") {
    const posologies = agreedPlan?.posologies || [];
    const activePos = posologies.filter(
      (p) => p.status === "start" || p.status === "adjust" || p.status === "keep",
    );
    const stoppedOrPausedPos = posologies.filter(
      (p) => p.status === "stop" || p.status === "pause",
    );
    const hasLiquidPos = activePos.some(
      (p) => p.dose_unit === "mL" || p.dose_unit === "gotas" || Boolean(p.conc_mg && p.conc_ml),
    );
    const createdIso = agreedPlan?.created_date_iso || new Date().toISOString().slice(0, 10);

    return (
      <div className="print-sheet-root hidden text-slate-950">
        <PrintProLetterhead branding={proBranding} isProActive={isProActive} />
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
            <QrCodeSvg value={caregiverQrUrl} size={104} label="QR Plan Acordado para casa" />
            <span className="mt-0.5 text-[9px] font-bold text-slate-700">Abrir en casa (Cuidador)</span>
          </div>
        </div>

        {/* Final Pre-Print Safety Verification Stamp (1-Page Agreed Plan) */}
        <PrintFinalSafetyAuditBox audit={printSafetyAudit} />

        {/* Section 1: High-legibility Agreed Posology Table (when clinician defined doses) */}
        {activePos.length > 0 && (
          <div className="mt-2.5 rounded border-2 border-teal-800 p-2.5">
            <div className="text-xs font-extrabold uppercase text-teal-950">
              1. Pauta posológica acordada por medicamento
            </div>
            <table className="mt-1.5 w-full border-collapse text-[11px]">
              <thead>
                <tr className="border-b border-slate-400 bg-slate-100 text-left font-extrabold">
                  <th className="px-1.5 py-1">Medicamento y estado</th>
                  <th className="px-1.5 py-1">Dosis exacta</th>
                  <th className="px-1.5 py-1">Frecuencia / horario</th>
                  <th className="px-1.5 py-1">Duración</th>
                  <th className="px-1.5 py-1">Indicaciones / Frasco</th>
                </tr>
              </thead>
              <tbody>
                {activePos.map((p) => {
                  const eq = computeLiquidEquivalence(p);
                  const isWeekly = p.frequency_code === "weekly";
                  return (
                    <tr key={`print-pos-${p.drug_inn_en}`} className="border-b border-slate-200 align-top">
                      <td className="px-1.5 py-1 font-bold">
                        {p.drug_display_es}{" "}
                        <span className="text-[10px] font-extrabold uppercase text-indigo-900">
                          [{POSOLOGY_STATUS_META[p.status].short_es}]
                        </span>
                      </td>
                      <td className="px-1.5 py-1 font-extrabold">
                        {typeof p.dose_value === "number" && p.dose_value > 0
                          ? `${formatNumberClean(p.dose_value)} ${p.dose_unit || "mg"}`
                          : "Confirmar"}
                      </td>
                      <td className="px-1.5 py-1">
                        {isWeekly ? (
                          <strong className="text-rose-900">
                            SOLO {p.weekly_day ? WEEKDAY_FULL_ES[p.weekly_day].toUpperCase() : "1 DÍA"} (1×/SEM — NUNCA DIARIO)
                          </strong>
                        ) : (
                          getFrequencyLabel(p.frequency_code)
                        )}
                      </td>
                      <td className="px-1.5 py-1">
                        {p.duration_days && p.duration_days > 0
                          ? `${p.duration_days} días (hasta ${formatResumeDateEs(createdIso, p.duration_days)})`
                          : "Continuo"}
                      </td>
                      <td className="px-1.5 py-1">
                        {p.conc_mg && p.conc_ml ? (
                          <div className="font-bold text-sky-950">
                            FRASCO: {formatNumberClean(p.conc_mg)} mg/{formatNumberClean(p.conc_ml)} mL
                            {eq.mgPerDose !== null ? ` (= ${formatNumberClean(eq.mgPerDose)} mg/toma)` : ""}
                          </div>
                        ) : null}
                        {p.timing_note_es ? <div>{p.timing_note_es}</div> : null}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            {hasLiquidPos && (
              <div className="mt-1.5 rounded border border-sky-700 bg-sky-50 px-2 py-1 text-[10px] font-extrabold text-sky-950">
                JERINGA ORAL: medir los jarabes o gotas SIEMPRE con jeringa graduada en mL (nunca cucharita de cocina) y verificar que la concentración del envase coincida exactamente.
              </div>
            )}
            {/* Compact Visual Time-Band Strip inside Plan Acordado 1-page sheet so doses & slots are corroborated together */}
            {(() => {
              const cfgPlan = scheduleConfig ?? buildDefaultPrintableScheduleConfig(data.daily_schedule);
              const slotsPlan = (data.daily_schedule?.slots || []).filter(
                (s) => s.slot_id !== "hold_confirm" && s.items.length > 0,
              );
              const bandMap: Record<VisualPillboxBandId, Array<{ name: string; dose: string; time: string }>> = {
                ayunas: [],
                manana: [],
                mediodia: [],
                cena: [],
                noche: [],
              };
              for (const sl of slotsPlan) {
                for (const it of sl.items) {
                  const row = resolveScheduleRow(it, sl.suggested_time_es, cfgPlan, sl.slot_id);
                  const r = resolveBandsForRow(sl.slot_id, row);
                  if (!r.isNonDaily) {
                    for (const b of r.bands) {
                      bandMap[b.bandId].push({
                        name: it.drug_inn_es.split(" (")[0],
                        dose: row.dose_text,
                        time: b.timeLabel,
                      });
                    }
                  }
                }
              }
              const usedBands = VISUAL_PILLBOX_BANDS.filter((b) => bandMap[b.id].length > 0);
              if (usedBands.length === 0) return null;
              return (
                <div className="mt-2 border-t border-teal-200 pt-1.5">
                  <div className="mb-1 text-[9.5px] font-extrabold uppercase tracking-wide text-teal-950">
                    Franjas horarias del día (Pastillero ajustado):
                  </div>
                  <div
                    className="grid gap-1"
                    style={{ gridTemplateColumns: `repeat(${Math.min(usedBands.length, 5)}, minmax(0, 1fr))` }}
                  >
                    {usedBands.map((b) => (
                      <div key={`ap-band-${b.id}`} className="rounded border border-slate-400 bg-slate-50 px-1.5 py-1">
                        <div className="border-b border-slate-300 pb-0.5 text-[9.5px] font-extrabold">
                          {b.short_es}
                        </div>
                        <ul className="mt-0.5 space-y-0.5 text-[9px] leading-tight">
                          {bandMap[b.id].map((it, idx) => (
                            <li key={`ap-${b.id}-${it.name}-${idx}`}>
                              <strong>{it.name}</strong>
                              {it.dose ? ` ${it.dose}` : ""} · <span className="font-mono-code">{it.time}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    ))}
                  </div>
                </div>
              );
            })()}
          </div>
        )}

        {/* Dedicated Pharmacogenomic Adjustment Constancia Box on 1-Page Plan Acordado */}
        {(agreedPlan?.pgx_adjustments?.length ?? 0) > 0 && (
          <div className="mt-2.5 rounded border-2 border-indigo-700 bg-indigo-50/60 p-2.5 text-[11px]">
            <div className="text-xs font-extrabold uppercase text-indigo-950">
              Constancia de Ajuste Farmacogenético (PGx)
            </div>
            <ul className="mt-1 space-y-1">
              {agreedPlan!.pgx_adjustments!.map((adj) => {
                const isExp =
                  adj.evidence_status === "exploratory_raw_unconfirmed" ||
                  adj.action === "confirm_exploratory_lab";
                return (
                  <li key={`print-pgx-${adj.id}`}>
                    • <strong>[{adj.gene}{adj.diplotype ? ` ${adj.diplotype}` : ""}{adj.phenotype ? ` · ${adj.phenotype}` : ""}{isExp ? " · SIN CONFIRMAR (DATOS CRUDOS)" : ""}]</strong>{" "}
                    {adj.summary_es}{" "}
                    <span className="text-[10px] text-slate-700">({adj.evidence_basis_es})</span>
                    {adj.targeted_test_name_es && (
                      <div className="pl-3 text-[9.5px] font-semibold text-indigo-950">
                        Prueba dirigida recomendada: {adj.targeted_test_name_es}
                      </div>
                    )}
                    {isExp && adj.technique_limitations_es && (
                      <div className="pl-3 text-[9.5px] text-amber-950">
                        Límite técnico: {adj.technique_limitations_es}
                      </div>
                    )}
                  </li>
                );
              })}
            </ul>
          </div>
        )}

        {/* Isolated Crimson Box for Stopped / Paused Medications */}
        {stoppedOrPausedPos.length > 0 && (
          <div className="mt-2 rounded border-2 border-rose-700 bg-rose-50/70 p-2 text-[11px] text-rose-950">
            <div className="font-extrabold uppercase">
              SUSPENDIDOS / PAUSADOS — RETIRAR DEL PASTILLERO / NO TOMAR HOY
            </div>
            <ul className="mt-1 space-y-0.5">
              {stoppedOrPausedPos.map((p) => (
                <li key={`print-stop-${p.drug_inn_en}`} className="font-bold">
                  • [{p.status === "stop" ? "SUSPENDIDO" : "PAUSADO"}] {p.drug_display_es}
                  {p.status === "stop"
                    ? " — Dejar de tomar definitivamente"
                    : p.resume_days
                      ? ` — Reanudar el ${formatResumeDateEs(createdIso, p.resume_days)} (tras ${p.resume_days} días)`
                      : " — Confirmar fecha de reanudación"}
                  {p.timing_note_es ? ` (${p.timing_note_es})` : ""}
                </li>
              ))}
            </ul>
          </div>
        )}

        <div className="mt-2.5 rounded border-2 border-indigo-700 bg-indigo-50/50 p-2.5">
          <div className="text-xs font-extrabold uppercase text-indigo-950">
            {activePos.length > 0 ? "2." : "1."} Conductas acordadas y respaldo clínico
          </div>
          {agreedPlan && agreedPlan.decisions.length > 0 ? (
            <ul className="mt-1.5 space-y-1.5 text-xs">
              {agreedPlan.decisions.map((dec) => (
                <li key={dec.option_id} className="font-semibold">
                  <div>
                    ☑ [{dec.target_drug_es}] {dec.label_es}
                    {dec.resume_days
                      ? ` — REANUDAR EL ${formatResumeDateEs(agreedPlan.created_date_iso, dec.resume_days).toUpperCase()} (tras ${dec.resume_days} días)`
                      : ""}
                  </div>
                  {(dec.evidence_basis_es || dec.evidence_grade_es) && (
                    <div className="pl-4 text-[10px] font-medium text-indigo-950">
                      Respaldo clínico / MBE: <strong>{dec.evidence_basis_es || "Guía clínica"}</strong>
                      {dec.evidence_grade_es ? ` · ${dec.evidence_grade_es}` : ""}
                    </div>
                  )}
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

          {agreedPlan?.guideline_references_es && agreedPlan.guideline_references_es.length > 0 && (
            <div className="mt-2 rounded border border-teal-400 bg-teal-50/50 px-2 py-1 text-[10px] text-teal-950">
              <strong>Guías internacionales y locales aplicadas:</strong>{" "}
              {agreedPlan.guideline_references_es.join(" · ")}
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
            <div className="font-extrabold text-slate-900">
              {activePos.length > 0 ? "3." : "2."} Lista de medicamentos revisados
            </div>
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
            <div className="font-extrabold text-slate-900">
              {activePos.length > 0 ? "4." : "3."} Exámenes o controles pendientes
            </div>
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

        <p className="mt-3 border-t border-slate-300 pt-1.5 text-[10px] leading-snug text-slate-700">
          <strong>Hoja informativa del plan acordado — no reemplaza la receta médica oficial vigente.</strong> Las dosis, horarios y controles reflejan lo acordado en consulta y deben coincidir con tu receta formal. Ante cualquier diferencia con el envase (especialmente concentración mg/mL en jarabes o gotas) o señal de alarma, confirma con tu médico o farmacéutico antes de administrar; nunca modifiques ni suspendas tratamientos crónicos por cuenta propia. Documento anónimo (0 % PHI en servidor) · Concomitant Pascal (No-SaMD).
        </p>
      </div>
    );
  }

  // 3. HOJA CLÍNICA DE CONSULTA / FARMACIA (1 PÁGINA CON QR PROFESIONAL)
  return (
    <div className="print-sheet-root hidden text-slate-950">
      <PrintProLetterhead branding={proBranding} isProActive={isProActive} />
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
              Genotipos registrados:{" "}
              {data.profile_echo.known_genotypes
                .map((g) =>
                  g.evidence_status === "exploratory_raw_unconfirmed"
                    ? `${g.gene}:${g.phenotype}[SIN CONFIRMAR]`
                    : `${g.gene}:${g.phenotype}`,
                )
                .join(", ")}
            </p>
          )}
        </div>
        <div className="flex flex-col items-center">
          <QrCodeSvg value={proQrUrl} size={90} label="QR Vista Profesional para médico o farmacéutico" />
          <span className="mt-0.5 text-[9px] font-bold text-slate-700">Escanea → Vista Profesional (2 s)</span>
          <span className="mt-0.5 max-w-[140px] text-center text-[8px] leading-tight text-slate-500">
            Gratis y 0 % PHI en {SITE_URL.replace(/^https?:\/\//, "")}
            {!IS_NATIVE_SHELL ? " · Membrete y HCE en /profesionales" : ""}
          </span>
        </div>
      </div>

      {/* Final Pre-Print Safety Verification Stamp (Consultation / Pharmacy Sheet) */}
      <PrintFinalSafetyAuditBox audit={printSafetyAudit} />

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
            {(data.lab_exam_guides ?? []).some(
              (ex) => ex.hold_pill_until_after_draw || ex.exam_id === "h_pylori_eradication_test",
            ) && (
              <div className="rounded border border-amber-500 bg-amber-50/50 p-2">
                <div className="font-extrabold text-amber-950">
                  Preparación clave «Día de Examen» (antes de ir al laboratorio)
                </div>
                <ul className="mt-0.5 list-disc pl-4">
                  {(data.lab_exam_guides ?? [])
                    .filter((ex) => ex.hold_pill_until_after_draw || ex.exam_id === "h_pylori_eradication_test")
                    .slice(0, 3)
                    .map((ex) => (
                      <li key={`print-prep-${ex.exam_id}`}>
                        <strong>{ex.short_code}:</strong> {ex.hold_pill_instruction_es || ex.exam_day_prep_steps_es[0]}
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
