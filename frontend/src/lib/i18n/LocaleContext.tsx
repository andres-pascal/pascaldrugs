"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { enDictionary } from "./dictionaries/en";
import { esDictionary } from "./dictionaries/es";
import { ptDictionary } from "./dictionaries/pt";
import {
  LOCALE_META,
  SUPPORTED_LOCALES,
  type SupportedLocale,
  type UiDictionary,
} from "./types";

const LOCALE_STORAGE_KEY = "pascal_locale_v2";

const DICTIONARIES: Record<SupportedLocale, UiDictionary> = {
  es: esDictionary,
  en: enDictionary,
  pt: ptDictionary,
};

export function normalizeLocale(raw: string | null | undefined): SupportedLocale | null {
  if (!raw) return null;
  const base = raw.trim().toLowerCase().replace("_", "-").split("-")[0];
  if (base === "es" || base === "en" || base === "pt") {
    return base;
  }
  return null;
}

function detectInitialLocale(): SupportedLocale {
  if (typeof window === "undefined") return "es";
  try {
    const urlLang = normalizeLocale(new URLSearchParams(window.location.search).get("lang"));
    if (urlLang) return urlLang;
  } catch {
    // ignore URL parse errors
  }
  try {
    const saved = normalizeLocale(window.localStorage.getItem(LOCALE_STORAGE_KEY));
    if (saved) return saved;
  } catch {
    // ignore restricted storage
  }
  try {
    const langs = navigator.languages?.length ? navigator.languages : [navigator.language];
    for (const candidate of langs) {
      const parsed = normalizeLocale(candidate);
      if (parsed) return parsed;
    }
  } catch {
    // ignore navigator access errors
  }
  return "es";
}

interface LocaleContextValue {
  locale: SupportedLocale;
  setLocale: (next: SupportedLocale) => void;
  t: UiDictionary;
  meta: (typeof LOCALE_META)[SupportedLocale];
  supportedLocales: readonly SupportedLocale[];
}

const LocaleContext = createContext<LocaleContextValue>({
  locale: "es",
  setLocale: () => {},
  t: esDictionary,
  meta: LOCALE_META.es,
  supportedLocales: SUPPORTED_LOCALES,
});

export function LocaleProvider({ children }: { children: React.ReactNode }) {
  const [locale, setLocaleState] = useState<SupportedLocale>("es");

  useEffect(() => {
    const detected = detectInitialLocale();
    setLocaleState(detected);
    if (typeof document !== "undefined") {
      document.documentElement.lang = detected;
    }
  }, []);

  const setLocale = useCallback((next: SupportedLocale) => {
    setLocaleState(next);
    if (typeof document !== "undefined") {
      document.documentElement.lang = next;
    }
    try {
      window.localStorage.setItem(LOCALE_STORAGE_KEY, next);
    } catch {
      // ignore storage errors
    }
  }, []);

  const value = useMemo<LocaleContextValue>(
    () => ({
      locale,
      setLocale,
      t: DICTIONARIES[locale],
      meta: LOCALE_META[locale],
      supportedLocales: SUPPORTED_LOCALES,
    }),
    [locale, setLocale],
  );

  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>;
}

export function useLocale(): LocaleContextValue {
  return useContext(LocaleContext);
}
