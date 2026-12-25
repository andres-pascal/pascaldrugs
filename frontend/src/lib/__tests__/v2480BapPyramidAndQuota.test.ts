import { describe, expect, it } from "vitest";
import {
  BAP_PYRAMID_TIERS,
  GRAPH_TUTORIAL_STORAGE_KEY,
  getBapPyramidTierMeta,
  hasSeenGraphTutorial,
  markGraphTutorialSeen,
  resetGraphTutorialSeen,
} from "../graphTutorial";
import {
  FREE_ANON_OPTIMIZER_RUNS,
  getRemainingFreeOptimizerRuns,
  isExemptFromOptimizerQuota,
} from "../proLicense";

function createMemoryStorage() {
  const store = new Map<string, string>();
  return {
    getItem: (k: string) => (store.has(k) ? store.get(k)! : null),
    setItem: (k: string, v: string) => {
      store.set(k, v);
    },
    removeItem: (k: string) => {
      store.delete(k);
    },
    clear: () => store.clear(),
  };
}

describe("v2.48.0+ BAP Evidence Pyramid, Free Quota (30/mo), Hospital Bypass & Graph Tutorial", () => {
  it("exposes >=30 monthly free complex Graph resolutions and exempts unlocked Hospital mode", () => {
    expect(FREE_ANON_OPTIMIZER_RUNS).toBe(30);

    expect(
      getRemainingFreeOptimizerRuns({
        monthKey: "2026-12",
        usedRealRuns: 0,
        totalRealRunsEver: 0,
        seenRunFingerprints: [],
      }),
    ).toBe(30);

    expect(
      getRemainingFreeOptimizerRuns({
        monthKey: "2026-12",
        usedRealRuns: 7,
        totalRealRunsEver: 7,
        seenRunFingerprints: [],
      }),
    ).toBe(23);

    expect(
      getRemainingFreeOptimizerRuns({
        monthKey: "2026-12",
        usedRealRuns: 35,
        totalRealRunsEver: 35,
        seenRunFingerprints: [],
      }),
    ).toBe(0);

    // Unlocked Hospital mode MUST NEVER hit the anonymous quota wall
    expect(
      isExemptFromOptimizerQuota({
        medCount: 22,
        majorConflictCount: 8,
        careSetting: "icu",
        isPreset: false,
        hasActiveLicense: false,
        isHospitalUnlocked: true,
      }),
    ).toBe(true);

    // Complex non-hospital outpatient without Pro burns quota normally
    expect(
      isExemptFromOptimizerQuota({
        medCount: 9,
        majorConflictCount: 3,
        careSetting: "outpatient",
        isPreset: false,
        hasActiveLicense: false,
        isHospitalUnlocked: false,
      }),
    ).toBe(false);
  });

  it("defines 4 ordered Evidence Pyramid tiers matching MBE hierarchy with safe fallback", () => {
    expect(BAP_PYRAMID_TIERS).toHaveLength(4);
    expect(BAP_PYRAMID_TIERS.map((t) => t.rank)).toEqual([1, 2, 3, 4]);
    expect(BAP_PYRAMID_TIERS.map((t) => t.level)).toEqual([
      "nivel_1_mbe_direct",
      "nivel_2_protocol_pgx",
      "nivel_3_mechanistic_bridge",
      "nivel_4_exploratory_anchor",
    ]);

    expect(getBapPyramidTierMeta("nivel_1_mbe_direct").roman).toBe("I");
    expect(getBapPyramidTierMeta("nivel_4_exploratory_anchor").roman).toBe("IV");
    expect(getBapPyramidTierMeta(null).level).toBe("nivel_2_protocol_pgx");
  });

  it("persists and resets Graph Tutorial first-visit flag safely via localStorage", () => {
    const prevWindow = (globalThis as { window?: unknown }).window;
    const memStorage = createMemoryStorage();
    (globalThis as { window?: unknown }).window = { localStorage: memStorage };
    try {
      expect(hasSeenGraphTutorial()).toBe(false);
      markGraphTutorialSeen();
      expect(memStorage.getItem(GRAPH_TUTORIAL_STORAGE_KEY)).toBe("1");
      expect(hasSeenGraphTutorial()).toBe(true);
      resetGraphTutorialSeen();
      expect(hasSeenGraphTutorial()).toBe(false);
    } finally {
      if (prevWindow === undefined) {
        delete (globalThis as { window?: unknown }).window;
      } else {
        (globalThis as { window?: unknown }).window = prevWindow;
      }
    }
  });
});
