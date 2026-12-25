"use client";

import { useEffect, useMemo, useState } from "react";
import {
  AlertOctagon,
  AlertTriangle,
  Check,
  ChevronDown,
  ChevronUp,
  Droplets,
  ExternalLink,
  Info,
  Loader2,
  Pill,
  Plus,
  Sparkles,
  Trash2,
} from "lucide-react";
import { getDrugPosologyReference } from "@/lib/api";
import {
  computeLiquidEquivalence,
  formatNumberClean,
  formatPosologySummary,
  FREQUENCY_OPTIONS,
  getDosesPerDay,
  POSOLOGY_STATUS_META,
  POSOLOGY_UNITS,
  sortWeekdays,
  TIME_OF_DAY_OPTIONS,
  WEEKDAY_FULL_ES,
} from "@/lib/posologySafety";
import type {
  AgreedDrugPosology,
  AnalyzeResponse,
  DrugPosologyReference,
  PosologyAlert,
  PosologyFrequencyCode,
  PosologyStatus,
  PosologyTimeOfDay,
  PosologyUnit,
  PosologyWeekdayCode,
} from "@/lib/types";

interface PosologyPlanEditorProps {
  data: AnalyzeResponse;
  posologies: AgreedDrugPosology[];
  alerts: PosologyAlert[];
  extraRefs: Record<string, DrugPosologyReference>;
  onAddExtraRef: (ref: DrugPosologyReference) => void;
  onChangePosologies: (next: AgreedDrugPosology[]) => void;
  autoExpandInn?: string | null;
  loadingRefInns?: Record<string, boolean>;
}

const WEEKDAYS: PosologyWeekdayCode[] = ["L", "M", "X", "J", "V", "S", "D"];
const WEEKDAY_PRESETS: Array<{ label: string; days: PosologyWeekdayCode[] }> = [
  { label: "L · X · V", days: ["L", "X", "V"] },
  { label: "M · J · S", days: ["M", "J", "S"] },
  { label: "M · J", days: ["M", "J"] },
  { label: "L – V", days: ["L", "M", "X", "J", "V"] },
];
const FLEXIBLE_TIME_OF_DAY_FREQS = new Set<string>([
  "q48h",
  "q72h",
  "specific_weekdays",
  "weekly",
  "q14d",
  "monthly",
  "q6m",
  "non_mtx_days",
  "single_dose",
  "prn",
]);
const QUICK_DURATIONS = [3, 5, 7, 10, 14, 30];
const QUICK_TIMING_CHIPS = [
  "Con comida (AM)",
  "Con almuerzo (grasas)",
  "Con cena",
  "En ayunas",
  "30 min antes",
  "Separar ≥2 h lácteos/Fe",
  "No triturar",
  "Agitar bien",
];

function parseInitialDoseText(
  raw: string | null | undefined,
  fallbackUnit: string,
): { value: number | null; unit: string } {
  if (!raw) return { value: null, unit: fallbackUnit };
  const m = /(\d+(?:[.,]\d+)?)\s*(mcg\/h|mcg|µg|μg|ug|mg|g|ml|ui|unidades|gotas|puff)?/i.exec(raw.trim());
  if (!m) return { value: null, unit: fallbackUnit };
  const num = Number(m[1].replace(",", "."));
  if (!Number.isFinite(num) || num <= 0) return { value: null, unit: fallbackUnit };
  const uRaw = (m[2] || "").toLowerCase();
  const unit =
    uRaw === "mcg/h"
      ? "mcg/h"
      : uRaw === "mcg" || uRaw === "µg" || uRaw === "μg" || uRaw === "ug"
        ? "mcg"
        : uRaw === "ml"
          ? "mL"
          : uRaw === "ui"
            ? "UI"
            : uRaw === "unidades"
              ? "unidades"
              : uRaw || fallbackUnit;
  return { value: num, unit };
}

