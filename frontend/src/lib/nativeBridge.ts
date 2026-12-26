/**
 * Capacitor Native Runtime Bridge (v2.47.0 · iOS & Android · 100 % Zero-Dependency Web Safe · 0 % PHI).
 *
 * Bridges web/PWA code cleanly with native Capacitor plugins when running inside the iOS/Android
 * native shell (`window.Capacitor`), while degrading gracefully with zero runtime errors on desktop/web:
 * - Deep Links (Apple Universal Links & Android App Links): captures `#case=`, `#pascal_dx=`, and
 *   `#pascal_key=` fragments purely on-device (`App.addListener("appUrlOpen")` + cold-start `getLaunchUrl()`).
 * - Secure Keychain / Keystore storage for Ed25519 licenses (`SecureStoragePlugin` -> `Preferences` -> `localStorage`).
 * - Hospital background auto-lock (`HOSPITAL_AUTO_LOCK_MS = 15 min`) via `App.addListener("appStateChange")`.
 * - Native Share sheet (`Share.share`), subtle Haptics (`Haptics.impact`), and Android 12+ exact-alarm check.
 */

import { IS_NATIVE_SHELL } from "./brand";

export type NativePlatformKind = "ios" | "android" | "web";

export const HOSPITAL_AUTO_LOCK_MS = 15 * 60 * 1000; // 15 minutes in background

export interface NativeRuntimeInfo {
  isNativeShellBuild: boolean;
  isCapacitorRuntime: boolean;
  platform: NativePlatformKind;
  hasLocalNotifications: boolean;
  hasAppPlugin: boolean;
  hasSecureStorage: boolean;
  hasPreferences: boolean;
  hasSharePlugin: boolean;
  hasHaptics: boolean;
}

interface CapacitorPluginHandle {
  [key: string]: unknown;
}

interface CapacitorGlobalLike {
  isNativePlatform?: () => boolean;
  getPlatform?: () => string;
  Plugins?: {
    App?: {
      addListener?: (
        eventName: string,
        listenerFunc: (event: Record<string, unknown>) => void,
      ) => Promise<{ remove: () => Promise<void> }> | { remove: () => void };
      getLaunchUrl?: () => Promise<{ url?: string } | undefined>;
    };
    LocalNotifications?: {
      checkExactNotificationSetting?: () => Promise<{ exact_alarm?: string }>;
      changeExactNotificationSetting?: () => Promise<{ exact_alarm?: string }>;
    };
    SecureStoragePlugin?: {
      get?: (opts: { key: string }) => Promise<{ value: string }>;
      set?: (opts: { key: string; value: string }) => Promise<{ value: boolean }>;
      remove?: (opts: { key: string }) => Promise<{ value: boolean }>;
    };
    Preferences?: {
      get?: (opts: { key: string }) => Promise<{ value: string | null }>;
      set?: (opts: { key: string; value: string }) => Promise<void>;
      remove?: (opts: { key: string }) => Promise<void>;
    };
    Share?: {
      share?: (opts: { title?: string; text?: string; url?: string; dialogTitle?: string }) => Promise<unknown>;
    };
    Haptics?: {
      impact?: (opts: { style: "LIGHT" | "MEDIUM" | "HEAVY" }) => Promise<void>;
    };
    [key: string]: CapacitorPluginHandle | undefined;
  };
}

function getCapacitorGlobal(): CapacitorGlobalLike | null {
  if (typeof window === "undefined") return null;
  const cap = (window as unknown as { Capacitor?: CapacitorGlobalLike }).Capacitor;
  return cap || null;
}

export function getNativeRuntimeInfo(): NativeRuntimeInfo {
  const cap = getCapacitorGlobal();
  const isCapacitorRuntime = Boolean(cap?.isNativePlatform?.());
  const rawPlatform = (cap?.getPlatform?.() || "").toLowerCase();
  const platform: NativePlatformKind =
    rawPlatform === "ios" ? "ios" : rawPlatform === "android" ? "android" : "web";
  const plugins = cap?.Plugins || {};
  return {
    isNativeShellBuild: IS_NATIVE_SHELL,
    isCapacitorRuntime,
    platform,
    hasLocalNotifications: Boolean(plugins.LocalNotifications),
    hasAppPlugin: Boolean(plugins.App),
    hasSecureStorage: Boolean(plugins.SecureStoragePlugin),
    hasPreferences: Boolean(plugins.Preferences),
    hasSharePlugin: Boolean(plugins.Share),
    hasHaptics: Boolean(plugins.Haptics),
  };
}

