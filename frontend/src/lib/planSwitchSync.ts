/**
 * Pure deterministic synchronization between Step 1 ("Conductas acordadas") and Step 2 ("Posología acordada")
 * inside ActionPlanBuilder (v2.8.3 · 0% PHI · No-SaMD).
 *
 * When a clinician selects a switch/pause conducta (e.g. "Cambiar Omeprazol por Pantoprazol 40 mg/día"
 * or clicks a concrete MBE / Function-Mechanism replacement drug):
 * - Automatically marks the replaced drug as `stop` ("Suspender — Sustituido por Pantoprazol")
 * - Automatically inserts the replacement drug as `start` ("Iniciar nuevo — Reemplaza a Omeprazol")
 *   pre-seeding any explicit dose/frequency hint from the label or the backend SmPC reference
 * - Reverts cleanly if the clinician unchecks that conducta without erasing manually authored doses.
 */

import type {
  AgreedDrugPosology,
  DrugPosologyReference,
  DrugVigilanceSummary,
  DuplicateIngredientAlert,
  PosologyFrequencyCode,
  PosologyUnit,
  TherapeuticOption,
} from "./types";

export interface SwitchLinkRecord {
  stoppedTargetInn?: string | null;
  addedReplacementInn?: string | null;
  adjustedTargetInn?: string | null;
}

export interface ParsedLabelDoseHint {
  dose_value: number | null;
  dose_unit: PosologyUnit | null;
  frequency_code: PosologyFrequencyCode | null;
}

export function normalizeMatchText(text: string): string {
  return text
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim();
}

/** Match a conducta's `target_drug_es` (e.g. "Omeprazol", "Omeprazol / Esomeprazol", "Omeprazol (IBP)") against active drugs. */
export function findTargetDrugInRegimen(
  targetDrugEs: string,
  drugs: DrugVigilanceSummary[],
): DrugVigilanceSummary | null {
  const normFull = normalizeMatchText(targetDrugEs);
  if (!normFull) return null;

  // 1. Exact full match first
  for (const ds of drugs) {
    if (!ds.drug.resolved) continue;
    const nEs = normalizeMatchText(ds.drug.inn_es);
    const nEsBase = normalizeMatchText(ds.drug.inn_es.split(" (")[0]);
    const nEn = normalizeMatchText(ds.drug.inn_en);
    const nQ = normalizeMatchText(ds.drug.input_query || "");
    if (normFull === nEs || normFull === nEsBase || normFull === nEn || (nQ && normFull === nQ)) {
      return ds;
    }
  }

  // 2. Token match across compound targets like "Omeprazol / Esomeprazol" or "Atorvastatina + Simvastatina"
  const tokens = normFull
    .split(/[/+(),]+/)
    .map((t) => t.trim())
    .filter((t) => t.length >= 3);
  for (const tok of tokens) {
    for (const ds of drugs) {
      if (!ds.drug.resolved) continue;
      const nEsBase = normalizeMatchText(ds.drug.inn_es.split(" (")[0]);
      const nEn = normalizeMatchText(ds.drug.inn_en);
      const nQ = normalizeMatchText(ds.drug.input_query || "");
      if (tok === nEsBase || tok === nEn || (nQ && tok === nQ)) {
        return ds;
      }
    }
  }

  return null;
}

/** Extract an explicit dose/frequency hint from a structured option label (e.g. "Pantoprazol 40 mg/día" or "Rabeprazol 20 mg c/12h"). */
export function parseDoseHintFromLabel(labelEs: string): ParsedLabelDoseHint {
  const m =
    /(\d+(?:[.,]\d+)?)\s*(mcg\/h|mcg|µg|μg|ug|mg|g|ml|ui|unidades|gotas|puff)\b/i.exec(labelEs);
  if (!m) {
    return { dose_value: null, dose_unit: null, frequency_code: null };
  }
  const num = Number(m[1].replace(",", "."));
  if (!Number.isFinite(num) || num <= 0) {
    return { dose_value: null, dose_unit: null, frequency_code: null };
  }
  const uRaw = m[2].toLowerCase();
  const unit: PosologyUnit =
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
              : (uRaw as PosologyUnit);

  const after = normalizeMatchText(labelEs.slice(m.index));
  let freq: PosologyFrequencyCode | null = null;
  if (/c\/12\s*h|cada\s*12\s*h|\bbid\b/.test(after)) {
    freq = "q12h";
  } else if (/c\/8\s*h|cada\s*8\s*h|\btid\b/.test(after)) {
    freq = "q8h";
  } else if (/c\/6\s*h|cada\s*6\s*h/.test(after)) {
    freq = "q6h";
  } else if (/1\s*vez\s*\/?\s*sem|semanal/.test(after)) {
    freq = "weekly";
  } else if (/\/dia|al\s*dia|c\/24\s*h|cada\s*24\s*h/.test(after)) {
    freq = "q24h_am";
  }

  return { dose_value: num, dose_unit: unit, frequency_code: freq };
}

