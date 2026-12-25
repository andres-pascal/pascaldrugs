import { describe, expect, it, vi } from "vitest";
import {
  extractSafeHashFromDeepLink,
  getNativeRuntimeInfo,
  saveSecureNativeItem,
  subscribeNativeAppUrlOpen,
} from "@/lib/nativeBridge";
import { buildZeroPhiHceHandoffNote } from "@/components/MobilePatientHandoffSheet";
import type { AgreedActionPlan, AgreedDrugPosology } from "@/lib/types";

describe("v2.47.0 Capacitor Native Bridge & Mobile Box Handoff", () => {
  it("extracts #hash cleanly from trusted drugsconcomitant.com Universal Links & pascal:// schemes and rejects foreign hosts", () => {
    expect(extractSafeHashFromDeepLink("https://drugsconcomitant.com/#case=abc123")).toBe("#case=abc123");
    expect(extractSafeHashFromDeepLink("https://www.drugsconcomitant.com/#pascal_key=PASCAL-PRO.xyz")).toBe(
      "#pascal_key=PASCAL-PRO.xyz",
    );
    expect(extractSafeHashFromDeepLink("pascal://open#case=xyz999")).toBe("#case=xyz999");
    expect(extractSafeHashFromDeepLink("#case=barehash")).toBe("#case=barehash");
    // Security: foreign hosts MUST be rejected
    expect(extractSafeHashFromDeepLink("https://evil-phishing.example/#case=spoof")).toBeNull();
    expect(extractSafeHashFromDeepLink("javascript:alert(1)#case=xss")).toBeNull();
    expect(extractSafeHashFromDeepLink("https://drugsconcomitant.com/")).toBeNull();
  });

  it("reports web runtime safely when window.Capacitor is absent", () => {
    const info = getNativeRuntimeInfo();
    expect(info.isCapacitorRuntime).toBe(false);
    expect(info.platform).toBe("web");
    expect(info.hasAppPlugin).toBe(false);
  });

  it("subscribes cleanly to Capacitor App.appUrlOpen + cold-start getLaunchUrl and saves to Keychain when mocked", async () => {
    const received: string[] = [];
    const listenerRef: { cb?: (ev: Record<string, unknown>) => void } = {};
    const setSpy = vi.fn().mockResolvedValue({ value: true });

    const g = globalThis as unknown as { window?: { Capacitor?: unknown } };
    const hadWindow = Object.prototype.hasOwnProperty.call(g, "window");
    const origWindow = g.window;
    g.window = {
      Capacitor: {
        isNativePlatform: () => true,
        getPlatform: () => "ios",
        Plugins: {
          App: {
            getLaunchUrl: async () => ({ url: "https://drugsconcomitant.com/#case=coldstart" }),
            addListener: (_name: string, cb: (ev: Record<string, unknown>) => void) => {
              listenerRef.cb = cb;
              return { remove: () => undefined };
            },
          },
          SecureStoragePlugin: {
            set: setSpy,
          },
        },
      },
    };

    try {
      expect(getNativeRuntimeInfo()).toMatchObject({
        isCapacitorRuntime: true,
        platform: "ios",
        hasAppPlugin: true,
        hasSecureStorage: true,
      });

      const unsub = subscribeNativeAppUrlOpen((h) => received.push(h));
      await Promise.resolve();
      expect(received).toContain("#case=coldstart");

      listenerRef.cb?.({ url: "pascal://open#pascal_dx=eyJ0ZXN0IjoxfQ" });
      listenerRef.cb?.({ url: "https://evil.example/#case=blocked" });
      expect(received).toContain("#pascal_dx=eyJ0ZXN0IjoxfQ");
      expect(received).not.toContain("#case=blocked");
      unsub();

      const backend = await saveSecureNativeItem("pascal_pro_license_v1", '{"token":"x"}');
      expect(backend).toBe("keychain");
      expect(setSpy).toHaveBeenCalledWith({ key: "pascal_pro_license_v1", value: '{"token":"x"}' });
    } finally {
      if (hadWindow) {
        g.window = origWindow;
      } else {
        delete g.window;
      }
    }
  });

  it("builds a clean 0 % PHI HCE clinical handoff note summarizing decisions, posologies & labs", () => {
    const plan: AgreedActionPlan = {
      created_date_iso: "2026-12-25",
      clinician_note_es: "",
      decisions: [
        {
          option_id: "opt_mbe_deprescribe_otc:phenylephrine",
          action_type: "pause_temporary",
          target_drug_es: "Fenilefrina",
          label_es: "Retirar Fenilefrina presora y usar lavado salino",
          resume_days: null,
          evidence_basis_es: "ESC HTA 2024",
          evidence_kind: "mechanism_function",
        },
      ],
      posologies: [],
      follow_up_labs: ["Control domiciliario de presión arterial"],
    };
    const pos: AgreedDrugPosology[] = [
      {
        drug_inn_en: "phenylephrine",
        drug_display_es: "Fenilefrina",
        status: "stop",
        dose_value: null,
        dose_unit: "mg",
        frequency_code: "prn",
        duration_days: null,
        conc_mg: null,
        conc_ml: null,
        weekly_day: null,
        resume_days: null,
        timing_note_es: "Sin descongestionante presor",
      },
    ];
    const note = buildZeroPhiHceHandoffNote(plan, pos);
    expect(note).toContain("0 % PHI");
    expect(note).toContain("Retirar Fenilefrina presora");
    expect(note).toContain("[SUSPENDER] Fenilefrina");
    expect(note).toContain("Control domiciliario de presión arterial");
  });
});