/**
 * Safely extract a `#hash` payload from any Universal Link, App Link, or custom scheme URL
 * (`https://drugsconcomitant.com/#case=...`, `pascal://open#case=...`, `#pascal_key=...`).
 * Strictly rejects foreign hosts so malicious third-party domains cannot spoof deep links.
 */
export function extractSafeHashFromDeepLink(rawUrl: string | null | undefined): string | null {
  const trimmed = (rawUrl || "").trim();
  if (!trimmed) return null;

  // Bare hash string
  if (trimmed.startsWith("#")) {
    return trimmed.length > 1 ? trimmed : null;
  }

  try {
    const parsed = new URL(trimmed);
    const proto = parsed.protocol.toLowerCase();
    if (proto === "pascal:") {
      return parsed.hash && parsed.hash.length > 1 ? parsed.hash : null;
    }
    if (proto === "https:" || proto === "http:") {
      const host = parsed.hostname.toLowerCase();
      const allowedHost =
        host === "drugsconcomitant.com" ||
        host === "www.drugsconcomitant.com" ||
        host === "localhost";
      if (!allowedHost) return null;
      return parsed.hash && parsed.hash.length > 1 ? parsed.hash : null;
    }
    return null;
  } catch {
    return null;
  }
}

/**
 * Subscribe to native Capacitor Universal Link / App Link events AND check cold-start `getLaunchUrl()`.
 * Returns a clean unsubscribe callback (no-op on web).
 */
export function subscribeNativeAppUrlOpen(
  onHashFragment: (hashFragment: string) => void,
): () => void {
  const cap = getCapacitorGlobal();
  const appPlugin = cap?.Plugins?.App;
  if (!appPlugin) return () => undefined;

  let active = true;
  let cleanupHandle: (() => void) | null = null;

  const dispatchIfSafe = (url?: string | null) => {
    if (!active || !url) return;
    const hash = extractSafeHashFromDeepLink(url);
    if (hash) {
      onHashFragment(hash);
    }
  };

  if (appPlugin.getLaunchUrl) {
    void appPlugin
      .getLaunchUrl()
      .then((res) => dispatchIfSafe(res?.url))
      .catch(() => undefined);
  }

  if (appPlugin.addListener) {
    try {
      const maybePromise = appPlugin.addListener("appUrlOpen", (event) => {
        dispatchIfSafe(typeof event?.url === "string" ? event.url : null);
      });
      if (maybePromise && typeof (maybePromise as Promise<{ remove: () => Promise<void> }>).then === "function") {
        void (maybePromise as Promise<{ remove: () => Promise<void> }>)
          .then((h) => {
            cleanupHandle = () => {
              void h.remove().catch(() => undefined);
            };
          })
          .catch(() => undefined);
      } else if (maybePromise && typeof (maybePromise as { remove?: () => void }).remove === "function") {
        cleanupHandle = () => (maybePromise as { remove: () => void }).remove();
      }
    } catch {
      // Ignore if native listener is unavailable
    }
  }

  return () => {
    active = false;
    cleanupHandle?.();
  };
}

/**
 * Subscribe to native background/foreground transitions to enforce Hospital Mode auto-lock
 * after `lockAfterMs` milliseconds away from the screen (zero PHI persists unguarded on shared tablets).
 */
