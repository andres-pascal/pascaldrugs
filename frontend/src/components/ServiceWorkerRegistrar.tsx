"use client";

import { useEffect } from "react";

export function ServiceWorkerRegistrar() {
  useEffect(() => {
    if (typeof window === "undefined" || !("serviceWorker" in navigator)) return;

    let activeRegistration: ServiceWorkerRegistration | null = null;
    let refreshing = false;
    const hadController = Boolean(navigator.serviceWorker.controller);

    const onControllerChange = () => {
      // Only reload when an existing SW controller was replaced by a newer deploy (never on first install!)
      if (!hadController || refreshing) return;
      refreshing = true;
      window.location.reload();
    };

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

    navigator.serviceWorker.addEventListener("controllerchange", onControllerChange);
    document.addEventListener("visibilitychange", onVisibilityChange);

    if (document.readyState === "complete") {
      register();
    } else {
      window.addEventListener("load", register, { once: true });
    }

    return () => {
      navigator.serviceWorker.removeEventListener("controllerchange", onControllerChange);
      document.removeEventListener("visibilitychange", onVisibilityChange);
      window.removeEventListener("load", register);
    };
  }, []);

  return null;
}
