"use client";

import Image from "next/image";
import Link from "next/link";
import { Award, BookOpenCheck, Building2, Compass, FolderHeart, Globe, HeartHandshake, Languages, Lock, Network, ShieldAlert, ShieldCheck, Stethoscope, Syringe, User } from "lucide-react";
import { IS_NATIVE_SHELL } from "@/lib/brand";
import { useLocale } from "@/lib/i18n/LocaleContext";
import type { SupportedLocale } from "@/lib/i18n/types";
import type { CountryOption, ViewMode } from "@/lib/types";

export interface HeaderProfileOption {
  id: string;
  label: string;
  medCount: number;
}

interface HeaderProps {
  viewMode: ViewMode;
  onViewModeChange: (mode: ViewMode) => void;
  isHospitalMode?: boolean;
  hospitalUnlocked?: boolean;
  onSelectHospitalMode?: () => void;
  countryIso2?: string;
  countries?: CountryOption[];
  onCountryChange?: (iso2: string) => void;
  countrySourceHint?: string | null;
  onOpenTour?: () => void;
  largeText?: boolean;
  onToggleLargeText?: () => void;
  onOpenEmergencyCard?: () => void;
  hasResults?: boolean;
  savedProfiles?: HeaderProfileOption[];
  activeProfileId?: string | null;
  onSelectProfile?: (profileId: string) => void;
}