export function subscribeHospitalBackgroundAutoLock(params: {
  isHospitalActive: () => boolean;
  onAutoLock: () => void;
  lockAfterMs?: number;
}): () => void {
  const cap = getCapacitorGlobal();
  const appPlugin = cap?.Plugins?.App;
  const threshold = params.lockAfterMs ?? HOSPITAL_AUTO_LOCK_MS;
  let backgroundedAtMs: number | null = null;

  const handleState = (isActive: boolean) => {
    if (!isActive) {
      if (params.isHospitalActive()) {
        backgroundedAtMs = Date.now();
      }
      return;
    }
    if (backgroundedAtMs !== null && params.isHospitalActive()) {
      const elapsed = Date.now() - backgroundedAtMs;
      backgroundedAtMs = null;
      if (elapsed >= threshold) {
        params.onAutoLock();
      }
    } else {
      backgroundedAtMs = null;
    }
  };

  let nativeCleanup: (() => void) | null = null;
  if (appPlugin?.addListener) {
    try {
      const maybePromise = appPlugin.addListener("appStateChange", (event) => {
        handleState(Boolean(event?.isActive));
      });
      if (maybePromise && typeof (maybePromise as Promise<{ remove: () => Promise<void> }>).then === "function") {
        void (maybePromise as Promise<{ remove: () => Promise<void> }>)
          .then((h) => {
            nativeCleanup = () => {
              void h.remove().catch(() => undefined);
            };
          })
          .catch(() => undefined);
      }
    } catch {
      // Ignore
    }
  }

  const onVisibility = () => {
    if (typeof document !== "undefined") {
      handleState(document.visibilityState === "visible");
    }
  };
  if (typeof document !== "undefined") {
    document.addEventListener("visibilitychange", onVisibility);
  }

  return () => {
    nativeCleanup?.();
    if (typeof document !== "undefined") {
      document.removeEventListener("visibilitychange", onVisibility);
    }
  };
}

/** Persist a small non-PHI secret (e.g. Ed25519 license JSON) into iOS Keychain / Android Keystore when available. */
export async function saveSecureNativeItem(key: string, value: string): Promise<"keychain" | "preferences" | "web"> {
  const cap = getCapacitorGlobal();
  if (cap?.Plugins?.SecureStoragePlugin?.set) {
    try {
      await cap.Plugins.SecureStoragePlugin.set({ key, value });
      return "keychain";
    } catch {
      // Fall through to Preferences
    }
  }
  if (cap?.Plugins?.Preferences?.set) {
    try {
      await cap.Plugins.Preferences.set({ key, value });
      return "preferences";
    } catch {
      // Fall through to web
    }
  }
  return "web";
}

export async function readSecureNativeItem(key: string): Promise<string | null> {
  const cap = getCapacitorGlobal();
  if (cap?.Plugins?.SecureStoragePlugin?.get) {
    try {
      const res = await cap.Plugins.SecureStoragePlugin.get({ key });
      if (res?.value) return res.value;
    } catch {
      // Missing key throws in SecureStoragePlugin; fall through
    }
  }
  if (cap?.Plugins?.Preferences?.get) {
    try {
      const res = await cap.Plugins.Preferences.get({ key });
      if (res?.value) return res.value;
    } catch {
      // Ignore
    }
  }
  return null;
}

export async function removeSecureNativeItem(key: string): Promise<void> {
  const cap = getCapacitorGlobal();
  if (cap?.Plugins?.SecureStoragePlugin?.remove) {
    try {
      await cap.Plugins.SecureStoragePlugin.remove({ key });
    } catch {
      // Ignore
    }
  }
  if (cap?.Plugins?.Preferences?.remove) {
    try {
      await cap.Plugins.Preferences.remove({ key });
    } catch {
      // Ignore
    }
  }
}

/** Share via Capacitor native share sheet -> Web Share API -> Clipboard fallback. */
export async function triggerNativeShare(opts: {
  title: string;
  text: string;
  url?: string;
}): Promise<"capacitor" | "web_share" | "clipboard" | "unavailable"> {
  const cap = getCapacitorGlobal();
  if (cap?.Plugins?.Share?.share) {
    try {
      await cap.Plugins.Share.share({
        title: opts.title,
        text: opts.text,
        url: opts.url,
        dialogTitle: opts.title,
      });
      return "capacitor";
    } catch {
      // User dismissed or plugin unavailable; fall through
    }
  }
  if (typeof navigator !== "undefined" && typeof navigator.share === "function") {
    try {
      await navigator.share({ title: opts.title, text: opts.text, url: opts.url });
      return "web_share";
    } catch {
      // Fall through to clipboard
    }
  }
  if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(opts.url ? `${opts.text}\n${opts.url}` : opts.text);
      return "clipboard";
    } catch {
      return "unavailable";
    }
  }
  return "unavailable";
}

