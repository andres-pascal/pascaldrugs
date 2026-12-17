"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowLeft, BookOpenCheck, HeartHandshake, Sparkles, Stethoscope, User } from "lucide-react";
import { ClinicalGuidelinesPanel } from "@/components/ClinicalGuidelinesPanel";
import { Footer } from "@/components/Footer";
import {
  ProfessionalGateModal,
  isProfessionalAttestedInSession,
} from "@/components/ProfessionalGateModal";
import { useLocale } from "@/lib/i18n/LocaleContext";
import type { ViewMode } from "@/lib/types";

const QUICK_GUIDELINE_EXAMPLES = [
  { label: "Hipertensión + Colesterol", meds: "Losartán,Amlodipino,Rosuvastatina" },
  { label: "Diabetes T2 + Protección Renal", meds: "Metformina,Semaglutida,Empagliflozina" },
  { label: "Rinitis Alérgica (ARIA)", meds: "Cetirizina,Mometasona" },
  { label: "Asma (GINA Track 1)", meds: "Budesonida,Formoterol,Salbutamol" },
  { label: "H. pylori (Maastricht VI)", meds: "Pylera,Esomeprazol" },
];

export function GuidelinesStandaloneClient() {
  const { locale, setLocale, t } = useLocale();
  // Strict 3-lens safety: public /guias defaults to Patient-safe view unless clinician attested ProfessionalGateModal!
  const [viewMode, setViewMode] = useState<ViewMode>("patient");
  const [proGateOpen, setProGateOpen] = useState<boolean>(false);
  const [countryIso2, setCountryIso2] = useState<string>("CL");

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem("pascal_country_v1");
      if (saved && saved.length === 2) setCountryIso2(saved.toUpperCase());
      if (isProfessionalAttestedInSession()) {
        setViewMode("professional");
      }
    } catch {
      /* ignore */
    }
  }, []);

  const handleRequestProLens = () => {
    if (isProfessionalAttestedInSession()) {
      setViewMode("professional");
    } else {
      setProGateOpen(true);
    }
  };

  const isPro = viewMode === "professional";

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
              {t.common.backToApp}
            </Link>
            <div className="flex items-center gap-1.5 text-sm font-extrabold text-indigo-950">
              <BookOpenCheck className="h-4 w-4 text-indigo-700" aria-hidden="true" />
              <span>Concomitant Pascal · {t.footer.guidelinesLink}</span>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {/* Explicit 3-Lens Toggle with Professional Gate */}
            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-0.5 text-xs font-bold">
              <button
                type="button"
                onClick={() => setViewMode("patient")}
                className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 transition ${
                  viewMode === "patient" ? "bg-teal-800 text-white shadow-2xs" : "text-slate-600 hover:bg-white"
                }`}
              >
                <User className="h-3.5 w-3.5" aria-hidden="true" />
                {t.header.lensPatient}
              </button>
              <button
                type="button"
                onClick={() => setViewMode("caregiver")}
                className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 transition ${
                  viewMode === "caregiver" ? "bg-teal-800 text-white shadow-2xs" : "text-slate-600 hover:bg-white"
                }`}
              >
                <HeartHandshake className="h-3.5 w-3.5" aria-hidden="true" />
                {t.header.lensCaregiver}
              </button>
              <button
                type="button"
                onClick={handleRequestProLens}
                className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 transition ${
                  isPro ? "bg-indigo-900 text-white shadow-2xs" : "text-slate-600 hover:bg-white"
                }`}
              >
                <Stethoscope className="h-3.5 w-3.5" aria-hidden="true" />
                {t.header.lensPro}
              </button>
            </div>

            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-0.5 text-[11px] font-extrabold uppercase">
              {(["es", "en", "pt"] as const).map((code) => (
                <button
                  key={code}
                  type="button"
                  onClick={() => setLocale(code)}
                  className={`rounded-lg px-2 py-1 ${
                    locale === code ? "bg-teal-800 text-white" : "text-slate-600 hover:bg-white"
                  }`}
                >
                  {code}
                </button>
              ))}
            </div>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-5 px-4 py-6 sm:px-6">
        <div className="rounded-2xl border border-teal-200 bg-gradient-to-r from-teal-900 via-teal-800 to-indigo-900 p-5 text-white shadow-sm">
          <div className="inline-flex flex-wrap items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-[11px] font-bold">
            <Sparkles className="h-3.5 w-3.5 text-amber-300" aria-hidden="true" />
            {isPro
              ? "Guías Clínicas Internacionales · Modo Explorativo MBE · Escaleras 1.ª / 2.ª / 3.ª Línea · 34 Países"
              : "Guía Educativa para Pacientes y Cuidadores · Preguntas para Consulta · 34 Países · No-SaMD"}
          </div>
          <h1 className="mt-2 text-xl font-extrabold tracking-tight sm:text-2xl">
            {isPro
              ? "Guías Clínicas, Líneas de Tratamiento y Modo Explorativo (MBE · No-SaMD)"
              : "Entiende para qué sirven los tratamientos y prepara mejores preguntas para tu médico"}
          </h1>
          <p className="mt-1.5 max-w-3xl text-xs leading-relaxed text-teal-50 sm:text-sm">
            {isPro ? (
              <>
                Explora escaleras terapéuticas, grados de recomendación, adaptación de formulario en 34 países y el{" "}
                <strong>Modo Explorativo MBE</strong> (alternativas con evidencia oficial cuando falta o no se tolera el
                fármaco habitual).
              </>
            ) : (
              <>
                Resúmenes en lenguaje claro basados en guías médicas internacionales para dialogar con tu médico o
                farmacéutico sin tecnicismos alarmistas. Si eres profesional de la salud o estudiante, activa el lente{" "}
                <strong>Profesional</strong> arriba para ver líneas de tratamiento y modo MBE.
              </>
            )}
          </p>
          <div className="mt-3.5 flex flex-wrap items-center gap-2">
            {QUICK_GUIDELINE_EXAMPLES.map((ex) => (
              <Link
                key={ex.label}
                href={`/?meds=${encodeURIComponent(ex.meds)}`}
                className="inline-flex items-center gap-1 rounded-xl bg-white/15 px-3 py-1.5 text-xs font-bold text-white ring-1 ring-white/25 transition hover:bg-white/25"
              >
                {ex.label} →
              </Link>
            ))}
            {!isPro && (
              <button
                type="button"
                onClick={handleRequestProLens}
                className="inline-flex items-center gap-1.5 rounded-xl bg-amber-400 px-3 py-1.5 text-xs font-extrabold text-slate-950 shadow-2xs transition hover:bg-amber-300"
              >
                <Stethoscope className="h-3.5 w-3.5" aria-hidden="true" />
                Desbloquear vista Profesional (líneas y MBE)
              </button>
            )}
          </div>
        </div>

        <ClinicalGuidelinesPanel
          matchedGuidelines={[]}
          viewMode={viewMode}
          defaultCountryIso2={countryIso2}
          defaultCountryNameEs={countryIso2}
          defaultShowAll={true}
        />
      </main>

      <Footer countryIso2={countryIso2} viewMode={viewMode} />

      <ProfessionalGateModal
        open={proGateOpen}
        onConfirm={() => {
          setProGateOpen(false);
          setViewMode("professional");
        }}
        onCancel={() => setProGateOpen(false)}
      />
    </div>
  );
}
