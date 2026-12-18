"use client";

import { useRef, useState } from "react";
import {
  AlertOctagon,
  AlertTriangle,
  CalendarDays,
  Check,
  Clock,
  Copy,
  Dna,
  LayoutList,
  Leaf,
  PackageSearch,
  PauseCircle,
  Pill,
  SlidersHorizontal,
  Stethoscope,
} from "lucide-react";
import {
  buildClinicianDosingSuggestionEs,
  buildDefaultPrintableScheduleConfig,
  getShortFoodTag,
  resolveScheduleRow,
} from "@/lib/schedulePrintUtils";
import type {
  AnalyzeResponse,
  PrintableScheduleConfig,
  ViewMode,
} from "@/lib/types";
import { DrugCard } from "./DrugCard";

interface PerDrugExplorerProps {
  data: AnalyzeResponse;
  viewMode: ViewMode;
  selectedInnEn: string | null;
  onSelectInnEn: (innEn: string) => void;
  scheduleConfig?: PrintableScheduleConfig | null;
  onJumpToSchedule?: () => void;
  onJumpToInteractions?: () => void;
  onOpenMonograph?: (innEn: string) => void;
  onEnterPgxGene?: (gene: string) => void;
}

const DOT_COLOR = {
  priority: "bg-rose-600",
  moderate: "bg-amber-500",
  incomplete: "bg-amber-500",
  standard: "bg-emerald-600",
} as const;

const LEVEL_SHORT = {
  priority: "Prioridad",
  moderate: "Moderada",
  incomplete: "Parcial",
  standard: "Estándar",
} as const;

