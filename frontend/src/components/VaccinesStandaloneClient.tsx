"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ArrowLeft,
  HeartHandshake,
  Loader2,
  Sparkles,
  Stethoscope,
  Syringe,
  User,
} from "lucide-react";
import { Footer } from "@/components/Footer";
import { VaccinesGuidancePanel } from "@/components/VaccinesGuidancePanel";
import { getVaccinesCatalog } from "@/lib/api";
import type { VaccineGuidancePayload, ViewMode } from "@/lib/types";

const COUNTRY_CHOICES = [
  { iso2: "CL", label: "Chile (PNI MINSAL)" },
  { iso2: "ES", label: "España (CISNS / AEP)" },
  { iso2: "CO", label: "Colombia (PAI MinSalud)" },
  { iso2: "MX", label: "México (CENSIA)" },
  { iso2: "AR", label: "Argentina (MSAL)" },
  { iso2: "PE", label: "Perú (MINSA)" },
  { iso2: "BR", label: "Brasil (PNI / CRIE SUS)" },
  { iso2: "PT", label: "Portugal (PNV DGS)" },
  { iso2: "GB", label: "Reino Unido (NHS)" },
  { iso2: "US", label: "Estados Unidos (CDC ACIP)" },
];

const STAGE_CHOICES: Array<{
  id: string;
  label: string;
  ageBand: string;
  pedSub: string | null;
  canPregnant: boolean;
}> = [
  { id: "0-2", label: "0–2 años (Lactante)", ageBand: "0-17", pedSub: "0-2", canPregnant: false },
  { id: "3-5", label: "3–5 años", ageBand: "0-17", pedSub: "3-5", canPregnant: false },
  { id: "6-11", label: "6–11 años", ageBand: "0-17", pedSub: "6-11", canPregnant: false },
  { id: "12-17", label: "12–17 años", ageBand: "0-17", pedSub: "12-17", canPregnant: true },
  { id: "18-39", label: "18–39 años", ageBand: "18-39", pedSub: null, canPregnant: true },
  { id: "40-64", label: "40–64 años", ageBand: "40-64", pedSub: null, canPregnant: true },
  { id: "65-79", label: "65–79 años", ageBand: "65-79", pedSub: null, canPregnant: false },
  { id: "80+", label: "80+ años", ageBand: "80+", pedSub: null, canPregnant: false },
];

const QUICK_DRUG_LINKS = [
  { label: "Cruzar Metotrexato + Prednisona", meds: "Metotrexato,Prednisona" },
  { label: "Cruzar Warfarina + Bisoprolol", meds: "Warfarina,Bisoprolol" },
  { label: "Cruzar Metformina + Losartán", meds: "Metformina,Losartán" },
];

