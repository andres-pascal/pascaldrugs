import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  clearCountryPreference,
  COUNTRY_CONFIRMED_STORAGE_KEY,
  COUNTRY_MISMATCH_ACK_STORAGE_KEY,
  COUNTRY_PREF_STORAGE_KEY,
  detectInitialCountry,
  resolveIso2FromTimezone,
  saveCountryPreference,
} from "../countryDetect";

function mockTimezone(tz: string) {
  vi.spyOn(Intl, "DateTimeFormat").mockImplementation(
    () =>
      ({
        resolvedOptions: () => ({ timeZone: tz }),
      }) as unknown as Intl.DateTimeFormat,
  );
}

describe("countryDetect (v2.25.1 upfront location clarification & timezone mismatch)", () => {
  beforeEach(() => {
    const store: Record<string, string> = {};
    vi.stubGlobal("window", {
      localStorage: {
        getItem: (k: string) => (k in store ? store[k] : null),
        setItem: (k: string, v: string) => {
          store[k] = String(v);
        },
        removeItem: (k: string) => {
          delete store[k];
        },
      },
    });
    vi.restoreAllMocks();
  });

  it("maps all Chilean IANA timezones (including America/Coyhaique & Chile/Continental) to CL", () => {
    expect(resolveIso2FromTimezone("America/Santiago")).toBe("CL");
    expect(resolveIso2FromTimezone("America/Coyhaique")).toBe("CL");
    expect(resolveIso2FromTimezone("America/Punta_Arenas")).toBe("CL");
    expect(resolveIso2FromTimezone("Pacific/Easter")).toBe("CL");
    expect(resolveIso2FromTimezone("Chile/Continental")).toBe("CL");
  });

  it("prompts upfront clarification on first visit (detected CL by timezone, not yet confirmed)", () => {
    mockTimezone("America/Santiago");
    const res = detectInitialCountry();
    expect(res.iso2).toBe("CL");
    expect(res.source).toBe("timezone");
    expect(res.isConfirmedByUser).toBe(false);
    expect(res.needsUpfrontClarification).toBe(true);
    expect(res.hasTimezoneMismatch).toBe(false);
  });

  it("stays silent for a regular returning user who already confirmed CL in Chile", () => {
    mockTimezone("America/Santiago");
    saveCountryPreference("CL");
    const res = detectInitialCountry();
    expect(res.iso2).toBe("CL");
    expect(res.source).toBe("saved");
    expect(res.isConfirmedByUser).toBe(true);
    expect(res.hasTimezoneMismatch).toBe(false);
    expect(res.needsUpfrontClarification).toBe(false);
  });

  it("flags an immediate timezone mismatch when stale saved country is CO while device is in Chile", () => {
    mockTimezone("America/Santiago");
    // Simulate legacy saved CO preference before explicit confirmation/mismatch check
    window.localStorage.setItem(COUNTRY_PREF_STORAGE_KEY, "CO");
    const res = detectInitialCountry();
    expect(res.iso2).toBe("CO");
    expect(res.timezoneIso2).toBe("CL");
    expect(res.hasTimezoneMismatch).toBe(true);
    expect(res.needsUpfrontClarification).toBe(true);

    // Once user switches to Chile, confirmation persists and prompt stays silent on regular searches
    saveCountryPreference("CL");
    const afterSwitch = detectInitialCountry();
    expect(afterSwitch.iso2).toBe("CL");
    expect(afterSwitch.hasTimezoneMismatch).toBe(false);
    expect(afterSwitch.needsUpfrontClarification).toBe(false);
  });

  it("remembers intentional mismatch if user explicitly keeps CO while in Chile, and clears cleanly on purge", () => {
    mockTimezone("America/Santiago");
    saveCountryPreference("CO");
    expect(window.localStorage.getItem(COUNTRY_MISMATCH_ACK_STORAGE_KEY)).toBe("CO|CL");
    const kept = detectInitialCountry();
    expect(kept.iso2).toBe("CO");
    expect(kept.hasTimezoneMismatch).toBe(false);
    expect(kept.needsUpfrontClarification).toBe(false);

    clearCountryPreference();
    expect(window.localStorage.getItem(COUNTRY_PREF_STORAGE_KEY)).toBeNull();
    expect(window.localStorage.getItem(COUNTRY_CONFIRMED_STORAGE_KEY)).toBeNull();
  });
});