export interface ApplySwitchParams {
  optionId: string;
  isSelecting: boolean;
  actionType: TherapeuticOption["action_type"];
  targetDrugEs: string;
  labelEs: string;
  replacementInnEn?: string | null;
  replacementDisplayEs?: string | null;
  currentPosologies: AgreedDrugPosology[];
  dataDrugs: DrugVigilanceSummary[];
  posologyRefsByInn: Record<string, DrugPosologyReference>;
  linkedByOption: Record<string, SwitchLinkRecord>;
  customNoteEs?: string | null;
  pauseResumeDays?: number | null;
}

export interface ApplySwitchResult {
  nextPosologies: AgreedDrugPosology[];
  nextLinkedByOption: Record<string, SwitchLinkRecord>;
  matchedTarget: DrugVigilanceSummary | null;
  addedReplacementKey: string | null;
  addedReplacementDisplay: string | null;
  adjustedTargetKey?: string | null;
  needsReferenceFetch: boolean;
}

/**
 * Compute updated Step 2 posologies when toggling a Step 1 conducta (switch_drug or pause_temporary).
 * Pure function — zero side effects, 100% unit-testable.
 */
export function applySwitchConductaToPosologies({
  optionId,
  isSelecting,
  actionType,
  targetDrugEs,
  labelEs,
  replacementInnEn,
  replacementDisplayEs,
  currentPosologies,
  dataDrugs,
  posologyRefsByInn,
  linkedByOption,
  customNoteEs,
  pauseResumeDays,
}: ApplySwitchParams): ApplySwitchResult {
  let nextPosologies = [...currentPosologies];
  const nextLinked: Record<string, SwitchLinkRecord> = { ...linkedByOption };
  const matchedTarget = findTargetDrugInRegimen(targetDrugEs, dataDrugs);

  if (!isSelecting) {
    // Cleanly revert auto-added replacement & auto-stopped target ONLY if no other selected option owns them
    const prevLink = nextLinked[optionId];
    delete nextLinked[optionId];
    if (prevLink) {
      const stillAddedByOther = new Set(
        Object.values(nextLinked)
          .map((l) => l.addedReplacementInn)
          .filter(Boolean) as string[],
      );
      const stillStoppedByOther = new Set(
        Object.values(nextLinked)
          .map((l) => l.stoppedTargetInn)
          .filter(Boolean) as string[],
      );
      if (
        prevLink.addedReplacementInn &&
        !stillAddedByOther.has(prevLink.addedReplacementInn)
      ) {
        const repKey = prevLink.addedReplacementInn.toLowerCase();
        nextPosologies = nextPosologies.filter(
          (p) => !(p.drug_inn_en.toLowerCase() === repKey && p.status === "start"),
        );
      }
      if (
        prevLink.stoppedTargetInn &&
        !stillStoppedByOther.has(prevLink.stoppedTargetInn)
      ) {
        const stopKey = prevLink.stoppedTargetInn.toLowerCase();
        nextPosologies = nextPosologies.filter(
          (p) =>
            !(
              p.drug_inn_en.toLowerCase() === stopKey &&
              (p.status === "stop" || p.status === "pause")
            ),
        );
      }
    }
    return {
      nextPosologies,
      nextLinkedByOption: nextLinked,
      matchedTarget,
      addedReplacementKey: null,
      addedReplacementDisplay: null,
      needsReferenceFetch: false,
    };
  }

  if (actionType !== "pause_temporary" && actionType !== "switch_drug") {
    // v2.29.0: Sync explicit `dose_adjust` / `schedule_space` hospital/clinical conducts into Step 2 Posology
    if (
      (actionType === "dose_adjust" || actionType === "schedule_space") &&
      matchedTarget &&
      customNoteEs
    ) {
      const targetKey = matchedTarget.drug.inn_en.toLowerCase();
      const existingRef = posologyRefsByInn[targetKey];
      const firstTyp = existingRef?.typical_regimens?.[0] || null;
      const existingIdx = nextPosologies.findIndex(
        (p) => p.drug_inn_en.toLowerCase() === targetKey,
      );
      const nextStatus: AgreedDrugPosology["status"] =
        actionType === "dose_adjust"
          ? "adjust"
          : existingIdx >= 0
            ? nextPosologies[existingIdx].status
            : "keep";
      const seededRow: AgreedDrugPosology = {
        drug_inn_en: targetKey,
        drug_display_es: matchedTarget.drug.inn_es,
        status: nextStatus,
        dose_value: firstTyp?.dose_value ?? null,
        dose_unit:
          (firstTyp?.unit as PosologyUnit | undefined) ??
          (existingRef?.canonical_unit as PosologyUnit | undefined) ??
          "mg",
        frequency_code:
          (firstTyp?.frequency_code as PosologyFrequencyCode | undefined) ??
          (existingRef?.default_frequency_code as PosologyFrequencyCode | undefined) ??
          "q24h_am",
        duration_days: firstTyp?.duration_days_hint ?? null,
        conc_mg: null,
        conc_ml: null,
        weekly_day: null,
        resume_days: null,
        timing_note_es: customNoteEs.slice(0, 72),
      };
      if (existingIdx >= 0) {
        const prev = nextPosologies[existingIdx];
        nextPosologies[existingIdx] = {
          ...prev,
          status: actionType === "dose_adjust" ? "adjust" : prev.status,
          dose_value: prev.dose_value ?? seededRow.dose_value,
          dose_unit: prev.dose_unit || seededRow.dose_unit,
          frequency_code: prev.frequency_code || seededRow.frequency_code,
          timing_note_es: customNoteEs.slice(0, 72),
        };
      } else {
        nextPosologies.push(seededRow);
      }
      nextLinked[optionId] = { adjustedTargetInn: targetKey };
      return {
        nextPosologies,
        nextLinkedByOption: nextLinked,
        matchedTarget,
        addedReplacementKey: null,
        addedReplacementDisplay: null,
        adjustedTargetKey: targetKey,
        needsReferenceFetch: false,
      };
    }
    return {
      nextPosologies,
      nextLinkedByOption: nextLinked,
      matchedTarget,
      addedReplacementKey: null,
      addedReplacementDisplay: null,
      adjustedTargetKey: null,
      needsReferenceFetch: false,
    };
  }

  const cleanRepKey = replacementInnEn?.trim().toLowerCase() || null;
  const cleanRepDisp = replacementDisplayEs?.trim() || null;
  const targetCleanEs = matchedTarget
    ? matchedTarget.drug.inn_es.split(" (")[0].trim()
    : targetDrugEs.split(" (")[0].trim();

  const linkRecord: SwitchLinkRecord = {};

  // 1. Mark target drug as Suspended (`stop`) or Paused (`pause`)
  if (matchedTarget) {
    const targetKey = matchedTarget.drug.inn_en.toLowerCase();
    const mappedStatus = actionType === "pause_temporary" ? "pause" : "stop";
    const baseStopNote =
      mappedStatus === "stop"
        ? cleanRepDisp
          ? `Sustituido por ${cleanRepDisp}`
          : labelEs.slice(0, 90)
        : null;
    const stopNote = customNoteEs
      ? baseStopNote
        ? `${baseStopNote} · ${customNoteEs}`.slice(0, 140)
        : customNoteEs.slice(0, 140)
      : baseStopNote;
    const syncedTarget: AgreedDrugPosology = {
      drug_inn_en: targetKey,
      drug_display_es: matchedTarget.drug.inn_es,
      status: mappedStatus,
      dose_value: null,
      duration_days: null,
      resume_days: mappedStatus === "pause" ? (pauseResumeDays ?? 14) : null,
      timing_note_es: stopNote,
    };
    const existingTargetIdx = nextPosologies.findIndex(
      (p) => p.drug_inn_en.toLowerCase() === targetKey,
    );
    if (existingTargetIdx >= 0) {
      nextPosologies[existingTargetIdx] = {
        ...nextPosologies[existingTargetIdx],
        ...syncedTarget,
      };
    } else {
      nextPosologies.push(syncedTarget);
    }
    linkRecord.stoppedTargetInn = targetKey;
  }

  // 2. For `switch_drug` with a concrete replacement drug, automatically insert it as `start` ("Iniciar nuevo")!
  let addedReplacementKey: string | null = null;
  let addedReplacementDisplay: string | null = null;
  let needsReferenceFetch = false;

  if (actionType === "switch_drug" && (cleanRepKey || cleanRepDisp)) {
    const repKey = cleanRepKey || normalizeMatchText(cleanRepDisp || "");
    const existingRef = posologyRefsByInn[repKey];
    const displayEs =
      cleanRepDisp ||
      (existingRef ? existingRef.inn_es.split(" (")[0].trim() : repKey);
    const labelHint = parseDoseHintFromLabel(labelEs);
    const firstTypical = existingRef?.typical_regimens?.[0] || null;

    // Respect explicit label dose (e.g. "Pantoprazol 40 mg/día"), falling back to SmPC typical regimen
    const chosenDoseVal = labelHint.dose_value ?? firstTypical?.dose_value ?? null;
    const chosenUnit: PosologyUnit =
      labelHint.dose_unit ??
      (firstTypical?.unit as PosologyUnit | undefined) ??
      (existingRef?.canonical_unit as PosologyUnit | undefined) ??
      "mg";
    const chosenFreq: PosologyFrequencyCode =
      (labelHint.frequency_code === "q24h_am" && existingRef?.default_frequency_code === "q24h_fasting"
        ? "q24h_fasting"
        : labelHint.frequency_code) ??
      (firstTypical?.frequency_code as PosologyFrequencyCode | undefined) ??
      (existingRef?.default_frequency_code as PosologyFrequencyCode | undefined) ??
      "q24h_am";

    const existingRepIdx = nextPosologies.findIndex(
      (p) => p.drug_inn_en.toLowerCase() === repKey,
    );
    const alreadyInActiveAnalysis = dataDrugs.some(
      (ds) => ds.drug.resolved && ds.drug.inn_en.toLowerCase() === repKey,
    );
    const repEntry: AgreedDrugPosology = {
      drug_inn_en: repKey,
      drug_display_es: displayEs,
      status: alreadyInActiveAnalysis ? "adjust" : "start",
      dose_value: chosenDoseVal,
      dose_unit: chosenUnit,
      frequency_code: chosenFreq,
      duration_days: firstTypical?.duration_days_hint ?? null,
      conc_mg: null,
      conc_ml: null,
      weekly_day: chosenFreq === "weekly" ? "L" : null,
      resume_days: null,
      timing_note_es: customNoteEs
        ? matchedTarget
          ? `Reemplaza a ${targetCleanEs} · ${customNoteEs}`.slice(0, 140)
          : customNoteEs.slice(0, 140)
        : matchedTarget
          ? `Reemplaza a ${targetCleanEs}`
          : null,
    };

    if (existingRepIdx >= 0) {
      // If previously stopped or missing dose, upgrade cleanly without clobbering manually authored doses
      const prev = nextPosologies[existingRepIdx];
      nextPosologies[existingRepIdx] = {
        ...prev,
        status: prev.status === "stop" || prev.status === "pause" ? repEntry.status : prev.status,
        dose_value: prev.dose_value ?? repEntry.dose_value,
        dose_unit: prev.dose_unit || repEntry.dose_unit,
        frequency_code: prev.frequency_code || repEntry.frequency_code,
        timing_note_es: prev.timing_note_es || repEntry.timing_note_es,
      };
    } else {
      nextPosologies.push(repEntry);
    }

    linkRecord.addedReplacementInn = repKey;
    addedReplacementKey = repKey;
    addedReplacementDisplay = displayEs;
    needsReferenceFetch = !existingRef;
  }

  if (linkRecord.stoppedTargetInn || linkRecord.addedReplacementInn) {
    nextLinked[optionId] = linkRecord;
  }

  return {
    nextPosologies,
    nextLinkedByOption: nextLinked,
    matchedTarget,
    addedReplacementKey,
    addedReplacementDisplay,
    needsReferenceFetch,
  };
}

