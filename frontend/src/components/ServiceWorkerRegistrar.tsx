"use client";

import { useEffect } from "react";

/**
 * Registers the offline-ready App-Shell Service Worker safely without ever force-reloading
 * an active clinical session (preserves unsaved UCI Kardex, local labs in RAM, and Lane-2 PGx VCFs).
 * Updated shells take effect cleanly on the next navigation or manual reload.
 */
export function ServiceWorkerRegistrar() {
  useEffect(() => {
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
