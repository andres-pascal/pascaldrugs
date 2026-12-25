import type {
  ConflictProblemItem,
  ProblemResolutionOption,
  SimulatedReplacementOption,
} from "./types";

export interface ProblemUniverseView {
  allOptions: ProblemResolutionOption[];
  primaryVisible: ProblemResolutionOption[];
  overflowAvailable: ProblemResolutionOption[];
  crossedOutOptions: ProblemResolutionOption[];
  allAvailableCount: number;
  activeNonMonitorCount: number;
  effectiveBapWinnerId: string | null;
  nextPromotedOptionId: string | null;
}

export interface GroupedUniverseBuckets {
  mbeDirect: ProblemResolutionOption[];
  mechanistic: ProblemResolutionOption[];
  nonSwap: ProblemResolutionOption[];
}

export function getProblemFullUniverse(prob: ConflictProblemItem): ProblemResolutionOption[] {
  const merged: ProblemResolutionOption[] = [];
  const seen = new Set<string>();
  for (const opt of [...(prob.options || []), ...(prob.extended_viable_options || [])]) {
    if (!seen.has(opt.option_id)) {
      seen.add(opt.option_id);
      merged.push(opt);
    }
  }
  return merged;
}

export function isOptionCrossedOutByStock(
  opt: Pick<ProblemResolutionOption, "action_type" | "replacement_drug_inn_en">,
  crossedOutInns: ReadonlySet<string>,
): boolean {
  if (crossedOutInns.size === 0) return false;
  if (opt.action_type !== "switch_drug" && opt.action_type !== "add_enabler") return false;
  const rep = (opt.replacement_drug_inn_en || "").trim().toLowerCase();
  return Boolean(rep && crossedOutInns.has(rep));
}

/**
 * 0 ms Client-Side Re-Crowning over a problem's complete viable universe:
 * - Filters out any option whose replacement drug was crossed out as unavailable locally.
 * - Promotes the next highest-ranked viable option from `extended_viable_options` into the primary view.
 * - Preserves at least one monitor_keep fallback and reports `activeNonMonitorCount` so the UI knows
 *   when to trigger backend Dead-End Rescue / Level-2 / QuickXplain MUS!
 */
export function filterAndRecrownProblemOptions(
  prob: ConflictProblemItem,
  crossedOutInns: ReadonlySet<string>,
  primaryNonMonitorLimit = 5,
): ProblemUniverseView {
  const allOptions = getProblemFullUniverse(prob);
  const available: ProblemResolutionOption[] = [];
  const crossedOutOptions: ProblemResolutionOption[] = [];

  for (const opt of allOptions) {
    if (isOptionCrossedOutByStock(opt, crossedOutInns)) {
      crossedOutOptions.push(opt);
    } else {
      available.push(opt);
    }
  }

  const nonMonitors = available.filter((o) => o.action_type !== "monitor_keep");
  const monitors = available.filter((o) => o.action_type === "monitor_keep");

  const primaryNonMonitors = nonMonitors.slice(0, primaryNonMonitorLimit);
  const overflowAvailable = nonMonitors.slice(primaryNonMonitorLimit);
  const primaryVisible = [...primaryNonMonitors, ...monitors.slice(0, 2)];

  const topViable =
    primaryVisible.find(
      (o) =>
        o.suitability_tier !== "not_recommended" &&
        o.preserves_pathology_coverage !== false &&
        o.organ_shift_status !== "avoid_vulnerable_organ",
    ) ||
    primaryVisible[0] ||
    null;

  return {
    allOptions,
    primaryVisible,
    overflowAvailable,
    crossedOutOptions,
    allAvailableCount: available.length,
    activeNonMonitorCount: nonMonitors.length,
    effectiveBapWinnerId: topViable?.option_id ?? null,
    nextPromotedOptionId: topViable?.option_id ?? null,
  };
}

/**
 * Optimistically updates `draftSelections` across all problems whenever a replacement drug is crossed out.
 * Returns `{ nextDraft, exhaustedProblemIds }` in O(P * O) (~0 ms, zero server wait).
 */
export function buildRecrownedDraftSelections(
  problems: ConflictProblemItem[],
  currentDraft: Record<string, string>,
  crossedOutInns: ReadonlySet<string>,
): { nextDraft: Record<string, string>; exhaustedProblemIds: string[]; promotedCount: number } {
  const nextDraft: Record<string, string> = { ...currentDraft };
  const exhaustedProblemIds: string[] = [];
  let promotedCount = 0;

  for (const prob of problems) {
    const view = filterAndRecrownProblemOptions(prob, crossedOutInns);
    const hadAnyNonMonitorBefore = getProblemFullUniverse(prob).some(
      (o) => o.action_type !== "monitor_keep",
    );
    if (hadAnyNonMonitorBefore && view.activeNonMonitorCount === 0) {
      exhaustedProblemIds.push(prob.problem_id);
    }
    const pickedId = nextDraft[prob.problem_id];
    if (!pickedId) continue;
    const pickedOpt = view.allOptions.find((o) => o.option_id === pickedId);
    if (pickedOpt && isOptionCrossedOutByStock(pickedOpt, crossedOutInns)) {
      if (view.nextPromotedOptionId) {
        nextDraft[prob.problem_id] = view.nextPromotedOptionId;
        promotedCount += 1;
      } else {
        delete nextDraft[prob.problem_id];
      }
    }
  }

  return { nextDraft, exhaustedProblemIds, promotedCount };
}

export function groupUniverseOptions(options: ProblemResolutionOption[]): GroupedUniverseBuckets {
  const mbeDirect: ProblemResolutionOption[] = [];
  const mechanistic: ProblemResolutionOption[] = [];
  const nonSwap: ProblemResolutionOption[] = [];

  for (const opt of options) {
    if (opt.action_type === "switch_drug") {
      if ((opt.evidence_pyramid_rank ?? 2) <= 2 && opt.epistemic_layer !== "E2_MECHANISTIC") {
        mbeDirect.push(opt);
      } else {
        mechanistic.push(opt);
      }
    } else {
      nonSwap.push(opt);
    }
  }
  return { mbeDirect, mechanistic, nonSwap };
}

export function getDrugGroupFullUniverse(
  options: SimulatedReplacementOption[],
  extended?: SimulatedReplacementOption[],
): SimulatedReplacementOption[] {
  const out: SimulatedReplacementOption[] = [];
  const seen = new Set<string>();
  for (const o of [...options, ...(extended || [])]) {
    if (!seen.has(o.option_id)) {
      seen.add(o.option_id);
      out.push(o);
    }
  }
  return out;
}