/**
 * Pure deterministic synchronization for Head-to-Head Therapeutic Duplication Resolution (v2.15.1):
 * - Marks all superseded duplicate siblings in the same class as `stop` ("Duplicidad terapéutica — se mantiene X")
 * - Ensures the chosen winning drug is active (`keep` or preserves `adjust`) with SmPC default dose/frequency if not yet authored.
 * - Cleanly flips winner <-> loser if the clinician switches their selection between duplicate candidates.
 */
export function applyDuplicationResolutionToPosologies(params: {
  dup: DuplicateIngredientAlert;
  keepInnEn: string;
  keepDisplayEs: string;
  stopDrugs: Array<{ inn_en: string; inn_es: string }>;
  currentPosologies: AgreedDrugPosology[];
  dataDrugs: DrugVigilanceSummary[];
  posologyRefsByInn: Record<string, DrugPosologyReference>;
}): AgreedDrugPosology[] {
  const { keepInnEn, keepDisplayEs, stopDrugs, currentPosologies, dataDrugs, posologyRefsByInn } =
    params;
  const keepKey = keepInnEn.trim().toLowerCase();
  const next = [...currentPosologies];

  // 1. Mark every superseded duplicate sibling as STOP
  for (const st of stopDrugs) {
    const stopKey = st.inn_en.trim().toLowerCase();
    if (!stopKey || stopKey === keepKey) continue;
    const matched = dataDrugs.find(
      (ds) => ds.drug.resolved && ds.drug.inn_en.toLowerCase() === stopKey,
    );
    const stopDisplay = matched
      ? matched.drug.inn_es.split(" (")[0].trim()
      : st.inn_es.split(" (")[0].trim();
    const existingIdx = next.findIndex((p) => p.drug_inn_en.toLowerCase() === stopKey);
    const stopNote = `Duplicidad terapéutica — se mantiene ${keepDisplayEs}`;
    if (existingIdx >= 0) {
      next[existingIdx] = {
        ...next[existingIdx],
        status: "stop",
        timing_note_es: stopNote,
      };
    } else {
      next.push({
        drug_inn_en: stopKey,
        drug_display_es: stopDisplay,
        status: "stop",
        dose_value: null,
        dose_unit: "mg",
        frequency_code: null,
        duration_days: null,
        conc_mg: null,
        conc_ml: null,
        weekly_day: null,
        resume_days: null,
        timing_note_es: stopNote,
      });
    }
  }

  // 2. Ensure the chosen winning drug is ACTIVE (keep / adjust) with SmPC seed if missing dose
  const ref = posologyRefsByInn[keepKey];
  const firstTyp = ref?.typical_regimens?.[0] || null;
  const defaultFreq =
    ((firstTyp?.frequency_code as PosologyFrequencyCode | undefined) ||
      (ref?.default_frequency_code as PosologyFrequencyCode | undefined) ||
      "q24h_am") as PosologyFrequencyCode;
  const defaultUnit =
    ((firstTyp?.unit as PosologyUnit | undefined) ||
      (ref?.canonical_unit as PosologyUnit | undefined) ||
      "mg") as PosologyUnit;
  const existingKeepIdx = next.findIndex((p) => p.drug_inn_en.toLowerCase() === keepKey);

  if (existingKeepIdx >= 0) {
    const prev = next[existingKeepIdx];
    const wasStoppedOrPaused = prev.status === "stop" || prev.status === "pause";
    next[existingKeepIdx] = {
      ...prev,
      status: wasStoppedOrPaused ? "keep" : prev.status,
      dose_value: prev.dose_value ?? firstTyp?.dose_value ?? null,
      dose_unit: prev.dose_unit || defaultUnit,
      frequency_code: prev.frequency_code || defaultFreq,
      weekly_day: (prev.frequency_code || defaultFreq) === "weekly" ? prev.weekly_day || "L" : prev.weekly_day,
      timing_note_es:
        prev.timing_note_es && prev.timing_note_es.startsWith("Duplicidad terapéutica")
          ? `Única opción mantenida de su clase (duplicidad resuelta)`
          : prev.timing_note_es || "Única opción mantenida de su clase (duplicidad resuelta)",
    };
  } else {
    next.push({
      drug_inn_en: keepKey,
      drug_display_es: keepDisplayEs,
      status: "keep",
      dose_value: firstTyp?.dose_value ?? null,
      dose_unit: defaultUnit,
      frequency_code: defaultFreq,
      duration_days: firstTyp?.duration_days_hint ?? null,
      conc_mg: null,
      conc_ml: null,
      weekly_day: defaultFreq === "weekly" ? "L" : null,
      resume_days: null,
      timing_note_es: "Única opción mantenida de su clase (duplicidad resuelta)",
    });
  }

  return next;
}
