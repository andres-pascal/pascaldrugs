import type { Metadata } from "next";
import Link from "next/link";
import { GuidelinesStandaloneClient } from "@/components/GuidelinesStandaloneClient";
import {
  buildGuidelineLanguageAlternates,
  getGuidelineHref,
  getSeoGuidelines,
  SITE_URL,
} from "@/lib/seoGuidelines";

export const metadata: Metadata = {
  title: "32 Guías Clínicas Internacionales y Adaptación en 34 Países | Concomitant Pascal",
  description:
    "Consulta abierta de 32 guías clínicas internacionales (ESC, ADA, KDIGO, GINA, GOLD, CANMAT, NICE, IASP, EULAR, ECCO, OMS, ESMO, AAD, EGS) con 29 exámenes Dual-Lens y adaptación local en 34 países.",
  alternates: {
    canonical: `${SITE_URL}/guias`,
    languages: buildGuidelineLanguageAlternates(),
  },
};

export default function GuidelinesPage() {
  const esCatalog = getSeoGuidelines("es");

  return (
    <>
      <GuidelinesStandaloneClient />
      <section
        aria-label="Índice estático de 32 guías clínicas internacionales"
        className="mx-auto max-w-6xl px-4 pb-12 sm:px-6"
      >
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-extrabold text-slate-950">
                Índice completo de las 32 guías educativas (ES · EN · PT)
              </h2>
              <p className="mt-1 text-xs text-slate-600">
                Acceso directo a cada ficha educativa con exámenes vinculados y preguntas para consulta.
              </p>
            </div>
            <div className="flex items-center gap-2 text-xs font-bold">
              <Link
                href="/en/guidelines"
                className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-slate-700 hover:bg-slate-100"
              >
                English (32)
              </Link>
              <Link
                href="/pt/diretrizes"
                className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-slate-700 hover:bg-slate-100"
              >
                Português (32)
              </Link>
            </div>
          </div>

          <div className="mt-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
            {esCatalog.guidelines.map((g) => (
              <Link
                key={g.guideline_id}
                href={getGuidelineHref("es", g.slug)}
                className="rounded-xl border border-slate-200/80 bg-slate-50/60 p-3 transition hover:border-teal-300 hover:bg-teal-50/40"
              >
                <p className="text-[10px] font-bold uppercase tracking-wide text-indigo-800">
                  {g.domain_label}
                </p>
                <p className="mt-1 text-xs font-extrabold text-slate-900">{g.title}</p>
                <p className="mt-0.5 text-[11px] text-slate-500">{g.organization}</p>
              </Link>
            ))}
          </div>
        </div>
      </section>
    </>
  );
}
