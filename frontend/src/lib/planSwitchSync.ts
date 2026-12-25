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
  AgreedActionPlan,
  AgreedDrugPosology,
  AgreedPlanDecision,
  DrugPosologyReference,
  DrugVigilanceSummary,
  DuplicateIngredientAlert,
  FullResolutionBundle,
  PlanBatchRegimenMutation,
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
    /(\d+(?:[.,]\d+)?)\s*(mcg\/h|mcg|µg|μg|ug|mg|g|ml|ui|unidades|gotas|puff|puls\.?|aplicaciones|aplicación|aplicacion|sobres?)\b/i.exec(labelEs);
  if (!m) {
    return { dose_value: null, dose_unit: null, frequency_code: null };
  }
  const num = Number(m[1].replace(",", "."));
  if (!Number.isFinite(num) || num <= 0) {
    return { dose_value: null, dose_unit: null, frequency_code: null };
  }
  const uRaw = m[2].toLowerCase().replace(/\.$/, "");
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
              : uRaw === "puls" || uRaw.startsWith("aplicaci")
                ? "puff"
                : uRaw.startsWith("sobre")
                  ? "mL"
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
        timing_note_es: customNoteEs.slice(0, 140),
      };
      if (existingIdx >= 0) {
        const prev = nextPosologies[existingIdx];
        nextPosologies[existingIdx] = {
          ...prev,
          status: actionType === "dose_adjust" ? "adjust" : prev.status,
          dose_value: prev.dose_value ?? seededRow.dose_value,
          dose_unit: prev.dose_unit || seededRow.dose_unit,
          frequency_code: prev.frequency_code || seededRow.frequency_code,
          timing_note_es: customNoteEs.slice(0, 140),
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
      resume_days:
        mappedStatus === "pause"
          ? pauseResumeDays !== undefined
            ? pauseResumeDays
            : 14
          : null,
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

    // Respect explicit label dose (e.g. "Pantoprazol 40 mg/día"), avoiding unit-class mismatch (e.g. "200 mcg" clobbering canonical "puff")
    const refCanonUnit = existingRef?.canonical_unit as PosologyUnit | undefined;
    const isUnitMismatchWithPuff =
      refCanonUnit === "puff" && labelHint.dose_unit !== null && labelHint.dose_unit !== "puff";
    const chosenDoseVal = (isUnitMismatchWithPuff ? null : labelHint.dose_value) ?? firstTypical?.dose_value ?? null;
    const chosenUnit: PosologyUnit =
      (isUnitMismatchWithPuff ? null : labelHint.dose_unit) ??
      (firstTypical?.unit as PosologyUnit | undefined) ??
      refCanonUnit ??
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

export interface ApplyOptimizerBundleParams {
  bundle: FullResolutionBundle;
  currentPlan: AgreedActionPlan;
  dataDrugs: DrugVigilanceSummary[];
  posologyRefsByInn: Record<string, DrugPosologyReference>;
  linkedByOption: Record<string, SwitchLinkRecord>;
  isHospitalMode?: boolean;
  resumeDaysOverrides?: Record<string, number | null>;
}

export interface ApplyOptimizerBundleResult {
  nextPlan: AgreedActionPlan;
  nextLinkedByOption: Record<string, SwitchLinkRecord>;
  refsToFetch: Array<{ key: string; disp: string }>;
  batchMutations: PlanBatchRegimenMutation[];
  firstExpandKey: string | null;
}

/**
 * Pure deterministic atomic sync from a verified FullResolutionBundle (v2.31.0) into
 * Step 1 Decisions + Step 2 Posologies + Follow-up Labs + Batch Regimen Mutations.
 *
 * Guarantees:
 * - Same-source pre-cleanup (reverts any prior optimizer decision acting on the same source drug)
 * - Canonical Myfortic® / EC-MPS prefix preservation within 140 chars (Gate 10D compatibility)
 * - Exact resume_days sync (including explicit null)
 * - Deduplicated follow_up_labs merge (steps + anchor_monitoring_protocols_es)
 * - Complete batchMutations[] (swaps + pauses + prophylaxis additions — never drops changes 2..N!)
 */
export function applyOptimizerBundleToPlan({
  bundle,
  currentPlan,
  dataDrugs,
  posologyRefsByInn,
  linkedByOption,
  isHospitalMode = false,
  resumeDaysOverrides = {},
}: ApplyOptimizerBundleParams): ApplyOptimizerBundleResult {
  let workingPos: AgreedDrugPosology[] = [...(currentPlan.posologies || [])];
  let workingLinked: Record<string, SwitchLinkRecord> = { ...linkedByOption };
  let nextDecisions: AgreedPlanDecision[] = [...(currentPlan.decisions || [])];
  const nextLabs: string[] = [...(currentPlan.follow_up_labs || [])];
  const seenLabs = new Set(nextLabs.map((l) => l.trim().toLowerCase()));
  const refsToFetchMap = new Map<string, string>();
  const batchMutations: PlanBatchRegimenMutation[] = [];
  let firstExpandKey: string | null = null;

  const pushLab = (raw: string | null | undefined) => {
    const cl = (raw || "").trim();
    if (!cl) return;
    const k = cl.toLowerCase();
    if (!seenLabs.has(k)) {
      seenLabs.add(k);
      nextLabs.push(cl);
    }
  };

  for (const step of bundle.steps || []) {
    const srcKey = (step.source_drug_inn_en || "").trim().toLowerCase();

    // 1. Pre-cleanup: if an older optimizer decision already acted on the SAME source drug (different option_id),
    // revert its linked posology row first so we never create ghost duplicate rows!
    if (srcKey && step.action_type !== "add_prophylaxis" && step.action_type !== "monitor_keep") {
      const priorOptionIds = Object.entries(workingLinked)
        .filter(([oid, rec]) => {
          if (oid === step.option_id) return false;
          return (
            rec.stoppedTargetInn?.toLowerCase() === srcKey ||
            rec.adjustedTargetInn?.toLowerCase() === srcKey
          );
        })
        .map(([oid]) => oid);

      for (const oldOid of priorOptionIds) {
        const rev = applySwitchConductaToPosologies({
          optionId: oldOid,
          isSelecting: false,
          actionType: "switch_drug",
          targetDrugEs: step.source_drug_es,
          labelEs: "",
          currentPosologies: workingPos,
          dataDrugs,
          posologyRefsByInn,
          linkedByOption: workingLinked,
        });
        workingPos = rev.nextPosologies;
        workingLinked = rev.nextLinkedByOption;
        nextDecisions = nextDecisions.filter((d) => d.option_id !== oldOid);
      }
    }

    // 2. Map optimizer action -> AgreedPlanDecision action_type (v2.32.0: supports add_enabler & deprescribe!)
    const mappedAction: TherapeuticOption["action_type"] =
      step.action_type === "formulation_switch"
        ? "dose_adjust"
        : step.action_type === "add_prophylaxis" || step.action_type === "add_enabler"
          ? "switch_drug"
          : step.action_type === "deprescribe"
            ? "pause_temporary"
            : step.action_type;

    const effectiveResumeDays: number | null =
      step.action_type === "pause_temporary"
        ? resumeDaysOverrides[step.option_id] !== undefined
          ? resumeDaysOverrides[step.option_id]
          : step.suggested_resume_days !== undefined
            ? step.suggested_resume_days
            : 14
        : null;

    const evidenceKind =
      step.action_type === "monitor_keep"
        ? "clinical_monitoring"
        : isHospitalMode
          ? "hospital_4axis"
          : "mechanism_function";

    const basisText = [
      `Resolución integral (${bundle.status_badge_es})`,
      step.mbe_basis_es || step.mechanism_basis_es,
      step.pgx_basis_es ? `PGx: ${step.pgx_basis_es}` : null,
    ]
      .filter(Boolean)
      .join(" · ")
      .slice(0, 185);

    const coveredFindingIds = (bundle.problem_coverage || [])
      .filter(
        (cov) =>
          cov.resolved_by_option_id === step.option_id &&
          (cov.coverage_kind === "irreducible_anchor_monitoring" ||
            cov.coverage_kind === "mitigated_by_protocol"),
      )
      .map((cov) => cov.problem_id);

    // v2.33.0: Merge 100% of monitoring_labs_es + monitoring_thresholds_es (deduplicated, zero silent drops!)
    const mergedStepThresholds: string[] = [];
    const seenStepThr = new Set<string>();
    for (const rawT of step.monitoring_thresholds_es || []) {
      const cl = (rawT || "").trim();
      if (!cl) continue;
      const kl = cl.toLowerCase();
      if (!seenStepThr.has(kl)) {
        seenStepThr.add(kl);
        mergedStepThresholds.push(cl);
      }
    }
    const mergedStepCues: string[] = [];
    const seenStepCue = new Set<string>();
    for (const rawC of [...(step.monitoring_labs_es || []), ...mergedStepThresholds]) {
      const cl = (rawC || "").trim();
      if (!cl) continue;
      const kl = cl.toLowerCase();
      if (!seenStepCue.has(kl)) {
        seenStepCue.add(kl);
        mergedStepCues.push(cl);
      }
    }

    const isPpiOrPcabSource = /(omeprazol|esomeprazol|pantoprazol|lansoprazol|rabeprazol|dexlansoprazol|vonoprazan|fexuprazan|tegoprazan)/i.test(
      srcKey,
    );
    const nextDec: AgreedPlanDecision = {
      option_id: step.option_id,
      action_type: mappedAction,
      target_drug_es:
        step.action_type === "add_prophylaxis" || step.action_type === "add_enabler"
          ? step.replacement_drug_es || step.source_drug_es
          : step.source_drug_es,
      label_es: step.summary_es,
      resume_days: effectiveResumeDays,
      evidence_basis_es: basisText,
      evidence_kind: evidenceKind,
      evidence_grade_es:
        step.action_type === "monitor_keep"
          ? "Peldaño 5 · Vigilancia"
          : step.action_type === "add_enabler"
            ? "Rescate Guía · Habilitador MBE"
            : step.action_type === "deprescribe"
              ? isPpiOrPcabSource
                ? "Deprescripción MBE (AGA/ACG)"
                : "Deprescripción MBE"
              : `Resolución integral (${bundle.total_problems_count - bundle.problems_unresolved_count}/${bundle.total_problems_count})`,
      ...(coveredFindingIds.length > 0 ? { acknowledged_finding_ids: coveredFindingIds } : {}),
      ...(mergedStepCues.length > 0 ? { monitoring_cues_es: mergedStepCues } : {}),
      ...(mergedStepThresholds.length > 0 ? { monitoring_thresholds_es: mergedStepThresholds } : {}),
      ...(step.epistemic_layer ? { epistemic_layer: step.epistemic_layer } : {}),
    };
    nextDecisions = [...nextDecisions.filter((d) => d.option_id !== step.option_id), nextDec];

    // 3. Synchronize Step 2 Posology with canonical Myfortic®/EC-MPS prefix & 140-char note safety
    let customNote = step.suggested_timing_note_es || step.mechanism_basis_es || null;
    if (step.action_type === "formulation_switch" && srcKey === "mycophenolate") {
      const baseNote = customNote || "inmune al pH gástrico (sin choque con IBP/P-CAB)";
      customNote = /myfortic|ec-?mps/i.test(baseNote)
        ? baseNote.slice(0, 140)
        : `Micofenolato sódico entérico (Myfortic® / EC-MPS) — ${baseNote}`.slice(0, 140);
    } else if (customNote) {
      customNote = customNote.slice(0, 140);
    }

    if (step.action_type === "monitor_keep") {
      // Honest Peldaño 5 monitoring: never stops/pauses the protected anchor; attaches concise lab cue if missing note
      const matched = findTargetDrugInRegimen(step.source_drug_es, dataDrugs);
      if (matched) {
        const mKey = matched.drug.inn_en.toLowerCase();
        const idx = workingPos.findIndex((p) => p.drug_inn_en.toLowerCase() === mKey);
        const monitorNote = customNote || "Mantener bajo vigilancia clínica y paraclínica dirigida";
        if (idx >= 0 && !workingPos[idx].timing_note_es) {
          workingPos[idx] = { ...workingPos[idx], timing_note_es: monitorNote.slice(0, 140) };
        }
      }
    } else {
      const syncRes = applySwitchConductaToPosologies({
        optionId: step.option_id,
        isSelecting: true,
        actionType: mappedAction,
        // For prophylaxis & enabler add-ons (e.g. Thiamine, Patiromer, SZC), NEVER stop any existing drug!
        targetDrugEs:
          step.action_type === "add_prophylaxis" || step.action_type === "add_enabler"
            ? ""
            : step.source_drug_es,
        labelEs: step.summary_es,
        replacementInnEn: step.replacement_drug_inn_en,
        replacementDisplayEs: step.replacement_drug_es,
        currentPosologies: workingPos,
        dataDrugs,
        posologyRefsByInn,
        linkedByOption: workingLinked,
        customNoteEs: customNote,
        pauseResumeDays: effectiveResumeDays,
      });
      workingPos = syncRes.nextPosologies;
      if (step.action_type === "deprescribe" && syncRes.matchedTarget) {
        const stopKey = syncRes.matchedTarget.drug.inn_en.toLowerCase();
        const defaultDepNote = isPpiOrPcabSource
          ? "Suspender / deprescribir según guía AGA/ACG"
          : "Suspender / deprescribir según criterio clínico MBE";
        workingPos = workingPos.map((p) =>
          p.drug_inn_en.toLowerCase() === stopKey
            ? {
                ...p,
                status: "stop",
                resume_days: null,
                timing_note_es: (customNote || defaultDepNote).slice(0, 140),
              }
            : p,
        );
      }
      if (step.action_type === "formulation_switch" && step.confirmed_formulation_code && syncRes.matchedTarget) {
        const formKey = syncRes.matchedTarget.drug.inn_en.toLowerCase();
        workingPos = workingPos.map((p) =>
          p.drug_inn_en.toLowerCase() === formKey
            ? { ...p, confirmed_formulation: step.confirmed_formulation_code }
            : p,
        );
      }
      workingLinked = syncRes.nextLinkedByOption;
      firstExpandKey = firstExpandKey || syncRes.addedReplacementKey || syncRes.adjustedTargetKey || null;

      if (syncRes.addedReplacementKey && syncRes.needsReferenceFetch) {
        const rk = syncRes.addedReplacementKey.toLowerCase();
        if (!refsToFetchMap.has(rk)) {
          refsToFetchMap.set(
            rk,
            syncRes.addedReplacementDisplay || step.replacement_drug_es || syncRes.addedReplacementKey,
          );
        }
      }

      // 4. Record atomic regimen mutation for multi-change live re-analysis (close-the-loop + FDC targetInnEn!)
      const resolvedTargetInn = syncRes.matchedTarget?.drug.inn_en || step.source_drug_inn_en || undefined;
      if (step.action_type === "switch_drug" && step.replacement_drug_es) {
        batchMutations.push({
          kind: "swap",
          replaceDrugName: syncRes.matchedTarget?.drug.input_query || step.source_drug_es,
          addDrugName: step.replacement_drug_es,
          targetInnEn: resolvedTargetInn,
        });
      } else if (step.action_type === "deprescribe") {
        batchMutations.push({
          kind: "deprescribe",
          drugName: syncRes.matchedTarget?.drug.input_query || step.source_drug_es,
          targetInnEn: resolvedTargetInn,
        });
      } else if (step.action_type === "pause_temporary") {
        batchMutations.push({
          kind: "pause",
          drugName: syncRes.matchedTarget?.drug.input_query || step.source_drug_es,
          resumeDays: effectiveResumeDays,
          targetInnEn: resolvedTargetInn,
        });
      } else if (
        (step.action_type === "add_prophylaxis" || step.action_type === "add_enabler") &&
        step.replacement_drug_es
      ) {
        batchMutations.push({
          kind: "add",
          addDrugName: step.replacement_drug_es,
        });
      } else if (step.action_type === "formulation_switch" && step.confirmed_formulation_code) {
        batchMutations.push({
          kind: "confirm_formulation",
          drugName: syncRes.matchedTarget?.drug.input_query || step.source_drug_es,
          formulation: step.confirmed_formulation_code,
        });
      }
    }

    // 5. Merge monitoring labs AND 100% of monitoring_thresholds_es from each step (zero silent loss!)
    for (const lab of step.monitoring_labs_es || []) {
      pushLab(lab);
    }
    for (const thr of step.monitoring_thresholds_es || []) {
      pushLab(thr);
    }
  }

  for (const proto of bundle.anchor_monitoring_protocols_es || []) {
    pushLab(proto);
  }

  const abandonmentWarnings =
    bundle.pathology_coverage_preserved === false ||
    bundle.verification_status === "pathology_abandonment_risk" ||
    (bundle.abandoned_pathology_warnings_es && bundle.abandoned_pathology_warnings_es.length > 0)
      ? Array.from(new Set((bundle.abandoned_pathology_warnings_es || []).map((w) => w.trim()).filter(Boolean)))
      : [];

  const nextPlan: AgreedActionPlan = {
    ...currentPlan,
    decisions: nextDecisions,
    posologies: workingPos,
    follow_up_labs: nextLabs,
    created_date_iso: new Date().toISOString().slice(0, 10),
    ...(abandonmentWarnings.length > 0
      ? { pathology_abandonment_warnings_es: abandonmentWarnings }
      : { pathology_abandonment_warnings_es: undefined }),
  };

  return {
    nextPlan,
    nextLinkedByOption: workingLinked,
    refsToFetch: Array.from(refsToFetchMap.entries()).map(([key, disp]) => ({ key, disp })),
    batchMutations,
    firstExpandKey,
  };
}

/**
 * v2.46.0 Atomic FDC Component-Splitting Helper (0% PHI):
 * When a multi-ingredient FDC box (e.g. "Dolex Gripa" -> Paracetamol + Fenilefrina + Clorfenamina)
 * receives a mutation targeting a single constituent ingredient (`targetInnEn = "phenylephrine"`),
 * splits the FDC entry in `medications` into its monocomponent names so removing/swapping/pausing
 * Fenilefrina NEVER silently deletes sibling ingredients (Paracetamol) or collides with a sibling swap!
 */
export function expandFdcMedicationsForBatch(params: {
  medications: string[];
  batchMutations: PlanBatchRegimenMutation[];
  dataDrugs: DrugVigilanceSummary[];
}): {
  medications: string[];
  batchMutations: PlanBatchRegimenMutation[];
  splitFromFdcMap: Record<string, string[]>;
} {
  const { medications, batchMutations, dataDrugs } = params;
  // Group resolved drugs by normalized `input_query` to detect multi-ingredient FDCs
  const byQuery = new Map<string, DrugVigilanceSummary[]>();
  for (const ds of dataDrugs) {
    if (!ds.drug.resolved) continue;
    const q = (ds.drug.input_query || "").trim().toLowerCase();
    if (!q) continue;
    const arr = byQuery.get(q) || [];
    if (!arr.some((x) => x.drug.inn_en.toLowerCase() === ds.drug.inn_en.toLowerCase())) {
      arr.push(ds);
    }
    byQuery.set(q, arr);
  }

  // Identify FDC input_queries referenced by at least one mutation with an explicit `targetInnEn`
  const queriesToSplit = new Set<string>();
  for (const mut of batchMutations) {
    if (mut.kind === "swap" && mut.targetInnEn) {
      const q = mut.replaceDrugName.trim().toLowerCase();
      if ((byQuery.get(q)?.length || 0) >= 2) queriesToSplit.add(q);
    } else if ((mut.kind === "deprescribe" || mut.kind === "pause") && mut.targetInnEn) {
      const q = mut.drugName.trim().toLowerCase();
      if ((byQuery.get(q)?.length || 0) >= 2) queriesToSplit.add(q);
    }
  }

  if (queriesToSplit.size === 0) {
    return { medications: [...medications], batchMutations: [...batchMutations], splitFromFdcMap: {} };
  }

  const splitFromFdcMap: Record<string, string[]> = {};
  const nextMeds: string[] = [];
  const seenMedLow = new Set<string>();

  for (const med of medications) {
    const low = med.trim().toLowerCase();
    if (queriesToSplit.has(low)) {
      const constituents = byQuery.get(low) || [];
      const expandedNames: string[] = [];
      for (const ds of constituents) {
        const cleanEs = ds.drug.inn_es.split(" (")[0].trim() || ds.drug.inn_en;
        expandedNames.push(cleanEs);
        const cLow = cleanEs.toLowerCase();
        if (!seenMedLow.has(cLow)) {
          seenMedLow.add(cLow);
          nextMeds.push(cleanEs);
        }
      }
      splitFromFdcMap[low] = expandedNames;
    } else {
      if (!seenMedLow.has(low)) {
        seenMedLow.add(low);
        nextMeds.push(med);
      }
    }
  }

  const resolveConstituentName = (queryLow: string, targetInnEn?: string): string | null => {
    if (!targetInnEn) return null;
    const tLow = targetInnEn.trim().toLowerCase();
    const hit = (byQuery.get(queryLow) || []).find((ds) => ds.drug.inn_en.toLowerCase() === tLow);
    return hit ? hit.drug.inn_es.split(" (")[0].trim() || hit.drug.inn_en : null;
  };

  const remappedBatch: PlanBatchRegimenMutation[] = batchMutations.map((mut) => {
    if (mut.kind === "swap") {
      const q = mut.replaceDrugName.trim().toLowerCase();
      if (queriesToSplit.has(q)) {
        const mono = resolveConstituentName(q, mut.targetInnEn);
        if (mono) return { ...mut, replaceDrugName: mono };
      }
    } else if (mut.kind === "deprescribe" || mut.kind === "pause") {
      const q = mut.drugName.trim().toLowerCase();
      if (queriesToSplit.has(q)) {
        const mono = resolveConstituentName(q, mut.targetInnEn);
        if (mono) return { ...mut, drugName: mono };
      }
    }
    return mut;
  });

  return { medications: nextMeds, batchMutations: remappedBatch, splitFromFdcMap };
}
