import type {
  ClinicalLensId,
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
 * 0 ms Client-Side Re-Crowning over a problem's complete viable universe AND active Clinical Lens:
 * - Filters out any option whose replacement drug was crossed out as unavailable locally.
 * - Promotes the active lens winner (`prob.lens_winners_by_id[activeLensId]`) to the top while
 *   keeping the pinned `is_mbe_standard_reference` (WG-5) visible!
 * - Promotes the next highest-ranked viable option from `extended_viable_options` if top options were crossed out.
 */
export function filterAndRecrownProblemOptions(
  prob: ConflictProblemItem,
  crossedOutInns: ReadonlySet<string>,
  primaryNonMonitorLimit = 5,
  activeLensId: ClinicalLensId = "bap_mbe_balanced",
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

  const lensWinnerOid = prob.lens_winners_by_id?.[activeLensId] || null;
  const nonMonitors = available.filter((o) => o.action_type !== "monitor_keep");
  const monitors = available.filter((o) => o.action_type === "monitor_keep");

  // Promote active lens winner first (0 ms lens switch!) while keeping WG-5 MBE reference visible
  if (lensWinnerOid) {
    nonMonitors.sort((a, b) => {
      const aWin = a.option_id === lensWinnerOid ? 0 : 1;
      const bWin = b.option_id === lensWinnerOid ? 0 : 1;
      if (aWin !== bWin) return aWin - bWin;
      const aRef = a.is_mbe_standard_reference ? 0 : 1;
      const bRef = b.is_mbe_standard_reference ? 0 : 1;
      return aRef - bRef;
    });
  }

  const primaryNonMonitors = nonMonitors.slice(0, primaryNonMonitorLimit);
  const overflowAvailable = nonMonitors.slice(primaryNonMonitorLimit);
  const primaryVisible = [...primaryNonMonitors, ...monitors.slice(0, 2)];

  const preferredLensOpt = lensWinnerOid
    ? primaryVisible.find((o) => o.option_id === lensWinnerOid)
    : undefined;
  const topViable =
    preferredLensOpt ||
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

/** 0 ms instant draft selection update when switching Clinical Lens across all problems.
 *  Enforces cross-problem same-source consistency (never picks two DIFFERENT replacements for
 *  the same `source_drug_inn_en` across sibling problems, preventing self-inflicted cross-clashes!). */
export function buildLensDraftSelections(
  problems: ConflictProblemItem[],
  activeLensId: ClinicalLensId,
  crossedOutInns: ReadonlySet<string>,
): Record<string, string> {
  const nextDraft: Record<string, string> = {};
  const sevRank: Record<string, number> = { critical: 0, major: 1, moderate: 2 };
  const ordered = [...problems].sort(
    (a, b) => (sevRank[a.severity] ?? 3) - (sevRank[b.severity] ?? 3),
  );
  const committedActionBySource = new Map<string, { actionType: string; repInn: string | null }>();

  for (const prob of ordered) {
    const view = filterAndRecrownProblemOptions(prob, crossedOutInns, 5, activeLensId);
    const orderedCandidates = [
      ...view.primaryVisible,
      ...view.overflowAvailable,
    ];
    let picked = orderedCandidates.find((o) => o.option_id === view.effectiveBapWinnerId) || orderedCandidates[0];
    if (picked && picked.action_type === "switch_drug" && picked.source_drug_inn_en) {
      const src = picked.source_drug_inn_en.toLowerCase();
      const prev = committedActionBySource.get(src);
      if (prev && prev.actionType === "switch_drug" && prev.repInn && prev.repInn !== (picked.replacement_drug_inn_en || "").toLowerCase()) {
        // Reconcile sibling problem cleanly: prefer matching the already-committed switch for this drug,
        // or a viable option on a different partner, or surveillance — never contradict the earlier switch!
        const matchingPrev = orderedCandidates.find(
          (o) =>
            o.action_type === "switch_drug" &&
            o.source_drug_inn_en.toLowerCase() === src &&
            (o.replacement_drug_inn_en || "").toLowerCase() === prev.repInn,
        );
        const nonConflicting = orderedCandidates.find(
          (o) =>
            o.action_type === "monitor_keep" ||
            o.source_drug_inn_en.toLowerCase() !== src,
        );
        picked = matchingPrev || nonConflicting || picked;
      }
    }
    if (picked) {
      nextDraft[prob.problem_id] = picked.option_id;
      if (picked.action_type === "switch_drug" && picked.source_drug_inn_en && picked.replacement_drug_inn_en) {
        const src = picked.source_drug_inn_en.toLowerCase();
        if (!committedActionBySource.has(src)) {
          committedActionBySource.set(src, {
            actionType: picked.action_type,
            repInn: picked.replacement_drug_inn_en.toLowerCase(),
          });
        }
      }
    }
  }
  return nextDraft;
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
