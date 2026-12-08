"use client";

import Image from "next/image";
import { Compass, Globe, HeartHandshake, ShieldCheck, Stethoscope, User } from "lucide-react";
import type { CountryOption, ViewMode } from "@/lib/types";

interface HeaderProps {
  viewMode: ViewMode;
  onViewModeChange: (mode: ViewMode) => void;
  countryIso2?: string;
  countries?: CountryOption[];
  onCountryChange?: (iso2: string) => void;
  countrySourceHint?: string | null;
  onOpenTour?: () => void;
}

export function Header({
  viewMode,
  onViewModeChange,
  countryIso2,
  countries = [],
  onCountryChange,
  countrySourceHint,
  onOpenTour,
}: HeaderProps) {
  return (
    <header className="no-print sticky top-0 z-30 border-b border-slate-200/90 bg-white/95 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="h-11 w-11 shrink-0 overflow-hidden rounded-full bg-[#F7F9F8] shadow-sm ring-2 ring-teal-700/25">
            <Image
              src="/pascal/pascal-welcome.jpg"
              alt="Pascal, compañero Fila Brasileiro negro"
              width={44}
              height={44}
              priority
              className="h-full w-full object-cover"
            />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-lg font-bold tracking-tight text-slate-900">Pascal</span>
              <span className="hidden rounded-full bg-teal-50 px-2.5 py-0.5 text-xs font-semibold text-teal-900 ring-1 ring-teal-200 sm:inline-block">
                {viewMode === "professional"
                  ? "Vigilancia Farmacológica Transversal"
                  : "Guía abierta y gratuita de medicamentos"}
              </span>
            </div>
            <p className="text-xs text-slate-600">
              {viewMode === "professional"
                ? "Un mismo caso en 3 lentes · Paciente, Cuidador/a y Profesional · LATAM & España"
                : "Guía clara para tus medicamentos en casa y en consulta · LATAM & España"}
            </p>
          </div>
        </div>

        <div className="flex w-full min-w-0 flex-wrap items-center gap-2 sm:w-auto sm:justify-end">
          {countryIso2 && countries.length > 0 && onCountryChange && (
            <div
              className="inline-flex max-w-full items-center gap-1.5 rounded-xl border border-teal-200 bg-teal-50/70 px-2.5 py-1.5 text-xs font-semibold text-teal-950"
              title={
                countrySourceHint
                  ? `País de referencia (${countrySourceHint}). Ajusta marcas comerciales, horarios, urgencias y portal sanitario.`
                  : "País de referencia: ajusta marcas comerciales, horarios, urgencias y portal sanitario."
              }
            >
              <Globe className="h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
              <label htmlFor="header-country-select" className="sr-only">
                País de referencia
              </label>
              <select
                id="header-country-select"
                value={countryIso2}
                onChange={(e) => onCountryChange(e.target.value)}
                className="max-w-[140px] cursor-pointer truncate bg-transparent pr-1 text-xs font-semibold text-teal-950 focus:outline-none sm:max-w-none"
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
            className="inline-flex max-w-full rounded-xl border border-slate-300 bg-slate-100 p-1"
            role="group"
            aria-label="Cambiar lente de visualización"
          >
            <button
              type="button"
              aria-pressed={viewMode === "patient"}
              onClick={() => onViewModeChange("patient")}
              className={`flex items-center gap-1 rounded-lg px-2 py-1.5 text-[11px] font-semibold transition-all sm:gap-1.5 sm:px-3 sm:text-xs ${
                viewMode === "patient"
                  ? "bg-white text-teal-950 shadow-sm ring-1 ring-slate-300"
                  : "text-slate-700 hover:text-slate-950"
              }`}
            >
              <User className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              Para mí
            </button>
            <button
              type="button"
              aria-pressed={viewMode === "caregiver"}
              onClick={() => onViewModeChange("caregiver")}
              className={`flex items-center gap-1 rounded-lg px-2 py-1.5 text-[11px] font-semibold transition-all sm:gap-1.5 sm:px-3 sm:text-xs ${
                viewMode === "caregiver"
                  ? "bg-amber-700 text-white shadow-sm"
                  : "text-slate-700 hover:text-slate-950"
              }`}
            >
              <HeartHandshake className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              Cuidador/a
            </button>
            <button
              type="button"
              aria-pressed={viewMode === "professional"}
              onClick={() => onViewModeChange("professional")}
              className={`flex items-center gap-1 rounded-lg px-2 py-1.5 text-[11px] font-semibold transition-all sm:gap-1.5 sm:px-3 sm:text-xs ${
                viewMode === "professional"
                  ? "bg-teal-800 text-white shadow-sm"
                  : "text-slate-700 hover:text-slate-950"
              }`}
            >
              <Stethoscope className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              Profesional
            </button>
          </div>
          {onOpenTour && (
            <button
              type="button"
              onClick={onOpenTour}
              title="Ver recorrido rápido por los módulos de Pascal"
              className="inline-flex items-center gap-1 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-[11px] font-semibold text-teal-900 shadow-2xs transition hover:border-teal-300 hover:bg-teal-50 sm:text-xs"
            >
              <Compass className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
              Tour
            </button>
          )}
          <span className="hidden items-center gap-1 text-xs font-medium text-slate-600 xl:inline-flex">
            <ShieldCheck className="h-4 w-4 text-teal-700" aria-hidden="true" />
            Sin registro · 0 % PHI
          </span>
        </div>
      </div>
    </header>
  );
}
