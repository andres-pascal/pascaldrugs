"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { IS_NATIVE_SHELL } from "@/lib/brand";
import { getNativeRuntimeInfo } from "@/lib/nativeBridge";

/**
 * Client-only Capacitor Native Shell lifecycle initializer (Phase 1 · v2.58.0 · 0 % PHI).
 * - Hides the native SplashScreen smoothly once React hydrates.
 * - Configures StatusBar edge-to-edge appearance cleanly without overlapping content.
 * - Routes incoming iOS Universal Links / Android App Links (`#case=`, `#pascal_dx_orders=`,
 *   `/rapido`, `/guias`) strictly in-device without leaking fragments to any server.
 * - Wires Android hardware back button safely.
 */
export function NativeShellInitializer() {
  const router = useRouter();

  useEffect(() => {
    const runtime = getNativeRuntimeInfo();
    if (!IS_NATIVE_SHELL && !runtime.isCapacitorRuntime) return;

    let removeUrlListener: (() => void) | null = null;
    let removeBackListener: (() => void) | null = null;

    const init = async () => {
      try {
        const [{ SplashScreen }, { StatusBar, Style }, { App }] = await Promise.all([
          import("@capacitor/splash-screen"),
          import("@capacitor/status-bar"),
          import("@capacitor/app"),
        ]);

        // StatusBar: keep readable dark icons on light header (Android edge-to-edge safe)
        try {
          await StatusBar.setStyle({ style: Style.Light });
          if (runtime.platform === "android") {
            await StatusBar.setOverlaysWebView({ overlay: false });
            await StatusBar.setBackgroundColor({ color: "#0f766e" });
          }
        } catch {
          // Non-fatal on web preview
        }

        // Smoothly dismiss native splash screen
        try {
          await SplashScreen.hide();
        } catch {
          // Ignore when running outside native shell
        }

        // Universal Links & Android App Links handler (zero-PHI hash fragments stay local!)
        try {
          const urlHandle = await App.addListener("appUrlOpen", (event) => {
            if (!event?.url) return;
            try {
              const parsed = new URL(event.url);
              const targetPath =
                parsed.protocol === "pascal:"
                  ? "/"
                  : parsed.pathname && parsed.pathname !== "/"
                    ? parsed.pathname
                    : "/";
              const hashPart = parsed.hash || "";
              if (targetPath === "/" && hashPart) {
                window.location.hash = hashPart;
                router.push(`/${hashPart}`);
              } else {
                router.push(`${targetPath}${hashPart}`);
              }
            } catch {
              // Ignore malformed URLs safely
            }
          });
          removeUrlListener = () => void urlHandle.remove();
        } catch {
          // Ignore outside native shell
        }

        // Hardware back button on Android: step back in browser history or minimize cleanly
        if (runtime.platform === "android") {
          try {
            const backHandle = await App.addListener("backButton", ({ canGoBack }) => {
              if (canGoBack) {
                window.history.back();
              } else {
                void App.minimizeApp();
              }
            });
            removeBackListener = () => void backHandle.remove();
          } catch {
            // Ignore
          }
        }
      } catch {
        // Capacitor native plugins unavailable in browser context
      }
    };

    void init();

    return () => {
      if (removeUrlListener) removeUrlListener();
      if (removeBackListener) removeBackListener();
    };
  }, [router]);

  return null;
}