export async function triggerNativeHaptic(style: "LIGHT" | "MEDIUM" | "HEAVY" = "LIGHT"): Promise<void> {
  const cap = getCapacitorGlobal();
  if (cap?.Plugins?.Haptics?.impact) {
    try {
      await cap.Plugins.Haptics.impact({ style });
      return;
    } catch {
      // Ignore
    }
  }
  if (typeof navigator !== "undefined" && typeof navigator.vibrate === "function") {
    try {
      navigator.vibrate(style === "HEAVY" ? 45 : style === "MEDIUM" ? 25 : 12);
    } catch {
      // Ignore
    }
  }
}

/** Check Android 12+ exact-alarm readiness cleanly (only uses Google Play compliant `SCHEDULE_EXACT_ALARM`). */
export async function checkNativeAlarmExactCapability(): Promise<"granted" | "needs_settings" | "not_applicable"> {
  const info = getNativeRuntimeInfo();
  if (!info.isCapacitorRuntime || info.platform !== "android") {
    return "not_applicable";
  }
  const cap = getCapacitorGlobal();
  const check = cap?.Plugins?.LocalNotifications?.checkExactNotificationSetting;
  if (!check) return "granted";
  try {
    const res = await check();
    return res?.exact_alarm === "granted" ? "granted" : "needs_settings";
  } catch {
    return "granted";
  }
}

/** Open Android system settings to enable exact medication alarms cleanly (no restricted permission). */
export async function openNativeAlarmExactSettings(): Promise<"granted" | "needs_settings" | "not_applicable"> {
  const info = getNativeRuntimeInfo();
  if (!info.isCapacitorRuntime || info.platform !== "android") {
    return "not_applicable";
  }
  const cap = getCapacitorGlobal();
  const change = cap?.Plugins?.LocalNotifications?.changeExactNotificationSetting;
  if (!change) return checkNativeAlarmExactCapability();
  try {
    const res = await change();
    return res?.exact_alarm === "granted" ? "granted" : "needs_settings";
  } catch {
    return checkNativeAlarmExactCapability();
  }
}

/**
 * Export & share a clinical summary or patient schedule file natively via Capacitor Filesystem + Share
 * (replaces dead `window.print()` calls inside iOS/Android WKWebView/WebView · 0 % PHI on servers).
 */
export async function shareNativeDocumentFile(opts: {
  filename: string;
  title: string;
  textContent: string;
}): Promise<"native_file_share" | "native_text_share" | "web_print" | "clipboard"> {
  const info = getNativeRuntimeInfo();
  if (info.isCapacitorRuntime) {
    try {
      const [{ Filesystem, Directory, Encoding }, { Share }] = await Promise.all([
        import("@capacitor/filesystem"),
        import("@capacitor/share"),
      ]);
      const safeName = opts.filename.replace(/[^a-zA-Z0-9._-]/g, "_").slice(0, 64) || "pascal_plan.txt";
      const written = await Filesystem.writeFile({
        path: safeName,
        data: opts.textContent,
        directory: Directory.Cache,
        encoding: Encoding.UTF8,
      });
      await Share.share({
        title: opts.title,
        text: opts.title,
        url: written.uri,
        dialogTitle: opts.title,
      });
      return "native_file_share";
    } catch {
      const res = await triggerNativeShare({ title: opts.title, text: opts.textContent });
      return res === "capacitor" || res === "web_share" ? "native_text_share" : "clipboard";
    }
  }
  if (typeof window !== "undefined" && typeof window.print === "function") {
    window.print();
    return "web_print";
  }
  await triggerNativeShare({ title: opts.title, text: opts.textContent });
  return "clipboard";
}
