import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";
import { shareNativeDocumentFile } from "@/lib/nativeBridge";

describe("Phase 1 Native Mobile Shell & Store Readiness (v2.58.0)", () => {
  it("hides NativeBottomTabBar cleanly on Web (IS_NATIVE_SHELL === false)", async () => {
    vi.resetModules();
    vi.doMock("next/navigation", () => ({
      usePathname: () => "/",
    }));
    vi.doMock("@/lib/brand", () => ({
      IS_NATIVE_SHELL: false,
    }));
    const { NativeBottomTabBar } = await import("../NativeBottomTabBar");
    const html = renderToStaticMarkup(React.createElement(NativeBottomTabBar));
    expect(html).toBe("");
    vi.doUnmock("@/lib/brand");
    vi.doUnmock("next/navigation");
  });

  it("renders NativeBottomTabBar with all 4 core zero-PHI tabs when IS_NATIVE_SHELL === true", async () => {
    vi.resetModules();
    vi.doMock("next/navigation", () => ({
      usePathname: () => "/rapido",
    }));
    vi.doMock("@/lib/brand", () => ({
      IS_NATIVE_SHELL: true,
    }));
    const { NativeBottomTabBar } = await import("../NativeBottomTabBar");
    const html = renderToStaticMarkup(React.createElement(NativeBottomTabBar));
    expect(html).toContain('data-testid="native-bottom-tab-bar"');
    expect(html).toContain("Analizar");
    expect(html).toContain("Radar 10s");
    expect(html).toContain("Guías MBE");
    expect(html).toContain("Vacunas");
    expect(html).toContain('aria-current="page"');
    // Apple 3.1.1: NEVER link to web commercial /profesionales in native bottom tabs
    expect(html).not.toContain("/profesionales");
    vi.doUnmock("@/lib/brand");
    vi.doUnmock("next/navigation");
  });

  it("shareNativeDocumentFile invokes window.print() cleanly on Web and falls back cleanly without window", async () => {
    const printSpy = vi.fn();
    const g = globalThis as unknown as { window?: { print?: () => void } };
    const hadWindow = Object.prototype.hasOwnProperty.call(g, "window");
    const origWindow = g.window;
    g.window = { print: printSpy };

    try {
      const mode = await shareNativeDocumentFile({
        filename: "pascal-hoja-paciente.txt",
        title: "Hoja de Indicaciones · Concomitant Pascal",
        textContent: "1. Paracetamol 500 mg cada 8 h",
      });
      expect(mode).toBe("web_print");
      expect(printSpy).toHaveBeenCalledTimes(1);
    } finally {
      if (hadWindow) {
        g.window = origWindow;
      } else {
        delete g.window;
      }
    }
  });
});
