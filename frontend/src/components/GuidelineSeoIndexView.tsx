import Link from "next/link";
import { ArrowLeft, ArrowRight, BookOpenCheck, Globe2, Sparkles, Stethoscope } from "lucide-react";
import {
  getGuidelineHref,
  SITE_URL,
  type GuidelineSeoLang,
  type SeoGuidelinesData,
} from "@/lib/seoGuidelines";

const INDEX_COPY: Record<
  GuidelineSeoLang,
  {
    backHome: string;
    title: string;
    subtitle: string;
    openInteractive: string;
    openAnalyzer: string;
    cardCta: string;
    drugsLabel: string;
    examsLabel: string;
    footerNote: string;
  }
> = {
  es: {
    backHome: "Volver al verificador",
    title: "32 Guías Clínicas Internacionales · Referencia Educativa y 34 Países",
    subtitle:
      "Índice estático abierto con explicación clara para pacientes y cuidadores, exámenes de seguimiento y preguntas clave para consulta. Accede al explorador interactivo para comparar adaptación local en 34 países y vista profesional.",
    openInteractive: "Explorar interactivamente (34 países)",
    openAnalyzer: "Analizar mis medicamentos",
    cardCta: "Ver guía educativa",
    drugsLabel: "fármacos",
    examsLabel: "exámenes",
    footerNote:
      "Concomitant Pascal · Síntesis bibliográfica original Clean-Room · 0 % PHI · No-SaMD.",
  },
  en: {
    backHome: "Back to checker",
    title: "32 Global Clinical Guidelines · Patient Reference & 34 Countries",
    subtitle:
      "Open bibliographic index with plain-language patient explanations, linked lab checks, and 3 appointment questions. Launch the interactive explorer for 34-country formulary alignment and the attested clinician view.",
    openInteractive: "Open interactive 34-country explorer",
    openAnalyzer: "Check my medications",
    cardCta: "Read educational guide",
    drugsLabel: "drugs",
    examsLabel: "labs",
    footerNote:
      "Concomitant Pascal · 100% Clean-Room original bibliographic synthesis · 0% PHI · Non-SaMD.",
  },
  pt: {
    backHome: "Voltar ao verificador",
    title: "32 Diretrizes Clínicas Internacionais · Referência Educativa e 34 Países",
    subtitle:
      "Índice bibliográfico aberto com explicação clara para pacientes e cuidadores, exames de acompanhamento e 3 perguntas para a consulta. Acesse o explorador interativo para comparar 34 países e a visão profissional.",
    openInteractive: "Abrir explorador interativo (34 países)",
    openAnalyzer: "Verificar meus medicamentos",
    cardCta: "Ver diretriz educativa",
    drugsLabel: "fármacos",
    examsLabel: "exames",
    footerNote:
      "Concomitant Pascal · Síntese bibliográfica original Clean-Room · 0% PHI · No-SaMD.",
  },
};

export function GuidelineSeoIndexView({
  lang,
  catalog,
}: {
  lang: GuidelineSeoLang;
  catalog: SeoGuidelinesData;
}) {
  const c = INDEX_COPY[lang];
  const canonicalUrl = `${SITE_URL}${getGuidelineHref(lang)}`;

  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "CollectionPage",
    url: canonicalUrl,
    name: c.title,
    description: c.subtitle,
    inLanguage: lang,
    numberOfItems: catalog.guidelines.length,
  };

  return (
    <div className="min-h-screen bg-[#F7F9F8] text-slate-900">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-bold text-slate-800 hover:bg-slate-50"
            >
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              {c.backHome}
            </Link>
            <div className="flex items-center gap-1.5 text-sm font-extrabold text-indigo-950">
              <BookOpenCheck className="h-4 w-4 text-indigo-700" aria-hidden="true" />
              <span>Concomitant Pascal</span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <nav
              aria-label="Language switcher"
              className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-0.5 text-[11px] font-extrabold uppercase"
            >
              {(["es", "en", "pt"] as const).map((code) => (
                <Link
                  key={code}
                  href={getGuidelineHref(code)}
                  className={`rounded-lg px-2.5 py-1 transition ${
                    lang === code
                      ? "bg-teal-800 text-white"
                      : "text-slate-600 hover:bg-white"
                  }`}
                >
                  {code}
                </Link>
              ))}
            </nav>
            <Link
              href="/guias"
              className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-900 px-3 py-1.5 text-xs font-bold text-white hover:bg-indigo-950"
            >
              <Stethoscope className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">{c.openInteractive}</span>
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
        <section className="rounded-2xl border border-indigo-200/80 bg-white p-6 shadow-xs">
          <div className="flex flex-wrap items-center gap-2 text-xs font-bold text-indigo-900">
            <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-3 py-1">
              <Globe2 className="h-3.5 w-3.5" aria-hidden="true" />
              {catalog.counts.guidelines} · {catalog.counts.labs} · {catalog.counts.countries}
            </span>
          </div>
          <h1 className="mt-3 text-2xl font-black tracking-tight text-slate-950 sm:text-3xl">
            {c.title}
          </h1>
          <p className="mt-2 max-w-3xl text-sm leading-relaxed text-slate-600">{c.subtitle}</p>
          <div className="mt-4 flex flex-wrap gap-3">
            <Link
              href="/"
              className="inline-flex items-center gap-2 rounded-xl bg-teal-800 px-4 py-2.5 text-sm font-bold text-white hover:bg-teal-900"
            >
              <Sparkles className="h-4 w-4" aria-hidden="true" />
              {c.openAnalyzer}
            </Link>
            <Link
              href="/guias"
              className="inline-flex items-center gap-2 rounded-xl border border-indigo-200 bg-indigo-50 px-4 py-2.5 text-sm font-bold text-indigo-950 hover:bg-indigo-100"
            >
              <Stethoscope className="h-4 w-4" aria-hidden="true" />
              {c.openInteractive}
            </Link>
          </div>
        </section>

        <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {catalog.guidelines.map((g) => (
            <Link
              key={g.guideline_id}
              href={getGuidelineHref(lang, g.slug)}
              className="group flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-xs transition hover:border-teal-300 hover:shadow-sm"
            >
              <div>
                <div className="flex items-center justify-between gap-2 text-[11px] font-bold">
                  <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-indigo-900">
                    {g.domain_label}
                  </span>
                  <span className="text-slate-400">{g.evidence_year}</span>
                </div>
                <h2 className="mt-2.5 text-base font-extrabold text-slate-950 group-hover:text-teal-900">
                  {g.title}
                </h2>
                <p className="mt-1 text-xs font-semibold text-slate-500">{g.organization}</p>
                <p className="mt-2 line-clamp-3 text-xs leading-relaxed text-slate-700">
                  {g.patient_plain_summary}
                </p>
              </div>
              <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-xs font-bold">
                <span className="text-slate-500">
                  {g.total_linked_drugs} {c.drugsLabel} · {g.related_exams.length} {c.examsLabel}
                </span>
                <span className="inline-flex items-center gap-1 text-teal-800 group-hover:translate-x-0.5 transition">
                  {c.cardCta}
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </span>
              </div>
            </Link>
          ))}
        </section>

        <footer className="rounded-2xl border border-slate-200 bg-white p-4 text-xs text-slate-500">
          {c.footerNote} · v{catalog.version} · {catalog.reviewed_iso}
        </footer>
      </main>
    </div>
  );
}
