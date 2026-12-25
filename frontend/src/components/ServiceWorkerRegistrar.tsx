"use client";

import { useEffect } from "react";
import { IS_NATIVE_SHELL } from "@/lib/brand";
import { getNativeRuntimeInfo } from "@/lib/nativeBridge";

/**
 * Registers the offline-ready App-Shell Service Worker safely on Web/PWA without ever
 * force-reloading an active clinical session, and cleanly skips SW registration inside
 * Capacitor iOS/Android native shells (prevents stale Android WebView `https://localhost` caches).
 */
export function ServiceWorkerRegistrar() {
  useEffect(() => {
    if (IS_NATIVE_SHELL || getNativeRuntimeInfo().isCapacitorRuntime) return;
    if (typeof window === "undefined" || !("serviceWorker" in navigator)) return;

    let activeRegistration: ServiceWorkerRegistration | null = null;

    const onVisibilityChange = () => {
      if (document.visibilityState === "visible" && activeRegistration) {
        void activeRegistration.update().catch(() => undefined);
      }
    };

    const register = () => {
      navigator.serviceWorker
        .register("/sw.js", { scope: "/", updateViaCache: "none" })
        .then((reg) => {
          activeRegistration = reg;
          void reg.update().catch(() => undefined);
        })
        .catch(() => {
          // Ignore registration errors in private browsing or non-HTTPS dev views
        });
    };

    document.addEventListener("visibilitychange", onVisibilityChange);

    if (document.readyState === "complete") {
      register();
    } else {
      window.addEventListener("load", register, { once: true });
    }

    return () => {
      document.removeEventListener("visibilitychange", onVisibilityChange);
      window.removeEventListener("load", register);
    };
  }, []);

  return null;
}
