import { beforeEach, describe, expect, it } from "vitest";
import {
  clearLocalFormularyOverlay,
  LOCAL_FORMULARY_STORAGE_KEY,
  markDrugPreferredLocally,
  markDrugUnavailableLocally,
  readLocalFormularyOverlay,
  removeDrugFromLocalOverlay,
} from "../localFormularyOverlay";

describe("localFormularyOverlay (Ola 3 · 0 % PHI browser persistence)", () => {
  beforeEach(() => {
    const store = new Map<string, string>();
    Object.defineProperty(globalThis, "window", {
      value: {
        localStorage: {
          getItem: (k: string) => store.get(k) ?? null,
          setItem: (k: string, v: string) => store.set(k, v),
          removeItem: (k: string) => store.delete(k),
        },
      },
      configurable: true,
    });
  });

  it("persists unavailable and preferred INNs mutually exclusively and clears cleanly", () => {
    let state = readLocalFormularyOverlay();
    expect(state).toMatchObject({
      unavailableInns: [],
      preferredInns: [],
      stockedInns: [],
      stockMode: "preferred_overlay",
    });

    state = markDrugUnavailableLocally(state, "Patiromer");
    expect(state.unavailableInns).toEqual(["patiromer"]);
    expect(readLocalFormularyOverlay().unavailableInns).toEqual(["patiromer"]);

    // Marking the same INN as preferred removes it from unavailable automatically
    state = markDrugPreferredLocally(state, "patiromer");
    expect(state.unavailableInns).toEqual([]);
    expect(state.preferredInns).toEqual(["patiromer"]);

    state = markDrugUnavailableLocally(state, "sodium zirconium cyclosilicate");
    state = removeDrugFromLocalOverlay(state, "patiromer");
    expect(state).toMatchObject({
      unavailableInns: ["sodium zirconium cyclosilicate"],
      preferredInns: [],
      stockedInns: [],
    });

    const raw = globalThis.window.localStorage.getItem(LOCAL_FORMULARY_STORAGE_KEY);
    expect(raw).toContain("sodium zirconium cyclosilicate");

    state = clearLocalFormularyOverlay();
    expect(state).toMatchObject({ unavailableInns: [], preferredInns: [], stockedInns: [] });
    expect(globalThis.window.localStorage.getItem(LOCAL_FORMULARY_STORAGE_KEY)).toBeNull();
  });
});