export function Header({
  viewMode,
  onViewModeChange,
  isHospitalMode = false,
  hospitalUnlocked = false,
  onSelectHospitalMode,
  countryIso2,
  countries = [],
  onCountryChange,
  countrySourceHint,
  onOpenTour,
  largeText = false,
  onToggleLargeText,
  onOpenEmergencyCard,
  hasResults = false,
  savedProfiles = [],
  activeProfileId = null,
  onSelectProfile,
}: HeaderProps) {
  const { locale, setLocale, t, supportedLocales } = useLocale();
  return (
    <header className="no-print pt-safe sticky top-0 z-30 border-b border-slate-200/90 bg-white/95 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl flex-col gap-2 px-3 py-2 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between sm:gap-3 sm:px-6 sm:py-3">
        {/* Row 1 on mobile: Brand + Compact Utility Controls */}
        <div className="flex items-center justify-between gap-2 sm:justify-start">
          <div className="flex min-w-0 items-center gap-2 sm:gap-3">
            <div className="h-8 w-8 shrink-0 overflow-hidden rounded-full bg-[#F7F9F8] shadow-sm ring-2 ring-teal-700/25 sm:h-11 sm:w-11">
              <Image
                src="/pascal/pascal-welcome.jpg"
                alt="Pascal, compañero Fila Brasileiro negro"
                width={44}
                height={44}
                priority
                className="h-full w-full object-cover"
              />
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <span className="flex flex-col leading-none sm:hidden">
                  <span className="text-[8px] font-extrabold uppercase tracking-tight text-teal-700">
                    Concomitant
                  </span>
                  <span className="text-[14px] font-extrabold tracking-tight text-slate-900">
                    Pascal
                  </span>
                </span>
                <span className="hidden truncate text-lg font-bold tracking-tight text-slate-900 sm:inline">
                  Concomitant Pascal
                </span>
                <span
                  className={`hidden rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 lg:inline-block ${
                    viewMode === "professional" && isHospitalMode
                      ? "bg-indigo-50 text-indigo-950 ring-indigo-300"
                      : "bg-teal-50 text-teal-900 ring-teal-200"
                  }`}
                >
                  {viewMode === "professional"
                    ? isHospitalMode
                      ? t.header.pillHospital
                      : t.header.pillPro
                    : t.header.pillPatient}
                </span>
              </div>
              <p className="hidden text-xs text-slate-600 sm:block">
                {viewMode === "professional"
                  ? isHospitalMode
                    ? t.header.subtitleHospital
                    : t.header.subtitlePro
                  : t.header.subtitlePatient}
              </p>
            </div>
          </div>

          {/* Mobile-only compact utility cluster (guaranteed zero overlap with brand at 360–390px!) */}
          <div className="flex shrink-0 items-center gap-0.5 sm:hidden">
            <div className="relative inline-flex h-[32px] items-center justify-center rounded-lg border border-slate-200 bg-slate-50 px-1.5 text-[10px] font-extrabold uppercase text-slate-800">
              <span>{locale.toUpperCase()}</span>
              <span className="ml-0.5 text-[8px] text-slate-500" aria-hidden="true">▾</span>
              <label htmlFor="header-lang-select-mobile" className="sr-only">
                {t.header.langAriaLabel}
              </label>
              <select
                id="header-lang-select-mobile"
                value={locale}
                onChange={(e) => setLocale(e.target.value as SupportedLocale)}
                aria-label={t.header.langAriaLabel}
                className="absolute inset-0 h-full w-full cursor-pointer opacity-0"
              >
                {supportedLocales.map((code) => (
                  <option key={`mob-lang-${code}`} value={code}>
                    {code === "es" ? "ES" : `${code.toUpperCase()} (beta)`}
                  </option>
                ))}
              </select>
            </div>
            {countryIso2 && countries.length > 0 && onCountryChange && (
              <div className="relative inline-flex h-[32px] items-center gap-0.5 rounded-lg border border-teal-200 bg-teal-50/80 px-1.5 text-[10px] font-extrabold text-teal-950">
                <Globe className="h-3 w-3 shrink-0 text-teal-700" aria-hidden="true" />
                <span>{countryIso2}</span>
                <span className="text-[8px] text-teal-700" aria-hidden="true">▾</span>
                <label htmlFor="header-country-select-mobile" className="sr-only">
                  {t.header.countryLabel}
                </label>
                <select
                  id="header-country-select-mobile"
                  value={countryIso2}
                  onChange={(e) => onCountryChange(e.target.value)}
                  className="absolute inset-0 h-full w-full cursor-pointer opacity-0"
                >
                  {countries.map((c) => (
                    <option key={c.iso2} value={c.iso2}>
                      {c.iso2} · {c.name_es}
                    </option>
                  ))}
                </select>
              </div>
            )}
            {onToggleLargeText && (
              <button
                type="button"
                aria-pressed={largeText}
                onClick={onToggleLargeText}
                title={largeText ? t.header.largeTextReset : t.header.largeTextTitle}
                className={`inline-flex h-[32px] w-[30px] items-center justify-center rounded-lg border text-[10px] font-extrabold transition ${
                  largeText
                    ? "border-teal-700 bg-teal-800 text-white"
                    : "border-slate-200 bg-white text-slate-800 hover:bg-slate-50"
                }`}
              >
                A+
              </button>
            )}
            {hasResults && onOpenEmergencyCard && (
              <button
                type="button"
                onClick={onOpenEmergencyCard}
                title={t.header.emergencyCardTitle}
                aria-label={t.header.emergencyCardTitle}
                className="inline-flex h-[32px] w-[30px] items-center justify-center rounded-lg border border-rose-300 bg-rose-50 text-rose-800 hover:bg-rose-100"
              >
                <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            )}
            <Link
              href="/vacunas"
              title="Vacunas por edad, medicamentos, alergias y calendario local"
              aria-label="Vacunas"
              className="inline-flex h-[32px] w-[30px] items-center justify-center rounded-lg border border-teal-300 bg-teal-50 text-teal-800 shadow-2xs transition hover:bg-teal-100"
            >
              <Syringe className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
            {onOpenTour && (
              <button
                type="button"
                onClick={onOpenTour}
                title={t.header.tourTitle}
                aria-label={t.header.tourBtn}
                className="inline-flex h-[32px] w-[30px] items-center justify-center rounded-lg border border-slate-200 bg-white text-teal-900 shadow-2xs transition hover:border-teal-300 hover:bg-teal-50"
              >
                <Compass className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
              </button>
            )}
          </div>
        </div>

        {/* Row 2 on mobile (single 3-col grid!) / Right cluster on sm+ */}
        <div className="flex w-full min-w-0 items-center gap-2 sm:w-auto sm:flex-wrap sm:justify-end">
          {/* Desktop ES | EN | PT Language Switcher */}
          <div
            className="hidden items-center gap-0.5 rounded-xl border border-slate-200 bg-slate-50 p-0.5 sm:inline-flex"
            role="group"
            aria-label={t.header.langAriaLabel}
          >
            <Languages className="ml-1.5 h-3.5 w-3.5 text-slate-500" aria-hidden="true" />
            {supportedLocales.map((code) => {
              const active = locale === code;
              const isBeta = code !== "es";
              return (
                <button
                  key={`desk-lang-${code}`}
                  type="button"
                  aria-pressed={active}
                  title={
                    isBeta
                      ? `${code.toUpperCase()} (beta · traducción en evolución)`
                      : "Español (idioma principal 100 % curado)"
                  }
                  onClick={() => setLocale(code)}
                  className={`rounded-lg px-2 py-1 text-[11px] font-extrabold uppercase transition ${
                    active
                      ? "bg-teal-800 text-white shadow-2xs"
                      : "text-slate-700 hover:bg-white hover:text-teal-950"
                  }`}
                >
                  {code}
                  {isBeta && (
                    <span className={`ml-0.5 text-[8px] font-bold lowercase ${active ? "text-teal-100" : "text-slate-400"}`}>
                      β
                    </span>
                  )}
                </button>
              );
            })}
          </div>

          {countryIso2 && countries.length > 0 && onCountryChange && (
            <div
              className="hidden items-center gap-1.5 rounded-xl border border-teal-200 bg-teal-50/70 px-2.5 py-1.5 text-xs font-semibold text-teal-950 sm:inline-flex"
              title={
                countrySourceHint
                  ? `${t.header.countryLabel} (${countrySourceHint}). ${t.header.countryTooltip}`
                  : t.header.countryTooltip
              }
            >
              <Globe className="h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
              <label htmlFor="header-country-select" className="sr-only">
                {t.header.countryLabel}
              </label>
              <select
                id="header-country-select"
                value={countryIso2}
                onChange={(e) => onCountryChange(e.target.value)}
                className="cursor-pointer bg-transparent pr-1 text-xs font-semibold text-teal-950 focus:outline-none"
              >
                {countries.map((c) => (
                  <option key={c.iso2} value={c.iso2}>
                    {c.name_es} ({c.iso2})
                  </option>
                ))}
              </select>
            </div>
          )}

          <div
            className={`grid w-full ${onSelectHospitalMode ? "grid-cols-4" : "grid-cols-3"} gap-1 rounded-xl border border-slate-300 bg-slate-100 p-1 sm:inline-flex sm:w-auto`}
            role="group"
            aria-label={t.header.lensesAriaLabel}
          >
            <button
              type="button"
              aria-pressed={viewMode === "patient"}
              onClick={() => onViewModeChange("patient")}
              className={`flex min-h-[38px] items-center justify-center gap-1 rounded-lg px-1.5 py-1.5 text-[11px] font-semibold transition-all sm:min-h-[34px] sm:gap-1.5 sm:px-3 sm:text-xs ${
                viewMode === "patient"
                  ? "bg-white text-teal-950 shadow-sm ring-1 ring-slate-300"
                  : "text-slate-700 hover:text-slate-950"
              }`}
            >
              <User className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span className="truncate">{t.header.lensPatient}</span>
            </button>
            <button
              type="button"
              aria-pressed={viewMode === "caregiver"}
              onClick={() => onViewModeChange("caregiver")}
              className={`flex min-h-[38px] items-center justify-center gap-1 rounded-lg px-1.5 py-1.5 text-[11px] font-semibold transition-all sm:min-h-[34px] sm:gap-1.5 sm:px-3 sm:text-xs ${
                viewMode === "caregiver"
                  ? "bg-amber-700 text-white shadow-sm"
                  : "text-slate-700 hover:text-slate-950"
              }`}
            >
              <HeartHandshake className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span className="truncate">{t.header.lensCaregiver}</span>
            </button>
            <button
              type="button"
              aria-pressed={viewMode === "professional" && !isHospitalMode}
              onClick={() => onViewModeChange("professional")}
              className={`flex min-h-[38px] items-center justify-center gap-1 rounded-lg px-1.5 py-1.5 text-[11px] font-semibold transition-all sm:min-h-[34px] sm:gap-1.5 sm:px-3 sm:text-xs ${
                viewMode === "professional" && !isHospitalMode
                  ? "bg-teal-800 text-white shadow-sm"
                  : "text-slate-700 hover:text-slate-950"
              }`}
            >
              <Stethoscope className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span className="truncate">{t.header.lensPro}</span>
            </button>
            {!IS_NATIVE_SHELL && onSelectHospitalMode && (
              <button
                type="button"
                aria-pressed={viewMode === "professional" && isHospitalMode}
                onClick={onSelectHospitalMode}
                title={
                  hospitalUnlocked
                    ? t.header.subtitleHospital
                    : "Módulo Hospitalario bloqueado temporalmente (requiere contraseña)"
                }
                className={`flex min-h-[38px] items-center justify-center gap-1 rounded-lg px-1.5 py-1.5 text-[11px] font-semibold transition-all sm:min-h-[34px] sm:gap-1.5 sm:px-3 sm:text-xs ${
                  viewMode === "professional" && isHospitalMode
                    ? "bg-indigo-800 text-white shadow-sm"
                    : hospitalUnlocked
                      ? "text-slate-700 hover:text-indigo-950"
                      : "text-slate-600 hover:text-indigo-950"
                }`}
              >
                {hospitalUnlocked ? (
                  <Building2 className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                ) : (
                  <Lock className="h-3.5 w-3.5 shrink-0 text-indigo-700" aria-hidden="true" />
                )}
                <span className="truncate">{t.header.lensHospital}</span>
              </button>
            )}
          </div>

          {savedProfiles.length > 0 && onSelectProfile && (
            <div className="inline-flex items-center gap-1.5 rounded-xl border border-amber-200 bg-amber-50/80 px-2 py-1 text-xs font-semibold text-amber-950 sm:px-2.5 sm:py-1.5">
              <FolderHeart className="h-3.5 w-3.5 shrink-0 text-amber-700" aria-hidden="true" />
              <label htmlFor="header-profile-select" className="sr-only">
                Botiquín familiar
              </label>
              <select
                id="header-profile-select"
                value={activeProfileId || ""}
                onChange={(e) => {
                  if (e.target.value) onSelectProfile(e.target.value);
                }}
                className="max-w-[130px] cursor-pointer truncate bg-transparent pr-1 text-xs font-bold text-amber-950 focus:outline-none"
              >
                {!activeProfileId && <option value="">Mis botiquines ({savedProfiles.length})</option>}
                {savedProfiles.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.label} ({p.medCount})
                  </option>
                ))}
              </select>
            </div>
          )}

          {onToggleLargeText && (
            <button
              type="button"
              aria-pressed={largeText}
              onClick={onToggleLargeText}
              title={largeText ? t.header.largeTextReset : t.header.largeTextTitle}
              className={`hidden items-center justify-center rounded-xl border px-2.5 py-1.5 text-xs font-extrabold transition sm:inline-flex ${
                largeText
                  ? "border-teal-700 bg-teal-800 text-white"
                  : "border-slate-200 bg-white text-slate-800 hover:border-teal-300 hover:bg-teal-50"
              }`}
            >
              A+
            </button>
          )}

          {hasResults && onOpenEmergencyCard && (
            <button
              type="button"
              onClick={onOpenEmergencyCard}
              title={t.header.emergencyCardTitle}
              className="hidden items-center gap-1 rounded-xl border border-rose-300 bg-rose-50 px-2.5 py-1.5 text-xs font-bold text-rose-900 transition hover:bg-rose-100 sm:inline-flex"
            >
              <ShieldAlert className="h-3.5 w-3.5 text-rose-700" aria-hidden="true" />
              {t.header.emergencyBtn}
            </button>
          )}

          <Link
            href="/vacunas"
            title="Vacunas por edad, medicamentos activos, alergias y calendario local"
            className="hidden items-center gap-1 rounded-xl border border-teal-200 bg-teal-50/80 px-2.5 py-1.5 text-xs font-bold text-teal-950 transition hover:bg-teal-100 sm:inline-flex"
          >
            <Syringe className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
            Vacunas
          </Link>

          {viewMode === "professional" && (
            <>
              <Link
                href="/guias"
                title={t.header.guidelinesTitle}
                className="hidden items-center gap-1 rounded-xl border border-indigo-200 bg-indigo-50/70 px-2.5 py-1.5 text-xs font-bold text-indigo-950 transition hover:bg-indigo-100 sm:inline-flex"
              >
                <BookOpenCheck className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                {t.header.guidelinesBtn}
              </Link>
              <Link
                href="/grafo"
                title="Atlas del Grafo Farmacológico: comunidades terapéuticas y fármacos puente entre especialidades"
                className="hidden items-center gap-1 rounded-xl border border-teal-200 bg-teal-50/70 px-2.5 py-1.5 text-xs font-bold text-teal-950 transition hover:bg-teal-100 sm:inline-flex"
              >
                <Network className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                Grafo
              </Link>
            </>
          )}

          {onOpenTour && (
            <button
              type="button"
              onClick={onOpenTour}
              title={t.header.tourTitle}
              className="hidden items-center gap-1 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-teal-900 shadow-2xs transition hover:border-teal-300 hover:bg-teal-50 sm:inline-flex"
            >
              <Compass className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
              {t.header.tourBtn}
            </button>
          )}

          {!IS_NATIVE_SHELL && (
            <Link
              href="/profesionales"
              title="Pascal Pro Clínico"
              className="hidden items-center gap-1 rounded-xl border border-indigo-200 bg-indigo-50 px-2.5 py-1.5 text-xs font-bold text-indigo-950 transition hover:bg-indigo-100 sm:inline-flex"
            >
              <Award className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
              Pro
            </Link>
          )}

          <span className="hidden items-center gap-1 text-xs font-medium text-slate-600 xl:inline-flex">
            <ShieldCheck className="h-4 w-4 text-teal-700" aria-hidden="true" />
            {viewMode === "professional" ? t.common.zeroPhiTag : t.header.noRegTag}
          </span>
        </div>
      </div>
    </header>
  );
}