export function PosologyPlanEditor({
  data,
  posologies,
  alerts,
  extraRefs,
  onAddExtraRef,
  onChangePosologies,
  autoExpandInn,
  loadingRefInns,
}: PosologyPlanEditorProps) {
  const [expandedKey, setExpandedKey] = useState<string | null>(null);
  const [showLiquidFor, setShowLiquidFor] = useState<Record<string, boolean>>({});
  const [showAddBox, setShowAddBox] = useState(false);
  const [newDrugQuery, setNewDrugQuery] = useState("");
  const [addingDrug, setAddingDrug] = useState(false);
  const [rowFilterMode, setRowFilterMode] = useState<"all" | "priority_modified">("all");

  useEffect(() => {
    if (autoExpandInn) {
      setExpandedKey(autoExpandInn.toLowerCase());
    }
  }, [autoExpandInn]);

  const refByInn = useMemo(() => {
    const map: Record<string, DrugPosologyReference> = {};
    for (const r of data.posology_references || []) {
      map[r.inn_en.toLowerCase()] = r;
    }
    for (const [k, v] of Object.entries(extraRefs)) {
      map[k.toLowerCase()] = v;
    }
    return map;
  }, [data.posology_references, extraRefs]);

  // Display rows: every active drug from `data.drugs` + any extra newly added drugs in `posologies`
  const displayRows = useMemo(() => {
    const existingByKey = new Map<string, AgreedDrugPosology>();
    for (const p of posologies) {
      existingByKey.set(p.drug_inn_en.toLowerCase(), p);
    }

    const rows: Array<{
      key: string;
      entry: AgreedDrugPosology;
      isCommitted: boolean;
      isAddedExtra: boolean;
      previousRawDose: string | null;
    }> = [];
    const seen = new Set<string>();

    for (const ds of data.drugs) {
      if (!ds.drug.resolved) continue;
      const key = ds.drug.inn_en.toLowerCase();
      if (seen.has(key)) continue;
      seen.add(key);

      const saved = existingByKey.get(key);
      const ref = refByInn[key];
      if (saved) {
        // v2.46.0: if saved entry is an unedited placeholder (dose_value==null, default unit "mg") and fresh
        // AnalyzeResponse brought a specific canonical unit (e.g. "puff" for Mometasone, "mL" for Sodium Alginate)
        // or frequency (e.g. "q8h"), hydrate cleanly without clobbering any clinician-entered dose!
        const firstTypical = ref?.typical_regimens?.[0];
        const shouldHydrateUnit =
          saved.dose_value == null &&
          saved.dose_unit === "mg" &&
          Boolean(ref?.canonical_unit) &&
          ref.canonical_unit !== "mg";
        const shouldHydrateFreq =
          saved.dose_value == null &&
          saved.frequency_code === "q24h_am" &&
          Boolean(firstTypical?.frequency_code || ref?.default_frequency_code) &&
          (firstTypical?.frequency_code || ref?.default_frequency_code) !== "q24h_am";
        const hydratedEntry: AgreedDrugPosology =
          shouldHydrateUnit || shouldHydrateFreq
            ? {
                ...saved,
                dose_value: firstTypical?.dose_value ?? saved.dose_value,
                dose_unit: shouldHydrateUnit
                  ? ((firstTypical?.unit || ref?.canonical_unit || saved.dose_unit) as AgreedDrugPosology["dose_unit"])
                  : saved.dose_unit,
                frequency_code: shouldHydrateFreq
                  ? ((firstTypical?.frequency_code || ref?.default_frequency_code || saved.frequency_code) as AgreedDrugPosology["frequency_code"])
                  : saved.frequency_code,
              }
            : saved;
        rows.push({
          key,
          entry: hydratedEntry,
          isCommitted: true,
          isAddedExtra: false,
          previousRawDose: ds.drug.raw_dose_text || null,
        });
      } else {
        const parsed = parseInitialDoseText(ds.drug.raw_dose_text, ref?.canonical_unit || "mg");
        rows.push({
          key,
          entry: {
            drug_inn_en: key,
            drug_display_es: ds.drug.inn_es,
            status: ds.drug.is_paused_by_md ? "pause" : "keep",
            dose_value: parsed.value,
            dose_unit: parsed.unit,
            frequency_code: ref?.default_frequency_code || "q24h_am",
            duration_days: null,
            conc_mg: null,
            conc_ml: null,
            weekly_day: ref?.default_frequency_code === "weekly" ? "L" : null,
            resume_days: ds.drug.is_paused_by_md ? 7 : null,
            timing_note_es: null,
          },
          isCommitted: false,
          isAddedExtra: false,
          previousRawDose: ds.drug.raw_dose_text || null,
        });
      }
    }

    // Include brand-new drugs added inside ActionPlanBuilder (e.g. switch to Pantoprazol / Fexuprazán)
    for (const p of posologies) {
      const key = p.drug_inn_en.toLowerCase();
      if (seen.has(key)) continue;
      seen.add(key);
      rows.push({
        key,
        entry: p,
        isCommitted: true,
        isAddedExtra: true,
        previousRawDose: null,
      });
    }

    // Place active/new replacements cleanly above Suspended (`stop`) rows so replacements are immediately front-and-center!
    const statusOrder: Record<PosologyStatus, number> = {
      start: 0,
      adjust: 1,
      keep: 2,
      pause: 3,
      stop: 4,
    };
    rows.sort((a, b) => statusOrder[a.entry.status] - statusOrder[b.entry.status]);

    return rows;
  }, [data.drugs, posologies, refByInn]);

  const globalAlerts = useMemo(
    () =>
      alerts.filter(
        (a) =>
          a.rule_id === "DUPLICATE_INGREDIENT_DAILY_SUM" ||
          a.rule_id === "SAME_CLASS_DUPLICATE_POSOLOGY",
      ),
    [alerts],
  );

  const alertsByDrug = useMemo(() => {
    const map: Record<string, PosologyAlert[]> = {};
    for (const a of alerts) {
      if (
        a.rule_id === "DUPLICATE_INGREDIENT_DAILY_SUM" ||
        a.rule_id === "SAME_CLASS_DUPLICATE_POSOLOGY"
      ) {
        continue;
      }
      const k = a.drug_inn_en.toLowerCase();
      if (!map[k]) map[k] = [];
      map[k].push(a);
    }
    return map;
  }, [alerts]);

  function upsertRow(key: string, base: AgreedDrugPosology, patch: Partial<AgreedDrugPosology>) {
    const nextItem: AgreedDrugPosology = {
      ...base,
      ...patch,
      drug_inn_en: key,
    };
    const exists = posologies.some((p) => p.drug_inn_en.toLowerCase() === key);
    const nextList = exists
      ? posologies.map((p) => (p.drug_inn_en.toLowerCase() === key ? nextItem : p))
      : [...posologies, nextItem];
    onChangePosologies(nextList);
  }

  function removeRow(key: string) {
    onChangePosologies(posologies.filter((p) => p.drug_inn_en.toLowerCase() !== key));
    if (expandedKey === key) setExpandedKey(null);
  }

  async function handleAddNewDrug() {
    const clean = newDrugQuery.trim();
    if (clean.length < 2 || addingDrug) return;
    setAddingDrug(true);
    try {
      let innKey = clean.toLowerCase();
      let displayName = clean;
      let defaultUnit: PosologyUnit = "mg";
      let defaultFreq: PosologyFrequencyCode = "q24h_am";
      let defaultVal: number | null = null;

      try {
        const fetched = await getDrugPosologyReference(clean, {
          ageBand: data.profile_echo.age_band,
          renalStatus: data.profile_echo.renal_status,
          hepaticStatus: data.profile_echo.hepatic_status,
          pregnant: data.profile_echo.pregnant,
          lactating: data.profile_echo.lactating,
          weightKg: data.profile_echo.weight_kg,
          activeInns: data.drugs.filter((d) => d.drug.resolved && !d.drug.is_paused_by_md).map((d) => d.drug.inn_en),
        });
        onAddExtraRef(fetched);
        innKey = fetched.inn_en.toLowerCase();
        displayName = fetched.inn_es;
        defaultUnit = (fetched.canonical_unit as PosologyUnit) || "mg";
        defaultFreq = (fetched.default_frequency_code as PosologyFrequencyCode) || "q24h_am";
        if (fetched.typical_regimens[0]) {
          defaultVal = fetched.typical_regimens[0].dose_value;
          defaultUnit = fetched.typical_regimens[0].unit as PosologyUnit;
          defaultFreq = fetched.typical_regimens[0].frequency_code as PosologyFrequencyCode;
        }
      } catch {
        // Fallback for custom non-cube drug name (still editable & zero-PHI)
      }

      const newRow: AgreedDrugPosology = {
        drug_inn_en: innKey,
        drug_display_es: displayName,
        status: "start",
        dose_value: defaultVal,
        dose_unit: defaultUnit,
        frequency_code: defaultFreq,
        duration_days: null,
        weekly_day: defaultFreq === "weekly" ? "L" : null,
        timing_note_es: null,
      };
      upsertRow(innKey, newRow, {});
      setExpandedKey(innKey);
      setNewDrugQuery("");
      setShowAddBox(false);
    } finally {
      setAddingDrug(false);
    }
  }

  const weightKg =
    data.profile_echo.age_band === "0-17" &&
    typeof data.profile_echo.weight_kg === "number" &&
    data.profile_echo.weight_kg > 0
      ? data.profile_echo.weight_kg
      : null;

  return (
    <div className="space-y-2.5 rounded-2xl border border-indigo-200 bg-white p-3.5 shadow-2xs">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-1.5 text-xs font-extrabold text-indigo-950">
            <Pill className="h-4 w-4 text-indigo-700" aria-hidden="true" />
            2. Posología acordada por medicamento (mg, mcg, mL, frecuencia y alertas)
          </div>
          <p className="mt-0.5 text-[11px] leading-relaxed text-slate-600">
            <strong>Rangos habituales de ficha técnica (orientativos · No-SaMD):</strong> toca un chip para precargar o abre <em>Editar</em> para definir dosis, concentración en jarabes y duración. Validación instantánea (0 % PHI).
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowAddBox((prev) => !prev)}
          className="inline-flex min-h-[32px] shrink-0 items-center gap-1 rounded-xl border border-teal-300 bg-teal-50 px-2.5 py-1 text-[11px] font-bold text-teal-950 transition hover:bg-teal-100"
        >
          <Plus className="h-3.5 w-3.5" aria-hidden="true" />
          Añadir fármaco nuevo
        </button>
      </div>

      {/* Add new drug to Agreed Plan (e.g. switch target like Pantoprazol / Fexuprazán) */}
      {showAddBox && (
        <div className="flex flex-wrap items-center gap-2 rounded-xl border border-teal-200 bg-teal-50/60 p-2.5">
          <input
            type="text"
            value={newDrugQuery}
            onChange={(e) => setNewDrugQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                void handleAddNewDrug();
              }
            }}
            placeholder="Ej: Pantoprazol, Fexuprazán, Famotidina..."
            className="min-h-[38px] min-w-0 flex-1 rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-base text-slate-900 sm:text-xs"
          />
          <button
            type="button"
            disabled={addingDrug || newDrugQuery.trim().length < 2}
            onClick={() => void handleAddNewDrug()}
            className="inline-flex min-h-[38px] items-center gap-1.5 rounded-xl bg-teal-800 px-3 py-1.5 text-xs font-bold text-white hover:bg-teal-900 disabled:opacity-50"
          >
            {addingDrug ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Plus className="h-3.5 w-3.5" />}
            Pautar en el plan
          </button>
        </div>
      )}

      {/* Global cross-drug posology alerts (cumulative APAP, dual NSAIDs, dual anticoagulants) */}
      {globalAlerts.map((alert) => (
        <div
          key={alert.alert_id}
          role={alert.severity === "critical" ? "alert" : "status"}
          className={`rounded-xl border-2 p-3 text-xs ${
            alert.severity === "critical"
              ? "border-rose-600 bg-rose-50 text-rose-950"
              : "border-amber-400 bg-amber-50 text-amber-950"
          }`}
        >
          <div className="flex items-start gap-2">
            {alert.severity === "critical" ? (
              <AlertOctagon className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
            ) : (
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
            )}
            <div className="space-y-0.5">
              <div className="font-extrabold">{alert.title_es}</div>
              <p className="text-[11px] leading-relaxed">{alert.detail_es}</p>
              <div className="text-[11px] font-semibold opacity-90">
                Verificar: {alert.suggested_check_es} ({alert.source})
              </div>
            </div>
          </div>
        </div>
      ))}

      {/* Compact filter strip for large hospital regimens (>12 drugs) */}
      {displayRows.length > 12 && (() => {
        const prioCount = displayRows.filter(
          (r) =>
            r.isCommitted ||
            r.isAddedExtra ||
            r.entry.status !== "keep" ||
            (alertsByDrug[r.key]?.length || 0) > 0,
        ).length;
        return (
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-indigo-200 bg-indigo-50/60 px-3 py-1.5 text-[11px]">
            <span className="font-bold text-indigo-950">
              Esquema extenso ({displayRows.length} fármacos):
            </span>
            <div className="inline-flex rounded-lg bg-white p-0.5 ring-1 ring-indigo-200">
              <button
                type="button"
                aria-pressed={rowFilterMode === "priority_modified"}
                onClick={() => setRowFilterMode("priority_modified")}
                className={`rounded-md px-2.5 py-0.5 font-bold transition ${
                  rowFilterMode === "priority_modified"
                    ? "bg-indigo-800 text-white"
                    : "text-slate-700 hover:bg-indigo-50"
                }`}
              >
                Prioritarios / modificados ({prioCount})
              </button>
              <button
                type="button"
                aria-pressed={rowFilterMode === "all"}
                onClick={() => setRowFilterMode("all")}
                className={`rounded-md px-2.5 py-0.5 font-bold transition ${
                  rowFilterMode === "all"
                    ? "bg-indigo-800 text-white"
                    : "text-slate-700 hover:bg-indigo-50"
                }`}
              >
                Todos ({displayRows.length})
              </button>
            </div>
          </div>
        );
      })()}

      {/* Compact 1-row-per-drug list */}
      <div className="space-y-2">
        {(displayRows.length > 12 && rowFilterMode === "priority_modified"
          ? displayRows.filter(
              (r) =>
                r.isCommitted ||
                r.isAddedExtra ||
                r.entry.status !== "keep" ||
                (alertsByDrug[r.key]?.length || 0) > 0,
            )
          : displayRows
        ).map(({ key, entry, isCommitted, isAddedExtra, previousRawDose }) => {
          const ref = refByInn[key];
          const rowAlerts = alertsByDrug[key] || [];
          const critCount = rowAlerts.filter((a) => a.severity === "critical").length;
          const majorCount = rowAlerts.filter((a) => a.severity === "major").length;
          const isOpen = expandedKey === key;
          const isStopped = entry.status === "stop";
          const isPaused = entry.status === "pause";
          const isLiquidUnit = entry.dose_unit === "mL" || entry.dose_unit === "gotas";
          const showLiquidControls =
            isLiquidUnit ||
            Boolean(entry.conc_mg) ||
            Boolean(showLiquidFor[key]) ||
            (data.profile_echo.age_band === "0-17" && (ref?.liquid_concentrations?.length || 0) > 0);
          const liqEq = computeLiquidEquivalence(entry);
          const dpd = getDosesPerDay(entry.frequency_code, entry.weekdays);

          // Transparent pediatric mg/kg/day arithmetic calculation (No-SaMD verification only)
          const computedDailyMg =
            entry.dose_unit === "mg" && typeof entry.dose_value === "number" && entry.dose_value > 0
              ? Math.round(entry.dose_value * dpd * 100) / 100
              : entry.dose_unit === "g" && typeof entry.dose_value === "number" && entry.dose_value > 0
                ? Math.round(entry.dose_value * 1000 * dpd * 100) / 100
                : liqEq.mgPerDay;
          const mgPerKgDay =
            weightKg && computedDailyMg ? Math.round((computedDailyMg / weightKg) * 10) / 10 : null;

          const rowBorderCls =
            critCount > 0
              ? "border-2 border-rose-500 bg-rose-50/40"
              : isStopped
                ? "border border-rose-300 bg-rose-50/40"
                : isPaused
                  ? "border border-dashed border-amber-400 bg-amber-50/40"
                  : entry.status === "start"
                    ? "border border-teal-400 bg-teal-50/30"
                    : entry.status === "adjust"
                      ? "border border-indigo-400 bg-indigo-50/30"
                      : isCommitted
                        ? "border border-emerald-300 bg-emerald-50/20"
                        : "border border-slate-200 bg-slate-50/40";

          return (
            <div key={key} className={`rounded-xl p-2.5 transition ${rowBorderCls}`}>
              {/* Collapsed Header Row */}
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex min-w-0 flex-1 flex-wrap items-center gap-1.5">
                  <span
                    className={`inline-block h-2.5 w-2.5 shrink-0 rounded-full ${
                      critCount > 0
                        ? "bg-rose-600"
                        : majorCount > 0
                          ? "bg-amber-500"
                          : isStopped
                            ? "bg-rose-500"
                            : isCommitted
                              ? "bg-emerald-600"
                              : "bg-slate-300"
                    }`}
                    aria-hidden="true"
                  />
                  <span
                    className={`text-xs font-extrabold ${
                      isStopped ? "text-rose-900 line-through" : "text-slate-900"
                    }`}
                  >
                    {entry.drug_display_es}
                  </span>

                  <select
                    aria-label={`Estado de ${entry.drug_display_es}`}
                    value={entry.status}
                    onChange={(e) => {
                      const nextStatus = e.target.value as PosologyStatus;
                      upsertRow(key, entry, {
                        status: nextStatus,
                        resume_days: nextStatus === "pause" ? entry.resume_days || 7 : null,
                      });
                      if (nextStatus === "adjust" || nextStatus === "start" || nextStatus === "pause") {
                        setExpandedKey(key);
                      }
                    }}
                    className={`rounded-lg px-2 py-0.5 text-[11px] font-extrabold ring-1 focus:outline-none ${POSOLOGY_STATUS_META[entry.status].badgeCls}`}
                  >
                    {(Object.keys(POSOLOGY_STATUS_META) as PosologyStatus[]).map((st) => (
                      <option key={st} value={st}>
                        {POSOLOGY_STATUS_META[st].label_es}
                      </option>
                    ))}
                  </select>

                  {isCommitted && (
                    <span className="inline-flex items-center gap-1 rounded-lg bg-white px-2 py-0.5 text-[11px] font-bold text-slate-800 ring-1 ring-slate-200">
                      <Check className="h-3 w-3 text-emerald-700" aria-hidden="true" />
                      {formatPosologySummary(entry)}
                    </span>
                  )}

                  {entry.timing_note_es && (
                    <span
                      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-extrabold ring-1 ${
                        entry.status === "stop"
                          ? "bg-rose-100 text-rose-900 ring-rose-300"
                          : entry.status === "pause"
                            ? "bg-amber-100 text-amber-950 ring-amber-300"
                            : entry.timing_note_es.startsWith("Reemplaza a ")
                              ? "bg-teal-100 text-teal-950 ring-teal-300"
                              : "bg-indigo-50 text-indigo-950 ring-indigo-200"
                      }`}
                    >
                      {entry.timing_note_es}
                    </span>
                  )}

                  {loadingRefInns?.[key] && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2 py-0.5 text-[10px] font-bold text-indigo-800 ring-1 ring-indigo-200">
                      <Loader2 className="h-2.5 w-2.5 animate-spin" aria-hidden="true" />
                      Cargando ficha técnica…
                    </span>
                  )}

                  {critCount > 0 && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-rose-700 px-2 py-0.5 text-[10px] font-extrabold text-white">
                      <AlertOctagon className="h-3 w-3" aria-hidden="true" />
                      {critCount} alerta{critCount > 1 ? "s" : ""} crítica{critCount > 1 ? "s" : ""}
                    </span>
                  )}
                  {critCount === 0 && majorCount > 0 && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-amber-600 px-2 py-0.5 text-[10px] font-extrabold text-white">
                      <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                      Revisar dosis
                    </span>
                  )}
                </div>

                <div className="flex shrink-0 items-center gap-1">
                  {isAddedExtra && (
                    <button
                      type="button"
                      onClick={() => removeRow(key)}
                      title="Quitar fármaco añadido"
                      className="inline-flex min-h-[34px] items-center rounded-lg px-2 text-rose-700 hover:bg-rose-100"
                    >
                      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => setExpandedKey(isOpen ? null : key)}
                    aria-expanded={isOpen}
                    className="inline-flex min-h-[34px] items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-bold text-slate-800 hover:bg-slate-50"
                  >
                    {isOpen ? "Cerrar" : "Editar"}
                    {isOpen ? (
                      <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
                    ) : (
                      <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
                    )}
                  </button>
                </div>
              </div>

              {/* 1-Tap Evidence-Based Reference Chips (visible even while collapsed!) */}
              {!isStopped && !isPaused && ref && ref.typical_regimens.length > 0 && (
                <div className="mt-2 flex flex-wrap items-center gap-1.5">
                  <span className="text-[10px] font-bold text-slate-500">
                    {ref.typical_regimens.some((r) => r.population !== "adult")
                      ? "Ajuste por estrato / ficha:"
                      : "Ficha técnica:"}
                  </span>
                  {ref.typical_regimens.slice(0, 4).map((reg) => {
                    const isStratumChip = reg.population !== "adult";
                    const isPicked =
                      isCommitted &&
                      entry.dose_value === reg.dose_value &&
                      entry.dose_unit === reg.unit &&
                      entry.frequency_code === reg.frequency_code;
                    return (
                      <button
                        key={reg.regimen_id}
                        type="button"
                        title={`${isStratumChip ? "[Ajuste por estrato] " : ""}${reg.indication_es} (${ref.official_source})`}
                        onClick={() =>
                          upsertRow(key, entry, {
                            dose_value: reg.dose_value,
                            dose_unit: reg.unit,
                            frequency_code: reg.frequency_code,
                            duration_days: reg.duration_days_hint ?? entry.duration_days ?? null,
                            weekly_day: reg.frequency_code === "weekly" ? entry.weekly_day || "L" : null,
                            timing_note_es: reg.note_es || entry.timing_note_es || null,
                            raw_dose_input_str: String(reg.dose_value),
                          })
                        }
                        className={`inline-flex min-h-[28px] items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-bold transition ${
                          isPicked
                            ? isStratumChip
                              ? "bg-teal-800 text-white shadow-2xs"
                              : "bg-indigo-800 text-white shadow-2xs"
                            : isStratumChip
                              ? "bg-teal-50 text-teal-950 ring-1 ring-teal-400 hover:bg-teal-100"
                              : "bg-white text-indigo-950 ring-1 ring-indigo-200 hover:bg-indigo-50"
                        }`}
                      >
                        <Sparkles className="h-2.5 w-2.5 shrink-0" aria-hidden="true" />
                        {reg.label_es}
                      </button>
                    );
                  })}
                </div>
              )}

              {/* Inline Real-Time Alerts for This Drug (ALWAYS visible even if drawer is collapsed!) */}
              {rowAlerts.length > 0 && (
                <div className="mt-2 space-y-1.5">
                  {rowAlerts.map((alert) => {
                    const isCrit = alert.severity === "critical";
                    const isMaj = alert.severity === "major";
                    return (
                      <div
                        key={alert.alert_id}
                        role={isCrit ? "alert" : "status"}
                        className={`rounded-xl border p-2.5 text-xs ${
                          isCrit
                            ? "border-rose-600 bg-rose-50 text-rose-950"
                            : isMaj
                              ? "border-amber-400 bg-amber-50 text-amber-950"
                              : "border-sky-300 bg-sky-50/80 text-sky-950"
                        }`}
                      >
                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <div className="flex min-w-0 flex-1 items-start gap-2">
                            {isCrit ? (
                              <AlertOctagon className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
                            ) : isMaj ? (
                              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
                            ) : (
                              <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" aria-hidden="true" />
                            )}
                            <div className="min-w-0 space-y-0.5">
                              <div className="font-extrabold">{alert.title_es}</div>
                              <p className="text-[11px] leading-relaxed">{alert.detail_es}</p>
                              <div className="text-[10px] font-semibold opacity-80">
                                {alert.suggested_check_es} · Fuente: {alert.source}
                              </div>
                            </div>
                          </div>

                          {alert.quick_fix_label_es && alert.quick_fix_patch ? (
                            <button
                              type="button"
                              onClick={() => upsertRow(key, entry, alert.quick_fix_patch!)}
                              className={`shrink-0 rounded-lg px-2.5 py-1.5 text-[11px] font-extrabold text-white transition ${
                                isCrit
                                  ? "bg-rose-700 hover:bg-rose-800"
                                  : isMaj
                                    ? "bg-amber-700 hover:bg-amber-800"
                                    : "bg-sky-700 hover:bg-sky-800"
                              }`}
                            >
                              {alert.quick_fix_label_es}
                            </button>
                          ) : alert.rule_id === "PGX_EXPLORATORY_CONFIRM_REQUIRED" ? (
                            <button
                              type="button"
                              onClick={() => {
                                document
                                  .getElementById("pgx-constancia-section")
                                  ?.scrollIntoView({ behavior: "smooth", block: "center" });
                              }}
                              className="shrink-0 rounded-lg bg-amber-700 px-2.5 py-1.5 text-[11px] font-extrabold text-white transition hover:bg-amber-800"
                            >
                              Ir a Constancia PGx ↑
                            </button>
                          ) : null}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}

              {/* Expanded Drawer */}
              {isOpen && (
                <div className="mt-2.5 space-y-2.5 border-t border-slate-200 pt-2.5">
                  {isStopped ? (
                    <div className="space-y-2">
                      <div className="rounded-lg bg-rose-100/80 px-3 py-2 text-xs font-bold text-rose-950">
                        SUSPENDIDO: este medicamento aparecerá en un bloque rojo separado para retirarlo del pastillero (sin dosis activa).
                      </div>
                      <input
                        type="text"
                        maxLength={56}
                        value={entry.timing_note_es || ""}
                        onChange={(e) => upsertRow(key, entry, { timing_note_es: e.target.value })}
                        placeholder="Motivo breve opcional (ej. sustituido por Pantoprazol)"
                        className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-base text-slate-900 sm:text-xs"
                      />
                    </div>
                  ) : isPaused ? (
                    <div className="space-y-2">
                      <div className="flex flex-wrap items-center gap-1.5 text-xs">
                        <span className="font-bold text-amber-950">Reanudar tras:</span>
                        {[5, 7, 10, 14].map((d) => (
                          <button
                            key={d}
                            type="button"
                            onClick={() => upsertRow(key, entry, { resume_days: d })}
                            className={`rounded-lg px-2.5 py-1 text-xs font-bold ${
                              entry.resume_days === d
                                ? "bg-amber-800 text-white"
                                : "bg-white text-amber-950 ring-1 ring-amber-300 hover:bg-amber-100"
                            }`}
                          >
                            {d} días
                          </button>
                        ))}
                        <input
                          type="number"
                          min={1}
                          max={90}
                          value={entry.resume_days ?? ""}
                          onChange={(e) =>
                            upsertRow(key, entry, {
                              resume_days: e.target.value ? Number(e.target.value) : null,
                            })
                          }
                          placeholder="días"
                          className="w-20 rounded-lg border border-amber-300 bg-white px-2 py-1 text-base text-slate-900 sm:text-xs"
                        />
                      </div>
                    </div>
                  ) : (
                    <>
                      {previousRawDose && entry.status === "adjust" && (
                        <div className="text-[11px] font-semibold text-indigo-900">
                          Dosis reportada previamente: <strong>{previousRawDose}</strong>
                        </div>
                      )}

                      {/* Row 1: Dose numeric + Unit */}
                      <div className="grid grid-cols-12 gap-2">
                        <div className="col-span-5">
                          <label className="mb-0.5 block text-[11px] font-bold text-slate-700">
                            Dosis por toma
                          </label>
                          <input
                            type="text"
                            inputMode="decimal"
                            value={
                              entry.raw_dose_input_str !== undefined && entry.raw_dose_input_str !== null
                                ? entry.raw_dose_input_str
                                : entry.dose_value != null
                                  ? String(entry.dose_value)
                                  : ""
                            }
                            onChange={(e) => {
                              const raw = e.target.value.replace(",", ".");
                              const num = Number(raw);
                              upsertRow(key, entry, {
                                raw_dose_input_str: raw,
                                dose_value: raw.trim() && Number.isFinite(num) && num > 0 ? num : null,
                              });
                            }}
                            placeholder="Ej: 50"
                            className="min-h-[40px] w-full rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-base font-bold text-slate-900 sm:text-xs"
                          />
                        </div>

                        <div className="col-span-7">
                          <label className="mb-0.5 block text-[11px] font-bold text-slate-700">
                            Unidad
                          </label>
                          <select
                            value={entry.dose_unit || ref?.canonical_unit || "mg"}
                            onChange={(e) =>
                              upsertRow(key, entry, { dose_unit: e.target.value as PosologyUnit })
                            }
                            className="min-h-[40px] w-full rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-base font-semibold text-slate-900 sm:text-xs"
                          >
                            {POSOLOGY_UNITS.map((u) => (
                              <option key={u} value={u}>
                                {u}
                                {ref?.canonical_unit === u ? " (habitual)" : ""}
                              </option>
                            ))}
                          </select>
                        </div>
                      </div>

                      {/* Row 2: Frequency + Duration */}
                      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                        <div>
                          <label className="mb-0.5 block text-[11px] font-bold text-slate-700">
                            Frecuencia
                          </label>
                          <select
                            value={entry.frequency_code || ref?.default_frequency_code || "q24h_am"}
                            onChange={(e) => {
                              const nextFreq = e.target.value as PosologyFrequencyCode;
                              upsertRow(key, entry, {
                                frequency_code: nextFreq,
                                weekly_day: nextFreq === "weekly" ? entry.weekly_day || "L" : null,
                                weekdays:
                                  nextFreq === "specific_weekdays"
                                    ? entry.weekdays && entry.weekdays.length > 0
                                      ? entry.weekdays
                                      : ["L", "X", "V"]
                                    : null,
                                time_of_day: FLEXIBLE_TIME_OF_DAY_FREQS.has(nextFreq)
                                  ? entry.time_of_day || "am"
                                  : null,
                              });
                            }}
                            className="min-h-[40px] w-full rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-base font-semibold text-slate-900 sm:text-xs"
                          >
                            {FREQUENCY_OPTIONS.map((f) => (
                              <option key={f.code} value={f.code}>
                                {f.label_es}
                              </option>
                            ))}
                          </select>
                        </div>

                        <div>
                          <label className="mb-0.5 block text-[11px] font-bold text-slate-700">
                            Duración
                          </label>
                          <div className="flex flex-wrap items-center gap-1">
                            {QUICK_DURATIONS.map((d) => (
                              <button
                                key={d}
                                type="button"
                                onClick={() => upsertRow(key, entry, { duration_days: d })}
                                className={`min-h-[32px] rounded-lg px-2 py-1 text-[11px] font-bold ${
                                  entry.duration_days === d
                                    ? "bg-indigo-800 text-white"
                                    : "bg-white text-slate-700 ring-1 ring-slate-300 hover:bg-indigo-50"
                                }`}
                              >
                                {d}d
                              </button>
                            ))}
                            <button
                              type="button"
                              onClick={() => upsertRow(key, entry, { duration_days: null })}
                              className={`min-h-[32px] rounded-lg px-2 py-1 text-[11px] font-bold ${
                                !entry.duration_days
                                  ? "bg-teal-800 text-white"
                                  : "bg-white text-slate-700 ring-1 ring-slate-300 hover:bg-teal-50"
                              }`}
                            >
                              Continuo
                            </button>
                          </div>
                        </div>
                      </div>

                      {/* Multi-day weekday picker for specific_weekdays (e.g. L · X · V) */}
                      {entry.frequency_code === "specific_weekdays" && (
                        <div className="space-y-1.5 rounded-xl bg-indigo-50/80 p-2.5 text-xs text-indigo-950 ring-1 ring-indigo-200">
                          <div className="flex flex-wrap items-center justify-between gap-1.5">
                            <span className="font-extrabold">Días de la semana que debe tomarlo:</span>
                            <div className="flex flex-wrap items-center gap-1">
                              {WEEKDAY_PRESETS.map((pre) => (
                                <button
                                  key={pre.label}
                                  type="button"
                                  onClick={() => upsertRow(key, entry, { weekdays: pre.days })}
                                  className="rounded-md bg-white px-2 py-0.5 text-[10px] font-bold text-indigo-900 ring-1 ring-indigo-300 hover:bg-indigo-100"
                                >
                                  {pre.label}
                                </button>
                              ))}
                            </div>
                          </div>
                          <div className="flex flex-wrap items-center gap-1.5">
                            {WEEKDAYS.map((wd) => {
                              const selectedDays = sortWeekdays(entry.weekdays);
                              const isSel = selectedDays.includes(wd);
                              return (
                                <button
                                  key={wd}
                                  type="button"
                                  aria-pressed={isSel}
                                  title={WEEKDAY_FULL_ES[wd]}
                                  onClick={() => {
                                    const nextDays = isSel
                                      ? selectedDays.length > 1
                                        ? selectedDays.filter((d) => d !== wd)
                                        : selectedDays
                                      : sortWeekdays([...selectedDays, wd]);
                                    upsertRow(key, entry, { weekdays: nextDays });
                                  }}
                                  className={`h-8 w-8 rounded-lg text-xs font-extrabold transition ${
                                    isSel
                                      ? "bg-indigo-800 text-white shadow-2xs"
                                      : "bg-white text-indigo-950 ring-1 ring-indigo-300 hover:bg-indigo-100"
                                  }`}
                                >
                                  {wd}
                                </button>
                              );
                            })}
                          </div>
                        </div>
                      )}

                      {/* Weekly fixed weekday picker */}
                      {entry.frequency_code === "weekly" && (
                        <div className="flex flex-wrap items-center gap-1.5 rounded-xl bg-amber-50/80 p-2 text-xs text-amber-950 ring-1 ring-amber-200">
                          <span className="font-extrabold">Día fijo semanal (NO diario):</span>
                          {WEEKDAYS.map((wd) => (
                            <button
                              key={wd}
                              type="button"
                              title={WEEKDAY_FULL_ES[wd]}
                              onClick={() => upsertRow(key, entry, { weekly_day: wd })}
                              className={`h-8 w-8 rounded-lg text-xs font-extrabold transition ${
                                entry.weekly_day === wd
                                  ? "bg-amber-800 text-white shadow-2xs"
                                  : "bg-white text-amber-950 ring-1 ring-amber-300 hover:bg-amber-100"
                              }`}
                            >
                              {wd}
                            </button>
                          ))}
                        </div>
                      )}

                      {/* Jornada / Momento del día selector for non-daily or flexible frequencies */}
                      {FLEXIBLE_TIME_OF_DAY_FREQS.has(entry.frequency_code || "") && (
                        <div className="flex flex-wrap items-center gap-1.5 rounded-xl bg-teal-50/70 p-2 text-xs text-teal-950 ring-1 ring-teal-200">
                          <span className="font-extrabold">Jornada / horario de la toma:</span>
                          {TIME_OF_DAY_OPTIONS.map((tod) => {
                            const active = entry.time_of_day === tod.code;
                            return (
                              <button
                                key={tod.code}
                                type="button"
                                aria-pressed={active}
                                onClick={() =>
                                  upsertRow(key, entry, {
                                    time_of_day: active ? null : (tod.code as PosologyTimeOfDay),
                                  })
                                }
                                className={`min-h-[30px] rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                                  active
                                    ? "bg-teal-800 text-white shadow-2xs"
                                    : "bg-white text-teal-950 ring-1 ring-teal-300 hover:bg-teal-100"
                                }`}
                              >
                                {tod.label_es}
                              </button>
                            );
                          })}
                        </div>
                      )}

                      {/* Row 3: Liquid concentration & transparent mg ↔ mL + mg/kg arithmetic verifier */}
                      {showLiquidControls ? (
                        <div className="space-y-2 rounded-xl border border-sky-200 bg-sky-50/70 p-2.5 text-xs text-sky-950">
                          <div className="flex flex-wrap items-center justify-between gap-1">
                            <span className="inline-flex items-center gap-1 font-extrabold">
                              <Droplets className="h-3.5 w-3.5 text-sky-700" aria-hidden="true" />
                              Concentración del frasco (jarabe / gotas)
                            </span>
                            <span className="text-[10px] font-semibold text-sky-800">
                              Verificador aritmético orientativo (no prescribe)
                            </span>
                          </div>

                          {ref && ref.liquid_concentrations.length > 0 && (
                            <div className="flex flex-wrap gap-1.5">
                              {ref.liquid_concentrations.map((lq) => {
                                const active =
                                  entry.conc_mg === lq.conc_mg && entry.conc_ml === lq.conc_ml;
                                return (
                                  <button
                                    key={lq.conc_id}
                                    type="button"
                                    onClick={() =>
                                      upsertRow(key, entry, {
                                        conc_mg: lq.conc_mg,
                                        conc_ml: lq.conc_ml,
                                      })
                                    }
                                    className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                                      active
                                        ? "bg-sky-800 text-white"
                                        : "bg-white text-sky-950 ring-1 ring-sky-300 hover:bg-sky-100"
                                    }`}
                                  >
                                    {lq.label_es}
                                  </button>
                                );
                              })}
                            </div>
                          )}

                          <div className="flex flex-wrap items-center gap-2">
                            <input
                              type="number"
                              min={0.1}
                              step="any"
                              value={entry.conc_mg ?? ""}
                              onChange={(e) =>
                                upsertRow(key, entry, {
                                  conc_mg: e.target.value ? Number(e.target.value) : null,
                                })
                              }
                              placeholder="mg (ej. 250)"
                              className="w-24 rounded-lg border border-sky-300 bg-white px-2 py-1 text-base text-slate-900 sm:text-xs"
                            />
                            <span className="font-bold">mg /</span>
                            <input
                              type="number"
                              min={0.1}
                              step="any"
                              value={entry.conc_ml ?? ""}
                              onChange={(e) =>
                                upsertRow(key, entry, {
                                  conc_ml: e.target.value ? Number(e.target.value) : null,
                                })
                              }
                              placeholder="mL (ej. 5)"
                              className="w-20 rounded-lg border border-sky-300 bg-white px-2 py-1 text-base text-slate-900 sm:text-xs"
                            />
                            <span className="font-bold">mL</span>
                          </div>

                          {liqEq.mgPerDose !== null && liqEq.mlPerDose !== null && (
                            <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-white px-2.5 py-1.5 text-[11px] font-bold text-sky-950 ring-1 ring-sky-200">
                              <span>
                                Equivalencia exacta: <strong>{formatNumberClean(liqEq.mlPerDose)} mL</strong> ={" "}
                                <strong>{formatNumberClean(liqEq.mgPerDose)} mg/toma</strong>
                                {liqEq.mgPerDay ? ` (${formatNumberClean(liqEq.mgPerDay)} mg/día)` : ""} · medir con jeringa oral en mL.
                              </span>
                              {entry.dose_unit === "mg" && (
                                <button
                                  type="button"
                                  onClick={() =>
                                    upsertRow(key, entry, {
                                      dose_value: liqEq.mlPerDose,
                                      dose_unit: "mL",
                                      raw_dose_input_str: String(liqEq.mlPerDose),
                                    })
                                  }
                                  className="rounded-lg bg-sky-800 px-2 py-1 text-[10px] font-extrabold text-white hover:bg-sky-900"
                                >
                                  Usar {formatNumberClean(liqEq.mlPerDose)} mL en hoja para casa
                                </button>
                              )}
                            </div>
                          )}
                        </div>
                      ) : (
                        <button
                          type="button"
                          onClick={() => setShowLiquidFor((prev) => ({ ...prev, [key]: true }))}
                          className="inline-flex items-center gap-1 text-[11px] font-bold text-sky-800 underline hover:text-sky-950"
                        >
                          <Droplets className="h-3 w-3" aria-hidden="true" />
                          + Especificar concentración de frasco (jarabe / gotas mg/mL)
                        </button>
                      )}

                      {/* Transparent Pediatric Weight Arithmetic Verification (when weight_kg is present) */}
                      {weightKg && mgPerKgDay !== null && (
                        <div className="rounded-xl bg-teal-50/70 px-3 py-2 text-[11px] text-teal-950 ring-1 ring-teal-200">
                          <strong>Verificador aritmético ({weightKg} kg):</strong>{" "}
                          {formatNumberClean(computedDailyMg || 0)} mg/día ÷ {weightKg} kg ={" "}
                          <strong>{formatNumberClean(mgPerKgDay)} mg/kg/día</strong>
                          {ref?.pediatric_mg_kg_day_range && (
                            <span>
                              {" "}
                              · Rango habitual ficha técnica: {ref.pediatric_mg_kg_day_range[0]}–
                              {ref.pediatric_mg_kg_day_range[1]} mg/kg/día
                              {ref.pediatric_absolute_max_daily_mg
                                ? ` (tope adulto ${ref.pediatric_absolute_max_daily_mg} mg/día)`
                                : ""}
                              .
                            </span>
                          )}
                        </div>
                      )}

                      {/* Row 4: Short timing/administration cue (chips toggle/append cleanly instead of wiping text!) */}
                      <div className="space-y-1">
                        <div className="flex flex-wrap gap-1">
                          {QUICK_TIMING_CHIPS.map((chip) => {
                            const curNote = (entry.timing_note_es || "").trim();
                            const curParts = curNote
                              ? curNote.split(" · ").map((s) => s.trim()).filter(Boolean)
                              : [];
                            const isPresent = curParts.some((p) => p.toLowerCase() === chip.toLowerCase());
                            return (
                              <button
                                key={chip}
                                type="button"
                                aria-pressed={isPresent}
                                onClick={() => {
                                  const nextParts = isPresent
                                    ? curParts.filter((p) => p.toLowerCase() !== chip.toLowerCase())
                                    : [...curParts, chip];
                                  upsertRow(key, entry, {
                                    timing_note_es: nextParts.join(" · ").slice(0, 80) || null,
                                  });
                                }}
                                className={`rounded-full px-2 py-0.5 text-[10px] font-semibold transition ${
                                  isPresent
                                    ? "bg-indigo-800 text-white"
                                    : "bg-slate-100 text-slate-700 hover:bg-indigo-50 hover:text-indigo-900"
                                }`}
                              >
                                {isPresent ? `✓ ${chip}` : `+ ${chip}`}
                              </button>
                            );
                          })}
                        </div>
                        <input
                          type="text"
                          maxLength={80}
                          value={entry.timing_note_es || ""}
                          onChange={(e) => upsertRow(key, entry, { timing_note_es: e.target.value })}
                          placeholder="Indicación adicional opcional (ej. Con comida AM · 30 min antes del desayuno)"
                          className="w-full rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-base text-slate-900 sm:text-xs"
                        />
                      </div>

                      {/* SmPC Reference Footer (Tier 1 vs Tier 2 transparent badge + organ/DDI cues) */}
                      {ref && (
                        <div className="space-y-1 rounded-xl bg-slate-50 p-2.5 text-[11px] text-slate-700 ring-1 ring-slate-200/80">
                          <div className="flex flex-wrap items-center justify-between gap-1">
                            <span className="font-bold text-slate-800">{ref.coverage_badge_es}</span>
                            {ref.official_reference_url && (
                              <a
                                href={ref.official_reference_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="inline-flex items-center gap-0.5 font-bold text-teal-800 underline hover:text-teal-950"
                              >
                                Ficha oficial
                                <ExternalLink className="h-3 w-3" aria-hidden="true" />
                              </a>
                            )}
                          </div>
                          {ref.effective_cap_reason_es && (
                            <div className="font-semibold text-indigo-900">
                              • {ref.effective_cap_reason_es}
                            </div>
                          )}
                          {ref.high_alert_note_es && (
                            <div className="font-semibold text-rose-900">• {ref.high_alert_note_es}</div>
                          )}
                          {ref.organ_and_age_cues_es.slice(0, 2).map((cue) => (
                            <div key={cue}>• {cue}</div>
                          ))}
                        </div>
                      )}
                    </>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