export function PerDrugExplorer({
  data,
  viewMode,
  selectedInnEn,
  onSelectInnEn,
  scheduleConfig,
  onJumpToSchedule,
  onJumpToInteractions,
  onOpenMonograph,
  onEnterPgxGene,
}: PerDrugExplorerProps) {
  const [showAllTogether, setShowAllTogether] = useState(false);
  const [copiedStockQuestion, setCopiedStockQuestion] = useState(false);
  const detailRef = useRef<HTMLDivElement>(null);

  if (data.drugs.length === 0) return null;

  const activeInn =
    selectedInnEn && data.drugs.some((d) => d.drug.inn_en === selectedInnEn)
      ? selectedInnEn
      : data.drugs[0].drug.inn_en;

  const selectedItem = data.drugs.find((d) => d.drug.inn_en === activeInn) ?? data.drugs[0];
  const cfg = scheduleConfig ?? buildDefaultPrintableScheduleConfig(data.daily_schedule);

  const findSlotEntryForDrug = (innEn: string) => {
    for (const slot of data.daily_schedule?.slots || []) {
      const found = slot.items.find((it) => it.drug_inn_en === innEn);
      if (found) {
        return {
          slot,
          item: found,
          row: resolveScheduleRow(found, slot.suggested_time_es, cfg, slot.slot_id),
        };
      }
    }
    return null;
  };

  const getInteractionsForDrug = (innEn: string) =>
    data.interactions.filter((inter) => {
      const inv = inter.involved_drugs_en?.length
        ? inter.involved_drugs_en
        : [inter.drug_a_en, inter.drug_b_en];
      return inv.includes(innEn);
    });

  const getExposuresForDrug = (innEn: string) =>
    data.exposure_alerts.filter((e) => e.drug_inn_en === innEn);

  const selectedSchedule = findSlotEntryForDrug(selectedItem.drug.inn_en);
  const selectedInteractions = getInteractionsForDrug(selectedItem.drug.inn_en);
  const selectedExposures = getExposuresForDrug(selectedItem.drug.inn_en);

  return (
    <section className="space-y-4">
      {/* Selector Header + Mode Toggle */}
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
          <div>
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <Pill className="h-5 w-5 text-teal-800" aria-hidden="true" />
              Consulta enfocada por medicamento ({data.drugs.length})
            </h2>
            <p className="mt-0.5 text-xs text-slate-600">
              Toca un medicamento para ver solo su horario, sus cruces específicos, cuidados y datos de vigilancia sin recorrer toda la página.
            </p>
          </div>
          {data.drugs.length > 1 && (
            <button
              type="button"
              onClick={() => setShowAllTogether((prev) => !prev)}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition ${
                showAllTogether
                  ? "border-teal-500 bg-teal-50 text-teal-950"
                  : "border-slate-300 bg-slate-50 text-slate-700 hover:bg-slate-100"
              }`}
            >
              <LayoutList className="h-3.5 w-3.5" aria-hidden="true" />
              {showAllTogether ? "Volver a vista 1 por 1" : `Ver los ${data.drugs.length} juntos`}
            </button>
          )}
        </div>

        {/* Visual Per-Medication Selector: Horizontal snap-scroll bar on mobile, grid on sm+ */}
        {!showAllTogether && (
          <div
            className="mt-3 flex snap-x gap-2 overflow-x-auto pb-1.5 sm:grid sm:grid-cols-2 sm:overflow-visible sm:pb-0 lg:grid-cols-3"
            role="tablist"
            aria-label="Seleccionar medicamento para ver detalle"
          >
            {data.drugs.map((ds) => {
              const isSelected = ds.drug.inn_en === selectedItem.drug.inn_en;
              const dInters = getInteractionsForDrug(ds.drug.inn_en);
              const dTier1 = dInters.filter((i) => i.actionability_tier === "avoid_modify").length;
              const dSched = findSlotEntryForDrug(ds.drug.inn_en);
              const isHeld = dSched?.slot.slot_id === "hold_confirm";
              const hasPgx = ds.pgx_findings.some(
                (p) => p.actionability_tier !== "reference_only" && (p.using_known_genotype || p.actionable_population_pct > 0),
              );
              return (
                <button
                  key={ds.drug.inn_en}
                  type="button"
                  role="tab"
                  aria-selected={isSelected}
                  onClick={() => {
                    onSelectInnEn(ds.drug.inn_en);
                    if (typeof window !== "undefined" && window.innerWidth < 640) {
                      setTimeout(() => {
                        detailRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
                      }, 40);
                    }
                  }}
                  className={`flex min-h-[48px] min-w-[200px] shrink-0 snap-start flex-col items-start gap-1.5 rounded-xl border p-3 text-left transition sm:min-w-0 ${
                    isSelected
                      ? "border-teal-600 bg-teal-50/75 shadow-xs ring-2 ring-teal-500/30"
                      : "border-slate-200 bg-slate-50/50 hover:border-teal-300 hover:bg-white"
                  }`}
                >
                  <div className="flex w-full items-center justify-between gap-2">
                    <span className="inline-flex min-w-0 items-center gap-1.5 text-xs font-extrabold text-slate-900">
                      <span
                        className={`h-2.5 w-2.5 shrink-0 rounded-full ${DOT_COLOR[ds.vigilance_level]}`}
                        aria-hidden="true"
                      />
                      <span className="truncate">{ds.drug.inn_es}</span>
                    </span>
                    <span className="shrink-0 rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-slate-700 ring-1 ring-slate-200">
                      {LEVEL_SHORT[ds.vigilance_level]}
                    </span>
                  </div>

                  <div className="flex flex-wrap items-center gap-1 text-[10px]">
                    {ds.drug.product_category === "supplement" ? (
                      <span className="inline-flex items-center gap-0.5 rounded-full bg-emerald-100 px-1.5 py-0.5 font-extrabold text-emerald-950 ring-1 ring-emerald-300">
                        <Leaf className="h-2.5 w-2.5" aria-hidden="true" />
                        Suplemento
                      </span>
                    ) : ds.drug.dual_regulatory_status ? (
                      <span className="inline-flex items-center gap-0.5 rounded-full bg-indigo-100 px-1.5 py-0.5 font-extrabold text-indigo-950 ring-1 ring-indigo-300">
                        Medicamento reg.
                      </span>
                    ) : null}
                    {ds.drug.raw_dose_text && (
                      <span className="rounded bg-white px-1.5 py-0.5 font-mono-code font-semibold text-slate-700 ring-1 ring-slate-200">
                        {ds.drug.raw_dose_text}
                      </span>
                    )}
                    {ds.drug.is_paused_by_md ? (
                      <span className="inline-flex items-center gap-0.5 rounded bg-rose-100 px-1.5 py-0.5 font-bold text-rose-900">
                        <PauseCircle className="h-2.5 w-2.5" aria-hidden="true" />
                        Pausado
                      </span>
                    ) : isHeld ? (
                      <span className="inline-flex items-center gap-0.5 rounded bg-rose-100 px-1.5 py-0.5 font-bold text-rose-950">
                        <AlertOctagon className="h-2.5 w-2.5" aria-hidden="true" />
                        En pausa hoy
                      </span>
                    ) : dSched ? (
                      <span className="inline-flex items-center gap-0.5 rounded bg-white px-1.5 py-0.5 font-semibold text-teal-900 ring-1 ring-teal-200">
                        <Clock className="h-2.5 w-2.5" aria-hidden="true" />
                        {dSched.row.times_text}
                      </span>
                    ) : null}

                    {dInters.length > 0 && (
                      <span
                        className={`inline-flex items-center gap-0.5 rounded px-1.5 py-0.5 font-bold ${
                          dTier1 > 0 ? "bg-rose-100 text-rose-950" : "bg-amber-100 text-amber-950"
                        }`}
                      >
                        <AlertTriangle className="h-2.5 w-2.5" aria-hidden="true" />
                        {dInters.length} {dInters.length === 1 ? "cruce" : "cruces"}
                      </span>
                    )}
                    {hasPgx && (
                      <span className="inline-flex items-center gap-0.5 rounded bg-teal-100 px-1.5 py-0.5 font-bold text-teal-950">
                        <Dna className="h-2.5 w-2.5" aria-hidden="true" />
                        PGx
                      </span>
                    )}
                  </div>
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Focused Single-Medication Dossier (Schedule Snapshot + Specific DDIs + Full DrugCard) */}
      {!showAllTogether ? (
        <div ref={detailRef} className="scroll-mt-28 space-y-3">
          {/* Quick-Glance Contextual Strip for the selected medication */}
          <div className="grid gap-3 md:grid-cols-2">
            {/* Schedule & Food Card for THIS drug */}
            <div
              className={`rounded-2xl border p-4 text-xs shadow-2xs ${
                selectedSchedule?.slot.slot_id === "hold_confirm"
                  ? "border-rose-300 bg-rose-50/75"
                  : "border-teal-200 bg-teal-50/50"
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 font-bold text-slate-900">
                  <CalendarDays className="h-4 w-4 text-teal-800" aria-hidden="true" />
                  Cómo se toma {selectedItem.drug.inn_es}
                </span>
                {onJumpToSchedule && (
                  <button
                    type="button"
                    onClick={onJumpToSchedule}
                    className="inline-flex items-center gap-1 rounded-lg bg-white px-2 py-1 text-[11px] font-semibold text-teal-900 ring-1 ring-teal-300 hover:bg-teal-50"
                  >
                    <SlidersHorizontal className="h-3 w-3" aria-hidden="true" />
                    Editar en Pastillero
                  </button>
                )}
              </div>

              {selectedItem.drug.is_paused_by_md ? (
                <p className="mt-2 font-semibold text-rose-950">
                  Marcado como pausado temporalmente por médico: dejar fuera del pastillero activo hoy.
                </p>
              ) : selectedSchedule ? (
                <div className="mt-2 space-y-1.5">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="rounded-md bg-slate-900 px-2 py-0.5 font-mono-code text-[11px] font-bold text-white">
                      {selectedSchedule.row.times_text}
                    </span>
                    <span className="rounded-md bg-white px-2 py-0.5 text-[11px] font-bold text-slate-800 ring-1 ring-slate-200">
                      {selectedSchedule.row.frequency_label_es}
                    </span>
                    <span className="rounded-md bg-indigo-50 px-2 py-0.5 text-[11px] font-bold text-indigo-950 ring-1 ring-indigo-200">
                      {selectedSchedule.row.duration_label_es}
                    </span>
                    <span className="rounded-md bg-emerald-100 px-2 py-0.5 text-[11px] font-bold text-emerald-950">
                      {getShortFoodTag(selectedSchedule.row.food_instruction_es).label}
                    </span>
                  </div>
                  <p className="text-slate-700">{selectedSchedule.row.food_instruction_es}</p>
                  {viewMode === "professional" && selectedSchedule.slot.slot_id !== "hold_confirm" && (
                    <div className="flex items-start gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50/70 px-2.5 py-1.5 text-[11px] text-indigo-950">
                      <Stethoscope className="mt-0.5 h-3.5 w-3.5 shrink-0 text-indigo-700" aria-hidden="true" />
                      <span>
                        <strong>Sugerencia clínica de toma:</strong>{" "}
                        {buildClinicianDosingSuggestionEs(
                          selectedSchedule.item,
                          selectedSchedule.row.slot_override || selectedSchedule.slot.slot_id,
                          selectedSchedule.row,
                        )}
                      </span>
                    </div>
                  )}
                  {selectedSchedule.row.recommendation_es && (
                    <p className="text-[11px] font-medium text-teal-950">
                      • {selectedSchedule.row.recommendation_es}
                    </p>
                  )}
                </div>
              ) : (
                <p className="mt-2 text-slate-600">Sigue el horario indicado en tu receta vigente.</p>
              )}
            </div>

            {/* Specific Interactions & Exposures for THIS drug */}
            <div className="rounded-2xl border border-slate-200 bg-white p-4 text-xs shadow-2xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 font-bold text-slate-900">
                  <AlertTriangle
                    className={`h-4 w-4 ${selectedInteractions.length > 0 ? "text-amber-600" : "text-emerald-600"}`}
                    aria-hidden="true"
                  />
                  Cruces de {selectedItem.drug.inn_es} ({selectedInteractions.length + selectedExposures.length})
                </span>
                {onJumpToInteractions && (selectedInteractions.length > 0 || selectedExposures.length > 0) && (
                  <button
                    type="button"
                    onClick={onJumpToInteractions}
                    className="rounded-lg bg-slate-100 px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-200"
                  >
                    Ver detalle completo →
                  </button>
                )}
              </div>

              {selectedInteractions.length === 0 && selectedExposures.length === 0 ? (
                <p className="mt-2 text-emerald-900">
                  Sin interacciones relevantes detectadas con los demás medicamentos reconocidos de esta lista.
                </p>
              ) : (
                <ul className="mt-2 space-y-1.5">
                  {selectedInteractions.slice(0, 3).map((inter) => {
                    const partner =
                      inter.drug_a_en === selectedItem.drug.inn_en ? inter.drug_b_es : inter.drug_a_es;
                    return (
                      <li
                        key={inter.finding_id}
                        className={`rounded-lg px-2.5 py-1.5 ${
                          inter.actionability_tier === "avoid_modify"
                            ? "bg-rose-50 text-rose-950 ring-1 ring-rose-200"
                            : "bg-amber-50 text-amber-950 ring-1 ring-amber-200"
                        }`}
                      >
                        <div className="font-bold">
                          Con {partner}: {viewMode === "professional" ? inter.title_es : inter.patient_title_es || inter.title_es}
                        </div>
                        <div className="mt-0.5 text-[11px] text-slate-700">{inter.management_es}</div>
                      </li>
                    );
                  })}
                  {selectedExposures.slice(0, 2).map((ex) => (
                    <li
                      key={`${ex.exposure}-${ex.drug_inn_en}`}
                      className="rounded-lg bg-amber-50/70 px-2.5 py-1.5 text-amber-950 ring-1 ring-amber-200"
                    >
                      <div className="font-bold">
                        {ex.exposure_label_es}: {ex.title_es}
                      </div>
                      <div className="mt-0.5 text-[11px] text-slate-700">{ex.practical_advice_es}</div>
                    </li>
                  ))}
                  {selectedInteractions.length > 3 && onJumpToInteractions && (
                    <li>
                      <button
                        type="button"
                        onClick={onJumpToInteractions}
                        className="inline-flex min-h-[34px] w-full items-center justify-center rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-[11px] font-bold text-amber-950 hover:bg-amber-100"
                      >
                        +{selectedInteractions.length - 3} cruce(s) más de {selectedItem.drug.inn_es} → Ver todos los cruces
                      </button>
                    </li>
                  )}
                </ul>
              )}
            </div>
          </div>

          {/* Patient / Caregiver Calm Shortage Continuity Card (100% No-SaMD) */}
          {(() => {
            const drugEs = selectedItem.drug.inn_es.split(" (")[0].trim();
            const isNeverStop = selectedItem.drug.discontinuation_class === "never_stop_abruptly";
            const isCompleteCourse = selectedItem.drug.discontinuation_class === "complete_full_course";
            const ntiNote = selectedItem.drug.narrow_therapeutic_index_note_es;
            const counterQuestion = ntiNote
              ? `No encontré mi marca habitual de ${drugEs} (medicamento de margen estrecho): ¿tienen la misma marca/bioequivalente certificado o debo avisar hoy a mi médico antes de cambiar de laboratorio?`
              : isNeverStop
                ? `No hay stock de ${drugEs} en esta presentación y no debo cortarlo de golpe: ¿tienen un bioequivalente exacto o una fracción temporal mientras mi médico indica el relevo?`
                : `No encontré ${drugEs} en stock: ¿tienen el mismo principio activo genérico bioequivalente o conviene consultar al médico por una alternativa de su misma familia?`;
            const handleCopyStockQ = async () => {
              try {
                await navigator.clipboard.writeText(counterQuestion);
                setCopiedStockQuestion(true);
                setTimeout(() => setCopiedStockQuestion(false), 2200);
              } catch {
                /* ignore */
              }
            };
            return (
              <details className="rounded-2xl border border-slate-200 bg-slate-50/80 p-3.5 text-xs text-slate-800 shadow-2xs">
                <summary className="flex cursor-pointer list-none items-center justify-between gap-2 font-bold text-slate-900">
                  <span className="inline-flex items-center gap-2">
                    <PackageSearch className="h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
                    ¿No hay stock de {drugEs} en tu farmacia? Cómo no cortar tu tratamiento
                  </span>
                  <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-teal-900 ring-1 ring-slate-200">
                    Guía práctica
                  </span>
                </summary>
                <div className="mt-2.5 space-y-2 border-t border-slate-200 pt-2.5 leading-relaxed">
                  {ntiNote ? (
                    <p className="rounded-lg bg-amber-50 px-2.5 py-2 text-amber-950 ring-1 ring-amber-200">
                      <strong>Atención (margen terapéutico estrecho):</strong> {ntiNote} Si cambia de laboratorio o marca por falta de stock, avisa a tu médico para confirmar si requiere un examen de control (p. ej. TSH, INR o niveles).
                    </p>
                  ) : isNeverStop ? (
                    <p className="rounded-lg bg-rose-50 px-2.5 py-2 text-rose-950 ring-1 ring-rose-200">
                      <strong>No lo cortes de golpe:</strong> {drugEs} es un tratamiento que no conviene interrumpir bruscamente. Pide en farmacia el mismo principio activo genérico bioequivalente o contacta a tu médico antes de quedarte sin dosis.
                    </p>
                  ) : isCompleteCourse ? (
                    <p className="rounded-lg bg-teal-50 px-2.5 py-2 text-teal-950 ring-1 ring-teal-200">
                      <strong>No interrumpas el ciclo:</strong> si falta esta presentación exacta de {drugEs}, consulta hoy en farmacia por otra presentación equivalente o pide al médico el reemplazo para completar el tratamiento.
                    </p>
                  ) : (
                    <p>
                      Pregunta en farmacia por el <strong>principio activo exacto ({drugEs})</strong> en su versión genérica bioequivalente o en otra presentación disponible; evita cambiar por otro fármaco distinto sin validación profesional.
                    </p>
                  )}
                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-white p-2.5 ring-1 ring-slate-200">
                    <p className="text-[11px] font-medium text-slate-700">
                      <strong>Pregunta lista para mostrador / consulta:</strong> «{counterQuestion}»
                    </p>
                    <button
                      type="button"
                      onClick={() => void handleCopyStockQ()}
                      className="inline-flex min-h-[34px] shrink-0 items-center gap-1 rounded-lg bg-teal-800 px-2.5 py-1 text-[11px] font-bold text-white hover:bg-teal-900"
                    >
                      {copiedStockQuestion ? (
                        <>
                          <Check className="h-3.5 w-3.5" aria-hidden="true" />
                          ¡Copiada!
                        </>
                      ) : (
                        <>
                          <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                          Copiar pregunta
                        </>
                      )}
                    </button>
                  </div>
                </div>
              </details>
            );
          })()}

          {/* Complete Clinical/Patient Card for the Selected Medication */}
          <DrugCard
            item={selectedItem}
            viewMode={viewMode}
            countryLocale={data.country_context.locale || "es-ES"}
            onOpenMonograph={onOpenMonograph}
            onEnterPgxGene={onEnterPgxGene}
          />
        </div>
      ) : (
        <div className="space-y-4">
          {data.drugs.map((item) => (
            <DrugCard
              key={item.drug.inn_en}
              item={item}
              viewMode={viewMode}
              countryLocale={data.country_context.locale || "es-ES"}
              onOpenMonograph={onOpenMonograph}
              onEnterPgxGene={onEnterPgxGene}
            />
          ))}
        </div>
      )}
    </section>
  );
}