export function VaccinesStandaloneClient() {
  const [viewMode, setViewMode] = useState<ViewMode>("patient");
  const [countryIso2, setCountryIso2] = useState<string>("CL");
  const [stageId, setStageId] = useState<string>("40-64");
  const [pregnant, setPregnant] = useState<boolean>(false);
  const [immunosuppressed, setImmunosuppressed] = useState<boolean>(false);
  const [anticoagulated, setAnticoagulated] = useState<boolean>(false);
  const [latexAllergy, setLatexAllergy] = useState<boolean>(false);

  const [guidance, setGuidance] = useState<VaccineGuidancePayload | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem("pascal_country_v1");
      if (saved && saved.length === 2) {
        const up = saved.toUpperCase();
        if (COUNTRY_CHOICES.some((c) => c.iso2 === up)) setCountryIso2(up);
      }
    } catch {
      /* ignore */
    }
  }, []);

  const currentStage = STAGE_CHOICES.find((s) => s.id === stageId) ?? STAGE_CHOICES[5];
  const effectivePregnant = currentStage.canPregnant ? pregnant : false;

  useEffect(() => {
    if (!currentStage.canPregnant && pregnant) {
      setPregnant(false);
    }
  }, [currentStage.canPregnant, pregnant]);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    getVaccinesCatalog(
      {
        countryIso2,
        ageBand: currentStage.ageBand,
        pediatricSubBand: currentStage.pedSub,
        pregnant: effectivePregnant,
        immunosuppressed,
        anticoagulated,
        latexAllergy,
        lang: "es",
      },
      controller.signal,
    )
      .then((data) => {
        setGuidance(data);
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(err instanceof Error ? err.message : "No fue posible cargar la guía de vacunas.");
      })
      .finally(() => {
        setLoading(false);
      });
    return () => controller.abort();
  }, [
    countryIso2,
    currentStage.ageBand,
    currentStage.pedSub,
    effectivePregnant,
    immunosuppressed,
    anticoagulated,
    latexAllergy,
  ]);

  return (
    <div className="min-h-screen bg-[#F7F9F8] text-slate-900">
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-bold text-slate-800 hover:bg-slate-50"
            >
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Volver a Concomitant Pascal
            </Link>
            <div className="flex items-center gap-1.5 text-sm font-extrabold text-teal-950">
              <Syringe className="h-4 w-4 text-teal-700" aria-hidden="true" />
              <span>Concomitant Pascal · Vacunas y Seguridad</span>
            </div>
          </div>

          <div
            role="group"
            aria-label="Cambiar enfoque de lectura"
            className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-0.5 text-xs font-bold"
          >
            {(
              [
                { id: "patient" as const, label: "Para mí", Icon: User },
                { id: "caregiver" as const, label: "Cuidador/a", Icon: HeartHandshake },
                { id: "professional" as const, label: "Profesional", Icon: Stethoscope },
              ]
            ).map(({ id, label, Icon }) => (
              <button
                key={id}
                type="button"
                onClick={() => setViewMode(id)}
                className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 transition ${
                  viewMode === id
                    ? "bg-teal-800 text-white shadow-2xs"
                    : "text-slate-700 hover:bg-white"
                }`}
              >
                <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{label}</span>
              </button>
            ))}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-5 px-4 py-6 sm:px-6">
        {/* Hero */}
        <div className="rounded-2xl border border-teal-200 bg-gradient-to-r from-teal-900 via-teal-800 to-sky-900 p-5 text-white shadow-sm">
          <div className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-[11px] font-bold">
            <Sparkles className="h-3.5 w-3.5 text-amber-300" aria-hidden="true" />
            15 Vacunas Núcleo · Evidencia Internacional + 10 Calendarios Locales · 0 % PHI
          </div>
          <h1 className="mt-2 text-xl font-extrabold tracking-tight sm:text-2xl">
            Vacunas por Edad, Medicamentos Activos, Alergias y Efectos Secundarios
          </h1>
          <p className="mt-1.5 max-w-3xl text-xs leading-relaxed text-teal-50 sm:text-sm">
            Consulta qué vacunas corresponden según etapa de la vida, embarazo o tratamientos como{" "}
            <strong>inmunosupresores</strong> y <strong>anticoagulantes</strong>, separa mitos reales de alergias
            (huevo, penicilina, látex) y distingue efectos esperables en 24–48 h de señales de alarma.
          </p>
          <div className="mt-3.5 flex flex-wrap gap-2">
            {QUICK_DRUG_LINKS.map((item) => (
              <Link
                key={item.label}
                href={`/?meds=${encodeURIComponent(item.meds)}`}
                className="inline-flex items-center gap-1 rounded-xl bg-white/15 px-3 py-1.5 text-xs font-bold text-white ring-1 ring-white/25 transition hover:bg-white/25"
              >
                {item.label} →
              </Link>
            ))}
          </div>
        </div>

        {/* Interactive Profile Explorer Controls */}
        <section
          aria-label="Filtros del explorador de vacunas"
          className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs sm:p-5"
        >
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div>
              <label htmlFor="vac-country" className="block text-xs font-extrabold text-slate-800">
                País y calendario nacional de referencia
              </label>
              <select
                id="vac-country"
                value={countryIso2}
                onChange={(e) => setCountryIso2(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-900 focus:border-teal-700 focus:outline-none"
              >
                {COUNTRY_CHOICES.map((c) => (
                  <option key={c.iso2} value={c.iso2}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <span className="block text-xs font-extrabold text-slate-800">
                Etapa de la vida / edad
              </span>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {STAGE_CHOICES.map((st) => (
                  <button
                    key={st.id}
                    type="button"
                    onClick={() => setStageId(st.id)}
                    className={`rounded-xl px-2.5 py-1.5 text-xs font-bold transition ${
                      stageId === st.id
                        ? "bg-teal-800 text-white shadow-2xs"
                        : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                    }`}
                  >
                    {st.label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
            <span className="text-[11px] font-extrabold uppercase tracking-wide text-slate-500">
              Simular situaciones frecuentes:
            </span>
            {currentStage.canPregnant && (
              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-bold text-slate-800 hover:bg-teal-50">
                <input
                  type="checkbox"
                  checked={effectivePregnant}
                  onChange={(e) => setPregnant(e.target.checked)}
                  className="h-3.5 w-3.5 accent-teal-800"
                />
                Embarazo
              </label>
            )}
            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-bold text-slate-800 hover:bg-rose-50">
              <input
                type="checkbox"
                checked={immunosuppressed}
                onChange={(e) => setImmunosuppressed(e.target.checked)}
                className="h-3.5 w-3.5 accent-rose-700"
              />
              Tomo inmunosupresores / corticoides
            </label>
            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-bold text-slate-800 hover:bg-amber-50">
              <input
                type="checkbox"
                checked={anticoagulated}
                onChange={(e) => setAnticoagulated(e.target.checked)}
                className="h-3.5 w-3.5 accent-amber-700"
              />
              Tomo anticoagulantes
            </label>
            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-bold text-slate-800 hover:bg-indigo-50">
              <input
                type="checkbox"
                checked={latexAllergy}
                onChange={(e) => setLatexAllergy(e.target.checked)}
                className="h-3.5 w-3.5 accent-indigo-700"
              />
              Alergia al látex
            </label>
          </div>
        </section>

        {loading && !guidance ? (
          <div className="flex items-center justify-center gap-2 rounded-2xl border border-slate-200 bg-white p-10 text-sm font-semibold text-slate-600">
            <Loader2 className="h-5 w-5 animate-spin text-teal-700" aria-hidden="true" />
            Cargando guía de vacunas y programa local...
          </div>
        ) : error ? (
          <div className="rounded-2xl border border-rose-200 bg-rose-50 p-5 text-xs font-semibold text-rose-900">
            {error}
          </div>
        ) : guidance ? (
          <div className={loading ? "opacity-60 transition-opacity" : "transition-opacity"}>
            <VaccinesGuidancePanel guidance={guidance} viewMode={viewMode} />
          </div>
        ) : null}
      </main>

      <Footer countryIso2={countryIso2} viewMode={viewMode} />
    </div>
  );
}
